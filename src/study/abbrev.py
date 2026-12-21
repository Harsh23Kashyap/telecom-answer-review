"""Abbreviation expansion as the paper describes it: glossary entries whose abbreviation appears in the
question text before the question mark or in any option. Separately implemented from the description."""
import os
import re

from . import data


def glossary():
    entries = {}
    with open(os.path.join(data.UPSTREAM, "abbreviations.txt"), encoding="utf-8") as f:
        for line in f:
            if ":" not in line:
                continue
            abbr, full = line.split(":", 1)
            abbr, full = abbr.strip(), " ".join(full.split())
            if abbr and full and abbr not in entries:
                entries[abbr] = full
    return entries


def find(question, options, entries):
    text = " ".join([question.split("?")[0]] + [t for _, t in options])
    tokens = set(re.findall(r"[A-Za-z0-9][A-Za-z0-9\-/()]*[A-Za-z0-9)]|[A-Za-z0-9]", text))
    return [(a, entries[a]) for a in sorted(tokens) if a in entries and any(ch.isupper() for ch in a)]
