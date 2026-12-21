import json

from study import agent

CHUNKS = ["The AMF sends the UE Context Modification Request to the NG-RAN during handover.", "Unrelated text about timers."]


def test_cite_answer_with_exact_quote_is_answered():
    raw = json.dumps({"answer": 4, "chunk": 1, "quote": "the AMF sends the UE Context Modification Request to the NG-RAN"})
    assert agent.parse("cite", raw, 5, CHUNKS)["status"] == "answered"


def test_quote_under_wrong_chunk_number_is_answered_and_marked():
    raw = json.dumps({"answer": 4, "chunk": 27, "quote": "the AMF sends the UE Context Modification Request"})
    d = agent.parse("cite", raw, 5, CHUNKS)
    assert d["status"] == "answered" and d["chunk"] == 1 and d["chunk_mismatch"] is True


def test_quote_in_no_chunk_is_withheld():
    raw = json.dumps({"answer": 4, "chunk": 1, "quote": "the SMF sends the PDU Session Release Command to the UE"})
    assert agent.parse("cite", raw, 5, CHUNKS)["status"] == "unverified"


def test_short_quote_is_withheld():
    raw = json.dumps({"answer": 4, "chunk": 1, "quote": "AMF"})
    assert agent.parse("cite", raw, 5, CHUNKS)["status"] == "unverified"


def test_abstain_and_unparsed():
    assert agent.parse("cite", '{"answer": "abstain"}', 5, CHUNKS)["status"] == "abstained"
    assert agent.parse("forced", '{"answer": "abstain"}', 5, CHUNKS)["status"] == "unparsed"
    assert agent.parse("forced", "no json here", 5, CHUNKS)["status"] == "unparsed"
    assert agent.parse("forced", '{"answer": 9}', 5, CHUNKS)["status"] == "unparsed"


def test_forced_answer_parsed_from_string():
    d = agent.parse("forced", '{"answer": "Option 3"}', 5, CHUNKS)
    assert d == {"status": "answered", "answer": 3}


def test_nocontext_prompt_has_no_chunks():
    q = {"question": "What is X? [3GPP Release 17]", "options": [(1, "a"), (2, "b")]}
    p = agent.build_prompt("nocontext", q, CHUNKS, [("AMF", "Access and Mobility Management Function")], lambda s: s)
    assert "Context" not in p and "AMF:" not in p
    p2 = agent.build_prompt("cite", q, CHUNKS, [], lambda s: s)
    assert "[1] The AMF" in p2 and "[2] Unrelated" in p2
