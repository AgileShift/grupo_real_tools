# Module Instructions — Ecommerce

These instructions apply to `grupo_real_tools/ecommerce/`.
Read the parent [AGENTS.md](../../AGENTS.md) before working in this module.
Follow the root and any intermediate guides. These instructions add module-specific requirements without weakening them.
If they conflict with parent instructions, ask the owner before proceeding.

## Required reading

Read the [module README](README.md) for the public API and response contracts.

## Module-specific rules

- Keep the public API grouped by the primary ERPNext resource under `ecommerce/api`.
- Expose browser-facing functions only with explicit `frappe.whitelist` and allowed HTTP methods.
- Keep public paths and response contracts stable unless the owner explicitly authorizes a coordinated migration.
- Treat Item, stock, price, category, attribute and media data as read-only catalog projections.
- Update this module's README when public method paths or response contracts change.

## Verification

- Use controlled fixtures and mocks for verification. Do not query or modify production business data.
- Follow the [Ecommerce verification instructions](README.md#verification).
