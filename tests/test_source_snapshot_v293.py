import pandas as pd
import pytest

from scripts.modeling.development_boundary_v292 import CUTOFF, fingerprint
from scripts.modeling.source_snapshot_v293 import compare_prepared, validate, write_checked


def source():
    frame = pd.DataFrame({"vote_date": pd.to_datetime(["2022-09-25"]), "votes_yes": [10]})
    expected = {"columns": list(frame.columns), "rows": len(frame),
                "projection_sha256": fingerprint(frame)}
    return frame, expected


def test_snapshot_physical_readback(tmp_path):
    frame, expected = source()
    path = tmp_path / "isolated.parquet"
    sha = write_checked(frame, path, expected, ("vote_date", CUTOFF))
    assert len(sha) == 64
    pd.testing.assert_frame_equal(pd.read_parquet(path), frame)


def test_future_rows_rejected_before_write(tmp_path):
    frame, expected = source()
    frame.loc[0, "vote_date"] = pd.Timestamp("2023-01-01")
    expected["projection_sha256"] = fingerprint(frame)
    path = tmp_path / "isolated.parquet"
    with pytest.raises(ValueError, match="Out-of-bound"):
        write_checked(frame, path, expected, ("vote_date", CUTOFF))
    assert not path.exists()


def test_extra_columns_rejected_on_validation():
    frame, expected = source()
    with pytest.raises(ValueError, match="schema"):
        validate(frame.assign(forbidden=1), expected, ("vote_date", CUTOFF))

def test_logical_comparison_ignores_compression_not_values(tmp_path):
    frame = pd.DataFrame({"value": [1.0, float("nan"), 2.0], "name": ["a", "b", "c"]})
    left, right = tmp_path / "left.parquet", tmp_path / "right.parquet"
    frame.to_parquet(left, compression="snappy", index=False)
    frame.to_parquet(right, compression="gzip", index=False)
    assert compare_prepared(left, right)["equal"]
    frame.loc[0, "value"] += 1e-12
    frame.to_parquet(right, index=False)
    result = compare_prepared(left, right)
    assert not result["equal"]
    assert result["different_columns"] == ["value"]


def test_logical_comparison_rejects_row_order_and_schema(tmp_path):
    frame = pd.DataFrame({"value": [1, 2]})
    left, right = tmp_path / "left.parquet", tmp_path / "right.parquet"
    frame.to_parquet(left, index=False)
    frame.iloc[::-1].to_parquet(right, index=False)
    assert not compare_prepared(left, right)["equal"]
    frame.rename(columns={"value": "other"}).to_parquet(right, index=False)
    assert not compare_prepared(left, right)["schema_equal"]
