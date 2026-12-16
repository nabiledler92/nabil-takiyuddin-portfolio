"""Phase 7 checks: track A's SPARQL answers and the side-by-side scoring.

The SPARQL tests run the queries on a tiny hand-made graph after the real rules,
so they check the queries, not the data.
"""

import pytest
from rdflib import RDF, Graph, Literal, URIRef

from generator import config as cfg
from reasoning.build import C
from reasoning.questions import SPARQL, run as ask
from tests.test_reasoning import iri, run as reason


def answer(g: Graph, qid: str):
    rows = ask(g, SPARQL[qid])
    return rows[0] if len(rows[0]) > 1 else next(iter(rows[0].values()))


def record(g: Graph, name: str, cls, **facts) -> URIRef:
    rec = iri("rec_" + name)
    g.add((rec, RDF.type, cls))
    for prop, value in facts.items():
        g.add((rec, getattr(C, prop), Literal(value)))
    return rec


@pytest.fixture(scope="module")
def tiny():
    g = Graph()
    orgs = {"top": "Acme Holdings Bhd", "sub": "Acme Logistics (Shah Alam) Sdn Bhd", "branch": "Acme Branch",
            "other": "Other Bhd"}
    for key, name in orgs.items():
        g.add((iri(key), RDF.type, C.Organization))
        g.add((iri(key), C.name, Literal(name)))
    g.add((iri("sub"), C.hasParent, iri("top")))
    g.add((iri("branch"), C.hasParent, iri("sub")))
    # sub is in the CRM and the ERP, under an old legal name in the ERP; other is ERP only
    g.add((iri("sub"), C.derivedFrom, record(g, "sub_crm", C.CrmAccount, nameCore="ACME LOGISTICS")))
    g.add((iri("sub"), C.derivedFrom, record(g, "sub_erp", C.ErpRecord, nameCore="ACME FREIGHT")))
    g.add((iri("other"), C.derivedFrom, record(g, "other_erp", C.ErpRecord, nameCore="OTHER")))
    for person, opened in (("ana", True), ("ben", False)):
        g.add((iri(person), RDF.type, C.Person))
        g.add((iri(person), C.worksFor, iri("branch")))
        g.add((iri(person), C.derivedFrom,
               record(g, person, C.MarketingRecord, openedLastCampaign=opened, emailConsent=opened)))
    g, _ = reason(g)
    return g


def test_one_query_per_question():
    if not (cfg.TRUTH_DIR / "answer_key" / "questions.json").exists():
        from eval.reference import main as build_key
        assert build_key() == 0
    import json
    questions = json.loads((cfg.TRUTH_DIR / "answer_key" / "questions.json").read_text(encoding="utf-8"))
    assert set(SPARQL) == {q["id"] for q in questions}


def test_group_questions_follow_the_inferred_ultimate_parent(tiny):
    assert answer(tiny, "Q04") == 3                      # top, sub and branch
    assert answer(tiny, "Q03") == 5                      # 3 companies + 2 people
    assert answer(tiny, "Q05") == "Acme Holdings Bhd"
    assert answer(tiny, "Q06") == 2                      # Acme and Other
    assert answer(tiny, "Q12") == 1
    assert answer(tiny, "Q17") == {"name": "Acme Holdings Bhd", "companies": 3}


def test_system_and_record_questions(tiny):
    assert answer(tiny, "Q08") == 1                      # sub: CRM and ERP
    assert answer(tiny, "Q09") == 1                      # other: ERP only
    assert answer(tiny, "Q13") == 1                      # ben opted out
    assert answer(tiny, "Q14") == 1                      # sub's ERP name differs


def test_track_a_scoring_reads_sparql_rows():
    from eval.answers import judge
    q = {"answer_type": "integer", "answer": 258}
    assert judge(q, {"answer": "258", "rows": [{"n": 258}]})
    assert not judge(q, {"answer": "182", "rows": [{"n": 182}]})
    assert not judge(q, {"answer": None, "rows": None, "error": "ParseException"})


def test_ceiling_falls_back_to_committed_results(monkeypatch):
    import eval.answers as answers

    def no_postgres():
        raise SystemExit("no DSN")
    monkeypatch.setattr(answers, "dsn", no_postgres)
    ceiling = answers.ceilings()
    assert len(ceiling) == 17 and ceiling["Q15"] == 39


def test_track_a_coverage_review_covers_every_reference_item(golden_db_path):
    if not (cfg.TRUTH_DIR / "answer_key" / "reference_model.json").exists():
        from eval.reference import main as build_key
        assert build_key() == 0
    from eval.coverage import score
    result = score("a")
    assert result["concepts"]["covered"] == 9 and result["links"]["covered"] == 7
