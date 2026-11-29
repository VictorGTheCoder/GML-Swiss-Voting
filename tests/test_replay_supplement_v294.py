import pandas as pd
import pytest

from scripts.modeling.development_boundary_v292 import OFS
from scripts.modeling.replay_supplement_v294 import exact_overlap, scoring_ballots


def test_overlap_requires_same_values_and_keys():
    a = pd.DataFrame({"id": [1, 2], "x": [0.1, 0.2]})
    exact_overlap(a, a.iloc[::-1], ["id"], ["x"])
    with pytest.raises(ValueError, match="overlap differs"):
        exact_overlap(a, a.assign(x=[0.1, 0.20001]), ["id"], ["x"])
    with pytest.raises(ValueError, match="overlap differs"):
        exact_overlap(a, a.iloc[:1], ["id"], ["x"])


def fixture():
    values = dict.fromkeys(OFS, False)
    values.update(municipality_id="1", vote_id="2", vote_key="k",
                  vote_date=pd.Timestamp("2022-09-25"), canton="VD",
                  votes_yes=10, votes_no=5)
    return pd.DataFrame([values], columns=OFS)


def test_scoring_only_projection():
    result = scoring_ballots(fixture())
    assert list(result) == ["municipality_id", "vote_id", "vote_date", "canton", "votes_yes", "votes_no"]
    assert len(result) == 1
    with pytest.raises(ValueError, match="Unexpected"):
        scoring_ballots(fixture().assign(ballots_cast=15))


def test_scoring_rejects_reserved_dates():
    with pytest.raises(ValueError, match="out-of-bound"):
        scoring_ballots(fixture().assign(vote_date=pd.Timestamp("2023-01-01")))
