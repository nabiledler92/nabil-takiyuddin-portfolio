# Customer golden record: MDM + ontology reasoning

One clean customer record built from three messy systems (a CRM, an ERP and a
marketing platform), with an ontology that works out parent companies and
households, written back to HubSpot. All data is synthetic.

**The story:** sales sees "Acme Sdn Bhd" in the CRM, finance bills
"ACME SDN. BHD." in the ERP, and marketing emails people at acme.com.my as
separate leads. Nobody can say how much Acme Group spends with us.

## Status

| Phase | What | State |
|---|---|---|
| 1 | Synthetic data generator | Done |
| 2 to 10 | Staging, matching, two ontology tracks, golden record, HubSpot sync, write-up | Not started |

## Run it

Python 3.11. `make` targets exist too, but `make` isn't needed.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # .venv/bin/python on macOS/Linux
.venv/Scripts/python -m generator                         # or: make data
.venv/Scripts/python -m pytest -q                         # or: make test
```

## Phase 1: synthetic messy data

A fixed seed (`generator/config.py`) means every run writes byte-for-byte the
same files.

**Truth set** (`data/truth/`, the answer key; only evaluation code reads it)

- 300 companies in 60 corporate groups, 2 to 3 levels deep (group, subsidiary, branch).
- 1,500 people. 390 of them share a home with 1 to 3 others, giving 142 households.
- Hard cases planted on purpose (`hard_cases.csv`): 8 pairs of different people with the
  same name at the same company, 8 renamed companies, and 10 people who moved out of a
  shared home while marketing still holds the old address.
- `truth_links.csv` maps every raw row to its real entity; `planted_issues.csv` lists
  the rule breaks for SHACL to find.

**Three exports** (`data/raw/`), each damaged the way that system really gets damaged

| File | Style | Damage |
|---|---|---|
| `crm_accounts.csv`, `crm_contacts.csv` | Salesforce | Duplicate accounts from different reps, nicknames (Muhammad / Mohd), stale titles, missing parent links |
| `erp_customers.csv` | SAP (KUNNR, NAME1, STCD1...) | Upper case, "SDN. BHD.", registration numbers in two formats, few emails, extra bill-to records |
| `mkt_contacts.csv` | HubSpot | Personal emails, typos, repeat registrations, free-text company, consent flags that disagree |

**Planted rule breaks:** 12 invalid emails, 4 companies that are their own parent,
10 contacts with no company, 12 badly formatted phones.

**How messy, measured:** 1,896 source rows for 1,271 real entities, so 33.0% of rows
duplicate another row and there are 1.49 rows per real customer. The target is 25 to 35%.
The generator fails if a change pushes the rate outside that band.

Faker's `en_MS` locale supplies street names. Its person names, phone numbers and
company names are American, so Malaysian names, Klang Valley postcodes, `+60`
numbers and company names come from small lists in `generator/reference.py`.
