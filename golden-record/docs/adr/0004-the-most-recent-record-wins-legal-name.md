# 4. The most recent record wins legal name, not the ERP

**Status:** accepted (phase 8). It replaces the plan's "ERP wins legal name".

**Context.** The plan said the ERP wins legal name and registration number,
because finance owns them. Finance also never updates a legal name after a
company renames, and keeps pre-2019 registration numbers.

**Decision.**
- **Legal name:** the most recently dated record wins.
- **Registration number:** a 12-digit (post-2019) number wins, then the ERP.
- **Steward queue:** any disagreement on either field goes there for a person
  to check.

**Consequences.** One renamed company is still wrong: finance opened a new
bill-to account in 2024 under the old name, so the newest record is stale too.
No rule based on dates can catch that, which is what the steward queue is for.

**Evidence.**
- **Legal name:** 257 of 258 right, against 250 for "ERP wins". All 8 renamed
  companies were stale under the plan's rule, and all 8 are in the steward
  queue.
- **Registration number:** 144 of 182 right, against 134.

The rules were chosen by scoring both on the truth set (`golden/results/golden.json`).
A real project would make the same choice on a sample checked by data stewards.
