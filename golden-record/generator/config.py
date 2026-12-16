"""All the knobs for the synthetic data in one place.

Change a number here, rerun `python -m generator`, and the output changes the
same way every time: everything random flows from SEED.
"""

import os
from datetime import date
from pathlib import Path

SEED = 20261216

# Every date in the data is relative to this, never to today, so reruns match.
REFERENCE_DATE = date(2026, 12, 1)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
TRUTH_DIR = DATA_DIR / "truth"
RAW_DIR = DATA_DIR / "raw"
# The DuckDB file dbt builds and later steps read; GOLDEN_DB overrides it (tests use a temp copy).
GOLDEN_DB = Path(os.environ.get("GOLDEN_DB", DATA_DIR / "golden.duckdb"))

# --- Truth set -------------------------------------------------------------
N_GROUPS = 60
N_COMPANIES = 300
N_PEOPLE = 1500
# People who share a home with 1 to 3 others (the household puzzle).
N_PEOPLE_IN_SHARED_HOMES = 400

# Hard cases, planted on purpose.
N_SAME_NAME_PAIRS = 8       # two different people, same name, same company
N_RENAMED_COMPANIES = 8     # company changed its legal name
N_MOVED_PEOPLE = 10         # left a shared home; some systems still have the old address

# --- Source coverage and damage ---------------------------------------------
# Share of truth entities each system knows about.
CRM_COMPANY_COVERAGE = 0.68
CRM_PERSON_COVERAGE = 0.38
ERP_COMPANY_COVERAGE = 0.52
MKT_PERSON_COVERAGE = 0.48

# CRM: a second rep creates the same account again.
CRM_DUP_ACCOUNT_RATE = 0.12
CRM_MISSING_PARENT_RATE = 0.45
# Of people who were promoted, the share whose CRM title was never updated.
CRM_STALE_TITLE_RATE = 0.60
# Of companies with a duplicate CRM account, the share of their contacts
# that a second rep also created on the duplicate.
CRM_DUP_CONTACT_RATE = 0.50
# ERP: extra bill-to record for another billing address.
ERP_EXTRA_BILL_TO_RATE = 0.20
ERP_EMAIL_PRESENT_RATE = 0.15
ERP_OLD_REG_FORMAT_RATE = 0.25
# Marketing: the same person registers 2 or 3 times.
MKT_REREGISTER_RATE = 0.15
MKT_PERSONAL_EMAIL_RATE = 0.35
MKT_TYPO_RATE = 0.12

# Planted rule breaks for SHACL to catch (counts per type).
N_INVALID_EMAILS = 12
N_SELF_PARENT = 4
N_CONTACT_WITHOUT_COMPANY = 10
N_BAD_PHONES = 12

# Target band for the share of source rows that duplicate another row.
TARGET_DUP_RATE = (0.25, 0.35)
