# Ecommerce

This module exposes the read-only ERPNext catalog projection used by the Vue storefront. Product availability comes
from the default company's warehouse, and prices use the selling price list configured in ERPNext.

## Public API

Use Frappe API v2 for browser requests:

```text
GET /api/v2/method/grupo_real_tools.ecommerce.api.item.get_items
GET /api/v2/method/grupo_real_tools.ecommerce.api.item.get_item_detail
GET /api/v2/method/grupo_real_tools.ecommerce.api.product_bundle.get_product_bundles
GET /api/v2/method/grupo_real_tools.ecommerce.api.product_bundle.get_product_bundle?item_code=COMBO-SKU
GET /api/v2/method/grupo_real_tools.ecommerce.api.item_group.get_item_groups
GET /api/v2/method/grupo_real_tools.ecommerce.api.item_attribute.get_item_attributes
```

Frappe API v2 returns method results under the `data` response property.
The files under `api/` define the public surface by primary ERPNext resource. `catalog.py` shares warehouse resolution
and catalog pricing between Item and Product Bundle.

`get_item_detail` accepts an exact SKU or an Item template code. A template request returns its available variants.

Listing and detail return variant `attributes` keyed by the exact ERPNext attribute name. Each entry contains
`value` and `abbr` from the configured list values. The storefront catalog uses non-numeric Item Attributes.

`get_items` accepts an `attributes` JSON object such as `{"RAM - Capacidad":["8 GB","16 GB"],"Procesador":["Core i5"]}`.
Values within one attribute are alternatives. Different attributes must match the same variant before pagination.
For `Color`, the listing matches the item or template name only when the variant has no Color row.
Pass comma-separated Item Group names in `item_group` to include those groups and their descendants.
Product detail resolves a variant SKU to its Item template and returns the template code and all available siblings.
The regular listing and detail require positive available stock in the catalog warehouse. A disabled Item is omitted
and a disabled Item template hides all of its variants.

`get_product_bundles` lists active Product Bundles across Item Groups. It returns the enabled parent
Item's code, name, image and catalog price, plus the included components and the number of complete bundles
available in the catalog warehouse. Stock uses `actual_qty - reserved_stock`. Non-stock components do not limit
availability. Each component includes its own Item Group so the bundle catalog can filter by included categories.
Bundles with a disabled parent Item, parent Item template, required component, or component template are omitted.
Bundles with no stock components or with stock components requiring unit conversion are also omitted.

`get_product_bundle` looks up the exact parent Item code under the same publication, pricing and stock rules.
Each component also includes its main Item image when it is a public `/files/` path or an Imgur HTTPS URL.
Missing or unsupported component images are null. Each component also returns its Item template code as `variant_of` when applicable. The detail includes each component's effective selling list rate
as `unit_price`, or null when unavailable, and `has_product_page` for enabled, sellable stock components. Missing, unpublished or unavailable bundles return HTTP 404.

Only functions under `ecommerce/api` are whitelisted.

## Verification

Run the Ecommerce tests through the repository's Frappe/Bench environment. Syntax checks alone do not verify stock,
pricing, category descendants or response contracts against ERPNext.

Bundle rows include `variant_of`, `template_item_name`, and variant `attributes`. Detail requests use the exact
sellable SKU and return the full family of available variants in `variants`, including the requested SKU. Every
entry includes its price, stock, image and component details. Non-variant bundles return an empty `variants` list.
The detail batches component metadata across the entire family.
