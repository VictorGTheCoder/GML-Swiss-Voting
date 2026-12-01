"""Train-only representations for the frozen, poll-free V24.1 data audit.

Each representation changes one declared aspect of the reference design.  The
function deliberately returns dense float64 arrays and a positional source map:
one-hot names are never parsed to recover their source variable.
"""
from __future__ import annotations

from collections import Counter
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

INSTITUTION = (
    "parliamentary_initiative",
    "chamber_share_gap",
    "nr_binary_seat_fraction",
    "sr_binary_seat_fraction",
)
VARIANTS = frozenset({
    "baseline", "native_nan", "native_nan_no_flags", "category_only",
    "rare_domains5", "native_categorical", "drop_constants",
    "native_nan_category_only",
})
MISSING = "__MISSING__"
RARE = "__RARE__"


def _json_value(value: Any) -> Any:
    """Convert estimator state to strict-JSON-compatible scalar containers."""
    if isinstance(value, dict):
        return {str(k): _json_value(v) for k, v in value.items()}
    if isinstance(value, (np.ndarray, list, tuple)):
        return [_json_value(v) for v in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def _auxiliary(value: Any, rows: int, columns: int, label: str) -> np.ndarray:
    result = np.asarray(value, dtype=np.float64)
    if result.shape != (rows, columns):
        raise ValueError(f"{label} must have shape {(rows, columns)}, got {result.shape}")
    if np.isinf(result).any():
        raise ValueError(f"{label} contains infinity")
    return result


def _objects(
    frame: pd.DataFrame, numeric: list[str], categorical: list[str], label: str,
) -> pd.DataFrame:
    if not isinstance(frame, pd.DataFrame) or len(frame) == 0:
        raise ValueError(f"{label} must be a nonempty DataFrame")
    if not frame.columns.is_unique:
        raise ValueError(f"{label} has duplicate column names")
    absent = set(numeric + categorical) - set(frame.columns)
    if absent:
        raise ValueError(f"{label} lacks declared columns: {sorted(absent)}")
    result = frame.loc[:, numeric + categorical].copy()
    for name in numeric:
        result[name] = pd.to_numeric(result[name], errors="raise").astype(np.float64)
        if np.isinf(result[name].to_numpy()).any():
            raise ValueError(f"{label}.{name} contains infinity")
    for name in categorical:
        result[name] = result[name].astype("string").fillna(MISSING).astype(object)
    return result


def build_design(
    train_objects: pd.DataFrame,
    val_objects: pd.DataFrame,
    numeric: list[str],
    categorical: list[str],
    extra_train: Any,
    extra_val: Any,
    text_train: Any,
    text_val: Any,
    variant: str,
) -> tuple[np.ndarray, np.ndarray, list[str], list[str], list[str], dict[str, Any]]:
    """Build one reproducible representation without fitting on validation.

    ``extra_*`` is four institution columns followed by their four indicators;
    ``text_*`` is sixteen frozen text coordinates followed by availability.
    The original arrays are preserved.  Source names associate indicators and
    one-hot levels with their underlying variable for grouped ablations.
    """
    if variant not in VARIANTS:
        raise ValueError(f"Unsupported representation: {variant}")
    numeric, categorical = list(numeric), list(categorical)
    declared = numeric + categorical
    if len(set(declared)) != len(declared):
        raise ValueError("Numeric and categorical feature lists must be unique and disjoint")
    if not declared:
        raise ValueError("At least one base feature is required")
    forbidden = [name for name in declared if "poll" in name.lower() or "survey" in name.lower()]
    if forbidden:
        raise ValueError(f"Poll/survey features are forbidden: {forbidden}")
    train = _objects(train_objects, numeric, categorical, "train_objects")
    val = _objects(val_objects, numeric, categorical, "val_objects")
    xt = _auxiliary(text_train, len(train), 17, "text_train")
    zt = _auxiliary(text_val, len(val), 17, "text_val")
    xe = _auxiliary(extra_train, len(train), 8, "extra_train")
    ze = _auxiliary(extra_val, len(val), 8, "extra_val")

    removed_sources: list[str] = []
    if variant in {"category_only", "native_nan_category_only"}:
        removed_sources = [name for name in numeric if name.startswith("political_direction_")]
        numeric = [name for name in numeric if name not in removed_sources]
    raw_train = train.loc[:, numeric].to_numpy(dtype=np.float64)
    raw_val = val.loc[:, numeric].to_numpy(dtype=np.float64)

    original_counts: dict[str, dict[str, int]] = {}
    validation_original_unseen: dict[str, dict[str, Any]] = {}
    rare_mapping: dict[str, list[str]] = {}
    for name in categorical:
        counts = Counter(train[name].tolist())
        original_counts[name] = dict(sorted(counts.items()))
        unknown = ~val[name].isin(counts)
        validation_original_unseen[name] = {
            "count": int(unknown.sum()),
            "values": sorted(val.loc[unknown, name].unique().tolist()),
        }
        if variant == "rare_domains5" and name.startswith("political_domain_"):
            if RARE in counts:
                raise ValueError(f"Reserved level {RARE} occurs in raw {name}")
            levels = sorted(level for level, count in counts.items() if count < 5 and level != MISSING)
            rare_mapping[name] = levels
            if levels:
                train[name] = train[name].where(~train[name].isin(levels), RARE)
                # An explicit missing marker keeps its meaning, including when
                # it first occurs at validation time.
                replace = (val[name].isin(levels) | unknown) & (val[name] != MISSING)
                val[name] = val[name].where(~replace, RARE)

    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)),
        ("scale", StandardScaler()),
    ])
    native_categories = variant == "native_categorical"
    encoder = (
        OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan, dtype=np.float64)
        if native_categories else
        OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    )
    transformer = ColumnTransformer(
        [("numeric", numeric_pipeline, numeric), ("categorical", encoder, categorical)],
        remainder="drop", sparse_threshold=0,
    )
    xbase = np.asarray(transformer.fit_transform(train), dtype=np.float64)
    zbase = np.asarray(transformer.transform(val), dtype=np.float64)
    base_names = transformer.get_feature_names_out().tolist()
    numerical_sources = list(numeric)
    imputation: dict[str, Any] = {}
    indicator_indices: list[int] = []
    if numeric:
        pipeline = transformer.named_transformers_["numeric"]
        imputer = pipeline.named_steps["imputer"]
        scaler = pipeline.named_steps["scale"]
        indicator_indices = imputer.indicator_.features_.tolist()
        numerical_sources += [numeric[index] for index in indicator_indices]
        imputation = {
            "features": numeric,
            "median": imputer.statistics_,
            "indicator_source_indices": indicator_indices,
            "all_missing_features": [numeric[i] for i in range(len(numeric)) if np.isnan(raw_train[:, i]).all()],
            "scaler_mean": scaler.mean_,
            "scaler_scale": scaler.scale_,
            "strategy": "median",
            "keep_empty_features": True,
        }
        if variant in {"native_nan", "native_nan_no_flags", "native_nan_category_only"}:
            # Keep the reference train-fitted scale so the only change is that
            # missing values reach XGBoost as NaN, rather than imputed medians.
            xbase[:, :len(numeric)] = (raw_train - scaler.mean_[:len(numeric)]) / scaler.scale_[:len(numeric)]
            zbase[:, :len(numeric)] = (raw_val - scaler.mean_[:len(numeric)]) / scaler.scale_[:len(numeric)]
            imputation["output_missing_policy"] = "native_nan"
        else:
            imputation["output_missing_policy"] = "median"

    categorical_sources: list[str] = []
    vocabulary: dict[str, list[str]] = {}
    validation_encoded_unseen: dict[str, dict[str, Any]] = {}
    if categorical:
        fitted_encoder = transformer.named_transformers_["categorical"]
        for name, levels in zip(categorical, fitted_encoder.categories_, strict=True):
            vocabulary[name] = levels.tolist()
            categorical_sources += [name] * (1 if native_categories else len(levels))
            unknown = ~val[name].isin(levels)
            validation_encoded_unseen[name] = {
                "count": int(unknown.sum()),
                "values": sorted(val.loc[unknown, name].unique().tolist()),
            }
    sources = numerical_sources + categorical_sources
    types = ["q"] * len(numerical_sources) + ["c" if native_categories else "q"] * len(categorical_sources)
    if len(base_names) != xbase.shape[1] or len(sources) != len(base_names):
        raise AssertionError("The positional source map does not match the encoded design")

    removed_columns: list[str] = []
    if variant == "native_nan_no_flags":
        keep = np.ones(xbase.shape[1], dtype=bool)
        keep[len(numeric):len(numerical_sources)] = False
        removed_columns = [name for name, retained in zip(base_names, keep, strict=True) if not retained]
        xbase, zbase = xbase[:, keep], zbase[:, keep]
        base_names = [name for name, retained in zip(base_names, keep, strict=True) if retained]
        sources = [name for name, retained in zip(sources, keep, strict=True) if retained]
        types = [name for name, retained in zip(types, keep, strict=True) if retained]

    text_names = [f"text__svd_{index:02d}" for index in range(16)] + ["text__available"]
    extra_names = [f"institution__{name}" for name in INSTITUTION] + [f"institution__missingindicator_{name}" for name in INSTITUTION]
    names = base_names + text_names + extra_names
    sources += ["text_document"] * 16 + ["text_available"] + list(INSTITUTION) * 2
    types += ["q"] * 25
    x = np.concatenate([xbase, xt, xe], axis=1)
    z = np.concatenate([zbase, zt, ze], axis=1)
    constant_columns: list[str] = []
    if variant == "drop_constants":
        first = x[0:1, :]
        constant = np.all((x == first) | (np.isnan(x) & np.isnan(first)), axis=0)
        constant_columns = [name for name, drop in zip(names, constant, strict=True) if drop]
        keep = ~constant
        x, z = x[:, keep], z[:, keep]
        names = [name for name, retained in zip(names, keep, strict=True) if retained]
        sources = [name for name, retained in zip(sources, keep, strict=True) if retained]
        types = [name for name, retained in zip(types, keep, strict=True) if retained]

    x, z = np.ascontiguousarray(x, dtype=np.float64), np.ascontiguousarray(z, dtype=np.float64)
    if np.isinf(x).any() or np.isinf(z).any():
        raise ValueError("Encoded design contains infinity")
    if len(set(names)) != len(names):
        raise ValueError("Encoded feature names collide")
    if not (x.shape[1] == z.shape[1] == len(names) == len(sources) == len(types)):
        raise AssertionError("Inconsistent output design widths")
    metadata = {
        "variant": variant,
        "n_features": len(names),
        "fit": {
            "n_objects": len(train),
            "numeric": numeric,
            "categorical": categorical,
            "imputation": imputation,
            "categorical_original_counts": original_counts,
            "categorical_vocabulary": vocabulary,
            "categorical_encoding": "ordinal_for_xgboost_categorical" if native_categories else "one_hot",
            "categorical_unknown_policy": "nan" if native_categories else "all_zero",
            "rare_domain_levels": rare_mapping,
            "rare_domain_min_frequency": 5 if variant == "rare_domains5" else None,
            "removed_source_features": removed_sources,
            "removed_indicator_columns": removed_columns,
            "removed_constant_columns": constant_columns,
            "text_columns": text_names,
            "institution_columns": extra_names,
        },
        "validation": {
            "n_objects": len(val),
            "original_unseen": validation_original_unseen,
            "encoded_unseen": validation_encoded_unseen,
        },
    }
    return x, z, names, sources, types, _json_value(metadata)
