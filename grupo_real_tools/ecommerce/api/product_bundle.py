from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit

import frappe
from frappe import _

from ..catalog import get_catalog_item_price, get_catalog_warehouse


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_product_bundles():
	"""Return in-stock storefront bundles and their component quantities."""
	return _get_available_product_bundles()


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_product_bundle(item_code: str):
	"""Return the requested bundle and full details for its available siblings."""
	template = frappe.db.get_value("Item", item_code, "variant_of") if item_code else None
	bundles = _get_available_product_bundles(item_code, template) if item_code else []
	bundle = next((row for row in bundles if row.item_code == item_code), None)
	if not bundle:
		frappe.throw(_("Bundle not found."), frappe.DoesNotExistError)

	component_codes = sorted({piece["item_code"] for row in bundles for piece in row.components})
	items = frappe.get_all(
		"Item",
		filters={"name": ["in", component_codes]},
		fields=["name", "image", "disabled", "is_sales_item", "is_stock_item", "variant_of"],
	)
	component_details = {}
	for item in items:
		sellable = item.is_sales_item and not item.disabled
		component_details[item.name] = {
			"image": _public_component_image(item.image),
			"variant_of": item.variant_of or None,
			"has_product_page": bool(item.is_stock_item and sellable),
			"unit_price": get_catalog_item_price(item.name).get("price_list_rate") if sellable else None,
		}

	for row in bundles:
		row.price = get_catalog_item_price(row.item_code)
		for piece in row.components:
			piece.update(component_details[piece["item_code"]])

	if not template:
		return bundle

	return frappe._dict(
		variant_of=template,
		template_item_name=bundle.template_item_name,
		selected_item_code=bundle.item_code,
		variants=bundles,
	)


def _public_component_image(image: str | None) -> str | None:
	if not image:
		return None

	parts = urlsplit(image)
	path = unquote(parts.path)
	if parts.scheme == "https" and parts.netloc == "i.imgur.com":
		return image
	if not parts.scheme and not parts.netloc and path.startswith("/files/") and (
		".." not in PurePosixPath(path).parts and "\\" not in path
	):
		return image
	return None


def _get_available_product_bundles(item_code: str | None = None, template: str | None = None):
	warehouse = get_catalog_warehouse()
	if not warehouse:
		return []

	bundle_item_filter = ""
	if template:
		bundle_item_filter = "AND bundle_item.variant_of = %(template)s"
	elif item_code is not None:
		bundle_item_filter = "AND bundle_item.name = %(item_code)s"
	bundles = frappe.db.sql(f"""
		WITH components AS (
			SELECT
				bundle_item.name AS item_code,
				component_item.name AS component_code,
				component_item.item_name AS component_name,
				component_item.item_group,
				component_item.is_stock_item,
				SUM(line.qty) AS qty_per_bundle,
				MAX(component_item.disabled OR COALESCE(component_template.disabled, 0)) AS is_disabled,
				MAX(component_item.is_stock_item = 1 AND COALESCE(line.uom, '') NOT IN ('', component_item.stock_uom))
					AS requires_conversion
			FROM `tabItem` AS bundle_item
			JOIN `tabProduct Bundle` AS bundle
				ON bundle.new_item_code = bundle_item.name AND bundle.disabled = 0
			JOIN `tabProduct Bundle Item` AS line ON line.parent = bundle.name
			JOIN `tabItem` AS component_item ON component_item.name = line.item_code
			LEFT JOIN `tabItem` AS component_template ON component_template.name = component_item.variant_of
			WHERE bundle_item.disabled = 0
				{bundle_item_filter}
			GROUP BY bundle_item.name, component_item.name, component_item.item_name,
				component_item.item_group, component_item.is_stock_item
		),
		availability AS (
			SELECT
				component.item_code,
				MIN(CASE WHEN component.is_stock_item = 1 THEN
					FLOOR(
						GREATEST(COALESCE(bin.actual_qty - bin.reserved_stock, 0), 0)
						/ component.qty_per_bundle
					)
				END) AS actual_qty,
				JSON_ARRAYAGG(JSON_OBJECT(
					'item_code', component.component_code,
					'item_name', component.component_name,
					'item_group', component.item_group,
					'qty', component.qty_per_bundle
				)) AS components
			FROM components AS component
			LEFT JOIN `tabBin` AS bin
				ON bin.item_code = component.component_code AND bin.warehouse = %(warehouse)s
			GROUP BY component.item_code
			HAVING MAX(component.requires_conversion) = 0 AND MAX(component.is_disabled) = 0
		)
		SELECT
			bundle_item.item_code,
			bundle_item.item_name,
			bundle_item.image,
			bundle_item.variant_of,
			bundle_template.item_name AS template_item_name,
			(
				SELECT JSON_OBJECTAGG(
					variant_attribute.attribute,
					JSON_OBJECT('value', variant_attribute.attribute_value, 'abbr', attribute_value.abbr)
				)
				FROM `tabItem Variant Attribute` AS variant_attribute
				LEFT JOIN `tabItem Attribute Value` AS attribute_value
					ON attribute_value.parent = variant_attribute.attribute
					AND attribute_value.attribute_value = variant_attribute.attribute_value
				WHERE variant_attribute.parent = bundle_item.name
			) AS attributes,
			availability.actual_qty,
			availability.components
		FROM availability
		JOIN `tabItem` AS bundle_item ON bundle_item.name = availability.item_code
		LEFT JOIN `tabItem` AS bundle_template ON bundle_template.name = bundle_item.variant_of
		WHERE availability.actual_qty > 0 AND COALESCE(bundle_template.disabled, 0) = 0
		ORDER BY bundle_item.creation DESC, bundle_item.name DESC
	""", {"warehouse": warehouse, "item_code": item_code, "template": template}, as_dict=True)

	for bundle in bundles:
		bundle.components = frappe.parse_json(bundle.components)
		bundle.attributes = frappe.parse_json(bundle.attributes) if bundle.attributes else {}
		if item_code is None:
			bundle.price = get_catalog_item_price(bundle.item_code)

	return bundles
