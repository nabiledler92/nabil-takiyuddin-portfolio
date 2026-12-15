# Each step is one target, so any step can be rerun alone.
# Later phases fill in reason | golden | sync | report.
# Run from the golden-record/ folder.

ifeq ($(OS),Windows_NT)
BIN = .venv/Scripts
else
BIN = .venv/bin
endif
PY  = $(BIN)/python
DBT = $(BIN)/dbt --project-dir dbt --profiles-dir dbt

.PHONY: all data stage match evaluate reference test clean

all: data stage match evaluate reference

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

test:
	$(PY) -m pytest -q

clean:
	rm -rf data dbt/target dbt/logs
