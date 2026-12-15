# Reference model: the answer key

Written in phase 4, before either ontology exists, so neither one shapes it.
Both tracks are scored against it in phase 7: track A, a hand-built OWL ontology
(phase 5), and track B, NVIDIA Auto Ontology (phase 6). The machine-readable
version is built from the truth set by `python -m eval.reference` into
`data/truth/answer_key/`. Figures below are for the default seed.

**Scored universe.** Only entities that appear in at least one source system
(258 companies, 1,041 people) are scored: no method can infer facts about
records it never sees. Where a fact is true but the data doesn't show it, the
answer key keeps it and marks it `visible = false`, and phase 7 reports scores
on everything and on the visible part.

## Concepts (scorecard 1)

| Concept | Meaning |
|---|---|
| Party | Anyone the business deals with: a person or an organization |
| Person | A human being, e.g. a buyer at a customer company |
| Organization | A company: group holding company, subsidiary or branch |
| Household | People who currently share a home address |
| Address | A street address with postcode, city and state |
| SourceRecord | One row in one source system, before matching |
| CrmRecord, ErpRecord, MarketingRecord | The three kinds of source row |

## Links (scorecard 2)

| Link | From -> to | Meaning |
|---|---|---|
| worksFor | Person -> Organization | Employed by |
| hasParent | Organization -> Organization | Direct parent company |
| hasAncestor | Organization -> Organization | Any company above it; hasParent followed any number of times |
| livesAt | Person -> Address | Current home address |
| locatedAt | Organization -> Address | Business address |
| memberOf | Person -> Household | Belongs to the household |
| derivedFrom | Party -> SourceRecord | A golden record was built from this source row |

Each concept and link also lists other names a track may use for it (for
example *company* or *account* for Organization). Phase 7 matches on those, and
a reviewer checks any remaining terms by hand, counting extra or wrong ones.

## Inferred facts (scorecards 3 and 4)

| Fact | Definition | In the key |
|---|---|---|
| ultimateParent | The ancestor with no parent; a top company is its own | 258 companies; for 119 the CRM's parent links lead all the way up |
| sameHouseholdAs | Two people with the same current home address | 186 pairs of known people; 53 pairs (39 households) visible in marketing addresses |
| keyAccount | A group whose top company has 3+ known companies below it | 36 groups |

**Traps.** 10 people moved out of a shared home, and marketing still holds
their old address. Pairing them with former housemates is a false positive.

## Rule breaks (scorecard 5)

Planted in phase 1 (`data/truth/planted_issues.csv`): 12 invalid emails,
4 companies that are their own parent, 10 CRM contacts with no company,
12 badly formatted phones. Anything else flagged counts as a false alarm.

## Questions (scorecard 6)

Scored by value, each asked 3 times. None needs a person's name, email or
phone, because track B drops those before data goes to hosted models.

| # | Question | Answer |
|---|---|---|
| Q01 | How many distinct companies appear across the CRM, ERP and marketing systems? | 258 |
| Q02 | How many distinct people appear across the three systems? | 1,041 |
| Q03 | How many distinct customers sit under Acme Group across all three systems? | 20 (5 companies, 15 people) |
| Q04 | How many Acme Group companies appear in at least one system? | 5 |
| Q05 | What is the ultimate parent company of Acme Logistics (Shah Alam) Sdn Bhd? | Acme Holdings Bhd |
| Q06 | How many corporate groups have at least one company in the data? | 60 |
| Q07 | How many key accounts are there (groups with 3+ companies below the top)? | 36 |
| Q08 | How many companies appear in both the CRM and the ERP? | 113 |
| Q09 | How many companies appear only in the ERP and not in the CRM? | 44 |
| Q10 | How many people appear in both the CRM and the marketing platform? | 298 |
| Q11 | How many people registered more than once in the marketing platform? | 108 |
| Q12 | How many people at Acme Group companies opened the last campaign? | 3 |
| Q13 | How many people have at least one record saying they do not want marketing email? | 346 |
| Q14 | How many companies changed their legal name, with the old name still in the ERP? | 8 |
| Q15 | How many households of 2+ people can be found from home addresses in the data? | 39 |
| Q16 | How many companies are based in WP Kuala Lumpur? | 13 |
| Q17 | Which corporate group, named by its top company, has the most companies in the data? | Cahaya Jaya Group Bhd |

Questions 06, 07 and 17 need the group structure, which the CRM shows only
partly: its parent links reach the top company for 119 of the 258 companies,
because many links are blank and many parents aren't in the CRM at all. A track
that answers them correctly
must infer groups from other evidence, such as shared names, domains or the
ERP's group key.
