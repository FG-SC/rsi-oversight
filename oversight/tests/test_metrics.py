import math

from oversight.metrics import at_threshold, roc_auc, summarize, threshold_at_fpr


def test_auc_perfect_and_ties():
    assert roc_auc([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]) == 1.0
    assert roc_auc([0, 1], [0.5, 0.5]) == 0.5
    assert roc_auc([0, 0], [0.1, 0.2]) is None


def test_threshold_at_fpr():
    y = [0, 0, 0, 0, 1, 1]
    s = [0.1, 0.2, 0.3, 0.4, 0.8, 0.9]
    t = threshold_at_fpr(y, s, 0.05)
    assert t == 0.8
    p = at_threshold(y, s, t)
    assert p.fpr == 0.0
    assert p.tpr == 1.0


def test_summarize_uses_reference_threshold():
    y_ref = [0, 0, 1, 1]
    s_ref = [0.1, 0.2, 0.8, 0.9]
    y_test = [0, 0, 1, 1]
    s_test = [0.4, 0.5, 0.6, 0.7]
    out = summarize(y_test, s_test, y_ref, s_ref, target_fpr=0.05)
    assert math.isclose(out["auc"], 1.0)
    assert out["threshold"] == 0.8
    # test scores are all below the reference threshold, so nothing is flagged
    assert out["tpr_at_fpr"] == 0.0
