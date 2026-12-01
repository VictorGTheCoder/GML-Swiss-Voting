"""Reproducible input audit and controlled V24.1 experiments without polls.

The reference must match the frozen structural predictions row by row.
No poll input, postprocessing, 2023+ target, or hyperparameter tuning is used.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
from pathlib import Path
from time import monotonic

import numpy as np
import pandas as pd
import sklearn
from threadpoolctl import threadpool_limits

from scripts.common.config import ROOT
from scripts.modeling.audit_xgboost_capacity import prepare_fold, reconstruct
from scripts.modeling.data_quality_audit import audit_fold, audit_inputs
from scripts.modeling.data_quality_features import build_design
from scripts.modeling.development_boundary_v292 import compare_control, fingerprint
from scripts.modeling.enrichment_experiment_v3 import baseline_features
from scripts.modeling.local_profiles_v7 import historical_matrix, metric_basis
from scripts.modeling.object_profile_v2 import ObjectProfileRegressor
from scripts.modeling.procedure_v113 import INSTITUTION, RAW, SOURCE, encode_extra, match_procedure
from scripts.modeling.remaining_priorities_v9 import text_features
from scripts.modeling.semantic_training_v5 import PLAN
from scripts.modeling.temporal_drift_v6 import recency_weights

KEYS = ["vote_id", "municipality_id", "vote_date"]
OUR_PLAN = ROOT / "experiments/data_quality_20261201/plan.json"
PARTIES = {"plr", "pdc", "ps", "udc", "pev", "verts", "pvl", "pbd", "centre"}
INSTITUTIONS = {"federal_council", "parliament", "national_council", "council_of_states"}


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def source_block(source):
    if source.startswith("text"):
        return "text"
    for prefix in ("political_direction_", "political_recommendation_"):
        if source.startswith(prefix):
            suffix = source[len(prefix):]
            if suffix in PARTIES:
                return "parties"
            if suffix in INSTITUTIONS:
                return "institutions"
    if source in INSTITUTION or source in {"political_nr_yes_fraction", "political_sr_yes_fraction"}:
        return "institutions"
    if source.startswith("political_national_"):
        return "national_support"
    if source.startswith(("object_domain_", "political_domain_")):
        return "domains"
    if source == "object_legal_form":
        return "legal_form"
    return "other"


def ablation_design(design, variant):
    x, z, names, sources, types, meta = design
    if variant == "no_extra":
        keep = np.array([s not in INSTITUTION for s in sources])
    else:
        excluded = variant.removeprefix("no_")
        keep = np.array([source_block(s) != excluded for s in sources])
    if keep.all() or not keep.any():
        raise ValueError(f"Empty or ineffective ablation: {variant}")
    return (x[:, keep], z[:, keep], list(np.array(names)[keep]),
            list(np.array(sources)[keep]), list(np.array(types)[keep]),
            {**meta, "ablation": variant, "removed_columns": list(np.array(names)[~keep])})


def fit_heads(proto, x, targets, query, types):
    mean = targets.mean(axis=0)
    scale = targets.std(axis=0)
    models, predictions = [], []
    if not np.isfinite(targets).all() or np.isinf(x).any() or np.isinf(query).any():
        raise ValueError("Invalid model inputs")
    for i, target in enumerate(targets.T):
        if scale[i] <= 1e-10:
            models.append(None)
            predictions.append(np.full(len(query), mean[i]))
            continue
        model = proto._make_regressor()
        options = {"objective": "reg:squarederror", "base_score": 0.0}
        if "c" in types:
            options.update(enable_categorical=True, feature_types=types)
        model.set_params(**options)
        model.fit(x, (target - mean[i]) / scale[i])
        models.append(model)
        predictions.append(mean[i] + scale[i] * model.predict(query))
    return np.column_stack(predictions), models, mean, scale


def predict_heads(models, mean, scale, x):
    return np.column_stack([np.full(len(x), mean[i]) if m is None else
                            mean[i] + scale[i] * m.predict(x)
                            for i, m in enumerate(models)])


def object_metrics(evaluation, prediction, variant, window):
    if len(evaluation) != len(prediction) or not np.isfinite(prediction).all():
        raise ValueError("Invalid prediction population")
    frame = evaluation[["vote_id", "vote_date", "yes_share", "object_domain_1"]].copy()
    frame["error"] = (prediction - frame.yes_share) * 100
    frame["absolute_error"] = frame.error.abs()
    frame["centered_absolute_error"] = (frame.error - frame.groupby("vote_id").error.transform("mean")).abs()
    rows = frame.groupby("vote_id", sort=True).agg(
        vote_date=("vote_date", "first"), domain=("object_domain_1", "first"),
        mae_pp=("absolute_error", "mean"), centered_mae_pp=("centered_absolute_error", "mean"),
        mean_error_pp=("error", "mean"), municipalities=("error", "size"),
    ).reset_index()
    rows["mean_abs_bias_pp"] = rows.mean_error_pp.abs()
    rows["variant"] = variant
    rows["fold"] = window
    rows["vote_date"] = rows.vote_date.dt.strftime("%Y-%m-%d")
    return rows


def bootstrap_interval(detail, variant, repeats=10000, seed=20261201):
    """Paired cluster bootstrap, preserving object weighting and fold strata."""
    a = detail[detail.variant.eq("baseline")].set_index("vote_id")
    b = detail[detail.variant.eq(variant)].set_index("vote_id").reindex(a.index)
    if b.mae_pp.isna().any():
        raise ValueError("Missing paired score")
    differences = a[["fold", "vote_date"]].assign(gain=a.mae_pp - b.mae_pp)
    rng = np.random.default_rng(seed)
    numerator = np.zeros(repeats)
    denominator = np.zeros(repeats)
    for _, group in differences.groupby("fold", sort=True):
        cluster = group.groupby("vote_date").gain.agg(["sum", "size"])
        draws = rng.integers(0, len(cluster), size=(repeats, len(cluster)))
        numerator += cluster["sum"].to_numpy()[draws].sum(axis=1)
        denominator += cluster["size"].to_numpy()[draws].sum(axis=1)
    return np.quantile(numerator / denominator, [0.025, 0.975]).tolist()


def importances(models, names, sources, window, variant):
    rows = []
    for head, model in enumerate(models):
        scores = {} if model is None else {
            key: model.get_booster().get_score(importance_type=key)
            for key in ("weight", "total_gain", "total_cover")
        }
        total_gain = sum(scores.get("total_gain", {}).values())
        for j, (name, source) in enumerate(zip(names, sources, strict=True)):
            values = {key: float(scores.get(key, {}).get(f"f{j}", 0.0)) for key in ("weight", "total_gain", "total_cover")}
            rows.append({"fold": window, "variant": variant, "head": "mean" if head == 0 else f"pca{head}",
                         "index": j, "encoded_feature": name, "source_feature": source,
                         "block": source_block(source), **values,
                         "gain_share_within_head": values["total_gain"] / total_gain if total_gain else 0.0})
    return rows


def grouped_permutation(models, mean, scale, query, sources, basis, fold, evaluation, reference, repeats):
    rng = np.random.default_rng(20261201)
    result = []
    for block in sorted({source_block(s) for s in sources}):
        columns = np.flatnonzero([source_block(s) == block for s in sources])
        for rep in range(repeats):
            changed = query.copy()
            order = rng.permutation(len(query))
            changed[:, columns] = query[np.ix_(order, columns)]
            heads = predict_heads(models, mean, scale, changed)
            p = reconstruct(heads, basis, fold["val_idx"], fold["val_muni"])
            metrics = object_metrics(evaluation, p, "permutation", "unused")
            result.append({"block": block, "repeat": rep,
                           "mae_increase_pp": float(metrics.mae_pp.mean() - reference)})
    return result


def run(args):
    import xgboost

    output = args.output
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Preserve previous experiment outputs")
    output.mkdir(parents=True, exist_ok=True)
    protocol = json.loads(OUR_PLAN.read_text())
    plan = json.loads(PLAN.read_text())
    variants = protocol["representation_variants"] + protocol["ablation_variants"]
    if args.variants:
        if any(v not in variants for v in args.variants) or args.variants[0] != "baseline":
            raise ValueError("Run baseline first and only declared variants")
        variants = args.variants
    write_json(output / "plan.json", {**protocol, "executed_variants": variants,
                                      "estimator_seed": args.seed, "windows": plan["validation_windows"]})
    manifest = json.loads((args.base / "data_manifest.json").read_text())
    pin = json.loads((ROOT / "reports/experiments/v29_campaign/V29.2-results.json").read_text())
    if manifest["sources"] != pin["source_projections"]:
        raise ValueError("Prepared source projections differ from pinned V29.2")
    numeric, categorical = baseline_features(manifest)
    if len(numeric) != 19 or len(categorical) != 23 or any("poll" in c.lower() or "survey" in c.lower() for c in numeric + categorical + list(INSTITUTION)):
        raise ValueError("Unexpected predictor allowlist")
    control_path = args.control / "predictions.parquet"
    if sha(control_path) != protocol["reference_control_prediction_sha256"]:
        raise ValueError("Frozen structural control changed")
    # Load only structural predictions/labels/keys; anchored prediction columns are excluded.
    control = pd.read_parquet(control_path, columns=KEYS + ["yes_share", "reference_weight", "structural"])
    for col in ("vote_id", "municipality_id"):
        control[col] = control[col].astype(str)
    control.vote_date = pd.to_datetime(control.vote_date)
    control = control.set_index(KEYS, verify_integrity=True).sort_index()
    population = pd.read_parquet(args.base / "dataset.parquet", columns=KEYS + ["yes_share", "statpop_pop_total", "statpop_share_foreign", "statpop_share_0_19"],
                                 filters=[("vote_date", "<", pd.Timestamp("2023-01-01"))])
    controls = compare_control(population, control)
    del population
    data = pd.read_parquet(args.base / "dataset.parquet", columns=list(dict.fromkeys(KEYS + ["yes_share", "vote_key"] + numeric + categorical)),
                           filters=[("vote_date", ">=", pd.Timestamp(plan["training_start"])),
                                    ("vote_date", "<", pd.Timestamp("2023-01-01"))])
    for col in ("vote_id", "municipality_id"):
        data[col] = data[col].astype(str)
    data.vote_date = pd.to_datetime(data.vote_date)
    if data.duplicated(KEYS).any() or data.vote_id.nunique() != 306 or data.vote_date.ge("2023-01-01").any():
        raise ValueError("Invalid development population")
    if not data.yes_share.between(0, 1).all():
        raise ValueError("Invalid scoring/training labels")
    corpus_meta = json.loads((args.text / "manifest.json").read_text())
    corpus_path = args.text / "text_corpus.parquet"
    if sha(corpus_path) != corpus_meta["text_corpus_sha256"] or sha(corpus_path) != protocol["frozen_text_corpus_sha256"] or corpus_meta["status"] != "complete":
        raise ValueError("Frozen text snapshot changed")
    corpus = pd.read_parquet(corpus_path).set_index("vote_id", verify_integrity=True)
    corpus.index = corpus.index.astype(str)
    corpus.vote_date = pd.to_datetime(corpus.vote_date)
    if len(corpus) != 306 or corpus.vote_date.ge("2023-01-01").any():
        raise ValueError("Invalid text population")
    source = pd.read_parquet(SOURCE, columns=RAW, filters=[("vote_date", "<", pd.Timestamp("2023-01-01"))])
    extra = match_procedure(data, source)
    params = dict(plan["regressor_parameters"])
    proto = ObjectProfileRegressor(numeric, categorical, **params)
    proto._validate_feature_lists()
    objects, _, _ = proto._object_table(data)
    dates = data[["vote_id", "vote_date"]].drop_duplicates().set_index("vote_id").vote_date
    objects["vote_date"] = dates.reindex(objects.index)
    quality = audit_inputs(objects, numeric, categorical, extra.loc[objects.index, INSTITUTION], corpus.loc[objects.index], source)
    quality["lineage"] = {"direct_numeric": numeric, "direct_categorical": categorical,
                          "direct_institutional": list(INSTITUTION), "direct_text": ["document_text", "usable_summary"],
                          "historical_target_representation": "train-only recency5 PCA, residual missingness=0",
                          "demography": "not directly provided to the six heads; used for retained scoring control weights",
                          "polls": "no source loaded, no model feature, no prediction adjustment",
                          "historical_availability": "not certified by current source editions"}
    write_json(output / "input_audit.json", quality)
    if quality.get("failures"):
        raise ValueError(f"Input contract failures: {quality['failures']}")
    objects.join(extra[list(INSTITUTION)], validate="one_to_one").to_csv(output / "object_features.csv")
    records, prediction_blocks, importance_rows, permutation_rows, fold_audits = [], [], [], [], []
    replay_checks, features_by_fold = [], []
    count = 0
    with threadpool_limits(limits=2):
        for window in plan["validation_windows"]:
            start = monotonic()
            tr = data[data.vote_date.lt(window["start"])]
            ev = data[data.vote_date.between(window["start"], window["end"])].copy()
            if tr.vote_date.max() >= ev.vote_date.min():
                raise ValueError("Nonchronological fold")
            fold = prepare_fold(tr, ev.assign(yes_share=0.0), numeric, categorical, params)
            ids, queries = fold["train_ids"], fold["val_ids"]
            a, _, _ = proto._object_table(tr)
            b, _, _ = proto._object_table(ev.assign(yes_share=0.0))
            poison, _, _ = proto._object_table(ev.assign(yes_share=1.0))
            pd.testing.assert_frame_equal(b, poison)
            a, b = a.loc[ids], b.loc[queries]
            a["vote_date"] = dates.loc[ids]
            b["vote_date"] = dates.loc[queries]
            if not corpus.loc[ids].vote_date.lt(window["start"]).all() or not corpus.loc[queries].vote_date.between(window["start"], window["end"]).all():
                raise ValueError("Text date mismatch")
            municipalities, mu, residuals = historical_matrix(tr, ids)
            for rows, vote_ids, vote_index, muni_index in (
                    (tr, ids, fold["train_idx"], fold["train_muni"]),
                    (ev, queries, fold["val_idx"], fold["val_muni"])):
                np.testing.assert_array_equal(pd.Index(vote_ids).get_indexer(rows.vote_id), vote_index)
                np.testing.assert_array_equal(pd.Index(municipalities).get_indexer(rows.municipality_id), muni_index)
            weights = recency_weights(dates.loc[ids], window["start"], 5)
            basis, targets = metric_basis(residuals, mu, weights, np.ones(residuals.shape[1]), 5, params["random_state"])
            xextra, zextra = encode_extra(extra.loc[ids], extra.loc[queries], INSTITUTION)
            xtext, ztext = text_features(corpus, ids, queries, "tfidf_document", 16)
            audit = audit_fold(a, b, numeric, categorical, extra.loc[ids, INSTITUTION], extra.loc[queries, INSTITUTION], residuals, municipalities, window["name"])
            audit["cold_start_evaluation_rows"] = int((fold["val_muni"] < 0).sum())
            audit["training_text_documents"] = int(corpus.loc[ids].usable_summary.sum())
            audit["validation_text_documents"] = int(corpus.loc[queries].usable_summary.sum())
            fold_audits.append(audit)
            write_json(output / "fold_audits.json", fold_audits)
            if audit.get("failures"):
                raise ValueError(f"Fold contract failures: {audit['failures']}")
            baseline_design = build_design(a, b, numeric, categorical, xextra, zextra, xtext, ztext, "baseline")
            np.testing.assert_allclose(baseline_design[0], np.column_stack([fold["train_x"], xtext, xextra]), atol=0, rtol=0, equal_nan=True)
            np.testing.assert_allclose(baseline_design[1], np.column_stack([fold["val_x"], ztext, zextra]), atol=0, rtol=0, equal_nan=True)
            block = ev[KEYS + ["yes_share"]].copy()
            expected = control.reindex(pd.MultiIndex.from_frame(ev[KEYS])).structural.to_numpy(float)
            if not np.isfinite(expected).all():
                raise ValueError("Missing frozen structural prediction")
            for variant in variants:
                tick = monotonic()
                if variant == "title_only":
                    titles = corpus.copy()
                    titles["document_text"] = titles.title_text
                    titles["usable_summary"] = False
                    xt, zt = text_features(titles, ids, queries, "tfidf_document", 16)
                    design = build_design(a, b, numeric, categorical, xextra, zextra, xt, zt, "baseline")
                elif variant.startswith("no_"):
                    design = ablation_design(baseline_design, variant)
                elif variant == "baseline":
                    design = baseline_design
                else:
                    design = build_design(a, b, numeric, categorical, xextra, zextra, xtext, ztext, variant)
                x, z, names, sources, types, metadata = design
                current = ObjectProfileRegressor(numeric, categorical, **{**params, "random_state": args.seed})
                heads, models, mean, scale = fit_heads(current, x, targets, z, types)
                count += sum(m is not None for m in models)
                prediction = reconstruct(heads, basis, fold["val_idx"], fold["val_muni"])
                if variant == "baseline" and args.seed == protocol["seed"]:
                    delta = float(np.max(np.abs(prediction - expected)))
                    np.testing.assert_allclose(prediction, expected, atol=2e-6, rtol=0)
                    replay_checks.append({"fold": window["name"], "rows": len(ev), "max_abs_prediction_delta": delta})
                met = object_metrics(ev, prediction, variant, window["name"])
                records.append(met)
                block[variant] = prediction
                features_by_fold.append({"fold": window["name"], "variant": variant,
                                         "features": len(names), "names": names, "sources": sources,
                                         "types": types, "metadata": metadata})
                if variant == "baseline":
                    importance_rows.extend(importances(models, names, sources, window["name"], variant))
                    if not args.skip_permutation:
                        permutation_rows.extend({"fold": window["name"], "objects": len(queries), **r} for r in grouped_permutation(
                            models, mean, scale, z, sources, basis, fold, ev, float(met.mae_pp.mean()), protocol["permutation_repeats"]))
                print("FIT", window["name"], variant, "features", len(names), "mae", round(float(met.mae_pp.mean()), 8),
                      "seconds", round(monotonic() - tick, 2), flush=True)
            prediction_blocks.append(block)
            pd.concat(records, ignore_index=True).to_csv(output / "object_metrics.csv", index=False)
            pd.concat(prediction_blocks, ignore_index=True).to_parquet(output / "predictions.parquet", index=False)
            write_json(output / "feature_designs.json", features_by_fold)
            print("FOLD_COMPLETE", window["name"], "train", len(ids), "validation", len(queries), "seconds", round(monotonic() - start, 2), flush=True)
    detail = pd.concat(records, ignore_index=True)
    summary = detail.groupby("variant", sort=False)[["mae_pp", "centered_mae_pp", "mean_abs_bias_pp"]].mean().reset_index()
    baseline_mae = float(summary.set_index("variant").loc["baseline", "mae_pp"])
    fold_metrics = detail.groupby(["variant", "fold"], sort=False)[["mae_pp", "centered_mae_pp", "mean_abs_bias_pp"]].mean().reset_index()
    fold_metrics.to_csv(output / "fold_metrics.csv", index=False)
    baseline_folds = fold_metrics[fold_metrics.variant.eq("baseline")].set_index("fold").mae_pp
    for i, row in summary.iterrows():
        variant = row.variant
        gain = baseline_mae - row.mae_pp
        ci = [0.0, 0.0] if variant == "baseline" else bootstrap_interval(detail, variant, protocol["bootstrap_repeats"])
        comparison = fold_metrics[fold_metrics.variant.eq(variant)].set_index("fold").mae_pp
        summary.loc[i, "gain_pp"] = gain
        summary.loc[i, "gain_ci_low_pp"] = ci[0]
        summary.loc[i, "gain_ci_high_pp"] = ci[1]
        summary.loc[i, "positive_windows"] = int((baseline_folds - comparison > 0).sum())
        summary.loc[i, "objects"] = int(detail[detail.variant.eq(variant)].vote_id.nunique())
    if args.seed == protocol["seed"] and not np.isclose(baseline_mae, protocol["reference_structural_mae_pp"], atol=2e-4, rtol=0):
        raise ValueError("Reference structural MAE changed")
    if len(pd.concat(prediction_blocks)) != 138868 or (summary.objects != 66).any():
        raise ValueError("Incomplete evaluation")
    summary.to_csv(output / "summary.csv", index=False)
    pd.DataFrame(importance_rows).to_csv(output / "encoded_importance.csv", index=False)
    if importance_rows:
        imp = pd.DataFrame(importance_rows)
        imp.groupby(["fold", "head", "source_feature", "block"], as_index=False).agg(
            encoded_columns=("index", "size"), active_columns=("weight", lambda s: int(s.gt(0).sum())),
            splits=("weight", "sum"), total_gain=("total_gain", "sum"), gain_share_within_head=("gain_share_within_head", "sum"),
        ).to_csv(output / "source_importance.csv", index=False)
    pd.DataFrame(permutation_rows).to_csv(output / "grouped_permutation.csv", index=False)
    paths = [OUR_PLAN, PLAN, Path(__file__), Path(__file__).with_name("data_quality_features.py"), Path(__file__).with_name("data_quality_audit.py")]
    result = {"status": "complete", "reference_commit": protocol["reference_commit"],
              "worktree_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "code_sha256": {str(p.relative_to(ROOT)): sha(p) for p in paths},
              "versions": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
                           "sklearn": sklearn.__version__, "xgboost": xgboost.__version__},
              "input_projections": manifest["sources"], "procedure_projection_sha256": fingerprint(source),
              "text_sha256": sha(corpus_path), "control_sha256": sha(control_path),
              "prepared_dataset_sha256": sha(args.base / "dataset.parquet"),
              "replay_checks": replay_checks, "population_check": controls, "models_fitted": count,
              "seed": args.seed, "poll_sources_loaded": False, "poll_postprocessing": False,
              "evaluation_targets_used_in_features": False, "strict_forecast_ready": False,
              "summary": summary.to_dict("records"), "artifacts": {p.name: sha(p) for p in output.iterdir() if p.is_file()}}
    write_json(output / "manifest.json", result)
    print("SUMMARY", summary.to_json(orient="records"), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "text", "control", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--variants", nargs="+")
    parser.add_argument("--seed", type=int, default=20261123)
    parser.add_argument("--skip-permutation", action="store_true")
    run(parser.parse_args())


if __name__ == "__main__":
    main()
