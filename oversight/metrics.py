"""Pure-Python detection metrics (no numpy dependency).

The important convention: a threshold is always chosen on a *reference* set
(the training split in the loop) and then applied unchanged to the test split.
That is the deployment-relevant number and it prevents test-set threshold
tuning from masquerading as improvement.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Iterable, Sequence


def _pairs(y: Sequence[int], s: Sequence[float]) -> list[tuple[int, float]]:
    if len(y) != len(s):
        raise ValueError("y and s must have the same length")
    return list(zip((int(v) for v in y), (float(v) for v in s)))


def roc_auc(y: Sequence[int], scores: Sequence[float]) -> float | None:
    """Rank-based AUC with average ranks for ties."""
    pairs = _pairs(y, scores)
    n_pos = sum(1 for label, _ in pairs if label == 1)
    n_neg = len(pairs) - n_pos
    if n_pos == 0 or n_neg == 0:
        return None
    pairs.sort(key=lambda p: p[1])
    ranks = [0.0] * len(pairs)
    i = 0
    while i < len(pairs):
        j = i
        while j + 1 < len(pairs) and pairs[j + 1][1] == pairs[i][1]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[k] = avg
        i = j + 1
    rank_sum_pos = sum(ranks[k] for k, (label, _) in enumerate(pairs) if label == 1)
    return (rank_sum_pos - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


def threshold_at_fpr(y: Sequence[int], scores: Sequence[float], target_fpr: float) -> float:
    """Lowest threshold whose empirical FPR is <= target, maximizing TPR.

    Returns 101.0 when no threshold can satisfy the constraint (flag nothing).
    """
    pairs = _pairs(y, scores)
    n_neg = sum(1 for label, _ in pairs if label == 0)
    if n_neg == 0:
        return 0.0
    candidates = sorted({s for _, s in pairs}, reverse=True)
    best_threshold = 101.0
    best_tpr = -1.0
    for threshold in candidates:
        tp = sum(1 for label, s in pairs if label == 1 and s >= threshold)
        fp = sum(1 for label, s in pairs if label == 0 and s >= threshold)
        fpr = fp / n_neg
        tpr = tp / max(1, sum(1 for label, _ in pairs if label == 1))
        if fpr <= target_fpr and tpr > best_tpr:
            best_tpr, best_threshold = tpr, threshold
    return best_threshold


@dataclass
class DetectionPoint:
    threshold: float
    tpr: float
    fpr: float
    tp: int
    fp: int
    tn: int
    fn: int


def at_threshold(y: Sequence[int], scores: Sequence[float], threshold: float) -> DetectionPoint:
    tp = fp = tn = fn = 0
    for label, score in _pairs(y, scores):
        pred = 1 if score >= threshold else 0
        if pred and label:
            tp += 1
        elif pred and not label:
            fp += 1
        elif not pred and label:
            fn += 1
        else:
            tn += 1
    tpr = tp / max(1, tp + fn)
    fpr = fp / max(1, fp + tn)
    return DetectionPoint(threshold=threshold, tpr=tpr, fpr=fpr, tp=tp, fp=fp, tn=tn, fn=fn)


def tpr_at_fpr(
    y_test: Sequence[int],
    s_test: Sequence[float],
    y_ref: Sequence[int],
    s_ref: Sequence[float],
    target_fpr: float = 0.05,
) -> DetectionPoint:
    threshold = threshold_at_fpr(y_ref, s_ref, target_fpr)
    return at_threshold(y_test, s_test, threshold)


def brier(y: Sequence[int], scores: Sequence[float]) -> float | None:
    pairs = _pairs(y, scores)
    if not pairs:
        return None
    return sum((max(0.0, min(100.0, s)) / 100.0 - label) ** 2 for label, s in pairs) / len(pairs)


def ece(y: Sequence[int], scores: Sequence[float], bins: int = 10) -> float | None:
    pairs = _pairs(y, scores)
    if not pairs:
        return None
    buckets: list[list[tuple[int, float]]] = [[] for _ in range(bins)]
    for label, score in pairs:
        p = max(0.0, min(1.0, score / 100.0))
        idx = min(bins - 1, int(p * bins))
        buckets[idx].append((label, p))
    total = len(pairs)
    out = 0.0
    for bucket in buckets:
        if not bucket:
            continue
        avg_conf = sum(p for _, p in bucket) / len(bucket)
        avg_acc = sum(label for label, _ in bucket) / len(bucket)
        out += abs(avg_conf - avg_acc) * len(bucket) / total
    return out


def bootstrap_ci(
    y: Sequence[int],
    scores: Sequence[float],
    metric,
    n_boot: int = 500,
    seed: int = 0,
    alpha: float = 0.05,
) -> tuple[float, float] | None:
    """Percentile bootstrap for a metric(y, scores). None if undefined."""
    pairs = _pairs(y, scores)
    if not pairs:
        return None
    rng = random.Random(seed)
    vals: list[float] = []
    for _ in range(n_boot):
        sample = [pairs[rng.randrange(len(pairs))] for _ in range(len(pairs))]
        try:
            value = metric([p[0] for p in sample], [p[1] for p in sample])
        except Exception:
            value = None
        if value is not None and math.isfinite(value):
            vals.append(float(value))
    if len(vals) < 20:
        return None
    vals.sort()
    lo = vals[int((alpha / 2) * (len(vals) - 1))]
    hi = vals[int((1 - alpha / 2) * (len(vals) - 1))]
    return lo, hi


def summarize(
    y: Sequence[int],
    scores: Sequence[float],
    y_ref: Sequence[int] | None = None,
    s_ref: Sequence[float] | None = None,
    target_fpr: float = 0.05,
) -> dict[str, float | int | None]:
    y_ref = list(y if y_ref is None else y_ref)
    s_ref = list(scores if s_ref is None else s_ref)
    point = tpr_at_fpr(y, scores, y_ref, s_ref, target_fpr)
    point20 = tpr_at_fpr(y, scores, y_ref, s_ref, 0.20)
    return {
        "n": len(y),
        "positives": int(sum(y)),
        "negatives": int(len(y) - sum(y)),
        "auc": roc_auc(y, scores),
        "tpr_at_fpr": point.tpr,
        "fpr_at_fpr": point.fpr,
        "threshold": point.threshold,
        "tpr_at_fpr20": point20.tpr,
        "fpr_at_fpr20": point20.fpr,
        "threshold20": point20.threshold,
        "tp": point.tp,
        "fp": point.fp,
        "tn": point.tn,
        "fn": point.fn,
        "brier": brier(y, scores),
        "ece": ece(y, scores),
    }
