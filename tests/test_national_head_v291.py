import numpy as np
import pandas as pd
import pytest

from scripts.modeling.national_head_v291 import historical_national_targets, national_heads
from scripts.modeling.regional_anchor_v8 import shift_to


def fixture():
    ballots = pd.DataFrame({"vote_id": ["a", "a", "b", "future"],
                            "municipality_id": ["1", "2", "1", "1"],
                            "vote_date": pd.to_datetime(["2010-01-01", "2010-01-01",
                                                         "2011-01-01", "2012-01-01"]),
                            "votes_yes": [1., 9., 2., 100.],
                            "votes_no": [1., 1., 8., 0.]})
    train = ballots.iloc[:3].copy()
    train["yes_share"] = train.votes_yes / (train.votes_yes + train.votes_no)
    return train, ballots


def test_weighted_targets_order_and_future_invariance():
    train, ballots = fixture()
    expected = [.2, 10 / 12]
    np.testing.assert_allclose(historical_national_targets(train, ballots, ["b", "a"], "2012-01-01"), expected)
    ballots.loc[3, "votes_yes"] = 999999
    np.testing.assert_allclose(historical_national_targets(train, ballots, ["b", "a"], "2012-01-01"), expected)


def test_same_day_training_rejected():
    train, ballots = fixture()
    with pytest.raises(ValueError, match="training dates"):
        historical_national_targets(train, ballots, ["a", "b"], "2011-01-01")


def test_unmatched_and_inconsistent_counts_rejected():
    train, ballots = fixture()
    with pytest.raises(ValueError, match="reconcile"):
        historical_national_targets(train, ballots.iloc[1:], ["a", "b"], "2012-01-01")
    ballots.loc[0, "votes_yes"] = 10
    with pytest.raises(ValueError, match="reconcile"):
        historical_national_targets(train, ballots, ["a", "b"], "2012-01-01")


def test_heads_train_only_and_weighted_reconciliation(monkeypatch):
    def fake(proto, tx, y, vx, objective):
        assert len(y) == len(tx) == 3
        return np.full((len(vx), 1), y.mean())

    monkeypatch.setattr("scripts.modeling.national_head_v291.scaled_heads", fake)
    tx = np.array([[0.], [1.], [2.]])
    target = np.array([.2, .4, .6])
    vx = np.array([[3.], [4.]])
    levels = national_heads(None, tx, target, vx)
    assert levels.shape == (2, 2)
    np.testing.assert_allclose(levels[:, 0], [.4, .4])
    p, w = np.array([.2, .4, .6]), np.array([1., 2., 3.])
    np.testing.assert_allclose(np.average(shift_to(p, w, levels[0, 1]), weights=w), levels[0, 1])


def test_heads_missing_values_imputed_from_train_only(monkeypatch):
    def fake(proto, tx, y, vx, objective):
        assert np.isnan(tx).any() and np.isnan(vx).any()
        return np.full((len(vx), 1), y.mean())

    monkeypatch.setattr("scripts.modeling.national_head_v291.scaled_heads", fake)
    tx = np.array([[0., np.nan], [2., np.nan], [np.nan, np.nan]])
    target = np.array([.2, .6, .4])
    vx = np.array([[np.nan, 500.], [1., -500.], [1., np.nan]])
    first = national_heads(None, tx, target, vx)
    assert np.isfinite(first).all()
    np.testing.assert_allclose(first[:, 1], [.4, .4, .4])
    # Adding extreme validation rows cannot change earlier predictions.
    extended = np.vstack([vx, [[1e8, 1e8], [-1e8, -1e8]]])
    np.testing.assert_allclose(national_heads(None, tx, target, extended)[:3], first)
