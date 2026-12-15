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

.PHONY: all data stage match evaluate reference reason score-a classify track-b score-b ao-compile ao-export ao-ask score-answers score-coverage test clean

all: data stage match evaluate reference reason score-a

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
	$(PY) -m eval.answers

score-coverage:
	$(PY) -m eval.coverage

# Needs Java (HermiT). Classifies the ontology plus the Acme slice.
classify:
	$(PY) -m reasoning.classify data/reasoning/acme_slice.ttl

test:
	$(PY) -m pytest -q

clean:
	rm -rf data dbt/target dbt/logs
