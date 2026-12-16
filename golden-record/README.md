# Customer golden record: MDM + ontology reasoning

One clean customer record built from three messy systems (a CRM, an ERP and a
marketing platform), with an ontology that works out parent companies and
households, written back to HubSpot. All data is synthetic.

**The story:** sales sees "Acme Sdn Bhd" in the CRM, finance bills
"ACME SDN. BHD." in the ERP, and marketing emails people at acme.com.my as
separate leads. Nobody can say how much Acme Group spends with us.

**The results**, scored against the generator's truth set
([`docs/metrics.md`](docs/metrics.md)):
- **Duplicates:** the duplicate rate fell from 33.1% of source rows to 1.0% of
  golden records.
- **Company links:** 79.8% of golden people are linked to a company, against
  41.9% of person rows before.
- **Consent:** 21 people would be emailed without consent, against 43 with no
  survivorship rules.
- **HubSpot:** 1,310 records synced, and a second run changes nothing.

The write-up is the portfolio case study
[`/projects/customer-golden-record-mdm-ontology`](https://nabil-takiyuddin.dev/projects/customer-golden-record-mdm-ontology).
The decisions are in [`docs/adr/`](docs/adr/), and a 3-minute demo script is
in [`docs/demo.md`](docs/demo.md).

## Status

| Phase | What | State |
|---|---|---|
| 1 | Synthetic data generator | Done |
| 2 | Staging and standardising in dbt (`stg_party`) | Done |
| 3 | Entity resolution with Splink 5 | Done |
| 4 | Reference model: the answer key both ontology tracks are scored on | Done |
| 5 | Track A: hand-built OWL ontology, OWL 2 RL + SHACL with pySHACL | Done |
| 6 | Track B: NVIDIA Auto Ontology on Postgres | Done (build effort not logged in hours; see phase 6) |
| 7 | Comparing both tracks on one scorecard | Done (build effort not logged in hours) |
| 8 | Golden record: survivorship rules, field lineage, steward queue | Done |
| 9 | Sync to HubSpot: upsert by golden ID, labelled links, idempotent re-runs | Done |
| 10 | Metrics report, demo script, decision records, portfolio page | Done, except the video, which is recorded from `docs/demo.md` |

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
.venv/Scripts/python -m eval.tracks a                     # or: make score-a (with eval.coverage a)
.venv/Scripts/python -m reasoning.questions               # or: make ask-a (with eval.answers a)
.venv/Scripts/python -m track_b                           # or: make track-b (needs Postgres, see phase 6)
.venv/Scripts/python -m eval.tracks b                     # or: make score-b
.venv/Scripts/python -m eval.compare                      # or: make compare (both tracks scored first)
.venv/Scripts/python -m golden                            # or: make golden
.venv/Scripts/python -m eval.golden                       # or: make score-golden
.venv/Scripts/python -m sync --dry-run                    # or: make sync-plan (sends nothing)
.venv/Scripts/python -m sync                              # or: make sync (needs a HubSpot key, see phase 9)
.venv/Scripts/python -m sync.audit                        # what HubSpot holds beyond the sync
.venv/Scripts/python -m eval.report                       # or: make report (docs/metrics.md)
.venv/Scripts/python -m demo                              # the demo's six scenes; `python -m demo 3` for one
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

## Phase 6: track B, NVIDIA Auto Ontology

Track B runs the same staged records and Splink clusters through
[NVIDIA Auto Ontology](https://github.com/NVIDIA/auto-ontology) (Apache-2.0),
set up as in my
[auto-ontology-marketing-showcase](https://github.com/nabiledler92/auto-ontology-marketing-showcase):
Docker, Postgres with pgvector, NVIDIA-hosted models. Auto Ontology drafts
terms, column descriptions and joins from the database. It has no formal
reasoner, so the parent, household and rule logic is written by hand as SQL
views, the track B counterpart of `rules.ttl` and `shapes.ttl`.

**Setup.**

1. Clone `NVIDIA/auto-ontology` next to this repo and copy its `.env.example`
   to `.env`. Set the passwords, `POSTGRES_PORT=5433` if 5432 is taken, the
   `nvapi-` keys, and
   `CONNECTION_STRINGS=postgresql://postgres:<password>@postgres:5432/golden_record`.
2. `docker compose up -d postgres` in that folder.
3. Put `TRACK_B_PG_DSN=postgresql://postgres:<password>@localhost:5433/golden_record`
   in this folder's `.env` (git-ignored), then run `python -m track_b` and
   `python -m eval.tracks b`.
4. `docker compose up -d` for the full Auto Ontology stack, then compile the
   `golden_record` database.

The showcase's patch (`ChatOpenAI` instead of `ChatNVIDIA`) no longer applies
to upstream. NVIDIA fixed the same rejected `guided_json` field in #547, so
track B runs unpatched upstream (commit `3f9537a0`). The compile log shows 0
failed model calls, so the patch isn't needed.

Two setup traps on Windows:
- **Line endings.** Clone Auto Ontology with `core.autocrlf=false`. Otherwise
  Git writes its shell scripts with CRLF line endings, and the containers fail
  with `exec ... No such file or directory`.
- **Docker networking.** Docker Desktop's container network dropped once
  mid-run: every outbound connection from the containers timed out while the
  host was fine. Restarting Docker Desktop fixed it, and
  `python -m track_b.auto_ontology ask` resumes where it stopped.

**What Auto Ontology reads** (`track_b/sql/`):

| Object | What it is |
|---|---|
| `customer.source_record` | One row per source record (1,942), with its Splink `customer_id`. No person names, emails, phones or street addresses: sampled values go to NVIDIA-hosted models. An address is an opaque id, a hash of postcode and normalised street |
| `customer.contact_check` | Email and phone check results. The checks (`contact_checks.sql`, the same patterns as the SHACL shapes) run at load time on raw values in a temporary table, and only the result is stored |
| `golden_customer` | One row per cluster: type, best company name, which systems it appears in |
| `company_parent`, `company_ultimate_parent` | Parent links lifted to clusters, then a recursive walk to the top company, with a loop guard |
| `key_account` | Top companies with 3 or more companies below |
| `person_employer` | CRM contact's account, or a marketing record's typed company name when it matches exactly one company |
| `person_home`, `household_pair`, `household` | Each person's latest home address, and the people who share it |
| `record_rule_break` | All four planted rule types: invalid email, bad phone, contact without company, self-parent |

`python -m track_b` loads Postgres, creates the views and copies their results
into `golden.duckdb` as `track_b_*` tables, so `eval.tracks` scores both tracks
with the same code.

**Results so far (measures 3 to 5 and key accounts):**

| Measure | Track A (OWL + SHACL) | Track B (SQL views) |
|---|---|---|
| Ultimate parent, all 258 companies | 119 right (46.1%), 5 unanswered | 119 right (46.1%), 0 unanswered |
| Ultimate parent, where the data shows the link | 100% | 100% |
| Household pairs, precision / recall against all true pairs | 96.4% / 28.5% | 96.4% / 28.5% |
| Household pairs, recall against pairs visible in the data | 100% | 100% |
| Pairs that include a person who moved out | 2 | 2 |
| Rule breaks caught | 38 of 38, 0 false alarms | 38 of 38, 0 false alarms |
| Key accounts, precision / recall | 100% / 22.2% | 100% / 22.2% |

The two tracks tie on these measures. With the same clusters and the same
logic, the same answers come out whether the logic is OWL rules or SQL. The
interesting differences are in measures 1, 2 and 6 (concepts, links,
questions), which need the Auto Ontology compile.

The one gap is the 5 "unanswered" companies. They are the 4 planted
self-parent accounts plus a subsidiary of one of them. Track A reads a
self-link as "has a parent", so these companies never become a top company.
Track B's view drops the self-link and calls each one its own top company.
Neither answer is right, because the planted error replaced the real parent
link. Only the record-level rule break (caught by both tracks) shows it.

**The compile.** `python -m track_b.auto_ontology compile` signs in to the
local instance, turns on semantic compilation and waits. It took 92.5 seconds
with `nvidia/nemotron-3.5-lightning-30b-a3b` (the default) and produced 11
tables, 50 column descriptions and 7 joins. `export` saves the Ossie YAML,
copied to [`track_b/export/`](track_b/export/).

**Concepts and links (measures 1 and 2).** I reviewed the export by hand
against the reference model. The verdicts, each with a reason, are in
[`track_b/coverage_review.json`](track_b/coverage_review.json):

| | Covered | Partial | Missing |
|---|---|---|---|
| 9 reference concepts | 3 (Party as GoldenCustomer, Household, SourceRecord) | 0 | 6 (Person, Organization, Address, the three record kinds) |
| 7 reference links | 1 (derivedFrom) | 4 (worksFor, hasParent, hasAncestor, livesAt) | 2 (locatedAt, memberOf) |

Auto Ontology names one term per table or view, so it finds the concepts that
have their own table. Concepts that live in a column (`customer_type`,
`source_system`) don't become terms. It added 7 terms the reference doesn't
have. Four are links modelled as entities (CompanyParent, PersonEmployer...),
two are derived facts (KeyAccount, RecordRuleBreak), and one is misnamed
(CheckName, for the table of check results).

The joins hold the most telling finding. Five of the 7 join a golden customer
id (`company_id`, `person_id`) to `source_record.record_id` instead of
`golden_customer.customer_id`. The data check passes because each Splink
cluster id reuses one member record's id, so the values overlap. That's partly
my id design, but it shows that "confirmed against the data" can confirm the
wrong join.

**Questions (measure 6).** `python -m track_b.auto_ontology ask` asks the 17
answer-key questions 3 times each through the chat API and keeps every answer
with its SQL. `python -m eval.answers b` scores them by value. Each answer is
scored twice: against the truth, and against the data ceiling, which is what
my own SQL on the same views returns. The ceiling separates the agent's
mistakes from what the data can't show: only 7 of the 17 ceilings equal the
truth, because 45% of parent links are hidden and the group questions depend
on them.

| | Answers right | Questions right all 3 times |
|---|---|---|
| Against the truth | 13 of 51 (25%) | 2 of 17 |
| Against the data ceiling | 38 of 51 (75%) | 10 of 17 |

Median time: 54 seconds per answer. All 51 answers are in
[`track_b/results/answers.jsonl`](track_b/results/answers.jsonl).

What the answers show:
- **The views help, when the question matches a view.** Ultimate parent, key
  accounts, group size, households and the in-both-systems counts matched the
  ceiling every time.
- **Names beat structure.** For "Acme Group" the agent searched for names
  containing "Acme" instead of using `company_ultimate_parent`, in 8 of the 9
  runs of Q03, Q04 and Q12 (the ninth refused). One of those still landed on
  the right number (Q04, 5).
  One Q01 answer was also right by luck: it counted distinct company names,
  which happened to equal the number of companies.
- **The wrong joins cost answers.** In Q12 the agent joined
  `person_employer.person_id` to `source_record.record_id`, the join Auto
  Ontology had inferred.
- **"Based in" was read as any record.** Q16 counted every record in
  WP Kuala Lumpur (19 or 105) instead of distinct companies with a business
  address there (13).
- **It refuses rather than guesses**, in 2 runs: no legal-name-change column
  (Q14), and no "Acme Group" term (Q04). In one more run (Q09) it described
  the catalog and gave no number.

**Build effort and running needs (measures 7 and 8).**
- **Build effort.** Hours weren't logged: this track was built with Claude
  Code, so wall-clock time says little. The hand-written part is
  `track_b/sql/views.sql` (9 views) and `contact_checks.sql`, the counterpart
  of track A's `rules.ttl` and `shapes.ttl`. Auto Ontology's own part was one
  92.5-second compile.
- **Running needs.** 7 Docker containers locally (Postgres with pgvector,
  backend, ingestion, frontend, pgAdmin, 2 one-shot migrations), an NVIDIA API
  key, and hosted models for compiling and answering. What leaves the machine:
  sampled column values of the de-identified tables, every question, and the
  embeddings. Cost wasn't measured.

**Tests.** `tests/test_track_b.py` checks that loaded rows carry no person
names or emails, and that addresses are opaque. With Postgres running, it also
loads track B, checks no email reaches the database, and checks every planted
rule break is caught. Without Postgres those tests skip. It also tests the
answer scorer (a returned value beats other numbers in the prose) and checks
that the coverage review gives a verdict for every reference concept and link.

## Phase 7: both tracks on one scorecard

Same staged data, same Splink clusters, same answer key. The full scorecard,
with every question run by run, is in [`docs/scorecard.md`](docs/scorecard.md),
generated by `python -m eval.compare`.

| Measure | Track A: hand-built OWL | Track B: NVIDIA Auto Ontology |
|---|---|---|
| 1 Concepts covered | 9 of 9 | 3 of 9 |
| 2 Links covered | 7 of 7 | 1 of 7 (4 partial, 2 missing) |
| 3 Ultimate parent right | 119 of 258 (5 left unanswered) | 119 of 258 |
| 4 Households | precision 96.4%, recall 28.5% | the same |
| 5 Rule breaks caught | 38 of 38, 0 false alarms | the same |
| 6 Answers right, vs the truth | 18 of 51 | 13 of 51 |
| 6 Answers right, vs what the data supports | 48 of 51 | 38 of 51 |
| 6 Median time per answer | 0.03 s (slowest 86 s) | 54 s |
| 7 Build effort | not logged in hours | not logged in hours |
| 8 Runs on | this machine only | 7 containers, an NVIDIA key, hosted models |

**Track A's questions (measure 6).** `python -m reasoning.questions` runs one
SPARQL query per question, written once, against the inferred graph, 3 times
each, and saves them in the same shape as track B's chat answers.
`python -m eval.answers a` scores both tracks the same way. The queries are in
[`reasoning/questions.py`](reasoning/questions.py), and every answer is in
[`reasoning/results/answers.jsonl`](reasoning/results/answers.jsonl).

One change to track A was needed first. Its graph had no consent flag,
last-campaign flag or standardised company name, so 3 questions couldn't be
asked. I added them as plain record values (`nameCore`, `emailConsent`,
`openedLastCampaign`), the same columns track B loads, and no new rules.
Measures 3 to 5 came out identical after the change.

**What the numbers say.**
- **Measures 3 to 5 are a tie, and the plan's hypothesis was wrong.** I
  expected formal rules to beat SQL views here. They give the same answers,
  because both work from the same parent and address links. A transitive
  property and a recursive view walk the same edges. What caps both is the data:
  45% of parent links are hidden. The one real difference is the 4 companies
  that name themselves as their parent. Track A flags them as loops and gives
  no ultimate parent; track B answers anyway, wrongly.
- **Measures 1 and 2 favour track A by construction.** I wrote the reference
  model in phase 4 and the ontology from it in phase 5, so 9 of 9 was expected.
  The point is what it took: track A gets full coverage because someone typed
  it, and track B gets a third of the concepts from one 92-second compile.
- **On questions, the gap is the agent, not the model.** Against what the data
  supports, the SPARQL misses only Q06: it counts 182 groups where the SQL
  counts 186, because the 4 self-parent companies get no top company in track
  A. The chat misses 13 answers. Measured against the truth, both tracks lose
  the same answers to the same two causes. Hidden parent links cost Q03 to
  Q07, Q12 and Q17. Matching costs Q02, Q10, Q11 and Q13: the clusters are a
  few people off.
- **A caveat on "what the data supports".** That baseline is my SQL on track
  B's views, and I also wrote the SPARQL, so track A agreeing with it is partly
  me agreeing with myself. The fair reading: once someone writes the queries,
  both representations answer equally well. Track B's chat writes them for
  you, and gets 38 of 51 right on that baseline to the hand-written SPARQL's 48.
- **Speed and running cost go to track A.** Most SPARQL answers take
  milliseconds. Q14 takes 86 seconds, because rdflib's query engine is slow on
  nested patterns (a triple store such as Jena would not be). Track B's median
  is 54 seconds, through hosted models, with de-identified samples leaving the
  machine.

**Where each fits.** Track A fits when the rules have to be exact,
explainable and checked: ultimate parent, key accounts, SHACL rule breaks,
with nothing leaving the machine. It needs someone who can write OWL, SHACL
and SPARQL. Track B fits when people without SQL need answers quickly. It
needed hand-written views to reach its 38, and its inferred joins need
checking (5 of 7 pointed at the wrong table). The golden record in phase 8
builds on track A's facts, since they are the ones with rules behind them.

**Tests.** `tests/test_compare.py` runs the SPARQL queries on a tiny
hand-made graph after the real rules. That's how the first Q03 was caught: its
`UNION` branch used `BIND(?c AS ?x)` before `?c` was bound, so companies were
never counted. It also checks there is one query per question, that SPARQL
rows score like chat rows, that the scorer falls back to the committed track B
results when Postgres is down, and that track A's coverage review is complete.

## Phase 8: the golden record

`python -m golden` writes three tables to `golden.duckdb`:

| Table | One row per | What it holds |
|---|---|---|
| `golden_customer` | golden party (1,310: 258 companies, 1,052 people) | every field, plus track A's links: employer, ultimate parent, key account, household |
| `field_lineage` | golden party and field (6,619) | the winning value, the source record and date it came from, the rule that picked it, how many records offered a value, and whether they disagreed |
| `steward_queue` | disagreement worth a person's time (126) | legal name, registration number, consent and job title conflicts |

`field_lineage` answers "where did this value come from?" For Acme Sdn Bhd,
the registration number comes from ERP record `0000100001`. It was picked by
the rule "a 12-digit (post-2019) number wins", and it's flagged because the
company's 3 records disagree.

**The rules were tested, not assumed.** The rules are in
[`golden/rules.py`](golden/rules.py). Each field has the plan's rule, and some
fields have one alternative, written where a known pattern in the sources could
beat the plan's rule. `python -m eval.golden` scores both against the truth
set. It also scores a no-rules baseline that takes an arbitrary record. The
golden record uses the better rule per field:

| Field | No rules | Plan's rule | Chosen rule | Chosen |
|---|---|---|---|---|
| Legal name (258) | 252 | 250: ERP wins | **257** | most recent record |
| Registration no. (182) | 131 | 134: ERP wins | **144** | a 12-digit number, then ERP |
| Email (1,049) | 1,024 | 1,025: most recent | **1,032** | CRM, then most recent |
| Job title (809) | 736 | 732: CRM wins | **736** | most recent record |
| Consent (1,052) | 988 | **993**: any opt-out wins | 993 | the plan's |
| Name (1,052) | 726 | **770**: CRM wins | 770 | the plan's |

Phone, mobile, website and industry come out right whatever the rule, because
the sources agree on them.

What the scores showed:
- **"ERP wins legal name" is the wrong rule here.** Finance never updates the
  legal name after a company renames, so the ERP keeps the old one. All 8
  renamed companies came out stale under the plan's rule. The most recent
  record fixes 7. The eighth has a bill-to account that finance opened in
  2024 under the old name, so no date-based rule can see it. The steward
  queue holds all 8.
- **The ERP also keeps pre-2019 registration numbers.** Preferring the 12-digit
  format fixes 10 more. The 38 still wrong have only the old number in every
  record.
- **"Most recent wins" picks typos for email.** People type their own email
  into marketing forms, and the newest form fill can be the misspelled one.
  CRM addresses, entered by sales, are cleaner.
- **"CRM wins job title" keeps stale titles.** The CRM still has the old title
  after a promotion. The most recent record is a little better, and 73 titles
  are still out of date in every source.
- **"Any opt-out wins" is right for consent, even though it scores lower than
  some rules.** Wrong answers are not all equal here. Compared with no rules,
  it halves the people the golden record would email without consent, from
  43 to 21. The cost is more over-cautious "no"s, 38 instead of 21. The 21
  left have no opt-out in any record.
- **Names stay at 73%,** and survivorship can't fix them. 209 of the 282 misses
  are people with one record. The rest are spellings like "Mohd" for
  "Muhammad" and "St." for "Siti" in every record. The scorer accepts word
  order, "bin"/"binti" and English names ("Karen Ong").

**A caveat on choosing rules.** I picked between the plan's rule and the
alternative by scoring both on the truth set, which a real project doesn't
have. There, the same choice would be made on a sample that data stewards had
checked. Each alternative was written before it was scored, from a known way
the sources go wrong, and there was only one per field.

**The links.** From track A: 839 people have an employer (10 have two, because
their company is split across two clusters), 86 people are in 39 households,
and 8 companies are key accounts. 213 people have no employer: marketing-only
people whose typed company name matched no company exactly.

**Tests.** `tests/test_golden.py` runs the rules on hand-made records: a
renamed company where the plan's rule keeps the old name, an opt-out that
beats a newer opt-in, and a CRM email that beats a newer typo. On the test
database it checks:
- one golden row per cluster;
- every value comes from a record in its own cluster;
- every golden email is valid;
- the chosen rules score at least as well as the plan's;
- the steward queue holds every renamed company.

## Phase 9: sync to HubSpot

`python -m sync` pushes the golden record to a free HubSpot account:
- 258 companies, with name, domain, phone, registration number and a key
  account flag;
- 1,052 contacts, with name, email, mobile, job title, consent and household;
- 839 contact-to-company links: the golden employer, set as the contact's
  primary company;
- 71 child-to-parent company links, each company under its group's top
  company. HubSpot holds one parent per company, so each group is flattened.

**How a re-run changes nothing.** Every record carries `golden_id`, a custom
property with unique values, so upserts update the same record instead of
adding one. Before sending anything, the sync reads what HubSpot holds and
compares it the way HubSpot stores values (an empty value equals a missing one,
and email and domain ignore case). It upserts only what's new or different,
and creates only links that are missing.

| Run | Companies | Contacts | Links created | API calls | Time |
|---|---|---|---|---|---|
| 1st | 258 created | 1,052 created | 507 employer, 71 parent | 63 | 51 s |
| 2nd | 258 unchanged | 1,052 unchanged | 0 | 22 | 12 s |
| 3rd, after the primary-company change | unchanged | unchanged | 392 primary labels | | |
| 4th | 258 unchanged | 1,052 unchanged | 0 | 22 | |

The run reports hold counts only, no record values. They're in
[`sync/results/`](sync/results/).

**What HubSpot did on its own.** `python -m sync.audit` compares HubSpot with
the golden record. It found:
- **HubSpot linked contacts to companies by email domain.** On the first run,
  332 of the 839 employer links were already there before the sync created
  them, and HubSpot added 524 more. That's the account's automatic
  company-association setting, which was still on. Its guess is wrong where
  group companies share a domain: every Acme company uses `acme.com.my`.
- **It chose each contact's primary company by domain.** So the sync now sets
  the golden employer as primary (HubSpot's association type 1), and HubSpot
  moves the label from its guess. All 839 golden employers are now primary.
  The 132 primary labels elsewhere all belong to contacts with no golden
  employer, where HubSpot's guess is the only one.
- **It created companies from contact email domains.** 24 companies without a
  `golden_id` appeared during the first run, and HubSpot linked golden
  contacts to 23 of them. Nothing in the golden record points at them. One
  contact without a `golden_id` also appeared, which the sync didn't send.
- **The account wasn't empty.** It held 45 companies and 76 contacts before the
  first run. The sync doesn't touch them: it only writes records keyed by
  `golden_id`, and no golden contact's email clashed with theirs.

**Choices worth knowing.**
- **One email per contact.** HubSpot allows one contact per email. One pair of
  golden people share an address, which is a matching miss. The one with more
  source records keeps the email, and the other is sent without one.
- **Names go in `firstname`.** Malaysian names don't split cleanly into first
  and last name ("Siti Aminah binti Hamzah"), so the whole golden name goes in
  one field.
- **Consent is a property, not a subscription.** `golden_email_consent` records
  the golden value. HubSpot's subscription status is managed through its own
  API, and this sync doesn't send it.
- **The key is a Service Key.** HubSpot stopped creating private apps on
  26 October 2026. Create a key under Development → Keys → Service keys with
  the `crm.objects.companies`, `crm.objects.contacts` (read and write) and
  `crm.schemas.companies.write` / `crm.schemas.contacts.write` scopes. Put it in
  `.env` as `HUBSPOT_SERVICE_KEY`; the file is git-ignored. Turn off automatic
  company creation and association in the account first.
- **Don't send campaigns from this account.** The contacts are synthetic, but
  some generated personal emails and company domains could be real.

**Tests.** `tests/test_sync.py` runs the sync against a fake HubSpot in
memory. A second run sends nothing, and one changed job title updates exactly
one contact. Parent links use the child-to-parent label. An unlabelled link to
the right company still gets the primary label. The payload gives each email
to one contact only, and never makes a top company its own child.

## Phase 10: metrics, demo and write-up

- **Metrics.** `python -m eval.report` writes
  [`docs/metrics.md`](docs/metrics.md): each measure from the plan, before
  (the three source exports) and after (the golden record), scored against the
  truth set.
- **Demo.** `python -m demo` prints the six scenes of the 3-minute demo, from
  Acme in the three systems to the metrics table, so the recording shows real
  output. [`docs/demo.md`](docs/demo.md) is the script, with timings and what
  to say. Scene 5 reads the company back from HubSpot and changes nothing.
- **Decisions.** Five short records in [`docs/adr/`](docs/adr/):
  1. Splink matches records, and neither ontology does.
  2. pySHACL runs in memory, not on a graph database.
  3. The golden record uses track A's facts.
  4. The most recent record wins legal name, not the ERP.
  5. The HubSpot sync reads before it writes, keyed by golden ID.
- **Write-up.** Case study CS-08 on the portfolio site,
  `/projects/customer-golden-record-mdm-ontology`, written up from this
  README. It includes an architecture diagram that follows the site's light
  and dark themes, and an FAQ. Its structured data is Article,
  SoftwareSourceCode (pointing at this folder) and FAQPage.

**Not done here:**
- **The video.** It's recorded from `docs/demo.md`.
- **Search Console.** Tracking the page there, after it goes live, is a manual
  step.
- **FAQ rich results.** Google shows FAQ rich results only for a few
  authoritative sites, so the FAQPage markup is there for answer engines, not
  for search snippets.
