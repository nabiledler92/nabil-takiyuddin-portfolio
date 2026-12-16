# 1. Splink matches records; neither ontology does

**Status:** accepted (phase 3)

**Context.** Both ontology tracks need to know which source rows are the same
customer. OWL can say two things are the same (`owl:sameAs`), but it can't
weigh fuzzy evidence such as a misspelt name next to a matching registration
number. NVIDIA Auto Ontology does no record-level matching at all.

**Decision.** Splink 5 on DuckDB clusters the records once, and both tracks
read the same clusters. Matching is scored on its own, not per track.

**Consequences.** The tracks are compared on modelling and reasoning alone. A
matching mistake shows up in both tracks the same way: the people split in two
cost both tracks the same questions in phase 7.

**Evidence.** Pairwise precision and recall: companies 100% and 100%, people
99.5% and 97.3% (`data/metrics/matching.json`).
