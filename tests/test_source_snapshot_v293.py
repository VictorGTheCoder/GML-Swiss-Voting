import pandas as pd
import pytest

from scripts.modeling.development_boundary_v292 import CUTOFF, fingerprint
from scripts.modeling.source_snapshot_v293 import validate, write_checked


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
