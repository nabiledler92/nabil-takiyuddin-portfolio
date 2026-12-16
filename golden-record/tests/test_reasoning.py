"""Phase 5 checks: the track A ontology, shapes and rules.

Unit tests run the shapes and rules on tiny hand-made graphs (fast). One module
fixture runs the whole track on the test database and scores it.
"""

import shutil

import duckdb
import owlrl
import pytest
from pyshacl import validate
from rdflib import RDF, Graph, Literal, URIRef

from generator import config as cfg
from reasoning.build import C

ONT = cfg.ROOT / "ontology"
EX = "http://example.org/test/"


def run(data: Graph) -> tuple[Graph, Graph]:
    shacl = Graph().parse(ONT / "shapes.ttl").parse(ONT / "rules.ttl")
    _, report, _ = validate(data, shacl_graph=shacl, ont_graph=Graph().parse(ONT / "customer.ttl"),
                            inference="owlrl", advanced=True, iterate_rules=True, inplace=True)
    return data, report


def iri(name: str) -> URIRef:
    return URIRef(EX + name)


def failing_focus(report: Graph) -> set[str]:
    sh = "http://www.w3.org/ns/shacl#"
    return {str(report.value(r, URIRef(sh + "focusNode")))
            for r in report.subjects(RDF.type, URIRef(sh + "ValidationResult"))}


# --- the ontology ------------------------------------------------------------------

def test_ontology_is_consistent_under_owl_rl():
    g = Graph().parse(ONT / "customer.ttl")
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    assert (None, RDF.type, URIRef("http://www.w3.org/2002/07/owl#Nothing")) not in g


def test_hermit_check_explains_missing_java(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _: None)
    from reasoning.classify import main
    assert main([]) == 2


@pytest.mark.skipif(shutil.which("java") is None, reason="HermiT needs Java on the PATH")
def test_hermit_finds_the_ontology_consistent(capsys):
    from reasoning.classify import main
    assert main([]) == 0
    assert "Consistent: True" in capsys.readouterr().out


# --- rules -----------------------------------------------------------------------------

def test_ultimate_parent_follows_the_chain():
    g = Graph()
    for name in ("group", "sub", "branch"):
        g.add((iri(name), RDF.type, C.Organization))
    g.add((iri("sub"), C.hasParent, iri("group")))
    g.add((iri("branch"), C.hasParent, iri("sub")))
    g, _ = run(g)
    for name in ("group", "sub", "branch"):
        assert set(g.objects(iri(name), C.ultimateParent)) == {iri("group")}, name
    assert (iri("branch"), C.hasAncestor, iri("group")) in g  # transitive, from OWL 2 RL
    assert (iri("group"), RDF.type, C.TopCompany) in g


def test_key_account_needs_three_companies_below():
    g = Graph()
    g.add((iri("top"), RDF.type, C.Organization))
    for i in range(3):
        g.add((iri(f"s{i}"), RDF.type, C.Organization))
        g.add((iri(f"s{i}"), C.hasParent, iri("top")))
    g.add((iri("small"), RDF.type, C.Organization))
    for i in range(2):
        g.add((iri(f"t{i}"), RDF.type, C.Organization))
        g.add((iri(f"t{i}"), C.hasParent, iri("small")))
    g, _ = run(g)
    assert (iri("top"), RDF.type, C.KeyAccount) in g
    assert (iri("small"), RDF.type, C.KeyAccount) not in g


def test_households_from_a_shared_address():
    g = Graph()
    for name in ("ana", "ben", "cai"):
        g.add((iri(name), RDF.type, C.Person))
    g.add((iri("ana"), C.livesAt, iri("home1")))
    g.add((iri("ben"), C.livesAt, iri("home1")))
    g.add((iri("cai"), C.livesAt, iri("home2")))
    g, _ = run(g)
    assert (iri("ana"), C.sameHouseholdAs, iri("ben")) in g
    assert (iri("ben"), C.sameHouseholdAs, iri("ana")) in g
    assert not set(g.objects(iri("cai"), C.sameHouseholdAs))
    # Both get the same Household node. (Classing them as HouseholdMember is
    # HermiT's job: OWL 2 RL runs before the rules create memberOf.)
    households = set(g.objects(iri("ana"), C.memberOf))
    assert households and households == set(g.objects(iri("ben"), C.memberOf))
    assert all((h, RDF.type, C.Household) in g for h in households)


# --- shapes ----------------------------------------------------------------------------

@pytest.mark.parametrize("phone, ok", [
    ("03-7890 1234", True), ("+60 3-7890 1234", True), ("603-78901234", True), ("0378901234", True),
    ("012-345 6789", True), ("+60 12-345 6789", True), ("011-3939 1133", True), ("+601135261323", True),
    ("12345", False), ("+60 3-ABCD 1234", False), ("0000000000", False), ("6012", False),
    ("n/a", False), ("03-1234", False),
])
def test_phone_shape(phone, ok):
    g = Graph()
    g.add((iri("r"), RDF.type, C.MarketingRecord))
    g.add((iri("r"), C.rawPhone, Literal(phone)))
    _, report = run(g)
    assert (EX + "r" not in failing_focus(report)) is ok


@pytest.mark.parametrize("email, ok", [
    ("hafiz.ahmad@acme.com.my", True), ("x@gmail.com", True),
    ("hafiz.ahmad.acme.com.my", False), ("hafiz@@acme.com.my", False),
    ("hafiz@acme", False), ("hafiz haf@acme.com.my", False),
])
def test_email_shape(email, ok):
    g = Graph()
    g.add((iri("r"), RDF.type, C.CrmContact))
    g.add((iri("r"), C.accountRecord, iri("acct")))
    g.add((iri("r"), C.rawEmail, Literal(email)))
    _, report = run(g)
    assert (EX + "r" not in failing_focus(report)) is ok


def test_self_parent_and_loops_are_flagged():
    g = Graph()
    g.add((iri("acct"), RDF.type, C.CrmAccount))
    g.add((iri("acct"), C.parentRecord, iri("acct")))
    g.add((iri("org"), RDF.type, C.Organization))
    g.add((iri("org"), C.hasParent, iri("org")))
    _, report = run(g)
    assert {EX + "acct", EX + "org"} <= failing_focus(report)


# --- the whole track on the test database -----------------------------------------------

@pytest.fixture(scope="module")
def track_a(golden_db_path):
    con = duckdb.connect(str(golden_db_path))
    has_clusters = con.sql("select count(*) from information_schema.tables "
                           "where table_name = 'match_clusters'").fetchall()[0][0]
    con.close()
    if not has_clusters:
        from matching.__main__ import main as run_matching
        assert run_matching() == 0
    if not (cfg.TRUTH_DIR / "answer_key" / "ultimate_parents.csv").exists():
        from eval.reference import main as build_key
        assert build_key() == 0
    from reasoning.__main__ import main as run_reasoning
    assert run_reasoning() == 0
    from eval.tracks import score
    con = duckdb.connect(str(golden_db_path))
    result = score(con, "a")
    con.close()
    return result


def test_track_a_catches_every_planted_rule_break(track_a):
    rb = track_a["rule_breaks"]
    assert rb["caught"] == rb["planted"] and rb["false_alarms"] == 0


def test_track_a_ultimate_parents_are_right_where_the_data_shows_them(track_a):
    assert track_a["ultimate_parent"]["visible"]["accuracy"] >= 0.99


def test_track_a_finds_visible_households(track_a):
    h = track_a["households"]["against_visible_pairs"]
    assert h["recall"] >= 0.95 and h["precision"] >= 0.9


def test_acme_slice_is_written(track_a):
    g = Graph().parse(cfg.DATA_DIR / "reasoning" / "acme_slice.ttl")
    names = {str(o) for o in g.objects(None, C.name)}
    assert "Acme Holdings Bhd" in names
