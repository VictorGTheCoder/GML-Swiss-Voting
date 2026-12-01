"""Read-only audits of the explicit V24.1 object-level inputs.

No estimator is fitted, no value is filled, and no polling data is imported.
The functions return ordinary JSON-compatible values and never mutate inputs.
Source defects which the feature builder may already have masked are reported
separately from violations in the features actually presented to a model.
"""
from __future__ import annotations

import hashlib
import re

import numpy as np
import pandas as pd

_PARTY_CODES = {
    "yes", "no", "no_recommendation", "blank_ballot", "free_vote",
    "prefer_counterproposal", "prefer_initiative", "neutral_legacy", "not_existing",
}
_INSTITUTIONS = {"federal_council", "parliament", "national_council", "council_of_states"}
_FRACTIONS = {
    "political_nr_yes_fraction", "political_sr_yes_fraction",
    "political_national_yes_electoral_share", "political_national_no_electoral_share",
    "political_national_binary_coverage", "political_national_yes_fraction_known",
    "chamber_share_gap", "nr_binary_seat_fraction", "sr_binary_seat_fraction",
}


def _missing(series):
    """Recognize source missing tokens and the explicit categorical sentinel."""
    result = series.isna()
    if pd.api.types.is_object_dtype(series.dtype) or pd.api.types.is_string_dtype(series.dtype):
        result = result | series.astype("string").str.strip().isin(["", ".", "__MISSING__"])
    return result.fillna(True)


def _numbers(series):
    clean = series.mask(_missing(series))
    return pd.to_numeric(clean, errors="coerce").to_numpy(dtype=float, na_value=np.nan)


def _dates(series):
    return pd.to_datetime(series.mask(_missing(series)), errors="coerce", utc=True,
                          format="mixed", dayfirst=True)


def _date_summary(series):
    d = _dates(series)
    good = d.dropna()
    return {
        "n": int(len(series)), "missing": int(_missing(series).sum()),
        "unparseable": int((~_missing(series) & d.isna()).sum()),
        "n_dates": int(d.nunique()),
        "first": None if good.empty else good.min().isoformat(),
        "last": None if good.empty else good.max().isoformat(),
    }


def _check(checks, name, count, *, scope="inputs", severity="failure", details=None):
    item = {"name": name, "passed": int(count) == 0, "count": int(count),
            "scope": scope, "severity": severity}
    if details is not None:
        item["details"] = details
    checks.append(item)


def _finish(result):
    result["failures"] = [c["name"] for c in result["checks"]
                          if not c["passed"] and c["severity"] == "failure"]
    result["passed"] = not result["failures"]
    return result


def _index_tokens(frame):
    return pd.Index(frame.index.astype(str), name=frame.index.name)


def _index_check(frame, name, checks):
    tokens = _index_tokens(frame)
    bad = pd.isna(frame.index) | tokens.str.strip().isin(["", "None", "<NA>", "nan"])
    _check(checks, name + "_index_missing", int(bad.sum()))
    _check(checks, name + "_index_duplicate", int(tokens.duplicated().sum()))
    _check(checks, name + "_duplicate_columns", int(frame.columns.duplicated().sum()))
    return tokens


def _stats(series, *, numeric=False):
    missing = _missing(series)
    values = series[~missing]
    counts = values.astype(str).value_counts()
    result = {
        "n": int(len(series)), "missing": int(missing.sum()),
        "missing_rate": float(missing.mean()) if len(series) else None,
        "observed": int((~missing).sum()), "nunique": int(len(counts)),
        "all_missing": bool(missing.all()), "constant_nonmissing": bool(len(counts) <= 1),
        "rare_levels_at_most_2": int((counts <= 2).sum()),
        "rows_in_rare_levels_at_most_2": int(counts[counts <= 2].sum()),
    }
    if numeric:
        nums = _numbers(series)
        finite = nums[np.isfinite(nums)]
        result.update({
            "unparseable": int((~missing.to_numpy() & np.isnan(nums)).sum()),
            "infinite": int(np.isinf(nums).sum()),
            "minimum": float(finite.min()) if len(finite) else None,
            "median": float(np.median(finite)) if len(finite) else None,
            "maximum": float(finite.max()) if len(finite) else None,
        })
    return result


def _duplicate_texts(values, identifiers):
    groups = {}
    for identifier, value in zip(identifiers, values, strict=True):
        normalized = re.sub(r"\s+", " ", value).strip()
        if not normalized:
            continue
        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
        groups.setdefault(digest, []).append(str(identifier))
    repeated = [{"sha256": digest, "objects": ids, "n_objects": len(ids)}
                for digest, ids in groups.items() if len(ids) > 1]
    return {"groups": repeated, "n_groups": len(repeated),
            "objects_in_repeated_groups": sum(g["n_objects"] for g in repeated),
            "normalization": "whitespace only; contents are not emitted"}


def _text_audit(corpus, checks, observations):
    required = {"title_text", "document_text", "usable_summary", "vote_date"}
    absent = sorted(required - set(corpus))
    _check(checks, "corpus_required_columns", len(absent), details=absent)
    if absent or not corpus.columns.is_unique:
        return {"skipped": "Missing or duplicate corpus columns", "missing_columns": absent}
    texts = {}
    result = {"objects": int(len(corpus)), "historical_availability_certified": False}
    for field in ("title_text", "document_text"):
        s = corpus[field].astype("string").fillna("").str.strip()
        texts[field] = s
        lengths = s.str.len().to_numpy(dtype=int)
        replacement = s.str.count("\ufffd").to_numpy(dtype=int)
        nul = s.str.count("\x00").to_numpy(dtype=int)
        controls = s.str.count(r"[\x01-\x08\x0b\x0c\x0e-\x1f]").to_numpy(dtype=int)
        mojibake = s.str.contains(r"Ã|Â|â€", regex=True, na=False).to_numpy()
        result[field] = {
            "missing_values": int(corpus[field].isna().sum()),
            "empty_after_strip": int((lengths == 0).sum()),
            "shorter_than_80_characters": int((lengths < 80).sum()),
            "length": {"min": int(lengths.min()) if len(lengths) else None,
                       "p10": float(np.quantile(lengths, .1)) if len(lengths) else None,
                       "median": float(np.median(lengths)) if len(lengths) else None,
                       "p90": float(np.quantile(lengths, .9)) if len(lengths) else None,
                       "max": int(lengths.max()) if len(lengths) else None},
            "replacement_characters": int(replacement.sum()),
            "objects_with_replacement_characters": int((replacement > 0).sum()),
            "nul_characters": int(nul.sum()), "other_control_characters": int(controls.sum()),
            "objects_with_possible_mojibake": int(mojibake.sum()),
            "duplicates": _duplicate_texts(s.tolist(), corpus.index),
        }
        observations.append({"name": field + "_quality_signals", "scope": "text",
                             "empty": int((lengths == 0).sum()),
                             "possible_encoding_damage": int(((replacement + nul + controls > 0) | mojibake).sum()),
                             "note": "Signals for source review, not automatic deletion or correction."})
    availability = _numbers(corpus.usable_summary)
    invalid = ~np.isfinite(availability) | ~np.isin(availability, [0., 1.])
    _check(checks, "text_availability_binary", int(invalid.sum()))
    fallback = (texts["title_text"] == texts["document_text"]).to_numpy()
    result.update({
        "usable_summary": int((availability == 1).sum()),
        "without_usable_summary": int((availability == 0).sum()),
        "document_equals_title": int(fallback.sum()),
        "document_equals_title_with_flag_false": int((fallback & (availability == 0)).sum()),
        "document_equals_title_with_flag_true": int((fallback & (availability == 1)).sum()),
        "document_differs_from_title_with_flag_false": int((~fallback & (availability == 0)).sum()),
        "limitations": ["Equality with title is a fallback signal, not proof of source coverage.",
                        "No automatic proof of page/object matching, language, or pre-vote publication."],
    })
    observations.append({"name": "document_coverage_and_fallback", "scope": "text",
                         "usable_summary": result["usable_summary"],
                         "document_equals_title": result["document_equals_title"]})
    return result


def _procedure_audit(source, checks, observations):
    result = {"rows": int(len(source)), "counts": {}, "dates": {}}
    for field in ("vote_key", "vote_date", "dat-parl", "nrja", "nrnein", "srja", "srnein"):
        if field not in source:
            _check(checks, "procedure_source_missing_" + field, 1,
                   scope="source", severity="observation")
    if "vote_key" in source:
        _check(checks, "procedure_source_duplicate_keys", int(source.vote_key.astype(str).duplicated().sum()),
               scope="source", severity="observation")
    for chamber, seats in (("nr", 200), ("sr", 46)):
        fields = [chamber + "ja", chamber + "nein"]
        for field in fields:
            if field not in source:
                continue
            nums = _numbers(source[field])
            finite = np.isfinite(nums)
            unparseable = ~_missing(source[field]).to_numpy() & np.isnan(nums)
            fractional = finite & ~np.isclose(nums, np.rint(nums), atol=1e-9, rtol=0)
            invalid = unparseable | np.isinf(nums) | fractional | (finite & ((nums < 0) | (nums > seats)))
            result["counts"][field] = {
                "missing": int(_missing(source[field]).sum()), "unparseable": int(unparseable.sum()),
                "infinite": int(np.isinf(nums).sum()), "fractional": int(fractional.sum()),
                "negative": int((finite & (nums < 0)).sum()),
                "above_chamber_size": int((finite & (nums > seats)).sum()),
            }
            _check(checks, "procedure_source_valid_" + field, int(invalid.sum()),
                   scope="source", severity="observation")
        if set(fields).issubset(source):
            yes, no = (_numbers(source[f]) for f in fields)
            finite = np.isfinite(yes) & np.isfinite(no)
            total = yes + no
            result["counts"][chamber + "_pair"] = {
                "both_observed_finite": int(finite.sum()),
                "zero_total": int((finite & (total == 0)).sum()),
                "total_above_seats": int((finite & (total > seats)).sum()),
                "incomplete_pair": int((np.isfinite(yes) ^ np.isfinite(no)).sum()),
            }
    for field in ("vote_date", "dat-parl", "dat-message"):
        if field in source:
            result["dates"][field] = _date_summary(source[field])
    if {"vote_date", "dat-parl"}.issubset(source):
        vote, parliament = _dates(source.vote_date), _dates(source["dat-parl"])
        both = vote.notna() & parliament.notna()
        not_before = both & parliament.ge(vote)
        result["dates"]["parliament_not_before_vote"] = int(not_before.sum())
        result["dates"]["parliament_strictly_before_vote"] = int((both & parliament.lt(vote)).sum())
        _check(checks, "procedure_source_parliament_before_vote", int(not_before.sum()),
               scope="source", severity="observation")
        if "dat-message" in source:
            message = _dates(source["dat-message"])
            result["dates"]["message_after_parliament"] = int((message.notna() & parliament.notna() & message.gt(parliament)).sum())
    observations.append({"name": "procedure_source_rejections", "scope": "source",
                         "failed_source_checks": [c["name"] for c in checks
                                                  if c["scope"] == "source" and not c["passed"]],
                         "note": "Raw source issues may already be masked by feature preparation; they are not automatically invalid model inputs."})
    return result


def audit_inputs(objects, numeric, categorical, extra, corpus, procedure_source):
    """Audit the raw object table and source projections without modifying them."""
    checks, observations = [], []
    numeric, categorical = list(numeric), list(categorical)
    result = {"schema_version": 1, "checks": checks, "observations": observations,
              "summary": {"objects": int(len(objects)), "numeric_features": len(numeric),
                          "categorical_features": len(categorical), "extra_features": list(extra.columns)},
              "features": [], "political_missingness": [], "numeric_ranges": []}
    tokens = _index_check(objects, "objects", checks)
    extra_tokens = _index_check(extra, "extra", checks)
    corpus_tokens = _index_check(corpus, "corpus", checks)
    _check(checks, "disjoint_unique_feature_lists", len(numeric + categorical) - len(set(numeric + categorical)))
    absent = sorted(set(numeric + categorical + ["vote_date"]) - set(objects))
    _check(checks, "required_object_columns", len(absent), details=absent)
    _check(checks, "extra_object_coverage", len(tokens.difference(extra_tokens)))
    _check(checks, "corpus_object_coverage", len(tokens.difference(corpus_tokens)))
    if not objects.columns.is_unique or not extra.columns.is_unique or not corpus.columns.is_unique:
        result["skipped"] = "Duplicate columns prevent unambiguous audit."
        return _finish(result)
    if "vote_date" in objects:
        result["summary"]["dates"] = _date_summary(objects.vote_date)
        _check(checks, "valid_object_dates", int(_dates(objects.vote_date).isna().sum()))
    if tokens.is_unique and corpus_tokens.is_unique and "vote_date" in objects and "vote_date" in corpus:
        dates = pd.Series(_dates(corpus.vote_date).to_numpy(), index=corpus_tokens).reindex(tokens)
        expected = _dates(objects.vote_date).to_numpy()
        _check(checks, "corpus_object_date_alignment", int((dates.to_numpy() != expected).sum()))
    for name, kind in [(c, "numeric") for c in numeric] + [(c, "categorical") for c in categorical]:
        if name not in objects:
            continue
        stats = _stats(objects[name], numeric=kind == "numeric")
        result["features"].append({"feature": name, "kind": kind, **stats})
        if kind == "numeric":
            _check(checks, "valid_numeric_" + name, stats["unparseable"] + stats["infinite"])
    for frame, names, scope in ((objects, numeric, "object"), (extra, list(extra), "institution")):
        for name in names:
            if name not in frame:
                continue
            nums = _numbers(frame[name])
            if scope == "institution":
                stats = _stats(frame[name], numeric=True)
                result["features"].append({"feature": name, "kind": scope, **stats})
                _check(checks, "valid_numeric_" + name, stats["unparseable"] + stats["infinite"])
            if name in _FRACTIONS or name == "parliamentary_initiative":
                # The builder admits a small rounding tolerance for the sum of
                # published electoral masses; float32 adds representation noise.
                tolerance = 1.1e-4 if name == "political_national_binary_coverage" else 1e-6
                outside = np.isfinite(nums) & ((nums < -tolerance) | (nums > 1 + tolerance))
                result["numeric_ranges"].append({"feature": name, "range": [0., 1.],
                                                 "rounding_tolerance": tolerance,
                                                 "outside": int(outside.sum()),
                                                 "observed_finite": int(np.isfinite(nums).sum())})
                _check(checks, "unit_interval_" + name, int(outside.sum()))
                if name == "parliamentary_initiative":
                    _check(checks, "binary_parliamentary_initiative",
                           int((np.isfinite(nums) & ~np.isin(nums, [0., 1.])).sum()))
    for recommendation in [c for c in categorical if c.startswith("political_recommendation_")]:
        if recommendation not in objects:
            continue
        entity = recommendation.removeprefix("political_recommendation_")
        s = objects[recommendation].astype("string").str.strip()
        missing = _missing(objects[recommendation])
        binary = s.isin(["yes", "no"])
        structural = ~missing & ~binary
        allowed = _PARTY_CODES
        if entity in _INSTITUTIONS:
            allowed = {"yes", "no", "no_recommendation", "prefer_counterproposal"}
            if entity == "federal_council":
                allowed = allowed | {"prefer_initiative"}
        unknown = ~missing & ~s.isin(allowed)
        _check(checks, "known_recommendation_categories_" + entity, int(unknown.sum()))
        item = {"feature": recommendation, "entity": entity, "true_missing": int(missing.sum()),
                "known_binary": int(binary.sum()), "known_nonbinary": int(structural.sum()),
                "not_existing": int(s.eq("not_existing").fillna(False).sum()),
                "categories": {str(k): int(v) for k, v in s[~missing].value_counts().items()}}
        direction = "political_direction_" + entity
        if direction in objects:
            actual = _numbers(objects[direction])
            expected = s.map({"yes": 1., "no": -1.}).to_numpy(dtype=float, na_value=np.nan)
            equal = np.isclose(actual, expected, rtol=0, atol=0, equal_nan=True)
            item.update({"direction_feature": direction, "direction_missing": int(np.isnan(actual).sum()),
                         "direction_structural_missing": int((np.isnan(actual) & structural.to_numpy()).sum()),
                         "direction_true_missing": int((np.isnan(actual) & missing.to_numpy()).sum()),
                         "direction_mismatches": int((~equal).sum())})
            _check(checks, "direction_category_determinism_" + entity, int((~equal).sum()))
        result["political_missingness"].append(item)
    for c in categorical:
        if c in objects and "domain" in c:
            observations.append({"name": "domain_missingness", "feature": c,
                                 "missing": int(_missing(objects[c]).sum()),
                                 "note": "An unassigned additional domain is not automatically an error."})
    selected_corpus = corpus
    if corpus_tokens.is_unique:
        selected_corpus = corpus.copy(deep=False)
        selected_corpus = selected_corpus.set_axis(corpus_tokens).reindex(tokens.intersection(corpus_tokens))
    result["text"] = _text_audit(selected_corpus, checks, observations)
    result["procedure"] = _procedure_audit(procedure_source, checks, observations)
    return _finish(result)


def audit_fold(train_objects, val_objects, numeric, categorical, extra_train, extra_val,
               residuals, municipality_ids, window_name):
    """Describe one chronological fold; correlations use training objects only."""
    checks = []
    result = {"schema_version": 1, "window": str(window_name), "checks": checks,
              "train_objects": int(len(train_objects)), "val_objects": int(len(val_objects)),
              "features": [], "correlated_numeric_pairs": [],
              "correlation_rule": "Pairwise complete training objects; absolute Spearman >= 0.95; at least three observations; support < 12 is marked.",
              "observations": []}
    train_ids = _index_check(train_objects, "train_objects", checks)
    val_ids = _index_check(val_objects, "validation_objects", checks)
    extra_train_ids = _index_check(extra_train, "extra_train", checks)
    extra_val_ids = _index_check(extra_val, "extra_validation", checks)
    _check(checks, "extra_training_coverage", len(train_ids.difference(extra_train_ids)))
    _check(checks, "extra_validation_coverage", len(val_ids.difference(extra_val_ids)))
    _check(checks, "disjoint_train_validation_objects", len(train_ids.intersection(val_ids)))
    if "vote_date" in train_objects and "vote_date" in val_objects:
        a, b = _dates(train_objects.vote_date), _dates(val_objects.vote_date)
        result["train_dates"], result["validation_dates"] = _date_summary(train_objects.vote_date), _date_summary(val_objects.vote_date)
        _check(checks, "valid_fold_dates", int(a.isna().sum() + b.isna().sum()))
        chronological = len(a) > 0 and len(b) > 0 and a.notna().all() and b.notna().all() and a.max() < b.min()
        _check(checks, "strict_fold_chronology", int(not chronological))
    else:
        _check(checks, "fold_date_columns", 1)
    if (not all(f.columns.is_unique for f in (train_objects, val_objects, extra_train, extra_val))
            or not all(i.is_unique for i in (train_ids, val_ids, extra_train_ids, extra_val_ids))):
        _check(checks, "unambiguous_fold_columns_and_indices", 1)
        return _finish(result)
    pairs = ([(c, "numeric", train_objects, val_objects) for c in numeric]
             + [(c, "categorical", train_objects, val_objects) for c in categorical]
             + [(c, "institution", extra_train, extra_val) for c in extra_train.columns])
    numeric_series = {}
    for name, kind, tr, ev in pairs:
        if name not in tr or name not in ev:
            _check(checks, "fold_feature_present_" + name, 1)
            continue
        train_stats, val_stats = _stats(tr[name], numeric=kind != "categorical"), _stats(ev[name], numeric=kind != "categorical")
        tr_values = set(tr.loc[~_missing(tr[name]), name].astype(str))
        val_present = ev.loc[~_missing(ev[name]), name].astype(str)
        unseen_mask = ~val_present.isin(tr_values)
        item = {"feature": name, "kind": kind, "train": train_stats, "validation": val_stats,
                "validation_new_missingness": bool(train_stats["missing"] == 0 and val_stats["missing"] > 0),
                "validation_unseen_levels": sorted(set(val_present[unseen_mask])),
                "validation_rows_with_unseen_levels": int(unseen_mask.sum()),
                "unseen_interpretation": "encoder categories" if kind == "categorical" else "exact numeric values; not an encoder error"}
        result["features"].append(item)
        if kind != "categorical":
            series = pd.Series(_numbers(tr[name]), index=_index_tokens(tr))
            series = series.reindex(train_ids)
            key = name if name not in numeric_series else "extra:" + name
            numeric_series[key] = series
    names = list(numeric_series)
    for i, left in enumerate(names):
        a = numeric_series[left].to_numpy()
        for right in names[i + 1:]:
            b = numeric_series[right].to_numpy()
            known = np.isfinite(a) & np.isfinite(b)
            if known.sum() < 3 or np.unique(a[known]).size < 2 or np.unique(b[known]).size < 2:
                continue
            ar, br = pd.Series(a[known]).rank(), pd.Series(b[known]).rank()
            rho = float(ar.corr(br))
            if np.isfinite(rho) and abs(rho) >= .95 - 1e-12:
                result["correlated_numeric_pairs"].append({"left": left, "right": right,
                                                          "spearman": rho, "paired_objects": int(known.sum()),
                                                          "low_support_below_12": bool(known.sum() < 12)})
    try:
        matrix = np.asarray(residuals, dtype=float)
    except (TypeError, ValueError):
        _check(checks, "numeric_pca_residual_matrix", 1)
        result["pca_missingness"] = {"skipped": "Residuals cannot be interpreted as numeric values."}
        return _finish(result)
    munis = [str(m) for m in municipality_ids]
    shape_ok = matrix.ndim == 2 and matrix.shape == (len(train_objects), len(munis))
    _check(checks, "pca_matrix_shape", int(not shape_ok),
           details={"actual": list(matrix.shape), "expected": [len(train_objects), len(munis)]})
    _check(checks, "pca_municipality_ids_unique", len(munis) - len(set(munis)))
    if shape_ok:
        missing = np.isnan(matrix)
        per_object, per_muni = missing.sum(axis=1), missing.sum(axis=0)
        _check(checks, "pca_residuals_finite_or_missing", int(np.isinf(matrix).sum()))
        _check(checks, "pca_object_has_observed_communes", int((per_object == matrix.shape[1]).sum()))
        result["pca_missingness"] = {
            "cells": int(matrix.size), "missing_cells": int(missing.sum()),
            "missing_rate": float(missing.mean()) if matrix.size else None,
            "municipalities": len(munis), "objects_with_missing": int((per_object > 0).sum()),
            "municipalities_with_missing": int((per_muni > 0).sum()),
            "all_missing_municipalities": int((per_muni == matrix.shape[0]).sum()),
            "by_object": [{"vote_id": str(v), "missing_cells": int(n),
                           "observed_communes": len(munis) - int(n)}
                          for v, n in zip(train_ids, per_object, strict=True)],
            "by_municipality": [{"municipality_id": m, "missing_objects": int(n),
                                 "observed_objects": len(train_objects) - int(n)}
                                for m, n in zip(munis, per_muni, strict=True)],
            "current_completion_policy": "Missing training residuals become zero in metric_basis.",
            "cold_start_assessed": False,
            "geography_scope": "Identifier coverage only; municipality mergers and historical boundaries are not certified.",
        }
    return _finish(result)
