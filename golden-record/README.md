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
| 2 | Staging and standardising in dbt (`stg_party`) | Done |
| 3 to 10 | Matching, two ontology tracks, golden record, HubSpot sync, write-up | Not started |

## Run it

Python 3.11. Run everything from this `golden-record/` folder. `make` targets exist
too, but `make` isn't needed.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # .venv/bin/python on macOS/Linux
.venv/Scripts/python -m generator                         # or: make data
.venv/Scripts/dbt build --project-dir dbt --profiles-dir dbt   # or: make stage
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
  shared home while marketing still holds the old address. Each renamed company is in
  both systems: the CRM has the new name, the ERP still has the old one.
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

**How messy, measured:** 1,929 source rows for 1,317 real entities, so 31.7% of rows
duplicate another row and there are 1.47 rows per real customer. The target is 25 to 35%.
The generator fails if a change pushes the rate outside that band.

Faker's `en_MS` locale supplies street names. Its person names, phone numbers and
company names are American, so Malaysian names, Klang Valley postcodes, `+60`
numbers and company names come from small lists in `generator/reference.py`.

## Phase 2: staging and standardising (dbt + DuckDB)

`dbt build` reads the four raw CSVs as sources (all text, so ids keep their
leading zeros) and writes `data/golden.duckdb`. One staging model per system
renames its columns to a shared shape; `stg_party` stacks them into one table
of 1,929 rows (413 organizations, 1,516 people), one per source row.

The cleaning rules live once, as macros in `dbt/macros/cleaning.sql`:

| Field | Rule | Example |
|---|---|---|
| Phone | Any Malaysian format to E.164; letters or wrong length = invalid | `03-7890 1234`, `603-78901234` -> `+60378901234` |
| Email | Lower case; invalid addresses become null and are flagged | `hafiz@@acme.com.my` -> flagged |
| Company name | Upper case, no dots, no `(M)`, legal suffix split off | `Acme (M) Sdn. Bhd.` -> `ACME` + `SDN BHD` |
| Given name | Matching key that undoes nicknames | `Mohd Hafiz` -> `MUHAMMAD HAFIZ`, `Noor`/`Nurul` -> `NUR`, `St.` -> `SITI` |
| Family name | `bin`/`binti`/`a/l`/`a/p` split off | `bin Ahmad` -> `AHMAD` |
| Registration no. | New 12-digit or old `1234567-K` format, kept with its format | `134803F` -> `134803-F` |
| Postcode, state | 5 digits; state from the field or, if blank, from the postcode | `47500` -> `Selangor` |
| Address | Key for matching: `Jln` -> `JALAN`, no punctuation, no `No.` | `No. 29, Jln Zaaba` -> `29 JALAN ZAABA` |

Raw values stay next to the cleaned ones, and `has_invalid_email` /
`has_invalid_phone` flag values that were present but could not be cleaned.

**Tests.** 27 dbt tests check shape: unique ids, formats, accepted values, no
dropped rows, bill-to rows pointing at a sold-to row. `tests/test_staging.py`
checks correctness against the truth set:

- the invalid-email and bad-phone flags catch exactly the 12 + 12 planted rows, with no false alarms;
- every cleaned mobile, company phone and registration number equals the real one;
- every CRM and ERP company name standardises to the real legal name, or its former name;
- every CRM spelling of a Malay given name gets the same key as the real name.
