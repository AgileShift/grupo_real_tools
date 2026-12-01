"""Shared warehouse and pricing for catalog queries."""

import frappe
from erpnext.utilities.product import get_price
from frappe.utils.caching import redis_cache


def get_catalog_warehouse() -> str | None:
	company = frappe.get_single_value("Global Defaults", "default_company")
	return frappe.get_value("Company", company, "default_warehouse") if company else None


@redis_cache(ttl=120)
def get_catalog_item_price(item_code: str, price_list: str | None = None, company: str | None = None):
	price = get_price(
		item_code=item_code,
		price_list=price_list or frappe.get_single_value("Selling Settings", "selling_price_list"),
		customer_group='',
		company=company or frappe.get_single_value("Global Defaults", "default_company"),
	) or {}

	if price.get('formatted_discount_rate'):
		# When 'Formatted Discount Rate' is Set, other fields are empty so auto-calculated here!
		price.mrp = float(price.formatted_mrp.replace('$', '').strip())
		price.discount_rate = float(price.formatted_discount_rate.replace('$', '').strip())
		price.discount_percent = round((price.discount_rate / price.mrp) * 100, 2)

	if price.get('discount_percent'):  # If there is any discount. FIXME: As Fallback?
		price.formatted_discount_percent = f"{price.discount_percent:.0f}%"

	return price
