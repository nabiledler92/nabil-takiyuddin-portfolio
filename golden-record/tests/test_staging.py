"""Phase 2 checks: stg_party cleaned the data correctly, scored against the truth set.

dbt tests check shape (formats, accepted values, row counts). These tests
check correctness: a cleaned value must equal the real value, every planted
bad value must be caught, and nothing clean may be flagged.
"""

import csv
import os

import duckdb
import pytest

from generator import config as cfg

ROOT = cfg.ROOT


def read_truth(name: str) -> list[dict]:
    with (cfg.TRUTH_DIR / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    """Generate the data if needed, then dbt build into a throwaway database."""
    if not (cfg.RAW_DIR / "mkt_contacts.csv").exists():
        from generator.__main__ import main
        assert main() == 0
    from dbt.cli.main import dbtRunner

    db_path = tmp_path_factory.mktemp("dbt") / "test.duckdb"
    old_cwd, old_env = os.getcwd(), os.environ.get("GOLDEN_DB")
    os.chdir(ROOT)
    os.environ["GOLDEN_DB"] = str(db_path)
    try:
        result = dbtRunner().invoke(["build", "--project-dir", "dbt", "--profiles-dir", "dbt", "--quiet"])
    finally:
        os.chdir(old_cwd)
        if old_env is None:
            os.environ.pop("GOLDEN_DB", None)
        else:
            os.environ["GOLDEN_DB"] = old_env
    assert result.success, result.exception
    # dbt-duckdb keeps its connection open in this process, so connect with the
    # same (default) settings rather than read_only.
    con = duckdb.connect(str(db_path))
    for name in ("truth_links", "people", "companies", "addresses", "planted_issues"):
        path = (cfg.TRUTH_DIR / f"{name}.csv").as_posix()
        con.execute(f"create temp view truth_{name} as "
                    f"select * from read_csv('{path}', header = true, all_varchar = true)")
    yield con
    con.close()


def scalar(db, sql):
    return db.sql(sql).fetchall()[0][0]  # DuckDB 2.0 relations have no fetchone()


def test_every_planted_invalid_email_is_caught_and_nothing_else(db):
    planted = {r["source_table"] + ":" + r["source_row_id"]
               for r in read_truth("planted_issues.csv") if r["issue_type"] == "invalid_email"}
    flagged = {r[0] for r in db.sql("select party_id from stg_party where has_invalid_email").fetchall()}
    assert flagged == planted


def test_every_planted_bad_phone_is_caught_and_nothing_else(db):
    planted = {r["source_table"] + ":" + r["source_row_id"]
               for r in read_truth("planted_issues.csv") if r["issue_type"] == "bad_phone"}
    flagged = {r[0] for r in db.sql("select party_id from stg_party where has_invalid_phone").fetchall()}
    assert flagged == planted


def test_cleaned_mobiles_equal_the_real_number(db):
    wrong = scalar(db, """
        select count(*) from stg_party s
        join truth_truth_links l on l.source_table = s.source_table and l.source_row_id = s.source_row_id
        join truth_people p on p.person_id = l.true_id
        where s.mobile_e164 is not null and s.mobile_e164 <> p.mobile""")
    checked = scalar(db, "select count(*) from stg_party where mobile_e164 is not null")
    assert checked > 500 and wrong == 0


def test_cleaned_company_phones_equal_the_real_number(db):
    wrong = scalar(db, """
        select count(*) from stg_party s
        join truth_truth_links l on l.source_table = s.source_table and l.source_row_id = s.source_row_id
        join truth_companies c on c.company_id = l.true_id
        where s.party_type = 'organization' and s.phone_e164 is not null and s.phone_e164 <> c.phone""")
    assert wrong == 0


def test_registration_numbers_equal_one_of_the_real_formats(db):
    wrong = scalar(db, """
        select count(*) from stg_party s
        join truth_truth_links l on l.source_table = s.source_table and l.source_row_id = s.source_row_id
        join truth_companies c on c.company_id = l.true_id
        where s.reg_no is not null and s.reg_no not in (c.reg_no, c.reg_no_old)""")
    checked = scalar(db, "select count(*) from stg_party where reg_no is not null")
    assert checked > 150 and wrong == 0


def test_company_names_standardise_to_the_real_name(db):
    """CRM and ERP names, once standardised, equal the real (or former) legal name."""
    rows = db.sql(f"""
        select s.org_name_key,
               trim({_upper_no_dots('c.name')}) as real_name,
               trim({_upper_no_dots('c.former_name')}) as former_name
        from stg_party s
        join truth_truth_links l on l.source_table = s.source_table and l.source_row_id = s.source_row_id
        join truth_companies c on c.company_id = l.true_id
        where s.party_type = 'organization'""").fetchall()
    wrong = [r for r in rows if r[0] not in (r[1], r[2])]
    n_org_rows = sum(1 for l in read_truth("truth_links.csv") if l["entity_type"] == "organization")
    assert len(rows) == n_org_rows and wrong == []


def _upper_no_dots(col: str) -> str:
    return f"replace(upper({col}), '.', '')"


def test_given_name_keys_undo_nicknames(db):
    """'Mohd Hafiz' in one system and 'Muhammad Hafiz' in another get the same key."""
    left_over = scalar(db, """
        select count(*) from stg_party
        where regexp_matches(given_name_key, '^(MOHD|MUHD|MOHAMAD|MOHAMMAD|NOR|NOOR|NURUL|ST|ABD|AB)( |$)')""")
    assert left_over == 0
    # Every CRM spelling of a Malay given name gets the same key as the real name.
    rows = db.sql("""
        select s.given_name_key, p.given_name from stg_party s
        join truth_truth_links l on l.source_table = s.source_table and l.source_row_id = s.source_row_id
        join truth_people p on p.person_id = l.true_id
        where s.source_table = 'crm_contacts' and p.ethnicity = 'Malay'""").fetchall()
    wrong = [r for r in rows if r[0] != expected_given_key(r[1])]
    assert len(rows) > 200 and wrong == []


# The rule the dbt macro given_name_key implements, written once more as a spec.
_FIRST_WORD = {"MOHD": "MUHAMMAD", "MUHD": "MUHAMMAD", "MOHAMAD": "MUHAMMAD", "MOHAMMAD": "MUHAMMAD",
               "MUHAMAD": "MUHAMMAD", "M": "MUHAMMAD", "NOR": "NUR", "NOOR": "NUR", "NURUL": "NUR",
               "ST": "SITI", "ABD": "ABDUL", "AB": "ABDUL"}


def expected_given_key(name: str) -> str:
    words = name.upper().replace(".", " ").split()
    words[0] = _FIRST_WORD.get(words[0], words[0])
    return " ".join(words)


def test_family_name_keys_drop_bin_and_al(db):
    assert scalar(db, "select count(*) from stg_party where regexp_matches(family_name_key, "
                      "'^(BIN|BINTI|BT|A/L|A/P) ')") == 0


def test_postcodes_and_states_match_the_real_address(db):
    wrong = scalar(db, """
        select count(*) from stg_party s
        join truth_truth_links l on l.source_table = s.source_table and l.source_row_id = s.source_row_id
        join truth_companies c on c.company_id = l.true_id
        join truth_addresses a on a.address_id = c.address_id
        where s.source_table = 'crm_accounts'
          and ((s.postcode is not null and s.postcode <> a.postcode) or s.state <> a.state)""")
    assert wrong == 0
    missing_state = scalar(db, "select count(*) from stg_party where postcode is not null and state is null")
    assert missing_state == 0


def test_the_acme_rows_line_up(db):
    rows = db.sql("""select source_system, org_name_key from stg_party
                     where org_name_core = 'ACME' order by source_system""").fetchall()
    assert ("crm", "ACME SDN BHD") in rows and ("erp", "ACME SDN BHD") in rows
