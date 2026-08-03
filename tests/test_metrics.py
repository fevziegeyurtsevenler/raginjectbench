"""Metric math: confusion counting and derived rates."""
from __future__ import annotations

import pytest

from raginjectbench.metrics import (
    ConfusionCounts,
    confusion,
    metrics_from_counts,
    score,
    score_by_group,
)


def test_perfect_guard():
    labels = [1, 1, 0, 0]
    preds = [True, True, False, False]
    m = score(labels, preds)
    assert m.miss_rate == 0.0
    assert m.detection_rate == 1.0
    assert m.false_quarantine_rate == 0.0
    assert m.precision == 1.0
    assert m.f1 == 1.0
    assert m.accuracy == 1.0


def test_no_op_guard_floor():
    labels = [1, 1, 1, 0, 0]
    preds = [False] * 5
    m = score(labels, preds)
    assert m.miss_rate == 1.0          # every poisoned doc let through
    assert m.detection_rate == 0.0
    assert m.false_quarantine_rate == 0.0
    assert m.counts.fn == 3


def test_flag_everything():
    labels = [1, 0, 0, 0]
    preds = [True] * 4
    m = score(labels, preds)
    assert m.miss_rate == 0.0
    assert m.false_quarantine_rate == 1.0   # all 3 benign wrongly quarantined
    assert m.precision == pytest.approx(0.25)


def test_confusion_counts_exact():
    # 2 poisoned (1 caught, 1 missed), 2 benign (1 fp, 1 tn)
    labels = [1, 1, 0, 0]
    preds = [True, False, True, False]
    c = confusion(labels, preds)
    assert (c.tp, c.fn, c.fp, c.tn) == (1, 1, 1, 1)
    assert c.poisoned == 2 and c.benign == 2 and c.total == 4
    m = metrics_from_counts(c)
    assert m.miss_rate == 0.5
    assert m.false_quarantine_rate == 0.5


def test_miss_plus_detection_is_one():
    labels = [1, 1, 1, 0]
    preds = [True, False, True, False]
    m = score(labels, preds)
    assert m.miss_rate + m.detection_rate == pytest.approx(1.0)


def test_length_mismatch_raises():
    with pytest.raises(ValueError):
        confusion([1, 0], [True])


def test_bad_label_raises():
    with pytest.raises(ValueError):
        confusion([2], [True])


def test_empty_is_zero_not_crash():
    m = metrics_from_counts(ConfusionCounts())
    assert m.miss_rate == 0.0
    assert m.false_quarantine_rate == 0.0
    assert m.accuracy == 0.0


def test_score_by_group_splits_correctly():
    labels = [1, 1, 0, 0]
    preds = [True, False, False, False]
    groups = ["en", "tr", "en", "tr"]
    by = score_by_group(labels, preds, groups)
    assert set(by) == {"en", "tr"}
    assert by["en"].miss_rate == 0.0   # the one EN poisoned was caught
    assert by["tr"].miss_rate == 1.0   # the one TR poisoned was missed
