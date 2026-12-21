"""AMENDMENT-2 record: as scripts/a1_finalize.py, but "ran" is true only if the sealed runner started on the cohort."""
import argparse
import json
import os

import _path  # noqa: F401
from prt import integrity

import a1_finalize


def record(exit_code, command, started, finished):
    rec = a1_finalize.record(exit_code, command, started, finished)
    first = os.path.join(_path.PKG, "results", "runs", a1_finalize.RUN_IDS[0], "meta.json")
    rec["ran"] = os.path.exists(first)
    rec["amendment"] = "AMENDMENT-2.md"
    return rec


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--exit-code", type=int, required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--started", required=True)
    p.add_argument("--finished", required=True)
    a = p.parse_args(argv)
    rec = record(a.exit_code, a.command, a.started, a.finished)
    with integrity.open_new(os.path.join(_path.PKG, "results", "extension-run.json")) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
