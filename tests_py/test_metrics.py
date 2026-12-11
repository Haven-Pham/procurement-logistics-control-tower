"""Checks the hand-written metrics against known answers (sklearn is not a dependency)."""
import numpy as np
import pandas as pd
import pytest

import train_models as tm


def test_auc_perfect_and_reversed():
    y = np.array([0, 0, 1, 1])
    assert tm.auc(y, np.array([0.1, 0.2, 0.8, 0.9])) == 1.0
    assert tm.auc(y, np.array([0.9, 0.8, 0.2, 0.1])) == 0.0


def test_auc_counts_ties_as_half():
    y = np.array([0, 1, 0, 1])
    assert tm.auc(y, np.full(4, 0.5)) == 0.5
    # pairs (pos, neg): (0.8,0.1)=1 (0.8,0.4)=1 (0.4,0.1)=1 (0.4,0.4)=0.5 -> 3.5/4
    assert tm.auc(y, np.array([0.1, 0.8, 0.4, 0.4])) == pytest.approx(0.875)


def test_auc_matches_brute_force():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 300)
    s = rng.integers(0, 20, 300).astype(float)
    pos, neg = s[y == 1], s[y == 0]
    brute = ((pos[:, None] > neg[None, :]) + 0.5 * (pos[:, None] == neg[None, :])).mean()
    assert tm.auc(y, s) == pytest.approx(brute)


def test_average_precision_known_value():
    # ranked hits 1,0,1 -> (1/1 + 2/3) / 2
    y = np.array([1, 0, 1])
    assert tm.average_precision(y, np.array([0.9, 0.8, 0.7])) == pytest.approx((1 + 2 / 3) / 2)
    assert tm.average_precision(np.array([1, 1, 0]), np.array([3.0, 2.0, 1.0])) == 1.0


def test_top_share_stats():
    y = np.array([1, 0, 1, 0, 0, 0, 0, 0, 0, 1])
    score = np.arange(10, 0, -1, dtype=float)  # first row scores highest
    precision, recall = tm.top_share_stats(y, score, 0.2)
    assert precision == 0.5
    assert recall == pytest.approx(1 / 3)


def test_freight_errors():
    out = tm.freight_errors(np.array([100.0, 200.0]), np.array([110.0, 300.0]))
    assert out["median_abs_pct_error"] == pytest.approx(0.3)
    assert out["share_within_25pct"] == 0.5
    assert out["total_predicted_usd"] == 410.0


def test_lane_rate_shrinks_toward_prior():
    history = pd.DataFrame({
        "country": ["A"] * 10 + ["B"] * 10,
        "shipment_mode": ["Air"] * 20,
        "fulfill_via": ["Direct Drop"] * 20,
        "late": [1] * 10 + [0] * 10,
    })
    frame = pd.DataFrame({"country": ["A", "B", "C"], "shipment_mode": ["Air"] * 3,
                          "fulfill_via": ["Direct Drop"] * 3})
    rates = tm.lane_rate(history, frame, k=10)
    # lane A: (10 + 10*0.5) / 20 = 0.75; lane B: 0.25; unseen lane C falls back to the prior 0.5
    assert rates == pytest.approx([0.75, 0.25, 0.5])
    assert tm.lane_rate(history, frame, k=0)[:2] == pytest.approx([1.0, 0.0])
