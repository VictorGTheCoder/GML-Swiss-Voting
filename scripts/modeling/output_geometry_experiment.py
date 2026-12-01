"""Exploratory output-rank, shrinkage, supervised output basis and residual benchmark. No promotion."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from sklearn.linear_model import Ridge
from sklearn.impute import SimpleImputer
from sklearn.utils.extmath import randomized_svd
from types import SimpleNamespace

from scripts.modeling.audit_xgboost_capacity import prepare_fold, reconstruct
from scripts.modeling.auxiliary_store_v295c import checked
from scripts.modeling.development_boundary_v292 import SOURCES, compare_control, fingerprint, prepare
from scripts.modeling.enrichment_experiment_v3 import baseline_features
from scripts.modeling.enrichment_v1089 import anchor
from scripts.modeling.ensemble_v1010 import KEYS, read_artifact
from scripts.modeling.expectations_v101 import REFERENCE, multiscale
from scripts.modeling.local_profiles_v7 import historical_matrix, metric_basis
from scripts.modeling.object_profile_v2 import ObjectProfileRegressor
from scripts.modeling.procedure_v113 import INSTITUTION, RAW, encode_extra, match_procedure
from scripts.modeling.remaining_priorities_v9 import text_features
from scripts.modeling.replay_supplement_v294 import scoring_ballots
from scripts.modeling.robust_v241 import scaled_heads
from scripts.modeling.semantic_poll_comparison_v4 import paired_date_bootstrap, sha
from scripts.modeling.semantic_training_v5 import PLAN, prepare_data
from scripts.modeling.spatial_margins_v81 import (
    CROSSWALK,
    REGIONS,
    latest_settlement,
    load_regional,
    load_settlement,
    regional_target,
)
from scripts.modeling.temporal_drift_v6 import recency_weights

METRICS = ("mae_pp", "centered_mae_pp", "national_mae_pp", "canton_mae_pp")
BEST = 6.950427808889042
CONFIGS = ("replay", "national_only", "margins_only", "structural")


def ablate(p, v, f, lm, um):
    """Postprocessing only; structural arm never reads polls."""
    structural = np.clip(np.asarray(p, dtype=float), 0, 1)
    no_national = v.assign(poll_available=False)
    return {
        "replay": anchor(structural, v, f, lm, um),
        "national_only": anchor(structural, v, f, None, None),
        "margins_only": anchor(structural, no_national, None, lm, um),
        "structural": structural,
    }


RANKS = (3, 8, 10, 15, 20, 30)
SUPERVISED_RANKS = (5, 10, 15)
RIDGE_ALPHAS = (10., 100., 1000.)


def supervised_basis(r, mu, rw, tx, rank, seed, alpha=100.):
    """Learn orthonormal output directions of a regularized training-only map X -> contrast."""
    complete = np.nan_to_num(r, nan=0.)
    center = np.average(complete, axis=0, weights=rw)
    centered = complete - center
    model = Ridge(alpha=alpha)
    model.fit(tx, centered, sample_weight=rw)
    fitted = model.predict(tx)
    fitted -= np.average(fitted, axis=0, weights=rw)
    _, _, v = randomized_svd(fitted * np.sqrt(rw[:, None]), n_components=rank,
                             random_state=seed, n_iter=7)
    return SimpleNamespace(mean_=center, components_=v), np.column_stack([mu, centered @ v.T])


def ridge_design(tx, vx):
    # XGBoost supports NaN natively. Only the new Ridge stages need imputation.
    if np.isinf(tx).any() or np.isinf(vx).any():
        raise ValueError("Infinite feature")
    imputer = SimpleImputer(strategy="median", keep_empty_features=True, add_indicator=True)
    return imputer.fit_transform(tx), imputer.transform(vx)


def output_variants(proto, tx, vx, residuals, mu, rw, basis, heads, h, fold, seed):
    """All fits use exclusively the current fold's historical X and Y."""
    args = fold["val_idx"], fold["val_muni"]
    rx, rv = ridge_design(tx, vx)
    results = {}
    for rank in RANKS:
        b, t = metric_basis(residuals, mu, rw, np.ones(residuals.shape[1]), rank, seed)
        p = scaled_heads(proto, tx, t, vx, "reg:squarederror")
        results[f"rank_{rank}"] = reconstruct(p, b, *args)
        if rank in (10, 15, 20):
            for factor in (.25, .5):
                shrunk = p.copy()
                # Preserve global mean and the first five contrast coefficients.
                shrunk[:, 6:] *= factor
                results[f"rank_{rank}_shrink_{factor}"] = reconstruct(shrunk, b, *args)
        print("RANK_DONE", rank, flush=True)
    for rank in SUPERVISED_RANKS:
        b, t = supervised_basis(residuals, mu, rw, rx, rank, seed)
        p = scaled_heads(proto, tx, t, vx, "reg:squarederror")
        results[f"supervised_{rank}"] = reconstruct(p, b, *args)
        print("SUPERVISED_DONE", rank, flush=True)
    # Learn remaining orthogonal municipal contrast, not in-sample XGB prediction errors.
    remainder = np.nan_to_num(residuals, nan=0.) - basis.mean_[None, :] - heads[:, 1:] @ basis.components_
    oi, mi = args
    known = mi >= 0
    profiles = basis.mean_[None, :] + h[:, 1:] @ basis.components_
    for alpha in RIDGE_ALPHAS:
        ridge = Ridge(alpha=alpha).fit(rx, remainder, sample_weight=rw)
        correction = ridge.predict(rv)
        # Orthogonalize to ensure the five existing contrast directions stay fixed.
        correction -= (correction @ basis.components_.T) @ basis.components_
        for factor in (.5, 1.):
            p = h[oi, 0].astype(float).copy()
            p[known] += (profiles + factor * correction)[oi[known], mi[known]]
            results[f"residual_{int(alpha)}_scale_{factor}"] = np.clip(p, 0, 1)
    return results


def run(base, acquisition, old_acquisition, fusion, frozen, output, auxiliary, sources, scoring):
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Preserve earlier experiments")
    m = json.loads((acquisition / "manifest.json").read_text())
    path = acquisition / "text_corpus.parquet"
    if m["status"] != "complete" or m["text_corpus_sha256"] != sha(path):
        raise ValueError("Frozen text source changed")
    corpus = pd.read_parquet(path).set_index("vote_id", verify_integrity=True)
    corpus.index = corpus.index.astype(str)
    corpus["vote_date"] = pd.to_datetime(corpus.vote_date)
    if len(corpus) != 306 or corpus.vote_date.ge("2023-01-01").any():
        raise ValueError("Unexpected text population")
    # original_text is exactly the already admitted corpus document_text.
    # The independent documentary evidence audit is not recomputed here.
    doc = corpus[["title_text", "vote_date", "document_text", "usable_summary"]].copy()
    fixed = read_artifact(frozen, ["reference", "reference_weight", "scaled_squared"])
    plan = json.loads(PLAN.read_text())
    params = dict(plan["regressor_parameters"])
    numeric, categorical = baseline_features(json.loads((base / "data_manifest.json").read_text()))
    if any("poll" in c.lower() or "survey" in c.lower() for c in numeric + categorical + list(INSTITUTION)):
        raise ValueError("Poll feature outside postprocessing; full ablation required")
    data, cases = isolated_contexts(base, old_acquisition, fusion, auxiliary, sources)
    if data.vote_date.ge("2023-01-01").any():
        raise ValueError("Forbidden comparison outcomes")
    data["municipality_id"] = data.municipality_id.astype(str)
    data["vote_id"] = data.vote_id.astype(str)
    procedure = sources / "supplement/procedure.parquet"
    source = pd.read_parquet(procedure, columns=RAW)
    extra = match_procedure(data, source)
    source_coverage = {c: int(extra[c].notna().sum()) for c in extra}
    selection = []
    print("SOURCE_COVERAGE", json.dumps(source_coverage), flush=True)
    case_map = {vote: (day, v, f, lm, um) for vote, day, v, f, lm, um in cases}
    obs = {k: g.set_index("municipality_id", verify_integrity=True) for k, g in scoring.groupby("vote_id")}
    records, canton_rows, blocks = [], [], []
    with threadpool_limits(limits=2):
        for window in plan["validation_windows"]:
            tr = data[data.vote_date.lt(window["start"])]
            ev = data[data.vote_date.between(window["start"], window["end"])].copy()
            if tr.vote_date.max() >= ev.vote_date.min():
                raise ValueError("Nonchronological fold")
            fold = prepare_fold(tr, ev.assign(yes_share=0.0), numeric, categorical, params)
            ids, queries = fold["train_ids"], fold["val_ids"]
            if not corpus.loc[ids].vote_date.lt(window["start"]).all():
                raise ValueError("Text training cutoff mismatch")
            if not corpus.loc[queries].vote_date.between(window["start"], window["end"]).all():
                raise ValueError("Text evaluation date mismatch")
            _, mu, residuals = historical_matrix(tr, ids)
            dates = tr[["vote_id", "vote_date"]].drop_duplicates().set_index("vote_id").vote_date
            rw = recency_weights(dates.loc[ids], window["start"], 5)
            basis, heads = metric_basis(residuals, mu, rw, np.ones(residuals.shape[1]), 5, params["random_state"])
            proto = ObjectProfileRegressor(numeric, categorical, **params)
            ordered = ev[["vote_id", "municipality_id"]].copy()
            extra_train, extra_query = extra.loc[ids], extra.loc[queries]
            chosen = INSTITUTION
            x, z = encode_extra(extra_train, extra_query, chosen)
            a, b = text_features(doc, ids, queries, "tfidf_document", 16)
            tx = np.column_stack([fold["train_x"], a, x])
            vx = np.column_stack([fold["val_x"], b, z])
            h = scaled_heads(proto, tx, heads, vx, "reg:squarederror")
            ordered["raw"] = reconstruct(h, basis, fold["val_idx"], fold["val_muni"])
            variants = output_variants(proto, tx, vx, residuals, mu, rw, basis, heads, h, fold, params["random_state"])
            for name, values in variants.items():
                ordered[name] = values
            selection.append({"fold": window["name"], "retained": chosen,
                              "train_coverage": extra_train[chosen].notna().sum().to_dict(),
                              "eval_coverage": extra_query[chosen].notna().sum().to_dict()})
            for vote, group in ordered.groupby("vote_id"):
                day, v, f, lm, um = case_map[vote]
                g = group.set_index("municipality_id", verify_integrity=True).reindex(v.municipality_id)
                keys = pd.MultiIndex.from_frame(v[KEYS].assign(vote_id=vote, vote_date=day))
                pinned = fixed.reindex(keys)
                w = v.weight.to_numpy(float)
                ref = pinned.reference.to_numpy(float)
                best = pinned.scaled_squared.to_numpy(float)
                if not np.isfinite(np.column_stack([ref, best])).all() or not np.allclose(w, pinned.reference_weight):
                    raise ValueError("Frozen prediction alignment mismatch")
                forecasts = {"reference": ref, **ablate(g.raw.to_numpy(float), v, f, lm, um)}
                if not np.allclose(forecasts["replay"], best, atol=2e-6, rtol=0):
                    raise ValueError("V24.1 replay differs from frozen predictions")
                for name in variants:
                    p = g[name].to_numpy(float)
                    forecasts[name] = anchor(p, v, f, lm, um)
                    forecasts[name + "__structural"] = p
                # Access actual ballots for scoring only.
                actual = obs[vote].reindex(v.municipality_id)
                y = v.yes_share.to_numpy(float)
                yes, no = actual.votes_yes.to_numpy(float), actual.votes_no.to_numpy(float)
                block = v[KEYS + ["yes_share"]].copy()
                block["reference_weight"] = w
                for name, p in forecasts.items():
                    national = bool(v.poll_available.iloc[0])
                    margins = lm is not None or um is not None
                    covered = {"reference": national or margins, "replay": national or margins,
                               "national_only": national, "margins_only": margins, "structural": False}.get(
                                   name, (national or margins) and not name.endswith("__structural"))
                    met, cs = multiscale(y, p, w, yes, no, actual.canton.astype(str).to_numpy())
                    records.append({"variant": name, "vote_id": vote, "vote_date": str(day.date()),
                                    "fold": window["name"], "domain": str(v.object_domain_1.iloc[0]),
                                    "covered": covered, "national_available": national,
                                    "language_available": lm is not None, "settlement_available": um is not None, **met})
                    canton_rows.extend({"variant": name, "vote_id": vote, **c} for c in cs)
                    block[name] = p
                blocks.append(block)
            print("FOLD", window["name"], "train", len(ids), "test", len(queries), flush=True)
    detail = pd.DataFrame(records)
    summary = []
    for name, g in detail.groupby("variant", sort=False):
        if len(g) != 66 or g.vote_date.nunique() != 23:
            raise ValueError("Incomplete benchmark")
        summary.append({"variant": name, "objects": 66, "covered_objects": int(g.covered.sum()),
                        **{k: float(g[k].mean()) for k in METRICS},
                        "gain_interval": [0., 0.] if name == "reference" else paired_date_bootstrap(detail, "reference", name),
                        "vs_replay_interval": [0., 0.] if name == "replay" else paired_date_bootstrap(detail, "replay", name)})
    by_name = {s["variant"]: s for s in summary}
    if not np.isclose(by_name["reference"]["mae_pp"], REFERENCE, atol=2e-4, rtol=0):
        raise ValueError("Reference changed")
    if not np.isclose(by_name["replay"]["mae_pp"], BEST, atol=2e-4, rtol=0):
        raise ValueError("V24.1 comparator changed")
    predictions = pd.concat(blocks, ignore_index=True)
    if len(predictions) != 138868 or predictions.duplicated(KEYS).any():
        raise ValueError("Prediction population changed")
    output.mkdir(parents=True, exist_ok=True)
    detail.to_csv(output / "object_metrics.csv", index=False)
    for column in ("fold", "domain", "vote_date"):
        detail.groupby(["variant", column])[list(METRICS)].agg(["mean", "size"]).to_csv(output / f"{column}_metrics.csv")
    pd.DataFrame(canton_rows).to_csv(output / "canton_metrics.csv", index=False)
    corpus[["vote_date", "usable_summary"]].to_csv(output / "audit_roster.csv")
    coverage = {s["variant"]: s["covered_objects"] for s in summary}
    (output / "coverage.json").write_text(json.dumps(coverage, indent=2), encoding="utf-8")
    (output / "selection.json").write_text(json.dumps(selection, indent=2), encoding="utf-8")
    extra.reset_index().to_csv(output / "institution_features.csv", index=False)
    for name in by_name:
        predictions[name + "_absolute_error"] = (predictions[name] - predictions.yes_share).abs() * 100
    errors = [name + "_absolute_error" for name in by_name]
    predictions.groupby("municipality_id")[errors].mean().to_csv(output / "municipality_metrics.csv")
    predictions.drop(columns=errors).to_parquet(output / "predictions.parquet", index=False)
    pd.DataFrame(summary).to_csv(output / "summary.csv", index=False)
    manifest = {"status": "complete", "strict_forecast_ready": False, "comparison_targets_loaded": False,
                "configs": list(by_name), "ablation_scope": "exploratory output geometry; fixed arms; no test selection", "no_other_source_certification": True, "coverage": coverage, "corpus_sha256": sha(path),
                "procedure_source_sha256": sha(procedure), "source_coverage": source_coverage,
                "selection": selection,
                "document_evidence_recomputed": False, "isolated_file_inputs": True,
                "os_level_isolation": False,
                "prediction_sha256": sha(output / "predictions.parquet"), "summary": summary}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, allow_nan=False), encoding="utf-8")
    print("SUMMARY", json.dumps(summary, allow_nan=False), flush=True)
    print("FOLD_MEANS", detail.groupby(["variant", "fold"]).mae_pp.mean().unstack().to_json(), flush=True)
    print("DOMAIN_MEANS", detail.groupby(["variant", "domain"]).mae_pp.mean().unstack().to_json(), flush=True)



def isolated_contexts(base, acquisition, fusion, auxiliary, sources):
    acq = json.loads((acquisition/"manifest.json").read_text())
    if sha(acquisition/"settlement_polls.csv") != acq["hashes"]["settlement_polls.csv"]:
        raise ValueError("Acquisition changed")
    fm = json.loads((fusion/"manifest.json").read_text())
    if fm["status"]!="complete" or fm["prediction_hash"]!=sha(fusion/"national_predictions.parquet"):
        raise ValueError("National fusion gate failed")
    pred = pd.read_parquet(fusion/"national_predictions.parquet",
                           columns=["vote_id", "municipality_id", "vote_date", "yes_share", "v8_reference"])
    pred["municipality_id"],pred["vote_id"] = pred.municipality_id.astype(str),pred.vote_id.astype(str)
    plan = json.loads(PLAN.read_text())
    data,_,_,_,_ = prepare_data(base, auxiliary / "polls/objects.csv",
                                    auxiliary / "semantics/history.json", auxiliary / "semantics/current.json",
                                    auxiliary / "polls/current.csv", auxiliary / "polls/historical.csv", plan)
    data["municipality_id"] = data.municipality_id.astype(str)
    typology = pd.read_parquet(sources / "supplement/typology_labels.parquet",
                              columns=["municipality_id","language_region","urban_rural","urban_rural_label"])
    typology["municipality_id"] = typology.municipality_id.astype(str)
    typology["urban_rural"] = typology.urban_rural.astype(str)
    counts = typology.urban_rural.value_counts().to_dict()
    if counts != {"1":509,"2":580,"3":1021}:
        raise ValueError(f"Unexpected OFS three-class codes/counts: {counts}")
    print("OFS_PROXY",typology.groupby(["urban_rural","urban_rural_label"]).size().to_json(),flush=True)
    typology["urban"] = typology.urban_rural.map(CROSSWALK)
    typology["language"] = typology.language_region.astype(str).map(REGIONS).fillna("other")
    eval_data = data[data.vote_date.ge("2016-01-01")].copy()
    eval_data = eval_data.merge(typology[["municipality_id","language","urban"]],on="municipality_id",how="left",validate="many_to_one")
    eval_data[["language","urban"]] = eval_data[["language","urban"]].fillna("other")
    eval_data["weight"] = (eval_data.statpop_pop_total*(1-eval_data.statpop_share_foreign)*(1-eval_data.statpop_share_0_19)).fillna(0)
    national = pd.read_csv(auxiliary / "polls/current.csv", dtype={"vote_key": str})
    regional = load_regional(auxiliary / "polls/regional.csv",national)
    settlement = load_settlement(acquisition/"settlement_polls.csv",national)
    rg = {str(k):v for k,v in regional.groupby("vote_key")}
    sg = {str(k):v for k,v in settlement.groupby("vote_key")}
    pg = {str(k):v.sort_values("municipality_id") for k,v in pred.groupby("vote_id")}
    cases = []
    for day,day_data in eval_data.groupby("vote_date",sort=True):
        for vote,v in day_data.groupby("vote_id",sort=False):
            v = v.sort_values("municipality_id")
            f = pg[str(vote)]
            if not np.array_equal(f.municipality_id.to_numpy(),v.municipality_id.to_numpy()) or not np.allclose(f.yes_share,v.yes_share):
                raise ValueError("Frozen prediction population mismatch")
            key = str(v.vote_key.iloc[0])
            lm = regional_target(rg.get(key,regional.iloc[:0]),str(day.date()),0.,"decided")
            um = latest_settlement(sg.get(key,settlement.iloc[:0]),str(day.date()))
            cases.append((str(vote), day, v, f.drop(columns=["yes_share"]), lm, um))
    if len(cases)!=66 or sum(len(c[2]) for c in cases)!=138868:
        raise ValueError("Incorrect spatial evaluation population")
    return data,cases



def verify_auxiliary(auxiliary, expected):
    actual = json.loads((auxiliary / "audit.json").read_text())
    pins = expected["files_sha256"]
    if actual["files_sha256"] != pins or len(pins) != 16:
        raise ValueError("Auxiliary reconstruction differs from V29.5c")
    for name, digest in pins.items():
        path = auxiliary / name
        if not path.resolve().is_relative_to(auxiliary.resolve()):
            raise ValueError("Path outside auxiliary store")
        checked(path, digest)


def verify_supplement(sources, expected):
    actual = json.loads((sources / "supplement_audit.json").read_text())
    for name in ("procedure", "typology_labels"):
        path = sources / "supplement" / ("procedure.parquet" if name == "procedure" else "typology_labels.parquet")
        frame = pd.read_parquet(path)
        if (fingerprint(frame) != expected[name]["projection_sha256"]
                or actual[name]["projection_sha256"] != expected[name]["projection_sha256"]):
            raise ValueError("Historical supplement differs")
    scoring = scoring_ballots(pd.read_parquet(sources / SOURCES["ofs"]))
    if fingerprint(scoring) != expected["scoring_projection_sha256"]:
        raise ValueError("Historical scoring projection differs")
    return scoring


def self_test():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        from hashlib import sha256
        root = Path(tmp)
        pins = {}
        for i in range(16):
            name = f"file{i}"
            (root / name).write_bytes(b"historical")
            pins[name] = sha256(b"historical").hexdigest()
        manifest = {"files_sha256": pins}
        (root / "audit.json").write_text(json.dumps(manifest))
        verify_auxiliary(root, manifest)
        for changed in ({"files_sha256": {}}, manifest):
            if changed is manifest:
                (root / "file0").write_bytes(b"changed")
            try:
                verify_auxiliary(root, changed)
            except ValueError:
                pass
            else:
                raise AssertionError("Changed input accepted")
    rng = np.random.default_rng(123)
    x = rng.normal(size=(50, 8))
    r = x @ rng.normal(size=(8, 12))
    r -= r.mean(axis=1, keepdims=True)
    rw = np.ones(len(x))
    b, t = supervised_basis(r, np.zeros(len(r)), rw, x, 5, 123)
    assert t.shape == (50, 6)
    assert np.allclose(b.components_ @ b.components_.T, np.eye(5))
    assert np.isfinite(t).all()
    rx, rv = ridge_design(np.array([[1., np.nan], [3., np.nan]]), np.array([[np.nan, 9.]]))
    assert np.isfinite(rx).all() and np.isfinite(rv).all()
    assert rv[0, 0] == 2.
    print("OUTPUT_BASIS_SELF_TEST passed", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test", action="store_true")
    for name in ("base", "sources", "auxiliary", "output", "audit-dir"):
        p.add_argument("--" + name, type=Path)
    a = p.parse_args()
    if a.self_test:
        self_test()
        return
    if any(x is None for x in (a.base, a.sources, a.auxiliary, a.output, a.audit_dir)):
        p.error("All paths required")
    verify_auxiliary(a.auxiliary, json.loads((a.audit_dir / "V29.5c-results.json").read_text()))
    scoring = verify_supplement(a.sources, json.loads((a.audit_dir / "V29.4-results.json").read_text()))
    table, manifest = prepare(a.sources, a.base)
    pin = json.loads((a.audit_dir / "V29.2-results.json").read_text())
    if manifest["sources"] != pin["source_projections"]:
        raise ValueError("Source projections differ from V29.2")
    control = read_artifact(a.auxiliary / "frozen", ["yes_share", "reference_weight"])
    comparison = compare_control(table, control)
    print("V296_INPUT", json.dumps({"comparison": comparison, "dataset_sha256": manifest["dataset_sha256"],
                                    "historical_binary_match": manifest["dataset_sha256"] == pin["dataset_sha256"],
                                    "auxiliary_files_verified": 16}), flush=True)
    del table, control
    run(a.base, a.auxiliary / "text", a.auxiliary / "settlement", a.auxiliary / "fusion",
        a.auxiliary / "frozen", a.output, a.auxiliary, a.sources, scoring)


if __name__ == "__main__":
    main()
