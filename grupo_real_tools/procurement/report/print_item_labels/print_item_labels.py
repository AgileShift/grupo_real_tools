import frappe
from frappe import _
from frappe.utils import cint
from frappe.utils.nestedset import get_descendants_of

from grupo_real_tools.ecommerce.catalog import get_catalog_item_price


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"fieldname": "item_code", "label": _("Item Code"), "fieldtype": "Link", "options": "Item", "width": 230},
		{"fieldname": "image", "label": _("Image"), "fieldtype": "Data", "width": 76},
		{"fieldname": "item_name", "label": _("Item Name"), "fieldtype": "Data", "width": 330},
		{"fieldname": "item_group", "label": _("Item Group"), "fieldtype": "Link", "options": "Item Group", "width": 140},
		{"fieldname": "actual_qty", "label": _("Actual Qty"), "fieldtype": "Float", "width": 100},
		{"fieldname": "regular_price", "label": _("Regular Price"), "fieldtype": "Data", "width": 120},
		{"fieldname": "discounted_price", "label": _("Discounted Price"), "fieldtype": "Data", "width": 155},
	]
	if not filters.company:
		return columns, [], _("Select a company.")
	if not (filters.warehouse or filters.item_group or filters.item_code or (filters.item_name or "").strip()):
		return columns, [], _("Set at least one filter to find items.")

	return columns, get_rows(filters)


def get_rows(filters):
	search = (filters.item_name or "").strip()
	item_fields = ["name", "item_name", "item_group", "variant_of", "image"]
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

	###
	# Item Code filters                 | Result
	# ----------------------------------|--------------------------------------------------------------
	# No warehouse                      | Item or all its variants. Actual Qty is blank.
	# Warehouse, Include Zero unchecked | Only SKUs with positive stock in the selected warehouse.
	# Warehouse, Include Zero checked   | Each SKU's balance, or 0 if there is no stock record.
	###
	include_zero_stock = cint(filters.include_zero_stock_items)
	keep_selected = filters.item_code and include_zero_stock
	stock = None
	if filters.warehouse:
		warehouse = frappe.get_doc("Warehouse", filters.warehouse, check_permission="read")
		if warehouse.is_group or warehouse.company != filters.company:
			frappe.throw(_("Select an individual warehouse from the selected company."))
		bin_filters = {"warehouse": filters.warehouse}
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
	if filters.item_group:
		group = filters.item_group
		frappe.get_doc("Item Group", group, check_permission="read")
		item_filters.append(["item_group", "in", [group, *get_descendants_of("Item Group", group)]])
	if filters.item_code:
		selected = frappe.get_list(
			"Item", filters={"name": filters.item_code, "disabled": 0}, fields=["name", "has_variants"]
		)
		if not selected:
			return []
		fieldname = "variant_of" if selected[0].has_variants else "name"
		item_filters.append([fieldname, "=", selected[0].name])
	if stock is not None and not keep_selected:
		item_filters.append(["name", "in", list(stock)])
	search_filters = {}
	if search:
		search_filters = {
			"name": ["in", [item.name for item in matches.values() if not item.has_variants]],
			"variant_of": ["in", [item.name for item in matches.values() if item.has_variants]],
		}
	items = frappe.get_list(
		"Item", filters=item_filters, or_filters=search_filters, fields=item_fields, order_by="item_name, name"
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
	return build_tree(items, templates, stock)


def build_tree(items, templates, stock):
	groups = {}
	for item in items:
		template = templates.get(item.variant_of)
		group = groups.setdefault(template.name if template else item.name, [])
		if template and not group:
			group.append(
				{"item_code": template.name, "item_name": template.item_name, "indent": 0, "is_template": True}
			)

		price = get_catalog_item_price(item.name)
		group.append(
			{
				"item_code": item.name,
				"item_name": item.item_name,
				"item_group": item.item_group,
				"image": item.image,
				"actual_qty": stock.get(item.name, 0) if stock is not None else None,
				"regular_price": price.get("formatted_mrp") or price.get("formatted_price"),
				"discounted_price": price.get("formatted_price") if price.get("discount_percent") else None,
				"indent": int(bool(template)),
			}
		)

	return [row for group in groups.values() for row in group]
