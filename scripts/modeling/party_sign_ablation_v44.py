"""V44: factorial ablation of party cues, institutional cues and signed policy topics.

No new labels, no parameter tuning, no reserved comparison-period outcomes.
Hold text, original Swissvotes topics and temporal PCA target basis constant.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from scripts.modeling.audit_xgboost_capacity import reconstruct
from scripts.modeling.development_boundary_v292 import compare_control, prepare
from scripts.modeling.enrichment_experiment_v3 import baseline_features
from scripts.modeling.enrichment_v1089 import anchor
from scripts.modeling.ensemble_v1010 import KEYS, read_artifact
from scripts.modeling.expectations_v101 import multiscale
from scripts.modeling.isolated_replay_v296 import isolated_contexts, verify_auxiliary, verify_supplement
from scripts.modeling.object_profile_v2 import ObjectProfileRegressor
from scripts.modeling.political_features_v2 import INSTITUTIONS, PARTIES
from scripts.modeling.procedure_v113 import INSTITUTION, RAW, match_procedure
from scripts.modeling.robust_v241 import scaled_heads
from scripts.modeling.semantic_poll_comparison_v4 import sha
from scripts.modeling.semantic_training_v5 import PLAN
from scripts.modeling.signed_policy_v43 import FILES, METRICS, ROOT, dump, encode, load_records, prepare_design

MODES = ("full", "no_party", "no_positions")
REPRESENTATIONS = ("original", "unsigned_subthemes", "status_subthemes", "signed_subthemes")
ARMS = tuple(mode + "__" + rep for mode in MODES for rep in REPRESENTATIONS)
PARTY_N = {"political_direction_" + p for p in PARTIES} | {
    "political_national_yes_electoral_share", "political_national_no_electoral_share",
    "political_national_binary_coverage", "political_national_yes_fraction_known",
}
PARTY_C = {"political_recommendation_" + p for p in PARTIES}
INST_N = {"political_direction_" + p for p in INSTITUTIONS} | {
    "political_nr_yes_fraction", "political_sr_yes_fraction",
}
INST_C = {"political_recommendation_" + p for p in INSTITUTIONS}
# Retain procedural initiative, but remove every extra derived from chamber voting.
INST_EXTRA = {"chamber_share_gap", "nr_binary_seat_fraction", "sr_binary_seat_fraction"}
STAGES = ("structural", "anchored")


def feature_lists(mode, numeric, categorical):
    if not PARTY_N | INST_N == set(numeric):
        raise ValueError("Unexpected V24.1 numeric allowlist")
    if not (PARTY_C | INST_C) <= set(categorical):
        raise ValueError("Missing political categorical feature")
    if mode not in MODES:
        raise ValueError("Unknown cue mode")
    n_drop = PARTY_N if mode != "full" else set()
    c_drop = PARTY_C if mode != "full" else set()
    if mode == "no_positions":
        n_drop = n_drop | INST_N
        c_drop = c_drop | INST_C
    return ([n for n in numeric if n not in n_drop],
            [c for c in categorical if c not in c_drop])


def prepare_mode(mode, design, tr, ev, numeric, categorical, params):
    _, fold, _, _, x, v = design
    nn, cc = feature_lists(mode, numeric, categorical)
    if mode == "full":
        return x, v, nn, cc, list(INSTITUTION)
    model = ObjectProfileRegressor(nn, cc, **params)
    model._validate_feature_lists()
    train_objects, _, _ = model._object_table(tr)
    val_objects, _, _ = model._object_table(ev.assign(yes_share=0.0))
    assert list(train_objects.index.astype(str)) == fold["train_ids"]
    assert list(val_objects.index.astype(str)) == fold["val_ids"]
    pre = model._make_preprocessor()
    xx, vv = pre.fit_transform(train_objects), pre.transform(val_objects)
    # Exact original text and procedure features, in the original order.
    # The V43 suffix contains 16 text SVD axes, one coverage flag and
    # four institutional quantities followed by their four missing flags.
    tail = 17 + 2 * len(INSTITUTION)
    assert len(INSTITUTION) == 4
    kept = [c for c in INSTITUTION if mode != "no_positions" or c not in INST_EXTRA]
    select = list(range(17))
    select += [17 + INSTITUTION.index(c) for c in kept]
    select += [17 + len(INSTITUTION) + INSTITUTION.index(c) for c in kept]
    xx = np.column_stack([xx, x[:, -tail:][:, select]])
    vv = np.column_stack([vv, v[:, -tail:][:, select]])
    return xx, vv, nn, cc, kept


def self_test():
    assert len(PARTY_N) == 13 and len(PARTY_C) == 9
    assert len(INST_N) == 6 and len(INST_C) == 4
    assert len(INST_EXTRA) == 3
    numeric = sorted(PARTY_N | INST_N)
    categorical = sorted(PARTY_C | INST_C) + ["object_domain_1"]
    assert feature_lists("no_party", numeric, categorical)[0] == sorted(INST_N)
    assert feature_lists("no_positions", numeric, categorical) == ([], ["object_domain_1"])
    print("V44_SELF_TEST passed", flush=True)


def bootstrap_stats(values, dates):
    values = np.asarray(values, float)
    unique, idx = np.unique(dates, return_inverse=True)
    assert len(unique) == 23 and len(values) == 66 and np.isfinite(values).all()
    rng = np.random.default_rng(20261123)
    draws = rng.integers(0, len(unique), size=(5000, len(unique)))
    counts = np.array([np.bincount(row, minlength=len(unique)) for row in draws])
    weights = counts[:, idx]
    means = (weights @ values) / weights.sum(axis=1)
    return {"estimate_pp": float(values.mean()), "ci_lo": float(np.quantile(means, .025)),
            "ci_hi": float(np.quantile(means, .975))}


def comparisons(detail):
    rows = []
    for stage in STAGES:
        subset = detail[detail.stage.eq(stage)]
        dates = subset[["vote_id", "vote_date"]].drop_duplicates().set_index("vote_id")
        for metric in METRICS:
            w = subset.pivot(index="vote_id", columns="variant", values=metric)
            assert w.shape == (66, len(ARMS)) and np.isfinite(w).all().all()
            days = dates.loc[w.index, "vote_date"].to_numpy()
            gains = {}
            for mode in MODES:
                def col(rep, m=mode):
                    return w[m+"__"+rep].to_numpy(float)
                for comparator in ("original", "unsigned_subthemes", "status_subthemes"):
                    delta = col(comparator) - col("signed_subthemes")
                    gains[mode, comparator] = delta
                    rows.append({"stage":stage,"metric":metric,"comparison":"signed_gain",
                                 "mode":mode,"comparator":comparator,**bootstrap_stats(delta, days)})
            for mode in MODES[1:]:
                for comparator in ("original", "unsigned_subthemes", "status_subthemes"):
                    delta = gains[mode, comparator] - gains["full", comparator]
                    rows.append({"stage":stage,"metric":metric,"comparison":"redundancy_interaction",
                                 "mode":mode,"comparator":comparator,**bootstrap_stats(delta, days)})
                for rep in REPRESENTATIONS:
                    delta = w[mode+"__"+rep] - w["full__"+rep]
                    rows.append({"stage":stage,"metric":metric,"comparison":"cue_removal_cost",
                                 "mode":mode,"comparator":rep,**bootstrap_stats(delta, days)})
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser()
    for arg in ("base", "sources", "auxiliary", "output", "audit-dir"):
        parser.add_argument("--"+arg, type=Path)
    parser.add_argument("--self-test", action="store_true")
    a = parser.parse_args()
    self_test()
    if a.self_test:
        return
    if a.output.exists() and any(a.output.iterdir()):
        raise FileExistsError("Preserve earlier runs")
    a.output.mkdir(parents=True, exist_ok=True)
    verify_auxiliary(a.auxiliary, json.loads((a.audit_dir/"V29.5c-results.json").read_text()))
    scoring = verify_supplement(a.sources, json.loads((a.audit_dir/"V29.4-results.json").read_text()))
    table, manifest = prepare(a.sources, a.base)
    pin = json.loads((a.audit_dir/"V29.2-results.json").read_text())
    assert manifest["sources"] == pin["source_projections"]
    compare_control(table, read_artifact(a.auxiliary/"frozen", ["yes_share","reference_weight"]))
    del table
    print("V44_SOURCE_GATE", manifest["dataset_sha256"], flush=True)
    corpus = pd.read_parquet(a.auxiliary/"text/text_corpus.parquet").set_index("vote_id", verify_integrity=True)
    corpus.index = corpus.index.astype(str)
    corpus["vote_date"] = pd.to_datetime(corpus.vote_date)
    assert len(corpus)==306 and corpus.vote_date.max()<pd.Timestamp("2023-01-01")
    doc = corpus[["title_text","vote_date","document_text","usable_summary"]]
    plan = json.loads(PLAN.read_text())
    params = dict(plan["regressor_parameters"])
    numeric, categorical = baseline_features(manifest)
    assert len(numeric)==19 and len(categorical)==23
    data,cases = isolated_contexts(a.base,a.auxiliary/"settlement",a.auxiliary/"fusion",a.auxiliary,a.sources)
    assert data.vote_date.max()<pd.Timestamp("2023-01-01")
    data["municipality_id"]=data.municipality_id.astype(str)
    data["vote_id"]=data.vote_id.astype(str)
    extra = match_procedure(data,pd.read_parquet(a.sources/"supplement/procedure.parquet",columns=RAW))
    context = {vote:(day,v,f,lm,um) for vote,day,v,f,lm,um in cases}
    ref = read_artifact(a.auxiliary/"frozen",["scaled_squared","reference_weight"])
    records,_ = load_records(corpus)
    hashes={name:sha(ROOT/name) for name in FILES}
    dump(a.output/"protocol.json",{"arms":list(ARMS),"stages":list(STAGES),
        "annotation_sha256":hashes,"source_data_sha256":manifest["dataset_sha256"],
        "removed_party_numeric":sorted(PARTY_N),"removed_party_categorical":sorted(PARTY_C),
        "removed_institution_numeric":sorted(INST_N),"removed_institution_categorical":sorted(INST_C),
        "removed_procedure":sorted(INST_EXTRA),"retained_procedure":"parliamentary_initiative",
        "text_unchanged":True,"original_swissvotes_topics_unchanged":True,
        "no_new_annotations":True,"final_test_opened":False})
    blocks, geometry = [], []
    max_delta = 0.
    with threadpool_limits(limits=2):
        for j,window in enumerate(plan["validation_windows"]):
            tr = data[data.vote_date.lt(window["start"])]
            ev = data[data.vote_date.between(window["start"],window["end"])].copy()
            design = prepare_design(tr,ev,numeric,categorical,params,doc,extra,window["start"])
            proto,fold,basis,heads,x,_ = design
            assert x.shape==[(240,365),(270,378),(282,382)][j]
            raw = {}
            encoded = {}
            for rep in REPRESENTATIONS[1:]:
                xx,vv,_,voc = encode(fold["train_ids"],fold["val_ids"],records,rep)
                encoded[rep] = (xx,vv,len(voc))
            for mode in MODES:
                tx,vx,nn,cc,keep = prepare_mode(mode,design,tr,ev,numeric,categorical,params)
                for rep in REPRESENTATIONS:
                    if rep=="original":
                        xx,vv,axes=tx,vx,0
                    else:
                        sem_tr,sem_va,axes=encoded[rep]
                        xx,vv=np.column_stack([tx,sem_tr]),np.column_stack([vx,sem_va])
                    name=mode+"__"+rep
                    h=scaled_heads(proto,xx,heads,vv,"reg:squarederror")
                    raw[name]=reconstruct(h,basis,fold["val_idx"],fold["val_muni"])
                    geometry.append({"fold":window["name"],"variant":name,"columns":int(xx.shape[1]),
                                     "semantic_axes":axes,"numeric":nn,"categorical":cc,"procedure":keep})
                    print("V44_FIT",window["name"],name,xx.shape,flush=True)
            ordered=ev[["vote_id","municipality_id"]].assign(**raw)
            for vote,g in ordered.groupby("vote_id"):
                day,v,f,lm,um=context[vote]
                q=g.set_index("municipality_id",verify_integrity=True).reindex(v.municipality_id)
                b=v[KEYS].copy()
                b["weight"]=v.weight.to_numpy(float)
                b["fold"]=window["name"]
                b["poll"]=bool(v.poll_available.iloc[0])
                b["margins"]=bool(lm is not None or um is not None)
                k=pd.MultiIndex.from_frame(b[KEYS])
                expected=ref.reindex(k)
                np.testing.assert_allclose(expected.reference_weight,v.weight)
                for name in ARMS:
                    pp=q[name].to_numpy(float)
                    b["structural__"+name]=pp
                    b["anchored__"+name]=anchor(pp,v,f,lm,um)
                delta=float(np.max(np.abs(b["anchored__full__original"]-expected.scaled_squared.to_numpy())))
                max_delta=max(max_delta,delta)
                if delta>2e-6:
                    raise ValueError(f"Frozen V24.1 mismatch: {delta}")
                blocks.append(b)
            print("V44_REFERENCE_GATE",window["name"],max_delta,flush=True)
    predictions=pd.concat(blocks,ignore_index=True)
    assert len(predictions)==138868 and predictions.vote_id.nunique()==66 and predictions.vote_date.nunique()==23
    assert not predictions.duplicated(KEYS).any()
    ppath=a.output/"predictions.parquet"
    predictions.to_parquet(ppath,index=False)
    pred_hash=sha(ppath)
    dump(a.output/"freeze.json",{"prediction_sha256":pred_hash,"script_sha256":sha(Path(__file__)),
                                 "annotation_sha256":hashes,"reference_max_delta":max_delta})
    dump(a.output/"geometry.json",geometry)
    obs={str(k):g.set_index("municipality_id",verify_integrity=True) for k,g in scoring.groupby("vote_id")}
    details=[]
    for vote,g in predictions.groupby("vote_id"):
        actual=obs[str(vote)].reindex(g.municipality_id)
        v=context[str(vote)][1].set_index("municipality_id").reindex(g.municipality_id)
        for stage in STAGES:
            for name in ARMS:
                met,cs=multiscale(v.yes_share,g[stage+"__"+name],g.weight,actual.votes_yes,actual.votes_no,actual.canton)
                c=pd.DataFrame(cs)
                corr=float(c.observed.corr(c.prediction))
                details.append({"stage":stage,"variant":name,"vote_id":str(vote),
                                "vote_date":str(g.vote_date.iloc[0].date()),"fold":g.fold.iloc[0],
                                "poll":bool(g.poll.iloc[0]),"margins":bool(g.margins.iloc[0]),
                                "canton_corr":corr,**met})
    detail=pd.DataFrame(details)
    assert detail.groupby(["stage","variant"]).size().eq(66).all()
    summary=detail.groupby(["stage","variant"])[list(METRICS)+["canton_corr"]].mean().reset_index()
    replay=summary.query("stage=='anchored' and variant=='full__original'").mae_pp.iloc[0]
    assert abs(replay-6.950427808889042)<2e-4
    cmp=comparisons(detail)
    summary.to_csv(a.output/"summary.csv",index=False)
    cmp.to_csv(a.output/"comparisons.csv",index=False)
    detail.to_csv(a.output/"object_metrics.csv",index=False)
    for field in ("fold","poll","margins"):
        detail.groupby(["stage","variant",field])[list(METRICS)].mean().to_csv(a.output/(field+"_metrics.csv"))
    assert sha(ppath)==pred_hash
    result={"status":"complete","prediction_sha256":pred_hash,"reference_max_delta":max_delta,
            "annotation_sha256":hashes,"summary":summary.to_dict("records"),
            "final_test_opened":False,"provisional_annotations":True,
            "strict_forecast_ready":False}
    dump(a.output/"manifest.json",result)
    print("V44_SUMMARY",summary.to_json(orient="records"),flush=True)
    print("V44_INTERACTION",cmp[cmp.metric.isin(["mae_pp","centered_mae_pp"])].to_json(orient="records"),flush=True)


if __name__=="__main__":
    main()
