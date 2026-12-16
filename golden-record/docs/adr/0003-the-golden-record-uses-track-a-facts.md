# 3. The golden record uses track A's facts, not Auto Ontology's

**Status:** accepted (phase 7)

**Context.** Both tracks produce ultimate parents, households and key accounts.
The golden record and the HubSpot sync need one source for them.

**Decision.** Use track A's: the OWL and SHACL facts written to `track_a_*`
tables. Auto Ontology stays as the question-answering layer for people who
don't write SQL or SPARQL.

**Consequences.** Every derived fact has a rule behind it that can be read and
tested. Auto Ontology's inferred joins aren't used for data: 5 of its 7 pointed
at the wrong table.

**Evidence.** On measures 3 to 5 the tracks tie, so accuracy doesn't decide
it. What decides it is that track A flags the 4 self-parent loops instead of
answering them, and that its facts come from rules, not from model-drafted
joins (`docs/scorecard.md`, README phase 7).
