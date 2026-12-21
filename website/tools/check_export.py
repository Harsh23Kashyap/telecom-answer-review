"""Check a case file exported by the question bench against the site's data.json.

Usage: python3 website/tools/check_export.py <case-file.json> [data.json]
Exit 0 when the file's data hash, claim ids and every exported question match the data; 1 otherwise.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA = [os.path.join(HERE, "..", "dist", "data.json"), os.path.join(HERE, "..", "public", "data.json")]


def same_value(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same_value(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same_value(x, y) for x, y in zip(a, b))
    return a == b


def main(argv):
    if len(argv) < 2:
        print("usage: check_export.py <case-file.json> [data.json]")
        return 1
    def reject_constant(value):
        raise ValueError(f"non-finite JSON value: {value}")

    with open(argv[1]) as stream:
        export = json.load(stream, parse_constant=reject_constant)
    if not isinstance(export, dict):
        print("FAIL case file must be a JSON object")
        return 1
    if type(export.get("schema")) is not int:
        print("FAIL schema must be an integer")
        return 1
    for key in ("claim_ids", "filters"):
        values = export.get(key)
        if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
            print(f"FAIL {key} must be a list of strings")
            return 1
    if not isinstance(export.get("questions"), list) or any(
        not isinstance(q, dict) or not isinstance(q.get("qid"), str)
        for q in export["questions"]
    ):
        print("FAIL questions must be a list of question objects with string IDs")
        return 1
    data_path = argv[2] if len(argv) > 2 else next(p for p in DEFAULT_DATA if os.path.exists(p))
    data = json.load(open(data_path))
    problems = []
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data.json does not match its own data_sha256")
    if export.get("schema") != 1 or export.get("kind") != "case-file":
        problems.append("not a schema 1 case file")
    if export.get("data_sha256") != data["data_sha256"]:
        problems.append("data_sha256 differs: the file came from other data")
    if export.get("package_version") != data["package_version"]:
        problems.append("package_version differs")
    claim_ids = {c["id"] for c in data["claims"]}
    required = {"C2", "C3", "C4", "C22", "C23", "C24", "C26"}
    ids = export.get("claim_ids", [])
    if not isinstance(ids, list) or set(ids) != required or len(ids) != len(required) or not required <= claim_ids:
        problems.append("case file must contain the seven evidence claims exactly once")
    filters = export.get("filters")
    allowed_filters = {"declined", "answered", "all8", "wrong", "low42", "r17", "r18", "miss"}
    if not isinstance(filters, list) or len(filters) != len(set(filters)) or not set(filters) <= allowed_filters:
        problems.append("filters must be a list of distinct supported filter names")
    rows = {q["qid"]: q for q in data["questions"]}
    questions = export.get("questions") or []
    if not 1 <= len(questions) <= 3:
        problems.append(f"expected 1 to 3 questions, found {len(questions)}")
    if len({q.get("qid") for q in questions}) != len(questions):
        problems.append("each question may appear only once")
    for q in questions:
        if q.get("qid") not in rows:
            problems.append(f"unknown question {q.get('qid')}")
        elif not same_value(q, rows[q["qid"]]):
            problems.append(f"{q['qid']} differs from data.json")
    for p in problems:
        print("FAIL", p)
    print("case file", "FAIL" if problems else "PASS", f"({len(questions)} questions, data {data['data_sha256'][:12]})")
    return 1 if problems else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as exc:
        print(f"FAIL {exc}")
        sys.exit(1)
