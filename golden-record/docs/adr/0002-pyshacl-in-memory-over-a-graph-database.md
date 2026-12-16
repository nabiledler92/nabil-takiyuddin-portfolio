# 2. pySHACL in memory, not a graph database

**Status:** accepted (phase 5)

**Context.** Track A needs OWL inference (a transitive `hasAncestor`), rules
that OWL's open world can't express ("has no parent", "3 or more companies")
and validation. A triple store such as Jena Fuseki or GraphDB would do all
three, but it's another service to run.

**Decision.** One pySHACL call does OWL 2 RL inference, then the SHACL rules,
then validation, on an in-memory rdflib graph. HermiT (via Owlready2) checks
that the ontology is consistent, as an optional step that needs Java.

**Consequences.** `make all` needs nothing but Python. The graph has 60,000
triples and reasons in about 90 seconds. rdflib's SPARQL engine is slow on
nested patterns: one phase 7 question takes 86 seconds. At a larger scale, or
with live queries, a triple store would be the next step.

**Evidence.** Every planted rule break is caught, with no false alarms
(`data/metrics/track_a.json`). The scorecard in `docs/scorecard.md` has the
query times.
