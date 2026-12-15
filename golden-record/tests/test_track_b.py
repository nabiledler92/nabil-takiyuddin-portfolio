"""Phase 6 checks: track B (Postgres views for NVIDIA Auto Ontology).

The first tests need no database. The rest load track B into the Postgres from
Auto Ontology's docker compose and skip when it isn't reachable.
"""

import duckdb
import pytest

from generator import config as cfg
from track_b.__main__ import COLUMNS, address_id, read_staged


def test_address_id_is_opaque_and_stable():
    a = address_id("47301", "12 JALAN SS 2/24")
    assert a == address_id("47301", "12 JALAN SS 2/24")
    assert a.startswith("addr_") and "JALAN" not in a
    assert address_id(None, "12 JALAN SS 2/24") is None


def test_loaded_rows_leave_out_personal_details(golden_db_path):
    con = duckdb.connect(str(golden_db_path))
    has_clusters = con.sql("select count(*) from information_schema.tables "
                           "where table_name = 'match_clusters'").fetchall()[0][0]
    if not has_clusters:
        con.close()
        from matching.__main__ import main as run_matching
        assert run_matching() == 0
        con = duckdb.connect(str(golden_db_path))
    records, contacts = read_staged(con)
    con.close()
    assert len(records[0]) == len(COLUMNS)
    assert not any("@" in str(v) for r in records for v in r if v is not None)
    assert any(c[1] for c in contacts)  # raw emails exist, but only for the check step
    person_names = {r[6] for r in records if r[4] == "person"}
    assert person_names == {None}


def test_answer_scoring_reads_the_returned_value():
    from eval.answers import judge, numbers, single_value
    q = {"answer_type": "integer", "answer": 258}
    assert single_value(['[{"distinct_companies": 258}]']) == 258
    assert judge(q, {"answer": "There are 258 companies.", "rows": ['[{"n": 258}]']})
    # the prose can mention other numbers; the returned value decides
    assert judge(q, {"answer": "Across 3 systems there are 258 companies.", "rows": ['[{"n": 258}]']})
    assert not judge(q, {"answer": "There are 266 companies.", "rows": ['[{"n": 266}]']})
    # with no single value, the first number in the prose decides
    assert judge(q, {"answer": "258 companies, from 3 systems.", "rows": None})
    assert not judge(q, {"answer": None, "error": "timed out", "rows": None})
    assert numbers("1,041 people in 3 systems") == [1041, 3]
    names = {"answer_type": "company_name_any_of", "answer": ["Cahaya Jaya Group Bhd"]}
    assert judge(names, {"answer": "The largest group is Cahaya Jaya Group Bhd.", "rows": None})
    assert not judge(names, {"answer": "Sinar Indah Group Bhd", "rows": None})


@pytest.fixture(scope="module")
def pg(golden_db_path):
    psycopg = pytest.importorskip("psycopg")
    from track_b import dsn
    try:
        url = dsn()
        psycopg.connect(url, connect_timeout=3).close()
    except (SystemExit, psycopg.OperationalError):
        pytest.skip("track B Postgres not reachable (start it with docker compose up -d postgres)")
    from track_b.__main__ import main as run_track_b
    if not (cfg.TRUTH_DIR / "answer_key" / "ultimate_parents.csv").exists():
        from eval.reference import main as build_key
        assert build_key() == 0
    assert run_track_b() == 0
    return psycopg.connect(url)


def test_no_email_reaches_postgres(pg):
    cols = [r[0] for r in pg.execute(
        "select column_name from information_schema.columns "
        "where table_schema = 'customer' and table_name = 'source_record' and data_type = 'text'").fetchall()]
    for col in cols:
        assert pg.execute(f"select count(*) from customer.source_record where {col} like '%@%'").fetchone()[0] == 0, col


def test_track_b_catches_every_planted_rule_break(pg, golden_db_path):
    from eval.tracks import score
    con = duckdb.connect(str(golden_db_path))
    result = score(con, "b")
    con.close()
    rb = result["rule_breaks"]
    assert rb["caught"] == rb["planted"] and rb["false_alarms"] == 0
    assert result["ultimate_parent"]["visible"]["accuracy"] >= 0.99
    assert result["ultimate_parent"]["all"]["unanswered"] == 0


def test_coverage_review_covers_every_reference_item(golden_db_path):
    if not (cfg.TRUTH_DIR / "answer_key" / "reference_model.json").exists():
        from eval.reference import main as build_key
        assert build_key() == 0
    from eval.coverage import score
    result = score()  # asserts every reference concept and link has a verdict
    assert result["concepts"]["reference"] == 9 and result["links"]["reference"] == 7
