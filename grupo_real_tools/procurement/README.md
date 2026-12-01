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

Select a company. Warehouse starts with the user default when it is an individual warehouse in that company. The
report can combine Warehouse, one or more exact Item Codes, a partial Item Name, and an Item
Group including its descendants. The Item Code selector accepts templates, variants, and standalone items. A selected
template includes its variants, and each SKU appears once.

Choose either **Pricing Rule** or **Purchase Receipt**. Selecting one disables the other until the selection is
cleared. Each can be combined with the other report filters.

- **Pricing Rule** accepts rules with **Apply On = Item Code** for the selected company or without a company.
  Codes listed on the rule select those items, and template codes also select their variants. The report and the
  label use the existing selling price calculation with the selected Price List.
- **Purchase Receipt** accepts submitted receipts for the selected company and excludes returns. Each item code
  on the receipt is included once. The warehouse filter checks current stock in the selected warehouse, including
  when the receipt originally recorded the item in a different warehouse.

| Warehouse filter | Item Code, Pricing Rule, or Purchase Receipt | Warehouse search without one of those filters |
| --- | --- | --- |
| Empty | Matching SKUs with Qty blank. | Any matching items have Qty blank. |
| Selected, Include Zero Stock Items off | Matching SKUs with positive stock in that warehouse. | Matching SKUs with positive stock in that warehouse. |
| Selected, Include Zero Stock Items on | All matching SKUs with their recorded balance, or zero if there is no stock record in that warehouse. | Matching SKUs with a recorded positive or zero balance in that warehouse. |

**Price List** starts with the default selling price list. Choose another enabled selling list to display its prices
and use it in the standard item label formats. The list does not restrict which SKUs match the filters.

Choose an enabled raw **Print Format** for Item, select item rows, and click **Print Labels** to send them directly to
the QZ Tray printer configured for that format. The browser remembers the last selected format. Template rows group
variants and are excluded from printing.

## Technical documentation

### Intended workflow and boundaries

The intended process keeps separate records for merchandise invoices, freight invoices, and additional costs.
Any future automation must use standard ERPNext documents and preserve their traceability.

Before expanding the workflow, define accepted input, source documents, proposal-to-item mapping,
creation and submission points, landed-cost allocation, idempotency, cancellation, and recovery.
Do not infer formats, identifiers, or integrations.
