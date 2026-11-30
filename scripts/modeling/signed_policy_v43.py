"""V43: target-blind provisional signed policy themes and matched unsigned controls.

The +/− sign denotes the direction of a named policy quantity, not an ideology.
Unknown, mixed, explicit maintenance and unmentioned are distinct.
No test-period outcomes and no independent semantic admission.
"""
from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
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

ROOT = Path("experiments/municipal_v43")
FILES = ("signed_policy_candidates.txt", "source_roster.tsv", "codebook.json")
METRICS = ("mae_pp", "centered_mae_pp", "national_mae_pp", "canton_mae_pp")
ARMS = ("onehot", "unsigned_domains", "signed_domains", "unsigned_subthemes",
        "signed_subthemes", "unsigned_both", "status_both", "signed_both", "signed_both_reversed")
STATES = frozenset(("+", "-", "=", "x", "?"))
FLIP = {"+": "-", "-": "+"}


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")


def collapse(states):
    """Aggregate only within a declared policy quantity family.

    Opposite known directions imply mixed. Otherwise unknown components
    prevent asserting a coherent aggregate direction. Maintenance is not absence.
    """
    states = set(states)
    if not states or not states <= STATES:
        raise ValueError("Invalid parent components")
    if "x" in states or {"+", "-"} <= states:
        return "x"
    if "?" in states:
        return "?"
    if "+" in states:
        return "+"
    if "-" in states:
        return "-"
    return "="


def themes(leaves):
    grouped = {}
    for key, state in leaves.items():
        grouped.setdefault(key.split(".", 1)[0], []).append(state)
    return {"domain:" + key: collapse(values) for key, values in grouped.items()}


def load_records(corpus):
    book = json.loads((ROOT / "codebook.json").read_text())
    roster = pd.read_csv(ROOT / "source_roster.tsv", sep="\t", dtype=str).set_index("vote_id", verify_integrity=True)
    if set(roster.index) != set(corpus.index) or len(roster) != 306:
        raise ValueError("Source roster mismatch")
    if not pd.to_datetime(roster.loc[corpus.index, "vote_date"]).eq(corpus.vote_date).all():
        raise ValueError("Source date mismatch")
    assert roster.origin.value_counts().to_dict() == {"V36.2": 202, "V4/V5": 104}
    records = {}
    for line in (ROOT / "signed_policy_candidates.txt").read_text().splitlines():
        if not line.strip():
            continue
        key, *tokens = line.split()
        if key in records or not tokens:
            raise ValueError("Duplicate or empty annotation")
        leaves = {}
        for token in tokens:
            axis, state = token[:-1], token[-1]
            if axis not in book["leaves"] or state not in STATES or axis in leaves:
                raise ValueError(f"Invalid leaf {key} {token}")
            leaves[axis] = state
        records[key] = leaves
    assert set(records) == set(roster.index)
    assert set().union(*(set(r) for r in records.values())) == set(book["leaves"])
    assert {k.split(".")[0] for k in book["leaves"]} == set(book["parents"])
    return records, roster


def features(leaves, mode, reverse=False):
    if reverse:
        leaves = {k: FLIP.get(v, v) for k, v in leaves.items()}
    out = {}
    if mode in ("domains", "both"):
        out.update(themes(leaves))
    if mode in ("subthemes", "both"):
        out.update({"leaf:" + k: v for k, v in leaves.items()})
    return out


def encode_one(record, vocab, scheme):
    out = []
    for key in vocab:
        state = record.get(key)
        present = float(state is not None)
        if scheme == "unsigned":
            out.append(present)
            continue
        direction = float((state == "+") - (state == "-"))
        if scheme == "status":
            direction = abs(direction)
        # [present, signed direction, mixed, unknown]. Maintenance is
        # [1,0,0,0] and unmentioned is [0,0,0,0]. No imputation from outcomes.
        out.extend((present, direction, float(state == "x"), float(state == "?")))
    return out


def encode(train_ids, val_ids, records, arm):
    scheme, mode = arm.split("_", 1)
    tr = [features(records[key], mode) for key in train_ids]
    va = [features(records[key], mode) for key in val_ids]
    vocab = sorted(set().union(*(set(r) for r in tr)))
    a = np.asarray([encode_one(r, vocab, scheme) for r in tr], float)
    b = np.asarray([encode_one(r, vocab, scheme) for r in va], float)
    if arm == "signed_both":
        flipped = [features(records[key], mode, True) for key in val_ids]
        reverse = np.asarray([encode_one(r, vocab, scheme) for r in flipped], float)
        # Same support and uncertainty indicators; signs alone change.
        np.testing.assert_array_equal(b[:, 0::4], reverse[:, 0::4])
        np.testing.assert_array_equal(b[:, 1::4], -reverse[:, 1::4])
        np.testing.assert_array_equal(b[:, 2::4], reverse[:, 2::4])
        np.testing.assert_array_equal(b[:, 3::4], reverse[:, 3::4])
    else:
        reverse = None
    return a, b, reverse, vocab


def reversible(leaves):
    return any(state in FLIP for state in leaves.values())


def self_test():
    record = {"tax.income": "-", "tax.energy": "+", "rights.marriage": "?"}
    assert themes(record) == {"domain:tax": "x", "domain:rights": "?"}
    assert collapse(["+", "?"]) == "?"
    assert collapse(["=", "-"]) == "-"
    assert collapse(["="]) == "="
    assert encode_one({"t": "-"}, ["t", "missing"], "signed") == [1., -1., 0., 0., 0., 0., 0., 0.]
    assert encode_one({"t": "="}, ["t"], "signed") == [1., 0., 0., 0.]
    assert encode_one({"t": "?"}, ["t"], "signed") == [1., 0., 0., 1.]
    assert encode_one({"t": "x"}, ["t"], "signed") == [1., 0., 1., 0.]
    r = {"a": record, "b": {"tax.income": "+", "env.water": "+"}}
    a, b, c, vocab = encode(["a"], ["b"], r, "signed_both")
    assert "leaf:env.water" not in vocab and a.shape == b.shape == c.shape
    print("V43_SELF_TEST passed", flush=True)


def coverage_report(records):
    leaf_counts = Counter(state for r in records.values() for state in r.values())
    parent_counts = Counter(state for r in records.values() for state in themes(r).values())
    return {"objects": len(records), "subthemes": len(set().union(*(set(r) for r in records.values()))),
            "domains": len(set().union(*(set(themes(r)) for r in records.values()))),
            "leaf_state_counts": dict(leaf_counts), "domain_state_counts": dict(parent_counts),
            "objects_with_known_direction": sum(reversible(r) for r in records.values()),
            "objects_with_multiple_subthemes": sum(len(r) > 1 for r in records.values()),
            "objects_with_mixed_parent": sum("x" in themes(r).values() for r in records.values()),
            "independently_approved": 0,
            "source_v36_archive_sha256": "61cc93e51856f055b8adeed6cc253c449f440a4c028d1bf9e7ddffd9a2a4ae18"}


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
    aa, bb = text_features(doc, ids, queries, "tfidf_document", 16)
    ex, ez = encode_extra(extra.loc[ids], extra.loc[queries], INSTITUTION)
    x, v = np.column_stack([xx, aa, ex]), np.column_stack([vv, bb, ez])
    _, mu, residuals = historical_matrix(tr, ids)
    dates = tr[["vote_id", "vote_date"]].drop_duplicates().set_index("vote_id").vote_date
    rw = recency_weights(dates.loc[ids], cutoff, 5)
    basis, heads = metric_basis(residuals, mu, rw, np.ones(residuals.shape[1]), 5, params["random_state"])
    return proto, fold, basis, heads, x, v


def predict_variants(design, records):
    proto, fold, basis, heads, x, v = design
    tr, va = fold["train_ids"], fold["val_ids"]
    results, dimensions, metadata = {}, {}, {}
    for name in ARMS:
        if name == "signed_both_reversed":
            continue
        flipped = None
        if name == "onehot":
            xx, vv = x, v
        else:
            extra, query, flipped, voc = encode(tr, va, records, name)
            xx = np.column_stack([x, extra])
            vv = np.column_stack([v, query])
            metadata[name] = {"train_axes":len(voc), "extra_columns":int(extra.shape[1]),
                              "axis_vocabulary":voc}
        if flipped is not None:
            vv = np.vstack([vv, np.column_stack([v, flipped])])
        h = scaled_heads(proto, xx, heads, vv, "reg:squarederror")
        results[name] = reconstruct(h[:len(va)], basis, fold["val_idx"], fold["val_muni"])
        dimensions[name] = int(xx.shape[1])
        if flipped is not None:
            results["signed_both_reversed"] = reconstruct(h[len(va):], basis, fold["val_idx"], fold["val_muni"])
            dimensions["signed_both_reversed"] = int(xx.shape[1])
        print("FIT", name, xx.shape, flush=True)
    return results, dimensions, metadata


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
    print("V43_SOURCE_GATE", manifest["dataset_sha256"], flush=True)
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
    records, roster = load_records(corpus)
    blocks, details, geometry, canton_rows = [], [], [], []
    vocabularies = {}
    cov = coverage_report(records)
    dump(a.output/"coverage.json", cov)
    print("V43_COVERAGE", json.dumps(cov), flush=True)
    # Export exact annotated axes, source date and origin for every object.
    annotated = [{"vote_id":k, "vote_date":roster.loc[k,"vote_date"], "origin":roster.loc[k,"origin"],
                  "domains":themes(r), "subthemes":r} for k,r in sorted(records.items())]
    dump(a.output/"annotations.json", annotated)
    with threadpool_limits(limits=2):
        for j, window in enumerate(plan["validation_windows"]):
            tick = time.monotonic()
            tr = data[data.vote_date.lt(window["start"])]
            ev = data[data.vote_date.between(window["start"], window["end"])].copy()
            outer = prepare_design(tr, ev, numeric, categorical, params, doc, extra, window["start"])
            assert outer[4].shape == [(240,365),(270,378),(282,382)][j]
            raw, dims, metadata = predict_variants(outer,records)
            vocabularies[window['name']] = metadata
            geometry.append({"fold":window["name"],**dims})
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
            print("V43_REFERENCE_GATE", window["name"], max_delta, flush=True)
            ordered = ev[["vote_id", "municipality_id"]].assign(**raw)
            for vote, g in ordered.groupby("vote_id"):
                day, v, f, lm, um = context[vote]
                q = g.set_index("municipality_id", verify_integrity=True).reindex(v.municipality_id)
                b = v[KEYS].copy()
                b["weight"] = v.weight.to_numpy(float)
                b["fold"] = window["name"]
                b["domain"] = str(v.object_domain_1.iloc[0])
                b["poll"] = bool(v.poll_available.iloc[0])
                b["reversible"] = reversible(records[vote])
                k = pd.MultiIndex.from_frame(b[KEYS])
                b["frozen_v241"] = ref.reindex(k).scaled_squared.to_numpy(float)
                for name in raw:
                    b[name] = anchor(q[name].to_numpy(float), v, f, lm, um)
                blocks.append(b)
            print("V43_FOLD_COMPLETE", window["name"], time.monotonic()-tick, flush=True)
            pd.DataFrame(geometry).to_csv(a.output/"dimensions.csv",index=False)
            dump(a.output/"vocabularies.json", vocabularies)
    # The candidate forecasts are all fixed before comparing outer metrics.
    predictions = pd.concat(blocks, ignore_index=True)
    assert len(predictions)==138868 and predictions.vote_id.nunique()==66 and predictions.vote_date.nunique()==23
    assert not predictions.duplicated(KEYS).any()
    pred_path = a.output / "predictions.parquet"
    predictions.to_parquet(pred_path, index=False)
    pred_hash = sha(pred_path)
    dump(a.output / "freeze.json", {"prediction_sha256": pred_hash, "script_sha256": sha(Path(__file__)),
                                    "arms": list(ARMS), "annotation_sha256": {name: sha(ROOT/name) for name in FILES}, "outer_population": len(predictions)})
    obs = {str(k): g.set_index("municipality_id", verify_integrity=True) for k,g in scoring.groupby("vote_id")}
    arms = [c for c in predictions.columns if c not in KEYS+["weight","fold","domain","poll","reversible"]]
    for vote,g in predictions.groupby("vote_id"):
        actual = obs[str(vote)].reindex(g.municipality_id)
        v = context[str(vote)][1].set_index("municipality_id").reindex(g.municipality_id)
        for name in arms:
            met,cs = multiscale(v.yes_share, g[name], g.weight, actual.votes_yes, actual.votes_no, actual.canton)
            c=pd.DataFrame(cs)
            corr=float(c.observed.corr(c.prediction))
            met["canton_corr"]=corr
            canton_rows.extend({"variant":name,"vote_id":str(vote),**r} for r in cs)
            details.append({"variant":name,"vote_id":str(vote),"vote_date":str(g.vote_date.iloc[0].date()),
                            "fold":g.fold.iloc[0],"domain":g.domain.iloc[0],"poll":bool(g.poll.iloc[0]),"reversible":bool(g.reversible.iloc[0]),**met})
    detail = pd.DataFrame(details)
    assert detail.groupby("variant").size().eq(66).all()
    summary = detail.groupby("variant")[list(METRICS)+["canton_corr"]].mean().reset_index()
    base = summary.set_index("variant").loc["onehot","mae_pp"]
    assert abs(base-6.950427808889042)<2e-4
    summary["gain_pp"] = base-summary.mae_pp
    summary[["ci_lo","ci_hi"]] = pd.DataFrame([paired_date_bootstrap(detail,"onehot",n,5000) for n in summary.variant],index=summary.index)
    summary = summary.sort_values("mae_pp")
    assert sha(pred_path)==pred_hash
    summary.to_csv(a.output/"summary.csv",index=False)
    detail.to_csv(a.output/"object_metrics.csv",index=False)
    pd.DataFrame(canton_rows).to_csv(a.output/"canton_metrics.csv",index=False)
    print("V43_CASES",detail[detail.vote_id.isin(["6330","6180","6130"])].to_json(orient="records"),flush=True)
    elig=detail[detail.reversible & detail.variant.isin(["signed_both","signed_both_reversed"])]
    print("V43_REVERSE",elig.groupby("variant")[list(METRICS)+["canton_corr"]].mean().reset_index().to_json(orient="records"),"n",elig.vote_id.nunique(),flush=True)
    comparisons = []
    for base_arm, signed_arm in (("unsigned_domains","signed_domains"),
                                  ("unsigned_subthemes","signed_subthemes"),
                                  ("unsigned_both","signed_both"),
                                  ("status_both","signed_both"),
                                  ("signed_both_reversed","signed_both")):
        for metric in METRICS:
            # paired_date_bootstrap expects mae_pp; reuse exact date-block logic
            # on a copy containing the requested metric.
            scores = detail[["vote_id","vote_date","variant",metric]].rename(columns={metric:"mae_pp"})
            means = scores.groupby("variant").mae_pp.mean()
            lo, hi = paired_date_bootstrap(scores,base_arm,signed_arm,5000)
            comparisons.append({"control":base_arm,"signed":signed_arm,"metric":metric,
                                "gain_pp":float(means[base_arm]-means[signed_arm]),
                                "ci_lo":float(lo),"ci_hi":float(hi)})
    pd.DataFrame(comparisons).to_csv(a.output/"signed_comparisons.csv",index=False)
    print("V43_COMPARISONS",json.dumps(comparisons),flush=True)
    print("V43_FOLDS",detail.groupby(["variant","fold"]).mae_pp.mean().reset_index().to_json(orient="records"),flush=True)
    for key in ("fold","domain","poll"):
        detail.groupby(["variant",key])[list(METRICS)].agg(["mean","size"]).to_csv(a.output/f"{key}_metrics.csv")
    dump(a.output/"manifest.json", {"status":"complete","prediction_sha256":pred_hash,"summary":summary.to_dict("records"),
                                 "input_sha256":manifest["dataset_sha256"],"script_sha256":sha(Path(__file__)),
                                 "source_projections_verified":True,"annotation_sha256":{name:sha(ROOT/name) for name in FILES},"provisional_candidates_only":True,"new_promotion":False,"strict_forecast_ready":False})
    print("V43_SUMMARY",summary.to_json(orient="records"),flush=True)


if __name__ == "__main__":
    main()
