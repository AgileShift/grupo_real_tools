import frappe
from frappe import _
from frappe.utils import cint
from frappe.utils.nestedset import get_descendants_of
from frappe.www.printview import get_rendered_raw_commands

from grupo_real_tools.ecommerce.catalog import get_catalog_item_price


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"fieldname": "item_code", "label": _("Item Code"), "fieldtype": "Link", "options": "Item", "width": 150},
		{"fieldname": "image", "label": _("Image"), "fieldtype": "Data", "width": 135},
		{"fieldname": "item_name", "label": _("Item Name"), "fieldtype": "Data", "width": 300},
		{"fieldname": "item_group", "label": _("Item Group"), "fieldtype": "Link", "options": "Item Group", "width": 140},
		{"fieldname": "qty", "label": _("Qty"), "fieldtype": "Float", "width": 90, "align": "center"},
		{"fieldname": "price_list_rate", "label": _("Price List Rate"), "fieldtype": "Data", "width": 110, "align": "center"},
		{"fieldname": "rate", "label": _("Rate"), "fieldtype": "Data", "width": 140, "align": "center"},
	]
	if not filters.company:
		return columns, [], _("Select a company.")
	if filters.pricing_rule and filters.purchase_receipt:
		frappe.throw(_("Select either a Pricing Rule or a Purchase Receipt."))
	if not (
		filters.warehouse or filters.item_group or filters.item_code
		or (filters.item_name or "").strip() or filters.pricing_rule or filters.purchase_receipt
	):
		return columns, [], _("Set at least one filter to find items.")

	validate_price_list(filters.price_list)
	return columns, get_rows(filters)


def get_rows(filters):
	source_items = get_source_item_codes(filters)
	if source_items == []:
		return []

	search = (filters.item_name or "").strip()
	item_fields = ["name", "item_name", "item_group", "variant_of", "image", "stock_uom"]
	matches = {}
	if search:
		pattern = f"%{search}%"
		matches = {
			item.name: item
			for item in frappe.get_list(
				"Item",
				filters={"disabled": 0, "item_name": ["like", pattern]},
				fields=["name", "has_variants"],
			)
		}
		if not matches:
			return []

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
			operator = ">=" if include_zero_stock else ">"
			bin_filters["actual_qty"] = [operator, 0]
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
	search_filters = {}
	if search:
		search_filters = {
			"name": ["in", [item.name for item in matches.values() if not item.has_variants]],
			"variant_of": ["in", [item.name for item in matches.values() if item.has_variants]],
		}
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
				{"item_code": template.name, "item_name": template.item_name, "indent": 0,
				 "is_template": True}
			)

		price = get_catalog_item_price(item.name, price_list=price_list, company=company)
		group.append(
			{
				"item_code": item.name,
				"item_name": item.item_name,
				"item_group": item.item_group,
				"image": item.image,
				"qty": stock.get(item.name, 0) if stock is not None else None,
				"stock_uom": item.stock_uom,
				"price_list_rate": price.get("formatted_mrp") or price.get("formatted_price"),
				"rate": price.get("formatted_price") if price.get("discount_percent") else None,
				"indent": int(bool(template)),
			}
		)

	return [row for group in groups.values() for row in group]


def validate_price_list(price_list):
	if price_list and not frappe.db.exists("Price List", {"name": price_list, "enabled": 1, "selling": 1}):
		frappe.throw(_("Select an enabled selling Price List."))


@frappe.whitelist()
def render_item_label(item_code: str, print_format: str, company: str, price_list: str | None = None):
	frappe.get_doc("Company", company, check_permission="read")
	validate_price_list(price_list)
	if not frappe.db.exists(
		"Print Format", {"name": print_format, "doc_type": "Item", "raw_printing": 1, "disabled": 0}
	):
		frappe.throw(_("Select an enabled raw Print Format for Item."))

	# Expose pricing to the existing label templates during this render only.
	previous_pricing = frappe.flags.item_label_pricing
	frappe.flags.item_label_pricing = {"price_list": price_list, "company": company}
	try:
		return get_rendered_raw_commands("Item", item_code, print_format)
	finally:
		frappe.flags.item_label_pricing = previous_pricing
