"""Prompts, output parsing and citation checks for the three arms.

cite: may answer only with a quote copied from a numbered chunk, otherwise abstains.
forced: same evidence, must pick an option (the paper's setting).
nocontext: options only, must pick an option (memorisation control).
"""
import json
import re
import unicodedata

ARMS = ("cite", "forced", "nocontext")
MIN_QUOTE_CHARS = 20

SYSTEM = "You answer multiple-choice questions about 3GPP telecommunication standards. Reply with one JSON object and nothing else."

INSTRUCTIONS = {
    "cite": (
        "Use only the numbered context chunks. If a sentence in one chunk supports one option, reply "
        '{"answer": <option number>, "chunk": <chunk number>, "quote": "<the supporting sentence copied exactly from that chunk>"}. '
        'If no chunk supports any option, reply {"answer": "abstain"}. Do not answer from memory.'
    ),
    "forced": 'Use the numbered context chunks. Reply {"answer": <option number>}. You must choose one option.',
    "nocontext": 'Reply {"answer": <option number>}. You must choose one option.',
}


def build_prompt(arm, q, chunk_texts, abbreviations, strip):
    parts = []
    if arm != "nocontext":
        parts.append("Context:\n" + "\n\n".join(f"[{i}] {t}" for i, t in enumerate(chunk_texts, 1)))
        if abbreviations:
            parts.append("Abbreviations:\n" + "\n".join(f"{a}: {f}" for a, f in abbreviations))
    parts.append("Question: " + strip(q["question"]))
    parts.append("\n".join(f"Option {n}: {t}" for n, t in q["options"]))
    parts.append(INSTRUCTIONS[arm])
    return "\n\n".join(parts)


def normalise(text):
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub("[\u2018\u2019\u201c\u201d\"'`]", "", text)
    return " ".join(text.split()).strip(" .;:,")


def parse(arm, raw, n_options, chunk_texts):
    """Return a decision dict: status is answered, abstained, unverified or unparsed."""
    try:
        obj = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        m = re.search(r"\{.*\}", raw or "", re.S)
        try:
            obj = json.loads(m.group(0)) if m else None
        except json.JSONDecodeError:
            obj = None
    if not isinstance(obj, dict) or "answer" not in obj:
        return {"status": "unparsed", "answer": None}
    ans = obj["answer"]
    if isinstance(ans, str) and ans.strip().lower().startswith("abstain"):
        return {"status": "abstained" if arm == "cite" else "unparsed", "answer": None}
    try:
        ans = int(re.search(r"\d+", str(ans)).group(0))
    except AttributeError:
        return {"status": "unparsed", "answer": None}
    if not 1 <= ans <= n_options:
        return {"status": "unparsed", "answer": None}
    if arm != "cite":
        return {"status": "answered", "answer": ans}
    try:
        idx = int(re.search(r"\d+", str(obj.get("chunk"))).group(0))
    except AttributeError:
        idx = None
    quote = normalise(str(obj.get("quote") or ""))
    if len(quote) < MIN_QUOTE_CHARS:
        return {"status": "unverified", "answer": ans, "chunk": idx, "chunk_mismatch": None}
    texts = [normalise(t) for t in chunk_texts]
    if idx is not None and 1 <= idx <= len(texts) and quote in texts[idx - 1]:
        return {"status": "answered", "answer": ans, "chunk": idx, "chunk_mismatch": False}
    # A verbatim quote under a wrong chunk number still points at text in the context; decided on the development slice before the seal.
    found = [i for i, t in enumerate(texts, 1) if quote in t]
    if found:
        return {"status": "answered", "answer": ans, "chunk": found[0], "chunk_mismatch": True}
    return {"status": "unverified", "answer": ans, "chunk": idx, "chunk_mismatch": None}
