ifeq ($(OS),Windows_NT)
PYTHON ?= python
else
PYTHON ?= python3
endif

.RECIPEPREFIX := >
PY := $(PYTHON) scripts/build.py

.PHONY: all lspmux install-lspmux hover-ui gix-diff check test clean

all:
>$(PY) all

lspmux:
>$(PY) lspmux

install-lspmux:
>$(PY) install-lspmux

hover-ui:
>$(PY) hover-ui

gix-diff:
>$(PY) gix-diff

check:
>$(PY) check

test:
>$(PY) test

clean:
>$(PY) clean
