"""Meaningful guards for read-only, target-independent audit diagnostics."""
import json

import numpy as np
import pandas as pd

from scripts.modeling.data_quality_audit import audit_fold, audit_inputs

NUMERIC = ["political_direction_ps", "political_nr_yes_fraction"]
CATEGORICAL = ["political_recommendation_ps", "object_domain_2"]


def inputs():
    ids = pd.Index(["a", "b", "c", "d"], name="vote_id")
    objects = pd.DataFrame({
        "vote_date": pd.to_datetime(["2010-01-01", "2011-01-01", "2012-01-01", "2013-01-01"]),
        "political_direction_ps": [1., -1., np.nan, np.nan],
        "political_nr_yes_fraction": [.1, .2, .3, .4],
        "political_recommendation_ps": ["yes", "no", "free_vote", None],
        "object_domain_2": [None, None, "1", None],
    }, index=ids)
    extra = pd.DataFrame({"chamber_share_gap": [.1, .2, .3, .4],
                          "parliamentary_initiative": [0., 1., np.nan, 0.]}, index=ids)
    corpus = pd.DataFrame({
        "vote_date": objects.vote_date,
        "title_text": ["Titre A", "Titre B", "Titre C", "Titre D"],
        "document_text": ["Titre A", "Texte commun descriptif", "Texte commun descriptif", "Texte avec \ufffd"],
        "usable_summary": [0, 1, 1, 1],
    }, index=ids)
    source = pd.DataFrame({
        "vote_key": ["1", "2", "3", "4"], "vote_date": objects.vote_date.to_numpy(),
        "dat-parl": ["01.12.2009", "01.12.2010", ".", "2012-12-01"],
        "dat-message": ["01.11.2009", "01.11.2010", ".", "2012-11-01"],
        "nrja": [100., 120., np.nan, 150.], "nrnein": [90., 70., np.nan, 40.],
        "srja": [30., 25., np.nan, 23.], "srnein": [15., 20., np.nan, 22.],
    })
    return objects, extra, corpus, source


def test_input_audit_distinguishes_structural_missingness_and_is_read_only():
    objects, extra, corpus, source = inputs()
    originals = [f.copy(deep=True) for f in (objects, extra, corpus, source)]
    result = audit_inputs(objects, NUMERIC, CATEGORICAL, extra, corpus, source)
    assert result["passed"]
    party = result["political_missingness"][0]
    assert party["true_missing"] == 1
    assert party["known_nonbinary"] == 1
    assert party["direction_missing"] == 2
    assert party["direction_structural_missing"] == 1
    assert party["direction_true_missing"] == 1
    assert result["text"]["document_equals_title"] == 1
    assert result["text"]["document_text"]["duplicates"]["n_groups"] == 1
    assert result["text"]["document_text"]["replacement_characters"] == 1
    encoded = json.dumps(result, allow_nan=False)
    assert "Texte commun descriptif" not in encoded
    assert "Texte avec" not in encoded
    assert not any("domain" in name for name in result["failures"])
    for original, current in zip(originals, (objects, extra, corpus, source), strict=True):
        pd.testing.assert_frame_equal(original, current)


def test_invalid_model_inputs_fail_but_maskable_source_issues_are_observations():
    objects, extra, corpus, source = inputs()
    objects.loc["c", "political_direction_ps"] = 0.  # free vote is not a neutral numeric zero
    extra.loc["b", "chamber_share_gap"] = 1.5
    objects.loc["d", "political_nr_yes_fraction"] = np.inf
    source.loc[0, "nrja"] = 100.5
    source.loc[1, "nrnein"] = 9999.
    source.loc[3, "dat-parl"] = "2014-01-01"
    result = audit_inputs(objects, NUMERIC, CATEGORICAL, extra, corpus, source)
    assert not result["passed"]
    assert "direction_category_determinism_ps" in result["failures"]
    assert "unit_interval_chamber_share_gap" in result["failures"]
    assert "valid_numeric_political_nr_yes_fraction" in result["failures"]
    assert result["procedure"]["counts"]["nrja"]["fractional"] == 1
    assert result["procedure"]["counts"]["nrnein"]["above_chamber_size"] == 1
    assert result["procedure"]["dates"]["parliament_not_before_vote"] == 1
    assert not any(name.startswith("procedure_source") for name in result["failures"])
    json.dumps(result, allow_nan=False)


def test_fold_correlations_are_train_only_and_cover_unknown_categories_and_pca_holes():
    train, extra, _, _ = inputs()
    validation = pd.DataFrame({
        "vote_date": pd.to_datetime(["2016-01-01", "2017-01-01"]),
        "political_direction_ps": [1., -1.],
        "political_nr_yes_fraction": [.5, np.nan],
        "political_recommendation_ps": ["yes", "not_existing"],
        "object_domain_2": ["2", None],
        "yes_share": [.1, .9],
    }, index=pd.Index(["e", "f"], name="vote_id"))
    extra_val = pd.DataFrame({"chamber_share_gap": [.9, .05],
                              "parliamentary_initiative": [0., 1.]}, index=validation.index)
    residuals = np.array([[.1, -.1, np.nan], [.2, np.nan, -.2], [.3, -.3, 0.], [.4, -.4, 0.]])
    args = (train, validation, NUMERIC, CATEGORICAL, extra, extra_val, residuals, ["1", "2", "3"], "2016-2018")
    result = audit_fold(*args)
    assert result["passed"]
    pca = result["pca_missingness"]
    assert pca["missing_cells"] == 2 and pca["cells"] == 12
    assert not pca["cold_start_assessed"]
    categorical = next(f for f in result["features"] if f["feature"] == "political_recommendation_ps")
    assert categorical["validation_unseen_levels"] == ["not_existing"]
    numeric = next(f for f in result["features"] if f["feature"] == "political_nr_yes_fraction")
    assert numeric["validation_new_missingness"]
    correlation = next(p for p in result["correlated_numeric_pairs"]
                       if {p["left"], p["right"]} == {"political_nr_yes_fraction", "chamber_share_gap"})
    assert abs(correlation["spearman"] - 1) < 1e-12
    assert correlation["paired_objects"] == 4 and correlation["low_support_below_12"]
    validation["yes_share"] = [1., 0.]
    changed = audit_fold(*args)
    assert result == changed  # Evaluation labels are not even inspected.
    extra_val["chamber_share_gap"] = [.001, .999]
    changed = audit_fold(*args)
    assert result["correlated_numeric_pairs"] == changed["correlated_numeric_pairs"]
    json.dumps(result, allow_nan=False)


def test_bad_keys_dates_shapes_and_missing_coverage_are_reported_without_filling():
    objects, extra, corpus, source = inputs()
    incomplete = corpus.drop(index="a")
    result = audit_inputs(objects, NUMERIC, CATEGORICAL, extra, incomplete, source)
    assert "corpus_object_coverage" in result["failures"]
    bad_date = corpus.copy()
    bad_date.loc["b", "vote_date"] = pd.Timestamp("2011-01-02")
    result = audit_inputs(objects, NUMERIC, CATEGORICAL, extra, bad_date, source)
    assert "corpus_object_date_alignment" in result["failures"]
    result = audit_fold(objects.iloc[:3], objects.iloc[2:], NUMERIC, CATEGORICAL,
                        extra.iloc[:3], extra.iloc[2:], np.zeros((3, 1)), ["1", "2"], "bad")
    assert "disjoint_train_validation_objects" in result["failures"]
    assert "strict_fold_chronology" in result["failures"]
    assert "pca_matrix_shape" in result["failures"]
    json.dumps(result, allow_nan=False)
