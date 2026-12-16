"""Classify customer.ttl with HermiT: `python -m reasoning.classify [graph.ttl]`.

HermiT is a full OWL DL reasoner (the one Protégé ships). It needs a Java
runtime on the PATH; Owlready2 bundles the reasoner itself. With no argument
it classifies the ontology alone; given a data graph (e.g. the Acme slice that
`python -m reasoning` writes) it also places individuals under the defined
classes (Subsidiary, Employee, HouseholdMember).
"""

from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

import rdflib

ONTOLOGY = Path(__file__).resolve().parent.parent / "ontology" / "customer.ttl"
NAMESPACE = "http://example.org/golden-record/customer#"


def main(argv: list[str]) -> int:
    if shutil.which("java") is None:
        print("HermiT needs Java, and no `java` is on the PATH. Install a JDK or JRE "
              "(17 or newer), then rerun.", file=sys.stderr)
        return 2
    import owlready2

    graph = rdflib.Graph().parse(ONTOLOGY)
    for extra in argv:
        graph.parse(extra)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "customer.owl"
        graph.serialize(path, format="xml")
        # Load from an open file: Owlready2 can't open file:///C:/... URIs on Windows.
        with path.open("rb") as fileobj:
            onto = owlready2.get_ontology(NAMESPACE).load(fileobj=fileobj)
        try:
            with onto:
                owlready2.sync_reasoner_hermit(infer_property_values=False, debug=0)
        except owlready2.OwlReadyInconsistentOntologyError:
            print("Consistent: False (HermiT found the ontology and data inconsistent)")
            return 1

        inconsistent = list(owlready2.default_world.inconsistent_classes())
        print(f"Consistent: {not inconsistent}")
        for cls in sorted(onto.classes(), key=lambda c: c.name):
            parents = sorted(p.name for p in cls.is_a if hasattr(p, "name"))
            print(f"  {cls.name:<16} subclass of {', '.join(parents) or 'Thing'}")
        for cls_name in ("Subsidiary", "Employee", "HouseholdMember"):
            cls = onto[cls_name]
            if cls is not None:
                print(f"  {cls_name}: {len(list(cls.instances()))} individuals")
        return 0 if not inconsistent else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
