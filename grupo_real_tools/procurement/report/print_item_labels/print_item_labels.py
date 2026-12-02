import frappe
from frappe import _
from frappe.utils import cint
from frappe.utils.nestedset import get_descendants_of

from grupo_real_tools.ecommerce.catalog import get_catalog_item_price


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"fieldname": "item_code", "label": _("Item Code"), "fieldtype": "Link", "options": "Item", "width": 170},
		{"fieldname": "image", "label": _("Image"), "fieldtype": "Data", "width": 135},
		{"fieldname": "item_name", "label": _("Item Name"), "fieldtype": "Data", "width": 320},
		{"fieldname": "item_group", "label": _("Item Group"), "fieldtype": "Link", "options": "Item Group", "width": 110, "align": "center"},
		{"fieldname": "qty", "label": _("Qty"), "fieldtype": "Float", "width": 90, "align": "center"},
		{"fieldname": "price_list_rate", "label": _("Price List Rate"), "fieldtype": "Data", "align": "center"},
		{"fieldname": "rate", "label": _("Rate"), "fieldtype": "Data", "width": 70, "align": "center"},
		{"fieldname": "discount_percentage", "label": _("Discount Percentage"), "fieldtype": "Percent", "width": 150, "align": "center"},
	]
	if not filters.company:
		return columns, [], _("Please select a company.")
	if filters.pricing_rule and filters.purchase_receipt:
		frappe.throw(_("Select either a Pricing Rule or a Purchase Receipt."))
	if not (
		filters.warehouse or filters.item_group or filters.item_code
		or (filters.item_name or "").strip() or filters.pricing_rule or filters.purchase_receipt
	):
		return columns, [], _("Please set filters")

	return columns, get_rows(filters)


def get_rows(filters):
	source_items = get_source_item_codes(filters)
	if source_items == []:
		return []

	item_fields = ["name", "item_name", "item_group", "variant_of", "image", "stock_uom"]
	search_filters = {}
	if search := (filters.item_name or "").strip():
		matches = frappe.get_list(
			"Item", filters={"disabled": 0, "item_name": ["like", f"%{search}%"]}, fields=["name", "has_variants"]
		)
		if not matches:
			return []
		search_filters = {
			"name": ["in", [item.name for item in matches if not item.has_variants]],
			"variant_of": ["in", [item.name for item in matches if item.has_variants]],
		}

	include_zero_stock = cint(filters.include_zero_stock_items)
	keep_selected = include_zero_stock and (filters.item_code or source_items is not None)
	stock = None
	if filters.warehouse:
		warehouse = frappe.get_doc("Warehouse", filters.warehouse, check_permission="read")
		if warehouse.is_group or warehouse.company != filters.company:
			frappe.throw(_("Select an individual warehouse from the selected company."))
		bin_filters = {"warehouse": filters.warehouse}
		if source_items is not None:
			bin_filters["item_code"] = ["in", source_items]
		if not keep_selected:
			bin_filters["actual_qty"] = [">=" if include_zero_stock else ">", 0]
		stock = dict(
			frappe.get_all(
				"Bin",
				filters=bin_filters,
				fields=["item_code", "actual_qty"],
				as_list=True,
			)
		)
		if not stock and not keep_selected:
			return []

	item_filters = [["disabled", "=", 0], ["has_variants", "=", 0]]
	if source_items is not None:
		item_filters.append(["name", "in", source_items])
	if filters.item_group:
		group = filters.item_group
		frappe.get_doc("Item Group", group, check_permission="read")
		item_filters.append(["item_group", "in", [group, *get_descendants_of("Item Group", group)]])
	if filters.item_code:
		codes = [filters.item_code] if isinstance(filters.item_code, str) else filters.item_code
		selected = frappe.get_list(
			"Item", filters={"name": ["in", codes], "disabled": 0}, fields=["name", "has_variants"]
		)
		skus = {item.name for item in selected if not item.has_variants}
		skus.update(get_variant_codes([item.name for item in selected if item.has_variants]))
		if not skus:
			return []
		item_filters.append(["name", "in", sorted(skus)])
	if stock is not None and not keep_selected:
		item_filters.append(["name", "in", list(stock)])
	items = frappe.get_list(
		"Item", filters=item_filters, or_filters=search_filters, fields=item_fields,
		order_by="item_name, name"
	)
	template_names = {item.variant_of for item in items if item.variant_of}
	templates = {}
	if template_names:
		templates = {
			item.name: item
			for item in frappe.get_list(
				"Item", filters={"name": ["in", list(template_names)]}, fields=["name", "item_name"]
			)
		}
	return build_tree(items, templates, stock, price_list=filters.price_list, company=filters.company)


def get_source_item_codes(filters):
	if filters.pricing_rule:
		rule = frappe.get_doc("Pricing Rule", filters.pricing_rule, check_permission="read")
		if rule.apply_on != "Item Code" or (rule.company and rule.company != filters.company):
			frappe.throw(_("Select a Pricing Rule that applies to Item Code for the selected company."))

		codes = {row.item_code for row in rule.items if row.item_code}
		# ERPNext also matches an Item Code rule against a variant's template.
		codes.update(get_variant_codes(sorted(codes)))
		return sorted(codes)

	if filters.purchase_receipt:
		receipt = frappe.get_doc("Purchase Receipt", filters.purchase_receipt, check_permission="read")
		if receipt.company != filters.company or receipt.docstatus != 1 or receipt.is_return:
			frappe.throw(_("Select a submitted Purchase Receipt for the selected company."))

		return sorted({row.item_code for row in receipt.items if row.item_code})

	return None


def get_variant_codes(template_codes):
	if not template_codes:
		return []
	return frappe.get_list(
		"Item", filters={"variant_of": ["in", template_codes], "disabled": 0}, pluck="name"
	)


def build_tree(items, templates, stock, *, price_list=None, company=None):
	groups = {}
	for item in items:
		template = templates.get(item.variant_of)
		group = groups.setdefault(template.name if template else item.name, [])
		if template and not group:
			group.append(
				{"item_code": template.name, "item_name": template.item_name, "indent": 0, "is_template": True}
			)

		price = get_catalog_item_price(item.name, price_list=price_list, company=company)
		label_pricing = {
			"formatted_mrp": price.get("formatted_mrp"),
			"formatted_price": price.get("formatted_price"),
			"discount_percent": price.get("discount_percent") or 0,
			"formatted_discount_percent": price.get("formatted_discount_percent"),
		}
		group.append(
			{
				"item_code": item.name,
				"item_name": item.item_name,
				"item_group": item.item_group,
				"image": item.image,
				"qty": stock.get(item.name, 0) if stock is not None else None,
				"stock_uom": item.stock_uom,
				"price_list_rate": label_pricing["formatted_mrp"] or label_pricing["formatted_price"],
				"rate": label_pricing["formatted_price"] if label_pricing["discount_percent"] else None,
				"discount_percentage": label_pricing["discount_percent"] or None,
				"label_pricing": label_pricing,
				"indent": int(bool(template)),
			}
		)

	return [row for group in groups.values() for row in group]
