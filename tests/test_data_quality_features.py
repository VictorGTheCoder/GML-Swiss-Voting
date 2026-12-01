"""Representation and leakage invariants; no model-performance assertions."""
import json

import numpy as np
import pandas as pd
import pytest
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from scripts.modeling.data_quality_features import INSTITUTION, VARIANTS, build_design


@pytest.fixture
def inputs():
    train = pd.DataFrame({
        "political_direction_ps": [1.0, -1.0, np.nan, 1.0, -1.0, 1.0, np.nan],
        "support": [0.2, 0.7, 0.9, np.nan, 0.5, 0.4, 0.6],
        "all_missing": [np.nan] * 7,
        "political_recommendation_ps": ["yes", "no", "not_existing", "yes", "no", "yes", "__MISSING__"],
        "political_domain_d1e2": ["common"] * 5 + ["rare", "__MISSING__"],
        "political_domain_d2e2": ["only"] * 7,
        "feature_a": ["b_c", "d", "b_c", "d", "b_c", "d", "b_c"],
        "feature_a_b": ["c", "x", "c", "x", "c", "x", "c"],
    })
    val = train.iloc[:3].copy()
    val["political_direction_ps"] = [np.nan, -1.0, 1.0]
    val["support"] = [100.0, np.nan, 0.5]
    val["political_recommendation_ps"] = ["free_vote", "no", "yes"]
    val["political_domain_d1e2"] = ["new", "__MISSING__", "common"]
    val["political_domain_d2e2"] = ["new", "only", "only"]
    # The deliberately ambiguous raw-name/level pair tests positional mapping.
    numeric = ["political_direction_ps", "support", "all_missing"]
    categorical = ["political_recommendation_ps", "political_domain_d1e2", "political_domain_d2e2", "feature_a", "feature_a_b"]
    xe = np.zeros((7, 8))
    ze = np.zeros((3, 8))
    xe[:, 1] = np.nan
    ze[:, 1] = np.nan
    xe[:, 5] = 1
    ze[:, 5] = 1
    xt = np.arange(7 * 17, dtype=float).reshape(7, 17) / 100
    zt = np.arange(3 * 17, dtype=float).reshape(3, 17) / 100
    # These category names otherwise produce duplicate standard sklearn names.
    train["feature_a_b"] = "distinct"
    val["feature_a_b"] = "distinct"
    return train, val, numeric, categorical, xe, ze, xt, zt


def test_baseline_matches_reference_column_transformer_exactly(inputs):
    a, b, numeric, categorical, xe, ze, xt, zt = inputs
    prep = ColumnTransformer([
        ("numeric", Pipeline([
            ("imputer", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)),
            ("scale", StandardScaler()),
        ]), numeric),
        ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical),
    ], remainder="drop", sparse_threshold=0)
    expected_x = np.column_stack([prep.fit_transform(a), xt, xe])
    expected_z = np.column_stack([prep.transform(b), zt, ze])
    x, z, names, sources, types, meta = build_design(*inputs, "baseline")
    np.testing.assert_allclose(x, expected_x, rtol=0, atol=0, equal_nan=True)
    np.testing.assert_allclose(z, expected_z, rtol=0, atol=0, equal_nan=True)
    assert names[:-25] == prep.get_feature_names_out().tolist()
    assert sources[-8:] == list(INSTITUTION) * 2
    assert sources[-25:-8] == ["text_document"] * 16 + ["text_available"]
    assert types == ["q"] * x.shape[1]
    assert x.dtype == z.dtype == np.float64
    json.dumps(meta, allow_nan=False)


@pytest.mark.parametrize("variant", sorted(VARIANTS))
def test_validation_values_never_change_fitted_state(inputs, variant):
    original = build_design(*inputs, variant)
    changed = list(inputs)
    changed[1] = inputs[1].copy()
    changed[1]["support"] = [-1e9, 5e8, np.nan]
    changed[1]["political_domain_d1e2"] = ["unexpected"] * 3
    changed[5] = np.full_like(inputs[5], 111.0)
    changed[7] = np.full_like(inputs[7], 222.0)
    result = build_design(*changed, variant)
    np.testing.assert_allclose(original[0], result[0], rtol=0, atol=0, equal_nan=True)
    assert original[2:5] == result[2:5]
    assert original[5]["fit"] == result[5]["fit"]
    json.dumps(result[5], allow_nan=False)


def test_native_nan_keeps_reference_scale_and_meaning(inputs):
    base = build_design(*inputs, "baseline")
    native = build_design(*inputs, "native_nan")
    n = len(inputs[2])
    np.testing.assert_array_equal(np.isnan(native[0][:, :n]), inputs[0][inputs[2]].isna().to_numpy())
    np.testing.assert_array_equal(np.isnan(native[1][:, :n]), inputs[1][inputs[2]].isna().to_numpy())
    mask = np.isfinite(native[0][:, :n])
    np.testing.assert_array_equal(native[0][:, :n][mask], base[0][:, :n][mask])
    np.testing.assert_allclose(native[0][:, n:], base[0][:, n:], rtol=0, atol=0, equal_nan=True)
    without_flags = build_design(*inputs, "native_nan_no_flags")
    assert not any(name.startswith("numeric__missingindicator_") for name in without_flags[2])
    assert without_flags[3][-8:] == list(INSTITUTION) * 2
    assert native[0].shape[1] - without_flags[0].shape[1] == 3
    np.testing.assert_array_equal(without_flags[0][:, -4:], inputs[4][:, -4:])


@pytest.mark.parametrize("variant", ["category_only", "native_nan_category_only"])
def test_category_only_removes_directions_and_their_indicators(inputs, variant):
    result = build_design(*inputs, variant)
    assert "political_direction_ps" not in result[3]
    assert "political_recommendation_ps" in result[3]
    assert result[5]["fit"]["numeric"] == ["support", "all_missing"]
    assert result[5]["fit"]["removed_source_features"] == ["political_direction_ps"]


def test_rare_domains_do_not_merge_political_states_or_missing(inputs):
    x, z, names, sources, types, meta = build_design(*inputs, "rare_domains5")
    vocab = meta["fit"]["categorical_vocabulary"]
    assert set(vocab["political_domain_d1e2"]) == {"common", "__RARE__", "__MISSING__"}
    assert set(vocab["political_recommendation_ps"]) == {"yes", "no", "not_existing", "__MISSING__"}
    rare = names.index("categorical__political_domain_d1e2___RARE__")
    missing = names.index("categorical__political_domain_d1e2___MISSING__")
    assert z[0, rare] == 1
    assert z[1, missing] == 1 and z[1, rare] == 0
    # No rare group existed in d2e2: its unknown remains all-zero.
    columns = [i for i, source in enumerate(sources) if source == "political_domain_d2e2"]
    assert z[0, columns].sum() == 0
    assert meta["validation"]["encoded_unseen"]["political_domain_d2e2"]["count"] == 1


def test_missing_first_seen_in_validation_is_never_turned_into_rare(inputs):
    changed = list(inputs)
    changed[0] = inputs[0].copy()
    changed[0]["political_domain_d1e2"] = ["common"] * 6 + ["rare"]
    result = build_design(*changed, "rare_domains5")
    columns = [i for i, source in enumerate(result[3]) if source == "political_domain_d1e2"]
    assert result[1][1, columns].sum() == 0  # unknown missing, not rare
    assert result[5]["validation"]["encoded_unseen"]["political_domain_d1e2"]["values"] == ["__MISSING__"]


def test_native_categorical_unknowns_are_nan_and_categories_are_declared(inputs):
    x, z, names, sources, types, meta = build_design(*inputs, "native_categorical")
    for category in inputs[3]:
        positions = [i for i, source in enumerate(sources) if source == category]
        assert len(positions) == 1
        assert types[positions[0]] == "c"
    idx = sources.index("political_recommendation_ps")
    assert np.isnan(z[0, idx])
    assert np.isfinite(x[:, idx]).all()  # Missing/inexistence are separate known states.
    assert "free_vote" not in meta["fit"]["categorical_vocabulary"]["political_recommendation_ps"]
    assert all(type_ == "q" for type_ in types[-25:])


def test_constant_filter_uses_only_training_and_counts_all_nan_as_constant(inputs):
    base = build_design(*inputs, "baseline")
    result = build_design(*inputs, "drop_constants")
    removed = result[5]["fit"]["removed_constant_columns"]
    assert "institution__chamber_share_gap" in removed
    assert "numeric__all_missing" in removed
    assert "numeric__missingindicator_all_missing" in removed
    keep = [i for i, name in enumerate(base[2]) if name not in removed]
    np.testing.assert_allclose(result[0], base[0][:, keep], rtol=0, atol=0, equal_nan=True)
    np.testing.assert_allclose(result[1], base[1][:, keep], rtol=0, atol=0, equal_nan=True)


def test_source_mapping_does_not_parse_ambiguous_underscores(inputs):
    result = build_design(*inputs, "baseline")
    first = result[2].index("categorical__feature_a_b_c")
    second = result[2].index("categorical__feature_a_b_distinct")
    assert result[3][first] == "feature_a"
    assert result[3][second] == "feature_a_b"
    for name, source in zip(result[2], result[3], strict=True):
        if name.startswith("numeric__missingindicator_"):
            assert source in inputs[2]


def test_guards_reject_poll_columns_infinity_and_misalignment(inputs):
    changed = list(inputs)
    changed[2] = inputs[2] + ["poll_latest"]
    with pytest.raises(ValueError, match="Poll/survey"):
        build_design(*changed, "baseline")
    changed = list(inputs)
    changed[0] = inputs[0].copy()
    changed[0].loc[0, "support"] = np.inf
    with pytest.raises(ValueError, match="infinity"):
        build_design(*changed, "baseline")
    changed = list(inputs)
    changed[4] = np.zeros((6, 8))
    with pytest.raises(ValueError, match="shape"):
        build_design(*changed, "baseline")


def test_inputs_are_not_modified(inputs):
    originals = [value.copy(deep=True) if isinstance(value, pd.DataFrame) else value.copy() for value in inputs]
    for variant in VARIANTS:
        build_design(*inputs, variant)
    for original, current in zip(originals, inputs, strict=True):
        if isinstance(original, pd.DataFrame):
            pd.testing.assert_frame_equal(original, current)
        elif isinstance(original, np.ndarray):
            np.testing.assert_array_equal(original, current)
        else:
            assert original == current
