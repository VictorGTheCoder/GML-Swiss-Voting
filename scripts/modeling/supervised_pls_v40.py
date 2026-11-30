"""V40: supervised PLS input compression and direct PLS2 regression."""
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

# Fixed grid before examining any V40 outer score.
GRID = {
    "pls_cat_xgb": [2, 5, 10, 20, 40],
    "pls_all_xgb": [2, 5, 10, 20, 40],
    "pls_direct_scaled": [1, 2, 5, 10, 20, 40],
    "pls_direct_unscaled": [1, 2, 5, 10, 20, 40],
}
METRICS = ("mae_pp", "centered_mae_pp", "national_mae_pp", "canton_mae_pp")


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False), encoding="utf-8")


def standardized_heads(heads):
    y = np.asarray(heads, dtype=float)
    assert y.ndim == 2 and y.shape[1] == 6 and np.isfinite(y).all()
    mean = y.mean(axis=0)
    scale = y.std(axis=0)
    scale = np.where(scale <= 1e-10, 1., scale)
    return (y - mean) / scale, mean, scale


def fit_pls(x, heads, k, scaled=True):
    """All supervised directions, X means/scales and Y statistics use train only."""
    y, mean, scale = standardized_heads(heads)
    model = PLSRegression(n_components=k, scale=scaled, max_iter=50000, tol=1e-08)
    model.fit(x, y)
    if len(model.n_iter_) != k or max(model.n_iter_) >= model.max_iter:
        raise ValueError("PLS rank/convergence gate failed")
    return model, mean, scale


def compression(x, v, cat_start, sizes, heads):
    end = cat_start + sum(sizes)
    keep = np.r_[np.arange(cat_start), np.arange(end, x.shape[1])]
    other_x, other_v = x[:, keep], v[:, keep]
    imp = SimpleImputer(strategy="median", keep_empty_features=True)
    full_x = imp.fit_transform(x)
    full_v = imp.transform(v)
    specs = {
        "pls_cat_xgb": (x[:, cat_start:end], v[:, cat_start:end], other_x, other_v),
        "pls_all_xgb": (full_x, full_v, x[:, :0], v[:, :0]),
    }
    designs = {"onehot": (x, v), "no_categories": (other_x, other_v)}
    stats = [{"variant": name, "rank": None, "dimensions": design[0].shape[1]}
             for name, design in designs.items()]
    for family, (a, b, left, right) in specs.items():
        # NIPALS components are nested; fit once to max rank, slice the prefix.
        model, _, _ = fit_pls(a, heads, max(GRID[family]), True)
        tr = model.transform(a)
        va = model.transform(b)
        for k in GRID[family]:
            name = f"{family}_{k}"
            designs[name] = (np.column_stack([left, tr[:, :k]]), np.column_stack([right, va[:, :k]]))
            stats.append({"variant": name, "rank": k, "dimensions": designs[name][0].shape[1],
                          "pls_input_columns": a.shape[1], "scaled_x": True})
    for family in ("pls_direct_scaled", "pls_direct_unscaled"):
        for k in GRID[family]:
            name = f"{family}_{k}"
            designs[name] = (full_x, full_v)
            stats.append({"variant": name, "rank": k, "dimensions": k,
                          "pls_input_columns": full_x.shape[1],
                          "scaled_x": family == "pls_direct_scaled"})
    return designs, stats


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
    designs, stats = compression(x, v, cat_start, sizes, heads)
    return proto, fold, basis, heads, designs, stats, dates.loc[ids].to_numpy(), cat_start, sum(sizes)


def fit_one(name, proto, heads, x, v, dates):
    if name.startswith("pls_direct_"):
        k = int(name.rsplit("_", 1)[1])
        model, mean, scale = fit_pls(x, heads, k, name.startswith("pls_direct_scaled_"))
        h = mean + scale * model.predict(v)
        if not np.isfinite(h).all():
            raise ValueError("Nonfinite PLS head predictions")
        return h
    return scaled_heads(proto, x, heads, v, "reg:squarederror")


def fit_design(d, names):
    proto, fold, basis, heads, designs, _, dates, _, _ = d
    results = {}
    for name in names:
        x, v = designs[name]
        h = fit_one(name, proto, heads, x, v, dates)
        results[name] = reconstruct(h, basis, fold["val_idx"], fold["val_muni"])
        print("FIT", name, x.shape, flush=True)
    return results


def self_test():
    rng = np.random.default_rng(20261130)
    x = rng.normal(size=(90, 20))
    heads = x[:, :6] @ rng.normal(size=(6, 6)) + rng.normal(size=(90, 6)) * .1
    q = rng.normal(size=(5, 20))
    model, mean, scale = fit_pls(x, heads, 10)
    # PLS supervised extraction has a genuine relationship to the target;
    # prefix fits agree, and extra query rows cannot affect its coordinates.
    prefix, _, _ = fit_pls(x, heads, 3)
    np.testing.assert_allclose(model.transform(q)[:, :3], prefix.transform(q), atol=1e-9)
    np.testing.assert_allclose(model.transform(q), model.transform(np.vstack([q, np.ones((2,20))*1e6]))[:len(q)])
    assert (mean + scale*model.predict(q)).shape == (5,6)
    for scaled in (True, False):
        m, _, _ = fit_pls(x, heads, 5, scaled)
        assert np.isfinite(m.predict(q)).all()
    print("V40_SELF_TEST passed: supervised target scaling, nested components, query invariance", flush=True)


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
    print("V40_SOURCE_GATE", manifest["dataset_sha256"], flush=True)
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
    blocks, details, selection, geometry = [], [], [], []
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
            chosen = {}
            for family, ranks in GRID.items():
                variants = [f"{family}_{k}" for k in ranks]
                ps = fit_design(inner, variants)
                scores = {name: float(pd.DataFrame({"vote": ie.vote_id.to_numpy(), "err": 100 * np.abs(p-ie.yes_share.to_numpy())}).groupby("vote").err.mean().mean()) for name, p in ps.items()}
                best = min(variants, key=lambda name: (scores[name], int(name.rsplit("_", 1)[1])))
                chosen[family] = best
                selection.append({"fold": window["name"], "family": family, "selected": best,
                                  "inner_train": it.vote_id.nunique(), "inner_validation": ie.vote_id.nunique(),
                                  "inner_start": str(cut.date()), "inner_structural_scores": scores})
            outer = prepare_design(tr, ev, numeric, categorical, params, doc, extra, window["start"])
            assert outer[4]["onehot"][0].shape == [(240,365),(270,378),(282,382)][j]
            geometry.extend({"fold": window["name"], **r} for r in outer[5])
            raw = fit_design(outer, ["onehot"])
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
            print("V40_REFERENCE_GATE", window["name"], max_delta, flush=True)
            raw.update(fit_design(outer, [name for name in outer[4] if name != "onehot"]))
            for family, name in chosen.items():
                raw[family+"_selected"] = raw[name]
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
            print("V40_FOLD_COMPLETE", window["name"], time.monotonic()-tick, flush=True)
            dump(a.output / "selection.json", selection)
            pd.DataFrame(geometry).to_csv(a.output/"dimensions.csv",index=False)
    # The candidate forecasts are all fixed before comparing outer metrics.
    predictions = pd.concat(blocks, ignore_index=True)
    assert len(predictions)==138868 and predictions.vote_id.nunique()==66 and predictions.vote_date.nunique()==23
    assert not predictions.duplicated(KEYS).any()
    pred_path = a.output / "predictions.parquet"
    predictions.to_parquet(pred_path, index=False)
    pred_hash = sha(pred_path)
    dump(a.output / "freeze.json", {"prediction_sha256": pred_hash, "script_sha256": sha(Path(__file__)),
                                    "rank_selection": selection, "outer_population": len(predictions)})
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
    summary = summary.sort_values("mae_pp")
    assert sha(pred_path)==pred_hash
    summary.to_csv(a.output/"summary.csv",index=False)
    detail.to_csv(a.output/"object_metrics.csv",index=False)
    for key in ("fold","domain","poll"):
        detail.groupby(["variant",key])[list(METRICS)].agg(["mean","size"]).to_csv(a.output/f"{key}_metrics.csv")
    dump(a.output/"manifest.json", {"status":"complete","prediction_sha256":pred_hash,"summary":summary.to_dict("records"),
                                 "input_sha256":manifest["dataset_sha256"],"script_sha256":sha(Path(__file__)),
                                 "source_projections_verified":True,"new_promotion":False,"strict_forecast_ready":False})
    print("V40_SUMMARY",summary.to_json(orient="records"),flush=True)


if __name__ == "__main__":
    main()
