"""V41: change only the predicted equal-commune mean; keep all five contrast heads."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cross_decomposition import PLSRegression
from sklearn.impute import SimpleImputer
from threadpoolctl import threadpool_limits

from scripts.modeling.audit_xgboost_capacity import prepare_fold, reconstruct
from scripts.modeling.development_boundary_v292 import compare_control, prepare
from scripts.modeling.enrichment_experiment_v3 import baseline_features
from scripts.modeling.enrichment_v1089 import anchor
from scripts.modeling.ensemble_v1010 import KEYS, read_artifact
from scripts.modeling.expectations_v101 import multiscale
from scripts.modeling.isolated_replay_v296 import isolated_contexts, verify_auxiliary, verify_supplement
from scripts.modeling.local_profiles_v7 import historical_matrix, metric_basis
from scripts.modeling.object_profile_v2 import ObjectProfileRegressor
from scripts.modeling.procedure_v113 import INSTITUTION, RAW, encode_extra, match_procedure
from scripts.modeling.remaining_priorities_v9 import text_features
from scripts.modeling.robust_v241 import scaled_heads
from scripts.modeling.semantic_poll_comparison_v4 import paired_date_bootstrap, sha
from scripts.modeling.semantic_training_v5 import PLAN
from scripts.modeling.temporal_drift_v6 import recency_weights

# Declared before any V41 scoring. PLS2 ranks 10 and 20 motivated by V40.
# The PLS1 ranks are selected independently using a chronological inner split.
GRID = {
    "pls1_xgb": [2, 5, 10, 20],
    "pls1_direct": [1, 2, 5, 10, 20],
}
METRICS = ("mae_pp", "centered_mae_pp", "national_mae_pp", "canton_mae_pp")


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False), encoding="utf-8")


def fit_pls(x, heads, rank, scaled=True):
    """Training-only PLS1 or PLS2; standardize each target separately."""
    y = np.asarray(heads, dtype=float)
    if y.ndim != 2 or y.shape[1] not in (1, 6) or not np.isfinite(y).all():
        raise ValueError("Invalid historical targets")
    mean, scale = y.mean(0), y.std(0)
    scale = np.where(scale <= 1e-10, 1., scale)
    model = PLSRegression(n_components=rank, scale=scaled, max_iter=50000, tol=1e-8)
    model.fit(x, (y - mean) / scale)
    if len(model.n_iter_) != rank or max(model.n_iter_) >= model.max_iter:
        raise ValueError("PLS convergence/rank gate")
    return model, mean, scale


def compression(x, v):
    imp = SimpleImputer(strategy="median", keep_empty_features=True)
    return imp.fit_transform(x), imp.transform(v)


def prepare_design(tr, ev, numeric, categorical, params, doc, extra, cutoff):
    proto = ObjectProfileRegressor(numeric, categorical, **params)
    proto._validate_feature_lists()
    fold = prepare_fold(tr, ev.assign(yes_share=0.), numeric, categorical, params)
    ids, queries = fold["train_ids"], fold["val_ids"]
    train_objects, _, _ = proto._object_table(tr)
    query_objects, _, _ = proto._object_table(ev)
    assert train_objects.index.tolist() == ids and query_objects.index.tolist() == queries
    assert tr.vote_date.max() < ev.vote_date.min()
    assert doc.loc[ids].vote_date.lt(cutoff).all()
    pre = proto._make_preprocessor()
    xx = pre.fit_transform(train_objects)
    vv = pre.transform(query_objects)
    np.testing.assert_allclose(xx, fold["train_x"])
    np.testing.assert_allclose(vv, fold["val_x"])
    sizes = [len(c) for c in pre.named_transformers_["categorical"].categories_]
    cat_start = xx.shape[1] - sum(sizes)
    aa, bb = text_features(doc, ids, queries, "tfidf_document", 16)
    ex, ez = encode_extra(extra.loc[ids], extra.loc[queries], INSTITUTION)
    x, v = np.column_stack([xx, aa, ex]), np.column_stack([vv, bb, ez])
    _, mu, residuals = historical_matrix(tr, ids)
    dates = tr[["vote_id", "vote_date"]].drop_duplicates().set_index("vote_id").vote_date
    rw = recency_weights(dates.loc[ids], cutoff, 5)
    basis, heads = metric_basis(residuals, mu, rw, np.ones(residuals.shape[1]), 5, params["random_state"])
    full_x, full_v = compression(x, v)
    return proto, fold, basis, heads, x, v, full_x, full_v


def hybrid_heads(base, level):
    """Replace only head 0 before reconstruction and clipping."""
    result = base.copy()
    result[:, 0] = np.asarray(level, float).reshape(-1)
    np.testing.assert_array_equal(result[:, 1:], base[:, 1:])
    if not np.isfinite(result).all():
        raise ValueError("Nonfinite hybrid heads")
    return result


def predict_levels(design, include_pls2):
    proto, fold, basis, heads, x, v, full_x, full_v = design
    mean = heads[:, :1]
    result = {}
    # PLS1: one target only. Prefix projections are nested.
    model, _, _ = fit_pls(full_x, mean, max(GRID["pls1_xgb"]))
    tr, va = model.transform(full_x), model.transform(full_v)
    for rank in GRID["pls1_xgb"]:
        result[f"pls1_xgb_{rank}"] = scaled_heads(proto, tr[:, :rank], mean, va[:, :rank], "reg:squarederror")[:, 0]
    for rank in GRID["pls1_direct"]:
        model, center, scale = fit_pls(full_x, mean, rank)
        result[f"pls1_direct_{rank}"] = (center + scale * model.predict(full_v))[:, 0]
    if include_pls2:
        # Exact V40 PLS2 representation (40 fitted axes, prefixes 10 and 20).
        model, _, _ = fit_pls(full_x, heads, 40)
        tr, va = model.transform(full_x), model.transform(full_v)
        for rank in (10, 20):
            result[f"pls2_xgb_{rank}"] = scaled_heads(proto, tr[:, :rank], mean, va[:, :rank], "reg:squarederror")[:, 0]
        model, center, scale = fit_pls(full_x, heads, 10, False)
        result["pls2_direct_unscaled_10"] = (center + scale * model.predict(full_v))[:, 0]
    if any(not np.isfinite(level).all() for level in result.values()):
        raise ValueError("Nonfinite predicted level")
    return result


def self_test():
    rng = np.random.default_rng(20261130)
    x = rng.normal(size=(90, 20))
    y = x[:, :6] @ rng.normal(size=(6, 6)) + rng.normal(size=(90, 6)) * .1
    q = rng.normal(size=(5, 20))
    for targets in (y[:, :1], y):
        model, mu, sd = fit_pls(x, targets, 10)
        prefix, _, _ = fit_pls(x, targets, 3)
        np.testing.assert_allclose(model.transform(q)[:, :3], prefix.transform(q), atol=1e-9)
        np.testing.assert_allclose(model.transform(q), model.transform(np.vstack([q, np.ones((2,20))*1e6]))[:len(q)])
        assert (mu + sd*model.predict(q)).shape == (len(q), targets.shape[1])
    base = rng.normal(size=(5, 6))
    new = hybrid_heads(base, np.full(5, .4))
    np.testing.assert_array_equal(new[:, 1:], base[:, 1:])
    np.testing.assert_array_equal(new[:, 0], np.full(5,.4))
    print("V41_SELF_TEST passed: PLS1/2 query invariance, nested axes, frozen contrast heads", flush=True)


def main():
    parser = argparse.ArgumentParser()
    for arg in ("base", "sources", "auxiliary", "output", "audit-dir"):
        parser.add_argument("--" + arg, type=Path)
    parser.add_argument("--self-test", action="store_true")
    a = parser.parse_args()
    self_test()
    if a.self_test:
        return
    if a.output.exists() and any(a.output.iterdir()):
        raise FileExistsError("Preserve earlier runs")
    a.output.mkdir(parents=True, exist_ok=True)
    verify_auxiliary(a.auxiliary, json.loads((a.audit_dir / "V29.5c-results.json").read_text()))
    scoring = verify_supplement(a.sources, json.loads((a.audit_dir / "V29.4-results.json").read_text()))
    table, manifest = prepare(a.sources, a.base)
    pin = json.loads((a.audit_dir / "V29.2-results.json").read_text())
    assert manifest["sources"] == pin["source_projections"]
    compare_control(table, read_artifact(a.auxiliary / "frozen", ["yes_share", "reference_weight"]))
    del table
    print("V41_SOURCE_GATE", manifest["dataset_sha256"], flush=True)
    corpus = pd.read_parquet(a.auxiliary / "text/text_corpus.parquet").set_index("vote_id", verify_integrity=True)
    corpus.index = corpus.index.astype(str)
    corpus["vote_date"] = pd.to_datetime(corpus.vote_date)
    assert len(corpus) == 306 and corpus.vote_date.max() < pd.Timestamp("2023-01-01")
    doc = corpus[["title_text", "vote_date", "document_text", "usable_summary"]]
    plan = json.loads(PLAN.read_text())
    params = dict(plan["regressor_parameters"])
    numeric, categorical = baseline_features(manifest)
    assert len(numeric) == 19 and len(categorical) == 23
    data, cases = isolated_contexts(a.base, a.auxiliary / "settlement", a.auxiliary / "fusion", a.auxiliary, a.sources)
    assert data.vote_date.max() < pd.Timestamp("2023-01-01")
    data["municipality_id"] = data.municipality_id.astype(str)
    data["vote_id"] = data.vote_id.astype(str)
    extra = match_procedure(data, pd.read_parquet(a.sources / "supplement/procedure.parquet", columns=RAW))
    context = {vote: (day, v, f, lm, um) for vote, day, v, f, lm, um in cases}
    ref = read_artifact(a.auxiliary / "frozen", ["scaled_squared", "reference_weight"])
    blocks, details, selection, level_rows = [], [], [], []
    with threadpool_limits(limits=2):
        for j, window in enumerate(plan["validation_windows"]):
            tick = time.monotonic()
            tr = data[data.vote_date.lt(window["start"])]
            ev = data[data.vote_date.between(window["start"], window["end"])].copy()
            inner_dates = sorted(tr.vote_date.unique())[-4:]
            cut = pd.Timestamp(inner_dates[0])
            it = tr[tr.vote_date.lt(cut)]
            ie = tr[tr.vote_date.ge(cut)].copy()
            print("INNER", window["name"], str(cut.date()), ie.vote_id.nunique(), flush=True)
            inner = prepare_design(it, ie, numeric, categorical, params, doc, extra, cut)
            # Rank selection on the actual unweighted historical object mean,
            # not on current national results or outer-fold targets.
            inner_levels = predict_levels(inner, False)
            inner_truth = ie.groupby("vote_id").yes_share.mean().reindex(inner[1]["val_ids"]).to_numpy(float)
            if not np.isfinite(inner_truth).all():
                raise ValueError("Inner target alignment")
            chosen = {}
            for family, ranks in GRID.items():
                variants = [f"{family}_{k}" for k in ranks]
                scores = {name: float(100*np.abs(inner_levels[name]-inner_truth).mean()) for name in variants}
                best = min(variants, key=lambda name: (scores[name], int(name.rsplit("_",1)[1])))
                chosen[family] = best
                selection.append({"fold": window["name"], "family": family, "selected": best,
                                  "inner_train": it.vote_id.nunique(), "inner_validation": ie.vote_id.nunique(),
                                  "inner_start": str(cut.date()), "inner_mean_mae_pp": scores})
            outer = prepare_design(tr, ev, numeric, categorical, params, doc, extra, window["start"])
            proto, fold, basis, heads, x, v, full_x, full_v = outer
            assert x.shape == [(240,365),(270,378),(282,382)][j]
            h0 = scaled_heads(proto, x, heads, v, "reg:squarederror")
            raw = {"onehot": reconstruct(h0, basis, fold["val_idx"], fold["val_muni"])}
            # Gate unchanged predictions before fitting outer alternatives.
            ordered = ev[["vote_id", "municipality_id"]].copy()
            ordered["onehot"] = raw["onehot"]
            max_delta = 0.
            for vote, g in ordered.groupby("vote_id"):
                day, v, f, lm, um = context[vote]
                p = g.set_index("municipality_id").reindex(v.municipality_id).onehot.to_numpy(float)
                k = pd.MultiIndex.from_frame(v[KEYS].assign(vote_id=vote, vote_date=day))
                expected = ref.reindex(k)
                np.testing.assert_allclose(expected.reference_weight, v.weight)
                max_delta = max(max_delta, float(np.max(np.abs(anchor(p,v,f,lm,um)-expected.scaled_squared.to_numpy()))))
            if max_delta > 2e-6:
                raise ValueError(f"Reference replay mismatch: {max_delta}")
            print("V41_REFERENCE_GATE", window["name"], max_delta, flush=True)
            levels = predict_levels(outer, True)
            for family, name in chosen.items():
                levels[family+"_selected"] = levels[name]
            # Fixed 50/50 shrinkage sensitivity for the V40 rank-10 result
            # and the independently selected PLS1-XGB level.
            levels["blend_pls2_xgb_10"] = .5*(h0[:,0] + levels["pls2_xgb_10"])
            levels["blend_pls1_xgb_selected"] = .5*(h0[:,0] + levels["pls1_xgb_selected"])
            # Preserve every contrast coefficient exactly. Store all levels
            # separately, including the unchanged baseline for later auditing.
            for name, level in levels.items():
                h = hybrid_heads(h0, level)
                raw[name] = reconstruct(h, basis, fold["val_idx"], fold["val_muni"])
            for name, level in {"onehot":h0[:,0], **levels}.items():
                for vote_id, value in zip(fold["val_ids"], level, strict=True):
                    level_rows.append({"fold":window["name"],"vote_id":vote_id,"variant":name,"predicted_mean":float(value)})
            print("V41_HEADS_GATE", window["name"], "unchanged contrasts", len(levels), flush=True)
            ordered = ev[["vote_id", "municipality_id"]].assign(**raw)
            for vote, g in ordered.groupby("vote_id"):
                day, v, f, lm, um = context[vote]
                q = g.set_index("municipality_id", verify_integrity=True).reindex(v.municipality_id)
                b = v[KEYS].copy()
                b["weight"] = v.weight.to_numpy(float)
                b["fold"] = window["name"]
                b["domain"] = str(v.object_domain_1.iloc[0])
                b["poll"] = bool(v.poll_available.iloc[0])
                k = pd.MultiIndex.from_frame(b[KEYS])
                b["frozen_v241"] = ref.reindex(k).scaled_squared.to_numpy(float)
                for name in raw:
                    b[name] = anchor(q[name].to_numpy(float), v, f, lm, um)
                blocks.append(b)
            print("V41_FOLD_COMPLETE", window["name"], time.monotonic()-tick, flush=True)
            dump(a.output / "selection.json", selection)
            pd.DataFrame(level_rows).to_csv(a.output/"predicted_levels.csv",index=False)
    # The candidate forecasts are all fixed before comparing outer metrics.
    predictions = pd.concat(blocks, ignore_index=True)
    assert len(predictions)==138868 and predictions.vote_id.nunique()==66 and predictions.vote_date.nunique()==23
    assert not predictions.duplicated(KEYS).any()
    pred_path = a.output / "predictions.parquet"
    predictions.to_parquet(pred_path, index=False)
    pred_hash = sha(pred_path)
    dump(a.output / "freeze.json", {"prediction_sha256": pred_hash, "script_sha256": sha(Path(__file__)),
                                    "rank_selection": selection, "outer_population": len(predictions)})
    lev = pd.DataFrame(level_rows)
    true_means = data.groupby("vote_id").yes_share.mean().rename("observed_mean")
    lev = lev.join(true_means, on="vote_id")
    lev["mean_mae_pp"] = 100*(lev.predicted_mean-lev.observed_mean).abs()
    assert lev.groupby("variant").size().eq(66).all()
    lev.to_csv(a.output/"level_metrics.csv",index=False)
    obs = {str(k): g.set_index("municipality_id", verify_integrity=True) for k,g in scoring.groupby("vote_id")}
    arms = [c for c in predictions.columns if c not in KEYS+["weight","fold","domain","poll"]]
    for vote,g in predictions.groupby("vote_id"):
        actual = obs[str(vote)].reindex(g.municipality_id)
        v = context[str(vote)][1].set_index("municipality_id").reindex(g.municipality_id)
        for name in arms:
            met,_ = multiscale(v.yes_share, g[name], g.weight, actual.votes_yes, actual.votes_no, actual.canton)
            details.append({"variant":name,"vote_id":str(vote),"vote_date":str(g.vote_date.iloc[0].date()),
                            "fold":g.fold.iloc[0],"domain":g.domain.iloc[0],"poll":bool(g.poll.iloc[0]),**met})
    detail = pd.DataFrame(details)
    assert detail.groupby("variant").size().eq(66).all()
    summary = detail.groupby("variant")[list(METRICS)].mean().reset_index()
    base = summary.set_index("variant").loc["onehot","mae_pp"]
    assert abs(base-6.950427808889042)<2e-4
    summary["gain_pp"] = base-summary.mae_pp
    summary[["ci_lo","ci_hi"]] = pd.DataFrame([paired_date_bootstrap(detail,"onehot",n,5000) for n in summary.variant],index=summary.index)
    level_summary = lev.groupby("variant").mean_mae_pp.mean()
    summary["level_mae_pp"] = summary.variant.replace({"frozen_v241":"onehot"}).map(level_summary)
    summary = summary.sort_values("mae_pp")
    assert sha(pred_path)==pred_hash
    summary.to_csv(a.output/"summary.csv",index=False)
    detail.to_csv(a.output/"object_metrics.csv",index=False)
    for key in ("fold","domain","poll"):
        detail.groupby(["variant",key])[list(METRICS)].agg(["mean","size"]).to_csv(a.output/f"{key}_metrics.csv")
    print("V41_POLL", detail.groupby(["variant","poll"])[list(METRICS)].mean().reset_index().to_json(orient="records"), flush=True)
    print("V41_FOLDS", detail.groupby(["variant","fold"]).mae_pp.mean().reset_index().to_json(orient="records"), flush=True)
    print("V41_SELECTION",json.dumps(selection),flush=True)
    dump(a.output/"manifest.json", {"status":"complete","prediction_sha256":pred_hash,"summary":summary.to_dict("records"),
                                 "input_sha256":manifest["dataset_sha256"],"script_sha256":sha(Path(__file__)),
                                 "source_projections_verified":True,"contrast_heads_unchanged":True,"new_promotion":False,"strict_forecast_ready":False})
    print("V41_SUMMARY",summary.to_json(orient="records"),flush=True)


if __name__ == "__main__":
    main()
