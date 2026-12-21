"""Risk ratios with question-bootstrap intervals, exact tests and prediction-powered recall."""
import math

import numpy as np
from scipy import stats

B = 10_000
BOOT_SEED = 287


def risk_ratio(flagged, error):
    """Error rate among flagged questions over error rate among the rest; Haldane 0.5 only when a cell is zero."""
    flagged, error = np.asarray(flagged, bool), np.asarray(error, bool)
    a, b = np.sum(flagged & error), np.sum(flagged & ~error)
    c, d = np.sum(~flagged & error), np.sum(~flagged & ~error)
    if min(a, b, c, d) == 0:
        a, b, c, d = a + 0.5, b + 0.5, c + 0.5, d + 0.5
    if a + b == 0 or c + d == 0:
        return float("nan")
    return float((a / (a + b)) / (c / (c + d)))


def table(flagged, error):
    flagged, error = np.asarray(flagged, bool), np.asarray(error, bool)
    return [[int(np.sum(flagged & error)), int(np.sum(flagged & ~error))],
            [int(np.sum(~flagged & error)), int(np.sum(~flagged & ~error))]]


def bootstrap_rr(flagged, error, control=None, b=B, seed=BOOT_SEED):
    """Percentile intervals for RR, and for log RR(flagged) minus log RR(control) when a control flag is given."""
    flagged, error = np.asarray(flagged, bool), np.asarray(error, bool)
    rng = np.random.default_rng(seed)
    n = len(error)
    rr, diff = [], []
    for _ in range(b):
        idx = rng.integers(0, n, n)
        r = risk_ratio(flagged[idx], error[idx])
        rr.append(r)
        if control is not None:
            rc = risk_ratio(np.asarray(control, bool)[idx], error[idx])
            diff.append(math.log(r) - math.log(rc))
    out = {"rr_ci95": [float(np.nanpercentile(rr, 2.5)), float(np.nanpercentile(rr, 97.5))]}
    if control is not None:
        out["log_rr_diff_ci95"] = [float(np.nanpercentile(diff, 2.5)), float(np.nanpercentile(diff, 97.5))]
    return out


def fisher(flagged, error):
    return float(stats.fisher_exact(table(flagged, error))[1])


def mcnemar_exact(a_correct, b_correct):
    """Two-sided exact McNemar on paired correctness; returns (a only, b only, p)."""
    a_correct, b_correct = np.asarray(a_correct, bool), np.asarray(b_correct, bool)
    n10 = int(np.sum(a_correct & ~b_correct))
    n01 = int(np.sum(~a_correct & b_correct))
    p = 1.0 if n10 + n01 == 0 else float(stats.binomtest(n10, n10 + n01, 0.5).pvalue)
    return n10, n01, p


def bootstrap_mean_diff(a, b, b_reps=B, seed=BOOT_SEED):
    a, b = np.asarray(a, float), np.asarray(b, float)
    rng = np.random.default_rng(seed)
    n = len(a)
    reps = [np.mean(a[idx] - b[idx]) for idx in (rng.integers(0, n, n) for _ in range(b_reps))]
    return float(np.mean(a - b)), [float(np.percentile(reps, 2.5)), float(np.percentile(reps, 97.5))]


def ppi_mean(judge_all, judge_labelled, human_labelled):
    """Prediction-powered mean (Angelopoulos et al. 2023) with its normal 95% interval."""
    f_all = np.asarray(judge_all, float)
    f_lab, y_lab = np.asarray(judge_labelled, float), np.asarray(human_labelled, float)
    rect = y_lab - f_lab
    est = f_all.mean() + rect.mean()
    se = math.sqrt(f_all.var(ddof=1) / len(f_all) + rect.var(ddof=1) / len(rect))
    return float(est), [float(est - 1.959964 * se), float(est + 1.959964 * se)]


def wilson(k, n):
    if n == 0:
        return [float("nan"), float("nan")]
    z = 1.959964
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [centre - half, centre + half]
