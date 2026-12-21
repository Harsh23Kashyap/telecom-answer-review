import math

import numpy as np

from study import analysis, stats


def test_risk_ratio_simple():
    flag = [True] * 10 + [False] * 10
    err = [True] * 5 + [False] * 5 + [True] * 1 + [False] * 9
    assert math.isclose(stats.risk_ratio(flag, err), 5.0)


def test_risk_ratio_zero_cell_uses_haldane():
    flag = [True] * 4 + [False] * 4
    err = [True] * 4 + [False] * 4
    assert math.isclose(stats.risk_ratio(flag, err), (4.5 / 5) / (0.5 / 5))


def test_bootstrap_is_deterministic():
    rng = np.random.default_rng(0)
    flag = rng.random(200) < 0.2
    err = rng.random(200) < 0.3
    a = stats.bootstrap_rr(flag, err, control=~flag, b=500)
    b = stats.bootstrap_rr(flag, err, control=~flag, b=500)
    assert a == b


def test_mcnemar_counts():
    n10, n01, p = stats.mcnemar_exact([1, 1, 0, 1], [0, 1, 0, 0])
    assert (n10, n01) == (2, 0) and math.isclose(p, 0.5)


def test_ppi_equals_human_mean_when_all_labelled():
    judge = [1, 1, 0, 1, 1, 0]
    human = [1, 0, 0, 1, 0, 0]
    est, ci = stats.ppi_mean(judge, judge, human)
    assert math.isclose(est, np.mean(human))
    assert ci[0] < est < ci[1]


def test_colbert_flag_picks_lowest_scores():
    chunks = {"question 1": [("a", 10.0)], "question 2": [("b", 5.0)], "question 3": [("c", 5.0)], "question 4": [("d", 20.0)]}
    flag = analysis.colbert_flag(list(chunks), chunks, 2)
    assert flag == [False, True, True, False]


def test_holm_monotone():
    adj = analysis.holm([0.01, 0.04, 0.03])
    assert adj == [0.03, 0.06, 0.06]


def test_verdict_inconclusive_with_few_declines():
    p = {"n": 326, "declined": 10, "declined_by_status": {"unparsed": 0}, "rr_agent_ci95": [1.2, 3.0], "log_rr_diff_ci95": [0.1, 0.5]}
    assert analysis.verdict(p) == "inconclusive"
    p["declined"] = 40
    assert analysis.verdict(p) == "H1 supported; H2 supported"
