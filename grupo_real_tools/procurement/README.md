# Procurement

App overview: [Grupo Real Tools](../../README.md).
Development instructions: [AGENTS.md](AGENTS.md).

## Purpose and scope

Procurement coordinates guided purchasing and item-configuration information.
It does not replace ERPNext purchasing, inventory, or accounting documents.

`Procurement Item Proposal` records proposed item information before a final `Item` necessarily exists.
`Procurement Item` is configuration for an item and must not become a parallel copy of the ERPNext Item master.

## Implemented behavior

`Procurement.before_validate` calculates proposal subtotals, total quantity, and document totals.
The form script has no operational behavior, and the integration test file is a scaffold without test cases.

`Configure Item` is present in the form metadata but has no implemented action.
The module does not automate creation of `Item`, `Purchase Invoice`, or `Landed Cost Voucher` documents.

### Print Item Labels

**Print Item Labels** is a Procurement report for printing barcode and selling-price labels for existing Item SKUs.
Open it from Desk search. The report groups variants under their Item template and shows their images, stock, and
selling prices so users can select the labels for a batch.

#### Filters and stock

Select a company and at least one filter for the items or stock to display. **Warehouse** starts with the user
default when it is an individual warehouse in that company. Combine Warehouse, one or more exact **Item Codes**,
a partial **Item Name**, and an **Item Group** including its descendants. The Item Code selector accepts templates,
variants, and standalone items. A selected template includes its variants, and each SKU appears once.

Choose either **Pricing Rule** or **Purchase Receipt**. Selecting one disables the other until the selection is cleared.
Each can be combined with the other report filters.

- **Pricing Rule** accepts rules with **Apply On = Item Code** for the selected company or without a company.
  Codes listed on the rule select those items, and template codes also select their variants.
- **Purchase Receipt** accepts submitted receipts for the selected company and excludes returns. Each item code
  on the receipt is included once. The warehouse filter checks current stock in the selected warehouse, even when
  the receipt originally recorded the item in a different warehouse.

| Warehouse filter | Item Code, Pricing Rule, or Purchase Receipt | Warehouse search without one of those filters |
| --- | --- | --- |
| Empty | Matching SKUs with Qty blank. | Any matching items have Qty blank. |
| Selected, Include Zero Stock Items off | Matching SKUs with positive stock in that warehouse. | Matching SKUs with positive stock in that warehouse. |
| Selected, Include Zero Stock Items on | All matching SKUs with their recorded balance, or zero if there is no stock record in that warehouse. | Matching SKUs with a recorded positive or zero balance in that warehouse. |

**Price List** starts with the default selling price list. The selected list and company determine the selling prices
shown in the report and printed on the labels. **Qty** shows on-hand stock in the selected warehouse and the item's
stock UOM. Refresh the report before printing if either the prices or the stock have changed.

#### Set up and print

1. Turn on **Enable Raw Printing** in Frappe **Print Settings**. Run QZ Tray on the workstation connected to the
   label printer.
2. In the report, open **Printer Settings** and map the printer to **Item Label With Price**. Frappe saves the
   mapping for that Item print format in the current browser.
3. Select the items and click **Print Labels**. The dialog defaults to **Item Label With Price**. Use **Negative** to
   invert the whole batch with the same printer mapping.
4. Choose **Quantity**, check **Total Qty**, and click **Print**.

| Quantity option | Labels in the batch |
| --- | --- |
| **One per Item** (default) | One per selected SKU. |
| **Available Qty** | One per full unit shown in **Qty**. Requires a warehouse and skips balances below one. |
| **Fixed Qty per Item** | The same positive whole number for every selected SKU. |

Click the checkbox or the empty space in the **Item Code** cell to toggle the row selection. Clicking the linked
item code opens the Item preview. Checking or unchecking a template does the same for its variants in the report,
even when collapsed. Unchecking a variant clears the template checkbox. Checking all its variants selects the
template again. The printer receives labels for standalone items and variants.

## Technical documentation

### Label printing

- [Report Python](report/print_item_labels/print_item_labels.py) reads warehouse balances from `Bin.actual_qty` and
  uses the catalog pricing helper for the selected company and price list. The formatted regular price, final price,
  and discount travel with each SKU in `label_pricing`.
- [Report JavaScript](report/print_item_labels/print_item_labels.js) passes that pricing, the company, and the
  inversion setting in `doc.label_options` to Frappe's `get_rendered_raw_commands`. It renders one label per SKU,
  repeats the resulting commands for the requested quantity, and submits one raw QZ Tray job.
- [Item Label With Price](print_format/item_label_with_price/item_label_with_price.json) is a raw `Item` print format.
  Update its **Raw Commands** from the Print Format form in Desk. The Jinja template reads `doc.label_options`
  and uses the same ZPL layout for normal and negative labels.

### Intended workflow and boundaries

The intended process keeps separate records for merchandise invoices, freight invoices, and additional costs.
Any future automation must use standard ERPNext documents and preserve their traceability.

Before expanding the workflow, define accepted input, source documents, proposal-to-item mapping,
creation and submission points, landed-cost allocation, idempotency, cancellation, and recovery.
Do not infer formats, identifiers, or integrations.
