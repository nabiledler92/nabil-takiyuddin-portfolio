# 5. The HubSpot sync reads before it writes, keyed by golden ID

**Status:** accepted (phase 9)

**Context.** The sync must be safe to re-run, and it must not duplicate
records or touch records it didn't create. HubSpot also acts on its own: it
links contacts to companies by email domain and picks a "primary company".

**Decision.**
- **One key.** Every company and contact carries `golden_id`, a custom
  property with unique values, and is upserted by it.
- **Read first.** The sync reads what HubSpot holds and sends only records and
  links that are new or different.
- **Primary company.** The golden employer is set as each contact's primary
  company.
- **Parents.** Each company is linked to its group's top company, because
  HubSpot holds one parent per company.

**Consequences.** A second run makes no changes. HubSpot's own domain links
and auto-created companies stay; `python -m sync.audit` counts them. The
sync never deletes, so it can't remove anything someone added by hand.

**Evidence.**
- **Re-runs.** The first run upserted 1,310 records with 0 errors. The second
  run changed nothing, in 22 API calls (`sync/results/`).
- **Primary company.** All 839 golden employers are primary after the change.
