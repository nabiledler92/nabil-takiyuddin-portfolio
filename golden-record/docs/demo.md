# 3-minute demo script

One customer before and after, then the numbers, then the architecture.
Every scene prints from `python -m demo <scene>`, so the recording shows real
output. Run `python -m demo` once before recording to check all six.

| Time | Scene | Show | Say |
|---|---|---|---|
| 0:00 to 0:25 | 1 | `python -m demo 1` | "Acme, as our three systems see it. 4 CRM rows, 4 ERP rows with the old and new registration numbers, and 11 marketing form fills spelling Acme 7 ways. Nobody can answer how much Acme Group spends with us." |
| 0:25 to 0:40 | build | `make all`, sped up | "One command: generate the messy data, stage it with dbt, match with Splink, reason over it, build the golden record." |
| 0:40 to 1:05 | 2 | `python -m demo 2` | "Why Splink says these two rows are one company: the name core, the registration number and the address each add about 9 to the match weight. Phone and website add nothing here, because one side is empty." |
| 1:05 to 1:35 | 3 | `python -m demo 3`, or the Acme slice in Protégé (`data/reasoning/acme_slice.ttl`) | "The ontology infers that Acme Sdn Bhd's ultimate parent is Acme Holdings, and that these people share a household. And the honest part: the CRM is missing 3 of Acme's 4 parent links, so reasoning can't place them. Rules can't invent links the data doesn't have." |
| 1:35 to 2:10 | 4 | `python -m demo 4` | "The golden record. Every field says where it came from and which rule picked it. The registration number came from the ERP, chose the post-2019 format, and is flagged because the records disagree. We tested the plan's rules: 'ERP wins legal name' kept every renamed company on its old name, so the data changed the rule." |
| 2:10 to 2:35 | 5 | `python -m demo 5`, then the company in HubSpot | "The same company in HubSpot, under Acme Holdings, with its contacts. The sync upserts by a golden ID and reads before it writes, so the second run changes nothing." |
| 2:35 to 3:00 | 6 | `python -m demo 6`, then the architecture diagram | "Duplicates down from 33% to 1%, 80% of people linked to a company, 43 people we'd have emailed without consent down to 21. Hand-built OWL and NVIDIA Auto Ontology tied on the rules; the hand-built one answered more questions." |

**Before recording:** run `make all`, `python -m eval.report` and
`python -m sync` once, so every scene has data. Scene 5 needs
`HUBSPOT_SERVICE_KEY` in `.env` and only reads from HubSpot.
