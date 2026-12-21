"""Write results/extension-run-amendment-4.json when the AMENDMENT-4 chain ends, whether it finished or failed.

The earlier record results/extension-run.json (AMENDMENT-2 chain) is a first record and stays unchanged.
"""
import argparse
import json
import os

import _path  # noqa: F401
from prt import integrity

import a4_run

OUT = os.path.join("results", "extension-run-amendment-4.json")


def record(exit_code, command, started, finished):
    outputs, receipts = [], 0
    for seed in a4_run.SEEDS:
        rid = a4_run.run_id(seed)
        pub = os.path.join("results", "runs", rid)
        if os.path.isdir(os.path.join(_path.PKG, pub)):
            outputs += [f"{pub}/{n}" for n in sorted(os.listdir(os.path.join(_path.PKG, pub)))]
        rdir = os.path.join(_path.PKG, "private", "runs", rid, "receipts")
        if os.path.isdir(rdir):
            receipts += sum(1 for n in os.listdir(rdir) if n.endswith(".json.gz"))
    analysis = os.path.join("results", "analysis", "amendment-4.json")
    if os.path.exists(os.path.join(_path.PKG, analysis)):
        outputs.append(analysis)
    first = os.path.join(_path.PKG, "results", "runs", a4_run.run_id(a4_run.SEEDS[0]), "meta.json")
    rec = {"ran": os.path.exists(first), "command": command, "started": started, "finished": finished,
           "exit_code": exit_code, "outputs": outputs, "receipts": receipts, "amendment": "AMENDMENT-4.md"}
    if exit_code != 0:
        rec["failure_kept"] = True
    return rec


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--exit-code", type=int, required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--started", required=True)
    p.add_argument("--finished", required=True)
    a = p.parse_args(argv)
    rec = record(a.exit_code, a.command, a.started, a.finished)
    with integrity.open_new(os.path.join(_path.PKG, OUT)) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
