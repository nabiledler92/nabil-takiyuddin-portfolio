# Customer golden record: MDM + ontology reasoning

One clean customer record built from three messy systems (a CRM, an ERP and a
marketing platform), with an ontology that works out parent companies and
households, written back to HubSpot. All data is synthetic.

**The story:** sales sees "Acme Sdn Bhd" in the CRM, finance bills
"ACME SDN. BHD." in the ERP, and marketing emails people at acme.com.my as
separate leads. Nobody can say how much Acme Group spends with us.

## Status

| Phase | What | State |
|---|---|---|
| 1 | Synthetic data generator | Done |
| 2 | Staging and standardising in dbt (`stg_party`) | Done |
| 3 | Entity resolution with Splink 5 | Done |
| 4 | Reference model: the answer key both ontology tracks are scored on | Done |
| 5 | Track A: hand-built OWL ontology, OWL 2 RL + SHACL with pySHACL | Done |
| 6 to 10 | Track B (NVIDIA Auto Ontology), comparison, golden record, HubSpot sync, write-up | Not started |

## Run it

Python 3.11. Run everything from this `golden-record/` folder. `make` targets exist
too, but `make` isn't needed.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # .venv/bin/python on macOS/Linux
.venv/Scripts/python -m generator                         # or: make data
.venv/Scripts/dbt build --project-dir dbt --profiles-dir dbt   # or: make stage
.venv/Scripts/python -m matching                          # or: make match
.venv/Scripts/python -m eval.matching                     # or: make evaluate
.venv/Scripts/python -m eval.reference                    # or: make reference
.venv/Scripts/python -m reasoning                         # or: make reason
.venv/Scripts/python -m eval.tracks a                     # or: make score-a
.venv/Scripts/python -m pytest -q                         # or: make test
```

## Phase 1: synthetic messy data

A fixed seed (`generator/config.py`) means every run writes byte-for-byte the
same files.

**Truth set** (`data/truth/`, the answer key; only evaluation code reads it)

- 300 companies in 60 corporate groups, 2 to 3 levels deep (group, subsidiary, branch).
- 1,500 people. 390 of them share a home with 1 to 3 others, giving 142 households.
- Hard cases planted on purpose (`hard_cases.csv`): 8 pairs of different people with the
  same name at the same company, 8 renamed companies, and 10 people who moved out of a
  shared home while marketing still holds the old address. Each renamed company is in
  both systems: the CRM has the new name, the ERP still has the old one.
- `truth_links.csv` maps every raw row to its real entity; `planted_issues.csv` lists
  the rule breaks for SHACL to find.

**Three exports** (`data/raw/`), each damaged the way that system really gets damaged

| File | Style | Damage |
|---|---|---|
| `crm_accounts.csv`, `crm_contacts.csv` | Salesforce | Duplicate accounts from different reps, nicknames (Muhammad / Mohd), stale titles, missing parent links |
| `erp_customers.csv` | SAP (KUNNR, NAME1, STCD1...) | Upper case, "SDN. BHD.", registration numbers in two formats, few emails, extra bill-to records |
| `mkt_contacts.csv` | HubSpot | Personal emails, typos, repeat registrations, free-text company, consent flags that disagree |

**Planted rule breaks:** 12 invalid emails, 4 companies that are their own parent,
10 contacts with no company, 12 badly formatted phones.

**How messy, measured:** 1,942 source rows for 1,299 real entities, so 33.1% of rows
duplicate another row and there are 1.50 rows per real customer. The target is 25 to 35%.
The generator fails if a change pushes the rate outside that band.

Faker's `en_MS` locale supplies street names. Its person names, phone numbers and
company names are American, so Malaysian names, Klang Valley postcodes, `+60`
numbers and company names come from small lists in `generator/reference.py`.

## Phase 2: staging and standardising (dbt + DuckDB)

`dbt build` reads the four raw CSVs as sources (all text, so ids keep their
leading zeros) and writes `data/golden.duckdb`. One staging model per system
renames its columns to a shared shape; `stg_party` stacks them into one table
of 1,942 rows (425 organizations, 1,517 people), one per source row.

The cleaning rules live once, as macros in `dbt/macros/cleaning.sql`:

| Field | Rule | Example |
|---|---|---|
| Phone | Any Malaysian format to E.164; letters or wrong length = invalid | `03-7890 1234`, `603-78901234` -> `+60378901234` |
| Email | Lower case; invalid addresses become null and are flagged | `hafiz@@acme.com.my` -> flagged |
| Company name | Upper case, no dots, no `(M)`, legal suffix split off | `Acme (M) Sdn. Bhd.` -> `ACME` + `SDN BHD` |
| Given name | Matching key that undoes nicknames | `Mohd Hafiz` -> `MUHAMMAD HAFIZ`, `Noor`/`Nurul` -> `NUR`, `St.` -> `SITI` |
| Family name | `bin`/`binti`/`a/l`/`a/p` split off | `bin Ahmad` -> `AHMAD` |
| Registration no. | New 12-digit or old `1234567-K` format, kept with its format | `134803F` -> `134803-F` |
| Postcode, state | 5 digits; state from the field or, if blank, from the postcode | `47500` -> `Selangor` |
| Address | Key for matching: `Jln` -> `JALAN`, no punctuation, no `No.` | `No. 29, Jln Zaaba` -> `29 JALAN ZAABA` |

Raw values stay next to the cleaned ones, and `has_invalid_email` /
`has_invalid_phone` flag values that were present but could not be cleaned.

**Tests.** 27 dbt tests check shape: unique ids, formats, accepted values, no
dropped rows, bill-to rows pointing at a sold-to row. `tests/test_staging.py`
checks correctness against the truth set:

- the invalid-email and bad-phone flags catch exactly the 12 + 12 planted rows, with no false alarms;
- every cleaned mobile, company phone and registration number equals the real one;
- every CRM and ERP company name standardises to the real legal name, or its former name;
- every CRM spelling of a Malay given name gets the same key as the real name.

## Phase 3: entity resolution (Splink 5)

`python -m matching` trains two probabilistic models on `stg_party`, one for
companies and one for people, scores candidate pairs, and clusters them. It
writes `match_org_pairs`, `match_person_pairs`, `match_person_cannot_links` and
`match_clusters` (party -> cluster) back to `data/golden.duckdb`, and saves each trained model (JSON) and
its match-weights chart (HTML) in `data/matching/`. Splink works in its own
in-memory database, so none of its scratch tables land in `golden.duckdb`.

| Model | Compares |
|---|---|
| Companies | core name (exact / Jaro-Winkler), registration number, phone, address, web domain, legal suffix |
| People | given-name words, family name (with term-frequency adjustment), work email (exact), personal email, mobile, employer, work domain, home address |

Two rules sit beside the models:

- **Sure link (companies):** an ERP bill-to row is always joined to its sold-to row.
- **Cannot-link (people):** two work emails at the same company domain that differ
  by more than a typo are two people (`hafiz@` vs `hafizk@` or `hafiz2@`), whatever
  the model scores. A typo is one swapped, dropped, doubled or changed letter, but
  not a change in digits, in only the last letter, or one extra letter at the end.

Companies are clustered with Splink's connected components. People are clustered
by `matching/constrained.py`: pairs are added strongest first, and two groups are
never joined if any record in one cannot-link with any record in the other.
Pairs at or above a match probability of 0.9 are joined; the threshold was set
before looking at scores.

**Results** (`python -m eval.matching`, which is the only code that reads the
truth set; recall counts every true pair, including pairs blocking never scored)

| | Source rows | Real entities | Clusters | Precision | Recall | Fully resolved |
|---|---|---|---|---|---|---|
| Companies | 425 | 258 | 258 | 100.0% | 100.0% | 100.0% |
| People | 1,517 | 1,041 | 1,052 | 99.5% | 97.3% | 98.2% |

"Fully resolved" means all of an entity's rows sit in one cluster that holds
nothing else. Precision and recall are over pairs of rows in the same cluster.

Hard cases: all 8 renamed companies are joined across their old and new
names; 9 of 10 people who moved have all their rows joined; 3 of the 8 pairs
of different people with the same name at the same company are still merged.
Those 3 are ambiguous by design: one record of the pair has only a personal
email, so nothing but a differing mobile (or nothing at all) tells them apart.

Companies score perfectly on this sample partly because the generator never
changes a company's phone or address between systems; real data would be harder.

**What changed the scores while building it** (each is a short story for the write-up)

1. *Billing addresses are not identity.* ERP bill-to rows carry the group finance
   office's address, which made parents and subsidiaries look identical. Bill-to
   rows no longer compare on address.
2. *Don't count a name twice, and split work from personal email.* Name words
   included the family name, already compared on its own. One email field made a
   work-vs-personal mismatch look like disagreement, so the model learned to
   ignore email mismatches. Two different work emails at one company now count
   as strong evidence of two people. People precision went from 48% to 92%.
3. *EM learns whatever its training pairs hold.* Training companies on pairs
   sharing a name's first word filled EM with sister companies, so it learned
   "same group", not "same company" (company precision 68%). Training on pairs
   with the same phone or the same exact name fixed it (100%).
4. *No single field gets a veto.* On clean synthetic data EM set some
   "disagree" m probabilities to 0, so one mismatch ruled a match out. Every m
   probability now has a 1% floor. The scores didn't change, but the model is
   safer on real data with typing errors.
5. *A fuzzy score on a whole email address measures the domain.* Jaro-Winkler on
   `hafiz@yewfatt.com.my` vs `hafizk@yewfatt.com.my` is above 0.95 because the
   shared domain dominates, so colleagues looked like one person. Work emails are
   now compared exactly, and the cannot-link rule above says what differing ones mean.
6. *Clustering chains; constrain it.* A record with no work email can match two
   colleagues and pull them into one cluster through itself. Constrained clustering
   refuses joins that would put a cannot-link pair together.

Effect of 5 and 6, on the same data (the committed phase 3 model vs now):

| People | Precision | Recall | Fully resolved | Namesake pairs merged |
|---|---|---|---|---|
| Before | 94.8% | 97.5% | 95.9% | 5 of 8 |
| After | 99.5% | 97.3% | 98.2% | 3 of 8 |

Remaining misses are mostly records with almost no shared evidence: a name only,
or a Chinese person who goes by an English name in one system and a Chinese
given name in another, with no email or phone in common.

**Tests.** `tests/test_matching.py` runs matching on a temp database and checks
that every party lands in exactly one cluster, clusters never mix people and
companies, bill-to rows sit with their sold-to, the Acme CRM and ERP rows are
one customer, the matching code never reads the truth set, no cluster holds a
cannot-link pair, and precision, recall and share resolved stay above floors a
little under today's scores. Unit tests pin the cannot-link rule on example
addresses and show constrained clustering stopping a chain that plain connected
components would make.
Repeat runs give byte-identical clusters and metrics.

## Phase 4: reference model (the answer key)

Written before either ontology exists, so neither can shape it. The one-page
version is [docs/reference_model.md](docs/reference_model.md);
`python -m eval.reference` builds the machine-readable key from the truth set
into `data/truth/answer_key/`:

| File | Scorecard measure | Holds |
|---|---|---|
| `reference_model.json` | 1, 2 | 9 concepts and 7 links, each with other names a track may use |
| `ultimate_parents.csv` | 3 | Top parent of each of the 258 known companies |
| `household_pairs.csv` | 4 | 186 pairs of known people sharing a home |
| `key_accounts.csv` | inferred fact | 36 groups with 3+ known companies below the top |
| `questions.json` | 6 | 17 plain-language questions with their answers |
| `../planted_issues.csv` | 5 | The rule breaks planted in phase 1 |

Only entities in at least one source system are scored. Where a fact is true
but the data doesn't show it, the key marks it `visible = false`: the CRM's
parent links reach the top company for only 119 of 258 companies, and marketing
shows both people at their current home for only 53 of the 186 household pairs.
Phase 7 reports scores on everything and on the visible part, so a track isn't
marked down for what no method could see, nor rewarded for ignoring it.

No question needs a person's name, email or phone, because track B drops those
before data goes to NVIDIA-hosted models. `tests/test_reference.py` checks that,
plus one ultimate parent per company, household pairs at one address, moved
people never paired with their old housemates, and the address matching
covering every marketing home address.

## Phase 5: track A, a hand-built OWL ontology

Three files in `ontology/`, all plain Turtle, open in Protégé:

| File | What it holds |
|---|---|
| `customer.ttl` | OWL classes (Party, Person, Organization, Household, Address, SourceRecord and its CRM/ERP/marketing kinds), links (worksFor, hasParent under the transitive hasAncestor, livesAt, memberOf, derivedFrom, and their inverses), and defined classes for HermiT (Subsidiary, Employee, HouseholdMember) |
| `rules.ttl` | SHACL rules for what OWL's open world can't say: a company with *no* parent is a top company and its own ultimate parent; ultimateParent = the ancestor with no parent; people at one address share a household; a top company with *3 or more* companies below is a key account |
| `shapes.ttl` | SHACL shapes: valid email, Malaysian phone (any common format), CRM contact has an account, no account is its own parent, every golden party comes from a source record, every company has exactly one ultimate parent and is never its own ancestor |

`python -m reasoning` builds an RDF graph from `stg_party` and Splink's
clusters: each cluster becomes a golden Party derived from its source records,
and the CRM's links (a contact's account, an account's parent) are lifted to
party links. A person lives at the address on their *most recent* marketing
record. Then one pySHACL call runs OWL 2 RL inference (`inference="owlrl"`),
the rules (`advanced=True`) and the shapes: 21k asserted triples become 56k,
in about 90 seconds. Results go back to `golden.duckdb` as `track_a_*` tables,
and the inferred graph, an Acme slice and the SHACL report to `data/reasoning/`.

**Scores** (`python -m eval.tracks a`, against the phase 4 answer key)

| Measure | Result |
|---|---|
| Ultimate parent | 119 of 258 companies right (46%): 119 of 119 where the CRM's links show the chain, 0 of 139 where they don't; 5 unanswered (the self-parent loops) |
| Households | 53 of 53 visible pairs found (precision 96%); 53 of 186 of all pairs, since only marketing holds home addresses |
| Rule breaks | 38 of 38 planted breaks caught (12 emails, 12 phones, 10 contacts without a company, 4 self-parents), no false alarms |
| Key accounts | 8 of 36 found, no wrong ones: the group structure the CRM shows is incomplete |

Track A is exact where the data states the fact and silent where it doesn't. It
never guesses a parent from a similar name. Whether guessing would help, and
at what cost in wrong answers, is the comparison phase 7 makes with track B.

Both wrong household pairs trace back to matching: one person who moved has
records split across two clusters, so the cluster holding only their old
registration still lives at the old address. The golden record is only as good
as the step before it.

**HermiT.** `python -m reasoning.classify` classifies `customer.ttl` with
HermiT, the full OWL DL reasoner that Protégé ships; `make classify` adds the
Acme slice. It needs Java 17 or newer on the PATH (built with Temurin 21) and
exits with a clear message without it. HermiT finds the ontology consistent
and keeps the intended hierarchy (KeyAccount under TopCompany under
Organization, and so on). On the Acme slice it is also consistent and places 1
Subsidiary, 14 Employees and 2 HouseholdMembers. That matches the slice: one
company carries a parent link in the CRM, 14 people work for an Acme company,
and 2 share a home. HouseholdMember is the class OWL 2 RL can't fill after the
SHACL rules run, so HermiT is where it gets checked.

**Tests.** `tests/test_reasoning.py` runs the rules and shapes on tiny
hand-made graphs (ultimate parent through a chain, key account needing three
companies, households, 14 phone formats, 6 email cases, self-parent loops),
then the whole track on the test database: every planted rule break caught
with no false alarms, ultimate parents right wherever the data shows them, and
visible households found.

One more generator fix came out of this phase: a moved person's old-address
registration now always predates their later ones. Before, "latest record wins"
could pick the old home, and track A paired 6 movers with former housemates.
