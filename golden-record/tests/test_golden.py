"""Phase 8 checks: survivorship rules, field lineage and the golden record.

Unit tests run the rules on a few hand-made records in an in-memory DuckDB.
One module fixture builds the golden record on the test database and scores it.
"""

import re

import duckdb
import pytest

from golden.rules import CHOSEN, FIELDS, lineage_sql

COLUMNS = ("party_id", "party_type", "source_table", "display_name", "org_name_core", "reg_no",
           "reg_no_format", "phone_e164", "website_domain", "industry", "owner_name", "email",
           "mobile_e164", "email_consent", "job_title", "updated_at", "created_at")


def records(*rows: dict):
    con = duckdb.connect()
    types = {"email_consent": "boolean", "updated_at": "date", "created_at": "date"}
    con.execute("create table stg_party (" + ", ".join(f"{c} {types.get(c, 'varchar')}" for c in COLUMNS) + ")")
    con.execute("create table match_clusters (party_id varchar, cluster_id varchar)")
    for r in rows:
        con.execute(f"insert into stg_party ({', '.join(r)}) values ({', '.join('?' * len(r))})", list(r.values()))
        con.execute("insert into match_clusters values (?, 'g1')", [r["party_id"]])
    return con


def winner(con, field: str, ruleset="planned") -> tuple:
    return con.sql(f"select value, source_table, rule, conflict from ({lineage_sql(ruleset)}) "
                   f"where field = '{field}'").fetchall()[0]


@pytest.fixture
def renamed_company():
    """The ERP kept the old name and the pre-2019 number; the CRM was updated later."""
    return records(
        {"party_id": "erp_customers:1", "party_type": "organization", "source_table": "erp_customers",
         "display_name": "Old Name Sdn Bhd", "org_name_core": "OLD NAME", "reg_no": "123456-K",
         "reg_no_format": "old", "created_at": "2020-01-01"},
        {"party_id": "crm_accounts:1", "party_type": "organization", "source_table": "crm_accounts",
         "display_name": "New Name Sdn Bhd", "org_name_core": "NEW NAME", "reg_no": "202001012345",
         "reg_no_format": "new", "owner_name": "Edwin Tan", "updated_at": "2025-06-01", "created_at": "2019-01-01"},
    )


def test_planned_rule_keeps_the_old_legal_name(renamed_company):
    value, source, rule, conflict = winner(renamed_company, "legal_name", "planned")
    assert (value, source) == ("Old Name Sdn Bhd", "erp_customers") and conflict
    assert rule.startswith("ERP wins")


def test_chosen_rules_take_the_current_name_and_number(renamed_company):
    assert winner(renamed_company, "legal_name", CHOSEN)[0] == "New Name Sdn Bhd"
    assert winner(renamed_company, "registration_no", CHOSEN)[0] == "202001012345"
    assert winner(renamed_company, "account_owner", CHOSEN)[:2] == ("Edwin Tan", "crm_accounts")


@pytest.fixture
def person():
    return records(
        {"party_id": "crm_contacts:1", "party_type": "person", "source_table": "crm_contacts",
         "display_name": "Mei Ling Lim", "email": "mei.lim@acme.com.my", "email_consent": True,
         "job_title": "Finance Manager", "updated_at": "2021-01-01"},
        {"party_id": "mkt_contacts:1", "party_type": "person", "source_table": "mkt_contacts",
         "display_name": "Mei Lign Lim", "email": "mei.lmi@acme.com.my", "email_consent": False,
         "job_title": "Finance Director", "updated_at": "2025-01-01"},
        {"party_id": "mkt_contacts:2", "party_type": "person", "source_table": "mkt_contacts",
         "display_name": "Mei Ling Lim", "email": None, "email_consent": True, "updated_at": "2026-01-01"},
    )


def test_any_opt_out_wins(person):
    value, source, _, conflict = winner(person, "email_consent", CHOSEN)
    assert value == "false" and source == "mkt_contacts" and conflict


def test_crm_email_beats_a_newer_form_fill(person):
    assert winner(person, "email", "planned")[0] == "mei.lmi@acme.com.my"   # most recent: the typo
    assert winner(person, "email", CHOSEN)[0] == "mei.lim@acme.com.my"


def test_job_title_takes_the_most_recent(person):
    assert winner(person, "job_title", "planned")[0] == "Finance Manager"    # CRM wins
    assert winner(person, "job_title", CHOSEN)[0] == "Finance Director"


def test_lineage_counts_candidates_and_skips_empty_values(person):
    row = person.sql(f"select candidates, distinct_values from ({lineage_sql(CHOSEN)}) "
                     "where field = 'email'").fetchall()[0]
    assert row == (2, 2)   # the third record has no email


# --- the golden record on the test database -----------------------------------------

@pytest.fixture(scope="module")
def golden(golden_db_path):
    con = duckdb.connect(str(golden_db_path))
    tables = {r[0] for r in con.sql("show tables").fetchall()}
    con.close()
    if "match_clusters" not in tables:
        from matching.__main__ import main as run_matching
        assert run_matching() == 0
    if "track_a_works_for" not in tables:
        from reasoning.__main__ import main as run_reasoning
        assert run_reasoning() == 0
    from eval.reference import main as build_key
    from generator import config as cfg
    if not (cfg.TRUTH_DIR / "answer_key" / "ultimate_parents.csv").exists():
        assert build_key() == 0
    from golden.__main__ import main as run_golden
    assert run_golden() == 0
    from eval.golden import score
    con = duckdb.connect(str(golden_db_path), read_only=True)
    yield con, score(con)
    con.close()


def test_one_golden_row_per_cluster(golden):
    con, _ = golden
    clusters, rows, ids = con.sql("""select (select count(distinct cluster_id) from match_clusters),
        (select count(*) from golden_customer), (select count(distinct golden_id) from golden_customer)""").fetchall()[0]
    assert clusters == rows == ids


def test_every_value_comes_from_a_record_in_its_cluster(golden):
    con, _ = golden
    orphans = con.sql("""select count(*) from field_lineage l where not exists (
        select 1 from match_clusters c where c.cluster_id = l.golden_id
          and c.party_id = l.source_table || ':' || l.source_row_id)""").fetchall()[0][0]
    assert orphans == 0
    assert con.sql("select count(distinct field) from field_lineage").fetchall()[0][0] == len(FIELDS)


def test_golden_emails_are_valid(golden):
    con, _ = golden
    emails = [r[0] for r in con.sql("select email from golden_customer where email is not null").fetchall()]
    assert emails and all(re.fullmatch(r"[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}", e) for e in emails)


def test_chosen_rules_beat_the_plan_and_no_rules(golden):
    _, result = golden
    for field in ("legal_name", "registration_no", "email", "job_title"):
        assert result["chosen"][field]["right"] >= result["planned"][field]["right"], field
    consent = {r: result[r]["email_consent"]["wrong_yes_emailed_without_consent"] for r in ("naive", "chosen")}
    assert consent["chosen"] < consent["naive"]


def test_steward_queue_holds_every_renamed_company(golden):
    _, result = golden
    q = result["steward_queue"]
    assert q["renamed_in_queue"] == q["renamed_companies"] > 0
