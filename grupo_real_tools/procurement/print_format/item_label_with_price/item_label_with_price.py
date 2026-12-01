import frappe
from grupo_real_tools.ecommerce.catalog import get_catalog_item_price


@frappe.whitelist(allow_guest=False, methods='GET')
def get_erpnext_price(item_code):
	return get_catalog_item_price(item_code, **(frappe.flags.item_label_pricing or {}))
