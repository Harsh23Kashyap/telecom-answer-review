"""Re-read every claims.json evidence pointer and match each numeric display value against the numbers it resolves to.

A display value counts as backed when some resolved number, or a count derived from it (list length, 2 x 2 cell sums,
x100 for percentages), rounds to it at the displayed precision. Unbacked values are listed for a reader to check by hand
(text counts such as "8 seeds" have no pointer). Exit 1 only when a pointer does not resolve.
"""
import json
import pathlib
import re
import sys

PKG = pathlib.Path(__file__).resolve().parents[1]


def resolve(ref):
    path, _, pointer = ref.partition("#")
    if not path.endswith(".json") or not pointer:
        return None
    node = json.loads((PKG / path).read_text())
    for part in pointer.strip("/").split("/"):
        node = node[int(part)] if isinstance(node, list) else node[part.replace("~1", "/").replace("~0", "~")]
    return node


def numbers(node, out):
    if isinstance(node, bool):
        out.add(float(node))
    elif isinstance(node, (int, float)):
        out.add(float(node))
    elif isinstance(node, dict):
        for v in node.values():
            numbers(v, out)
    elif isinstance(node, list):
        out.add(float(len(node)))
        flat = [x for x in node if isinstance(x, (int, float)) and not isinstance(x, bool)]
        if flat and len(flat) == len(node):
            out.update({float(min(flat)), float(max(flat)), float(sum(flat))})
        if node and all(isinstance(r, list) and len(r) == 2 for r in node):
            out.update({float(node[0][0] + node[1][0]), float(sum(map(sum, node)))})
        for v in node:
            numbers(v, out)
    elif isinstance(node, str):
        out.update(float(m) for m in re.findall(r"-?\d+(?:\.\d+)?", node))


def backed(display, pool):
    text = display.replace(",", "")
    try:
        target = float(text.rstrip("%"))
    except ValueError:
        return True
    decimals = len(text.rstrip("%").partition(".")[2])
    scales = (100.0, 1.0) if text.endswith("%") else (1.0, 100.0)
    return any(round(x * s, decimals) == round(target, decimals) for x in pool for s in scales)


def main():
    claims = json.loads((PKG / "claims.json").read_text())["claims"]
    broken, loose = [], []
    for c in claims:
        pool = set()
        for ref in c["evidence"]:
            try:
                node = resolve(ref)
            except (KeyError, IndexError, ValueError, FileNotFoundError) as exc:
                broken.append(f"{c['id']}: {ref} ({exc!r})")
                continue
            if node is not None:
                numbers(node, pool)
        loose += [f"{c['id']}: {v}" for v in c.get("display_values", []) if pool and not backed(v, pool)]
    print(f"{len(claims)} claims, {len(broken)} broken pointers, {len(loose)} display values not matched to a pointer")
    for line in broken + loose:
        print("  " + line)
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
