"""Phase 5 (track A) entry point: `python -m reasoning` (or `make reason`).

1. Build an RDF graph from stg_party and the Splink clusters (reasoning/build.py).
2. One pySHACL call: OWL 2 RL inference with customer.ttl (transitive
   hasAncestor, inverse links), then the SHACL rules in rules.ttl (ultimate
   parent, households, key accounts), then validation against shapes.ttl.
3. Write the inferred facts and every violation back to golden.duckdb:
     track_a_ultimate_parent   party -> its ultimate parent party
     track_a_household_pairs   pairs of people in one household
     track_a_key_accounts      top companies with 3+ companies below
     track_a_violations        every SHACL result, with its focus node
     track_a_works_for         person party -> employer party
     track_a_member_of         person party -> household
   and the graphs to data/reasoning/ (the full inferred graph, and an Acme
   slice small enough to open in Protégé).
"""

from __future__ import annotations

import hashlib
import sys
import time
from pathlib import Path
from urllib.parse import unquote

import duckdb
from pyshacl import validate
from rdflib import RDF, Graph, Namespace

from generator import config as cfg

from .build import BASE, C, build_graph

ONTOLOGY_DIR = cfg.ROOT / "ontology"
OUT_DIR = cfg.DATA_DIR / "reasoning"
SH = Namespace("http://www.w3.org/ns/shacl#")


def local_id(iri) -> str:
    """party/<cluster_id> or record/<party_id> -> the id."""
    return unquote(str(iri).removeprefix(BASE).split("/", 1)[1])


def run_shacl(data: Graph) -> tuple[bool, Graph]:
    shacl = Graph().parse(ONTOLOGY_DIR / "shapes.ttl").parse(ONTOLOGY_DIR / "rules.ttl")
    ontology = Graph().parse(ONTOLOGY_DIR / "customer.ttl")
    conforms, report, _ = validate(
        data, shacl_graph=shacl, ont_graph=ontology,
        inference="owlrl", advanced=True, iterate_rules=True,
        inplace=True, allow_warnings=True,
    )
    return conforms, report


def violations(report: Graph) -> list[tuple]:
    out = []
    for result in report.subjects(RDF.type, SH.ValidationResult):
        focus = report.value(result, SH.focusNode)
        path = report.value(result, SH.resultPath)
        value = report.value(result, SH.value)
        message = report.value(result, SH.resultMessage)
        # the check's name sits on the property shape or SPARQL constraint that fired
        name = None
        for source in (report.value(result, SH.sourceConstraint), report.value(result, SH.sourceShape)):
            if source is not None and name is None:
                name = report.value(source, SH.name)
        kind = "record" if str(focus).startswith(BASE + "record/") else "party"
        out.append((kind, local_id(focus), str(name) if name else None,
                    str(path).split("#")[-1] if path else None,
                    str(value) if value is not None else None, str(message) if message else None))
    return sorted(out, key=lambda r: tuple(x or "" for x in r))


def acme_slice(data: Graph) -> Graph:
    """Acme Group parties, their records and links: small enough for Protégé and HermiT."""
    acme = {s for s, o in data.subject_objects(C.name) if str(o).lower().startswith("acme")
            and (s, RDF.type, C.Organization) in data}
    people = {s for s, o in data.subject_objects(C.worksFor) if o in acme}
    nodes = acme | people
    nodes |= {o for n in list(nodes) for o in data.objects(n, C.derivedFrom)}
    out = Graph()
    out.bind("", C)
    for n in nodes:
        for p, o in data.predicate_objects(n):
            out.add((n, p, o))
    return out


def main() -> int:
    if not cfg.GOLDEN_DB.exists():
        print("golden.duckdb not found: run `make data stage match` first", file=sys.stderr)
        return 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()

    con = duckdb.connect(str(cfg.GOLDEN_DB))
    data, sizes = build_graph(con)
    n_asserted = len(data)
    conforms, report = run_shacl(data)
    elapsed = time.perf_counter() - started

    ultimate = sorted((local_id(s), local_id(o)) for s, o in data.subject_objects(C.ultimateParent))
    households = sorted({tuple(sorted((local_id(s), local_id(o))))
                         for s, o in data.subject_objects(C.sameHouseholdAs) if s != o})
    keys = sorted(local_id(s) for s in data.subjects(RDF.type, C.KeyAccount))
    works_for = sorted({(local_id(s), local_id(o)) for s, o in data.subject_objects(C.worksFor)})
    # household ids are hashed, since the IRI is built from the address
    member_of = sorted({(local_id(s), "hh_" + hashlib.sha256(str(o).encode()).hexdigest()[:12])
                        for s, o in data.subject_objects(C.memberOf)})
    found = violations(report)

    con.execute("create or replace table track_a_ultimate_parent (cluster_id varchar, ultimate_parent_cluster_id varchar)")
    con.executemany("insert into track_a_ultimate_parent values (?, ?)", ultimate)
    con.execute("create or replace table track_a_household_pairs (cluster_id_a varchar, cluster_id_b varchar)")
    con.executemany("insert into track_a_household_pairs values (?, ?)", households)
    con.execute("create or replace table track_a_key_accounts (cluster_id varchar)")
    con.executemany("insert into track_a_key_accounts values (?)", [(k,) for k in keys])
    # links the golden record and the HubSpot sync use (phases 8 and 9)
    con.execute("create or replace table track_a_works_for (person_cluster_id varchar, org_cluster_id varchar)")
    con.executemany("insert into track_a_works_for values (?, ?)", works_for)
    con.execute("create or replace table track_a_member_of (person_cluster_id varchar, household_id varchar)")
    con.executemany("insert into track_a_member_of values (?, ?)", member_of)
    con.execute("""create or replace table track_a_violations (
        focus_kind varchar, focus_id varchar, check_name varchar, path varchar, value varchar, message varchar)""")
    con.executemany("insert into track_a_violations values (?, ?, ?, ?, ?, ?)", found)
    con.close()

    data.serialize(OUT_DIR / "golden_graph.ttl", format="turtle")
    acme_slice(data).serialize(OUT_DIR / "acme_slice.ttl", format="turtle")
    report.serialize(OUT_DIR / "shacl_report.ttl", format="turtle")

    by_check: dict[str, int] = {}
    for kind, _, name, _, _, message in found:
        label = name or f"{kind}: {message}"
        by_check[label] = by_check.get(label, 0) + 1
    print(f"Graph: {sizes['records']} source records, {sizes['parties']} golden parties, "
          f"{n_asserted} asserted triples, {len(data)} after reasoning ({elapsed:.1f}s)")
    print(f"Ultimate parents: {len(ultimate)}   household pairs: {len(households)}   key accounts: {len(keys)}")
    print(f"Conforms: {conforms}   violations: {len(found)}")
    for label, n in sorted(by_check.items(), key=lambda kv: -kv[1]):
        print(f"  {n:>4}  {label}")
    print(f"Graphs: {Path(OUT_DIR).relative_to(cfg.ROOT).as_posix()}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
