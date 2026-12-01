"""Tests for scoring/ablation risks; the frozen replay is the integration gate."""
import subprocess
import sys

import numpy as np
import pandas as pd

from scripts.modeling.data_quality_experiment import (
    ablation_design,
    bootstrap_interval,
    object_metrics,
    source_block,
)


def test_runner_import_does_not_require_optional_booster():
    subprocess.run(
        [sys.executable, "-c", "import sys; sys.modules['xgboost'] = None; import scripts.modeling.data_quality_experiment"],
        check=True, capture_output=True, text=True,
    )


def test_macro_object_score_does_not_overweight_large_objects():
    evaluation = pd.DataFrame({
        "vote_id": ["a", "a", "a", "b"],
        "vote_date": pd.to_datetime(["2020-01-01"] * 4),
        "yes_share": [0.5] * 4,
        "object_domain_1": ["domain"] * 4,
    })
    result = object_metrics(evaluation, np.array([0.6, 0.6, 0.6, 0.8]), "test", "fold")
    assert np.isclose(result.mae_pp.mean(), 20)
    assert np.isclose(result.centered_mae_pp.mean(), 0)


def test_paired_cluster_bootstrap_keeps_identical_improvement_exact():
    base = pd.DataFrame({
        "vote_id": ["a", "b", "c", "d", "e"],
        "vote_date": ["2016-01-01", "2016-01-01", "2016-02-01", "2021-01-01", "2021-02-01"],
        "fold": ["early"] * 3 + ["late"] * 2,
        "mae_pp": [5.0, 7.0, 6.0, 8.0, 9.0], "variant": "baseline",
    })
    candidate = base.assign(variant="candidate", mae_pp=base.mae_pp - 0.75)
    low, high = bootstrap_interval(pd.concat([base, candidate]), "candidate", repeats=200)
    assert low == high == 0.75


def test_ablation_removes_all_encodings_of_source_group():
    sources = ["political_direction_ps", "political_recommendation_ps", "text_document",
               "parliamentary_initiative", "parliamentary_initiative", "object_legal_form"]
    design = (np.zeros((3, 6)), np.zeros((2, 6)), [f"f{i}" for i in range(6)], sources, ["q"] * 6, {})
    no_party = ablation_design(design, "no_parties")
    assert no_party[0].shape[1] == 4
    assert not any(source_block(s) == "parties" for s in no_party[3])
    no_extra = ablation_design(design, "no_extra")
    assert no_extra[0].shape[1] == 4
    assert "parliamentary_initiative" not in no_extra[3]
