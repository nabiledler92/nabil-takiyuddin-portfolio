"""Phase 3 checks: matching runs, clusters are well formed, and quality holds.

The quality floors sit a little under today's scores, so a change that makes
matching noticeably worse fails here instead of slipping into the golden record.
"""

from pathlib import Path

import duckdb
import pytest

from eval.matching import evaluate
from generator import config as cfg
from matching.__main__ import main as run_matching
from matching.constrained import constrained_clusters
from matching.features import PERSON_CANNOT_LINK


@pytest.fixture(scope="module")
def con(golden_db_path):
    assert run_matching() == 0
    con = duckdb.connect(str(golden_db_path))
    yield con
    con.close()


@pytest.fixture(scope="module")
def report(con):
    return evaluate(con)


def rows(con, sql):
    return con.sql(sql).fetchall()


def test_every_party_is_in_exactly_one_cluster(con):
    n_party, n_clustered, n_distinct = rows(con, """
        select (select count(*) from stg_party), count(*), count(distinct party_id)
        from match_clusters""")[0]
    assert n_party == n_clustered == n_distinct


def test_clusters_never_mix_people_and_companies(con):
    assert rows(con, """select count(*) from (
        select cluster_id from match_clusters group by 1 having count(distinct party_type) > 1)""")[0][0] == 0


def test_bill_to_rows_sit_with_their_sold_to(con):
    assert rows(con, """
        select count(*) from stg_party b
        join stg_party s on s.source_table = 'erp_customers' and s.source_row_id = b.erp_sold_to_row_id
        join match_clusters cb on cb.party_id = b.party_id
        join match_clusters cs on cs.party_id = s.party_id
        where b.erp_account_group = 'bill_to' and cb.cluster_id <> cs.cluster_id""")[0][0] == 0


def test_acme_crm_and_erp_rows_are_one_customer(con):
    clusters = rows(con, """
        select distinct c.cluster_id from stg_party s join match_clusters c using (party_id)
        where s.org_name_key = 'ACME SDN BHD'""")
    assert len(clusters) == 1


def test_matching_never_reads_the_truth_set():
    for path in (cfg.ROOT / "matching").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "TRUTH_DIR" not in text and "truth_links" not in text, path.name


def test_organization_matching_quality(report):
    org = report["organization"]
    assert org["pairwise"]["precision"] >= 0.98
    assert org["pairwise"]["recall"] >= 0.97
    assert org["share_fully_resolved"] >= 0.97


def test_person_matching_quality(report):
    person = report["person"]
    assert person["pairwise"]["precision"] >= 0.97
    assert person["pairwise"]["recall"] >= 0.95
    assert person["share_fully_resolved"] >= 0.96


def test_models_and_charts_are_saved(con):
    out = Path(cfg.DATA_DIR / "matching")
    for name in ("org_model.json", "person_model.json", "org_match_weights.html", "person_match_weights.html"):
        assert (out / name).stat().st_size > 0, name


def test_no_cluster_holds_a_cannot_link_pair(con):
    assert rows(con, """
        select count(*) from match_person_cannot_links x
        join match_clusters a on a.party_id = x.unique_id_l
        join match_clusters b on b.party_id = x.unique_id_r
        where a.cluster_id = b.cluster_id""")[0][0] == 0


@pytest.mark.parametrize("left, right, expected", [
    ("hafiz", "hafizk", True),          # another initial: a colleague
    ("izzah", "izzah2", True),          # clash suffix: a colleague
    ("nurhalizaz", "nurhalizas", True), # only the last letter differs
    ("rizalr", "rizal.rahman", True),   # different style altogether
    ("hafiz.ahmad", "hafiz.ahmda", False),   # swapped letters: a typo
    ("hafiz.ahmad", "hafiz.ahmd", False),    # dropped letter: a typo
    ("hafiz.ahmad", "hafiz.ahhmad", False),  # doubled letter: a typo
    ("hafiz.ahmad", "hafiz.ahmad", False),   # same address
])
def test_work_email_cannot_link_rule(left, right, expected):
    sql = (f"select {PERSON_CANNOT_LINK} from (select '{left}@acme.com.my' as work_email_l, "
           f"'{right}@acme.com.my' as work_email_r)")
    assert duckdb.sql(sql).fetchall()[0][0] is expected


def test_constrained_clustering_stops_chaining():
    # c has no work email and matches both a and b; a and b are colleagues.
    nodes = ["a", "b", "c"]
    edges = [("a", "c", 0.99), ("b", "c", 0.95)]
    plain = constrained_clusters(nodes, edges, set(), 0.9)
    assert len(set(plain.values())) == 1  # connected components chains all three
    kept_apart = constrained_clusters(nodes, edges, {frozenset(("a", "b"))}, 0.9)
    assert kept_apart["a"] == kept_apart["c"] != kept_apart["b"]  # strongest edge wins
