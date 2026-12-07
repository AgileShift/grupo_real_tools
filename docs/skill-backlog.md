# Skill backlog

This records work not implemented or enabled by the POS proposal pilot.

## Upload First POS settlement queue

**Status:** Backlog. The pilot ships only
[statement proposals](../skills/pos-settlement-from-statement/SKILL.md) and
[single bank-report proposals](../skills/pos-settlement-from-bank-report/SKILL.md). Neither writes records.

### Recheck upstream before building

[Frappe PR #48126](https://github.com/frappe/frappe/pull/48126) was open against `develop`
on 2026-12-07. The reviewed patch adds opt-in extraction through a dedicated Flow agent and proposes values
for eligible fields on the unsaved target form. It is not a published guarantee that Upload First runs a
packaged app skill. The patch does not match the underlying ERP collections, cross-check the bank statement,
or reuse an existing settlement by business identity. Before implementation, verify the released version and
whether it supports custom extraction instructions or skills, private-file access, and review before applying.

### Scope if still needed

- An operator can request a bounded batch of pending Upload First reports for Payment Settlement Entry.
  Check company, bank and period from the report; upload time is not the deposit date. Never widen file permissions.
- Reuse the single-report workflow rather than maintain another interpretation of the bank report. Prefer native
  extraction for reading the file if the released feature works; keep ERP reference matching separate from extraction.
- Look for the same deposit and collections in the statement and in existing draft or submitted settlements.
  If the accountant already prepared the draft, propose filing the report there. If a report arrives first,
  keep the proposal pending statement check until verified. Partial overlap or conflicting evidence goes to review.
- Preview per-file results without changing Attachment Queue. Confirm the target settlement before any future
  approved filing. If saving is later approved, guard against simultaneous saves from both entry paths in the
  same database transaction; a lock on one queue row does not prevent duplicates across different sources.

### Pilot checks

Use synthetic evidence. Try statement first and report first, one unrelated upload, and two uploads of the same lot.
Check file access using the intended reviewer role and verify that previews leave the queue unchanged. If writes
are later scoped and approved, test simultaneous confirmation, a retry after a failed attachment link, and a later
bank date with a different destination rate while retaining historical clearing amounts. No automatic submit or
reconciliation is part of the proposal pilot.
