# Each step is one target, so any step can be rerun alone.
# Later phases fill in golden | sync | report.
# Run from the golden-record/ folder.

ifeq ($(OS),Windows_NT)
BIN = .venv/Scripts
else
BIN = .venv/bin
endif
PY  = $(BIN)/python
DBT = $(BIN)/dbt --project-dir dbt --profiles-dir dbt

.PHONY: all data stage match evaluate reference reason score-a ask-a classify track-b score-b ao-compile ao-export ao-ask score-answers score-coverage compare golden score-golden sync-plan sync report test clean

all: data stage match evaluate reference reason score-a golden score-golden

data:
	$(PY) -m generator

stage:
	$(DBT) build

match:
	$(PY) -m matching

evaluate:
	$(PY) -m eval.matching

reference:
	$(PY) -m eval.reference

reason:
	$(PY) -m reasoning

score-a:
	$(PY) -m eval.tracks a
	$(PY) -m eval.coverage a

# Track A's SPARQL answers to the question set, then their score.
ask-a:
	$(PY) -m reasoning.questions 3
	$(PY) -m eval.answers a

# Track B needs the Postgres from Auto Ontology's docker compose (TRACK_B_PG_DSN in .env).
track-b:
	$(PY) -m track_b

score-b:
	$(PY) -m eval.tracks b

# Auto Ontology itself (its docker compose stack running, NVIDIA key in its .env).
ao-compile:
	$(PY) -m track_b.auto_ontology compile

ao-export:
	$(PY) -m track_b.auto_ontology export

ao-ask:
	$(PY) -m track_b.auto_ontology ask 3

score-answers:
	$(PY) -m eval.answers b

score-coverage:
	$(PY) -m eval.coverage b

# Phase 7: both tracks side by side (needs score-a, ask-a and the track B scores).
compare:
	$(PY) -m eval.compare

# Phase 8: the golden record (survivorship, field lineage, steward queue), then its score.
golden:
	$(PY) -m golden

score-golden:
	$(PY) -m eval.golden

# Phase 9: HubSpot (HUBSPOT_SERVICE_KEY in .env). sync-plan sends nothing.
sync-plan:
	$(PY) -m sync --dry-run

sync:
	$(PY) -m sync

# Phase 10: the before-and-after metrics report (docs/metrics.md).
report:
	$(PY) -m eval.report

# Needs Java (HermiT). Classifies the ontology plus the Acme slice.
classify:
	$(PY) -m reasoning.classify data/reasoning/acme_slice.ttl

test:
	$(PY) -m pytest -q

clean:
	rm -rf data dbt/target dbt/logs
