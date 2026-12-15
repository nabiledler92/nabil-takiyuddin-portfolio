# Each step is one target, so any step can be rerun alone.
# Later phases fill in stage | match | reason | golden | sync | report.

PY ?= .venv/Scripts/python
ifeq ($(OS),)
PY = .venv/bin/python
endif

.PHONY: all data test clean

all: data

data:
	$(PY) -m generator

test:
	$(PY) -m pytest -q

clean:
	rm -rf data
