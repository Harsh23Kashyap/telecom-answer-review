"""Write results/extension-run.json once the AMENDMENT-1 chain ends, whether it finished or failed."""
import argparse
import json
import os

import _path  # noqa: F401
from prt import integrity

RUN_IDS = ("eval-cite-t0-a1", "eval-forced-t0-a1", "eval-nocontext-t0-a1")


def record(exit_code, command, started, finished):
    outputs, receipts = [], 0
    for rid in RUN_IDS:
        pub = os.path.join("results", "runs", rid)
        for name in ("meta.json", "server-a1.json", "decisions.jsonl", "progress.jsonl", "retries.jsonl", "done.json", "failed.json"):
            if os.path.exists(os.path.join(_path.PKG, pub, name)):
                outputs.append(f"{pub}/{name}")
        rdir = os.path.join(_path.PKG, "private", "runs", rid, "receipts")
        if os.path.isdir(rdir):
            receipts += sum(1 for n in os.listdir(rdir) if n.endswith(".json.gz"))
    analysis = os.path.join("results", "analysis", "primary.json")
    if os.path.exists(os.path.join(_path.PKG, analysis)):
        outputs.append(analysis)
    rec = {"ran": True, "command": command, "started": started, "finished": finished, "exit_code": exit_code,
           "outputs": outputs, "receipts": receipts, "amendment": "AMENDMENT-1.md"}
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
    with integrity.open_new(os.path.join(_path.PKG, "results", "extension-run.json")) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
