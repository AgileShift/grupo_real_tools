import frappe
from frappe import _

from grupo_real_tools.ecommerce.catalog import get_catalog_item_price


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"fieldname": "item_code", "label": _("Item Code"), "fieldtype": "Link", "options": "Item", "width": 185},
		{"fieldname": "image", "label": _("Image"), "fieldtype": "Data", "width": 76},
		{"fieldname": "item_name", "label": _("Item Name"), "fieldtype": "Data", "width": 260},
		{"fieldname": "item_group", "label": _("Item Group"), "fieldtype": "Link", "options": "Item Group", "width": 140},
		{"fieldname": "actual_qty", "label": _("Actual Qty"), "fieldtype": "Float", "width": 100},
		{"fieldname": "regular_price", "label": _("Regular Price"), "fieldtype": "Data", "width": 120},
		{"fieldname": "discounted_price", "label": _("Discounted Price"), "fieldtype": "Data", "width": 130},
	]
	if not (filters.warehouse or (filters.item_search or "").strip()):
		return columns, [], _("Select a warehouse or enter an item code or name.")

	return columns, get_rows(filters)


def get_rows(filters):
	search = (filters.item_search or "").strip()
	item_fields = ["name", "item_name", "item_group", "variant_of", "image"]
	matches = {}
	if search:
		pattern = f"%{search}%"
		matches = {
			item.name: item
			for item in frappe.get_list(
				"Item",
				filters={"disabled": 0},
				or_filters={"item_code": ["like", pattern], "item_name": ["like", pattern]},
				fields=[*item_fields, "has_variants"],
			)
		}
		if not matches:
			return []

	stock = {}
	if filters.warehouse:
		frappe.get_doc("Warehouse", filters.warehouse, check_permission="read")
		stock = dict(
			frappe.get_all(
				"Bin",
				filters={"warehouse": filters.warehouse, "actual_qty": [">", 0]},
				fields=["item_code", "actual_qty"],
				as_list=True,
			)
		)
		if not stock:
			return []

	item_filters = {"disabled": 0, "has_variants": 0}
	if filters.warehouse:
		item_filters["name"] = ["in", list(stock)]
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
				"actual_qty": stock.get(item.name),
				"regular_price": price.get("formatted_mrp") or price.get("formatted_price"),
				"discounted_price": price.get("formatted_price") if price.get("discount_percent") else None,
				"indent": int(bool(template)),
			}
		)

	return [row for group in groups.values() for row in group]
