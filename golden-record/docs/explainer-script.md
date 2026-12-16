# Explainer animation: storyboard and narration

**How it's made:**
- **Voiceover:** ElevenLabs (`eleven_v4`, voice "Aabo", take 1 of 2), from
  [`explainer/narration.txt`](explainer/narration.txt). The audio file is
  `golden-record/explainer/assets/narration.mp3`, in the HyperFrames project.
- **Scene timing:** [`explainer/scene_timing.py`](explainer/scene_timing.py)
  finds each paragraph's start in the voiceover. It uses the longest pause near
  where that paragraph should begin, because breaks between paragraphs run
  about 0.6 to 0.75 s against 0.3 to 0.55 s between sentences. The result is
  [`explainer/scenes.json`](explainer/scenes.json).
- **Animation:** a local HyperFrames project in [`../explainer/`](../explainer/),
  one composition per scene, with the voiceover as its audio track. Inside each
  scene, parts appear at the sentence pauses where the narration names them.
- **Render:** from `golden-record/explainer`, using the launcher of the
  installed skill:

  ```bash
  node ../../.claude/skills/hyperframes/scripts/plugin-cli.mjs check
  node ../../.claude/skills/hyperframes/scripts/plugin-cli.mjs render --quality delivery -o ../data/explainer/golden-record-explainer.mp4
  ```

The scenes as built differ slightly from the storyboard below: shorter labels,
since all reading text is at least 28 px, and real values from `python -m demo`.

About 85 seconds, 16:9, for people who have never heard of MDM or ontologies.
Every number is from `docs/metrics.md` and `docs/scorecard.md`. Words to speak
are in quotes; the rest is what's on screen.

| # | Time | On screen | Narration |
|---|---|---|---|
| 1 | 0:00 to 0:10 | Three app windows side by side, labelled CRM, ERP and Marketing. Each shows the same company spelled differently: "Acme Sdn. Bhd.", "ACME SDN. BHD.", "acme". | "One customer. Three systems. Three different spellings. Sales, finance and marketing each think they know Acme." |
| 2 | 0:10 to 0:20 | Rows multiply into a grid. Counters tick up: 1,942 rows, 1,299 real customers, 33% duplicates. A question mark: "How much does Acme Group spend with us?" | "Across the three systems there are nearly two thousand records for thirteen hundred real customers. A third are duplicates, so nobody can answer a simple question: how much does Acme Group spend with us?" |
| 3 | 0:20 to 0:32 | Step 1, Clean and match. The messy rows slide through a "Standardise" bar, then pairs snap together with a match-weight meter (name, registration number, address). | "Step one: clean the data, then match it. A probabilistic model weighs the evidence (name, registration number, address) and groups the records that belong to the same customer." |
| 4 | 0:32 to 0:46 | Step 2, Reason. A company tree draws itself: Acme Holdings at the top, Acme Sdn Bhd below. Two people link to one home and form a household. A red flag appears on a bad email. | "Step two: reason over it. An ontology describes how companies, people and homes relate, so rules can work out each company's ultimate parent, find households, and flag records that break the rules." |
| 5 | 0:46 to 0:58 | Step 3, The golden record. One clean card assembles field by field. Each field shows a small tag with its source and date. One field shows "conflict, sent to a person". | "Step three: build one golden record. Every field takes the most trustworthy value, and keeps a note of where it came from. When sources disagree, a person checks it." |
| 6 | 0:58 to 1:06 | Step 4, Sync. The golden card flies into a CRM window. A second arrow loops back with "0 changes". | "Step four: send it back to the CRM. Run it again, and nothing changes." |
| 7 | 1:06 to 1:16 | Side-by-side scoreboard: "Hand-built ontology" against "AI-generated ontology (NVIDIA Auto Ontology)". Tie on rules; answers 18 of 51 against 13 of 51. | "I also compared a hand-built ontology with an AI-generated one on the same data. They tied on the rules, and the hand-built one answered more questions correctly." |
| 8 | 1:16 to 1:26 | Results, four big numbers: duplicates 33% → 1%; people linked to a company 42% → 80%; emailed without consent 43 → 21; re-sync 0 changes. End card: "Customer golden record", nabil-takiyuddin.dev. | "The result: duplicates down from a third to one percent, twice as many people linked to their company, and half as many people emailed without consent. One customer, one record." |

**Narration word count:** 210 words, about 85 seconds at a calm pace.

**Style:** match the portfolio site, a dark navy background with cyan and
teal accents and clean sans-serif type. Data looks like data: rows, cards and
small labels, no stock people.
