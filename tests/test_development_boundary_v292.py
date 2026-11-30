import pandas as pd
import pytest

from scripts.integration.build_modeling_dataset import prior_history
from scripts.modeling.development_boundary_v292 import bounded_read, fingerprint


def fixture(path, future_value):
    frame = pd.DataFrame({
        "vote_date": pd.to_datetime(["2022-09-25", "2022-09-25", "2023-01-01", "2024-06-09"]),
        "votes_yes": [10, 20, future_value, future_value],
        "forbidden_national_result": [1, 2, 999, 999],
    })
    frame.to_parquet(path, index=False)


def test_filtered_projection_and_future_poison_invariance(tmp_path):
    a, b = tmp_path / "a.parquet", tmp_path / "b.parquet"
    fixture(a, 1)
    fixture(b, 999999)
    x = bounded_read(a, ["vote_date", "votes_yes"])
    y = bounded_read(b, ["vote_date", "votes_yes"])
    assert list(x) == ["vote_date", "votes_yes"]
    assert len(x) == 2
    pd.testing.assert_frame_equal(x, y)
    assert fingerprint(x) == fingerprint(y)


def test_missing_required_column_fails_closed(tmp_path):
    path = tmp_path / "test.parquet"
    fixture(path, 1)
    with pytest.raises(ValueError, match="Missing required"):
        bounded_read(path, ["vote_date", "votes_no"])


def test_reader_rejects_filter_violation(tmp_path, monkeypatch):
    path = tmp_path / "test.parquet"
    fixture(path, 1)
    full = pd.read_parquet(path)
    monkeypatch.setattr(pd, "read_parquet", lambda *args, **kwargs: full)
    with pytest.raises(ValueError, match="out-of-bound"):
        bounded_read(path, ["vote_date", "votes_yes"])


def test_same_day_and_future_do_not_change_prior_history():
    dates = pd.to_datetime(["2020-01-01", "2021-01-01", "2021-01-01", "2022-01-01"])
    data = pd.DataFrame({"municipality_id": ["1"] * 4, "vote_date": dates,
                         "yes_share": [.2, .3, .4, .5]})
    original = prior_history(data)
    data.loc[1:, "yes_share"] = .99
    modified = prior_history(data)
    assert original.loc[1, "history_mean_yes"] == pytest.approx(.2)
    assert modified.loc[1, "history_mean_yes"] == pytest.approx(.2)
    assert original.loc[1, "history_n_objects"] == 1
