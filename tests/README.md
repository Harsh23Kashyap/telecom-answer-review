# tests

Run `environment/.venv/bin/python -m pytest -q tests` from the package root: 29 tests for the parser and quote check, the loaders and runner guards, the statistics, and the AMENDMENT-1 and AMENDMENT-2 records. They need no model server.

`test_a4.py` covers AMENDMENT-4: resume paths, seal refusal, seed list, decision rule, bootstrap sanity and the finalize record (36 tests in all on 16 December).
