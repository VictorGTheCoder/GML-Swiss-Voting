"""V42: provisional legal-effect ablations and reversed-action diagnostic."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import time
import zlib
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
from scripts.modeling.semantic_labels_v5 import HIST_FAMILIES, TARGET_MAP, V4_FAMILIES
from scripts.modeling.semantic_poll_comparison_v4 import paired_date_bootstrap, sha
from scripts.modeling.semantic_training_v5 import PLAN
from scripts.modeling.temporal_drift_v6 import recency_weights

# All configurations fixed before any V42 score. No final-test read.
ARMS = ("onehot", "coverage_only", "A_action", "B_instrument", "C_affected_groups",
        "D_quantities", "D_partial_clauses", "B_reversed_action")
DIR = dict(zip(("introduce","remove","extend","restrict","increase","decrease",
                "preserve","reallocate","mixed"),"iseradmlx",strict=True))
DIR_FR = {"introduire":"i","supprimer":"s","étendre":"e","restreindre":"r",
          "augmenter":"a","diminuer":"d","maintenir":"m","réallouer":"l","mixte":"x"}
FLIP = {"i":"s","s":"i","e":"r","r":"e","a":"d","d":"a"}
# Coarsen heterogeneous annotation schemas BEFORE looking at the outcomes.
FAM = {"treaty":"I","rights":"D","employment_rule":"N","environment_rule":"N",
       "institutional":"I","public_finance":"F","migration_rule":"R",
       "benefit":"P","insurance":"P","legal_restriction":"R","taxation":"T",
       "democratic_rule":"I","health_rule":"N","business_rule":"N",
       "planning_rule":"N","security_rule":"L","defense_rule":"F"}
GROUP = {"households":"H","workers":"W","employers":"B","pensioners":"P",
         "insured":"M","patients":"M","agriculture":"A","consumers":"C",
         "business":"B","housing":"L","voters":"V","government":"G",
         "migrants":"X","security":"S","children":"H","students":"E",
         "researchers":"E","travellers":"T"}
CLAUSE_FAM = {"institution_procedure":"I","restriction_interdiction":"R",
              "financement_soutien":"F","autorisation_ouverture":"A",
              "fiscalite_redevance":"T","droit_eligibilite":"D",
              "prestation_assurance":"P","prix_normes":"N",
              "abrogation_suppression":"S","penal_responsabilite":"L",
              "echeance_transition":"E","prestation_droit":"P",
              "taxe_financement":"T","quota_seuil":"N"}
UNITS = {"p":r"(?:%|pour cent\b)", "c":r"(?:CHF|francs?)\b",
         "y":r"(?:ans?|années?)\b", "d":r"jours?\b",
         "w":r"semaines?\b", "m":r"mois\b"}
NUM = r"(?<![\d.,])([0-9]+(?:[\s\u00a0\u202f\'’][0-9]{3})*(?:[.,][0-9]+)?)\s*"
PROJECTION_SHA = "b14474643dfae13a5b1770ff8b768a95251a6a1ec55d825266a4ab222cd35040"
METRICS = ("mae_pp", "centered_mae_pp", "national_mae_pp", "canton_mae_pp")

def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False), encoding="utf-8")


def quantity_mentions(text):
    out = {}
    for unit, pattern in UNITS.items():
        numbers = []
        for m in re.finditer(NUM+pattern,text,re.I):
            value = float(re.sub(r"[\s'’]", "", m.group(1)).replace(",","."))
            if np.isfinite(value) and value >= 0:
                numbers.append(value)
        if numbers:
            out[unit] = (min(numbers), max(numbers), len(numbers))
    return out


def load_legal(auxiliary):
    root = Path("experiments/municipal_v42")
    blob = zlib.decompress(base64.b64decode((root/"v36_candidate_projection.b64").read_text().strip(),validate=True))
    if hashlib.sha256(blob).hexdigest()!=PROJECTION_SHA:
        raise ValueError("V36 projection hash mismatch")
    records = {}
    for line in blob.decode().splitlines():
        key,date,direction,families,groups,quantities,verified=line.split("\t")
        assert key not in records and "1990-01-01"<=date<"2023-01-01"
        qs={}
        for token in filter(None,quantities.split(";")):
            unit,low,high,count=token.split(":")
            qs[unit]=(float(low),float(high),int(count))
        fs=set(families)-{"U"}
        ds={direction}
        records[key]={"date":date,"legacy":False,"anchor":verified=="1",
                      "action":ds,"family":fs,"pairs":{d+f for d in ds-{"u","x"} for f in fs},
                      "groups":set(groups),"quantities":qs,"clauses":set(),"clause_count":np.nan,
                      "second_read":False}
    assert len(records)==202
    # Legacy annotations come from the exact historical auxiliary files.
    for name, old in (("history.json",True),("current.json",False)):
        raw=json.loads((auxiliary/"semantics"/name).read_text())
        for r in raw["votes"]:
            key=r["vote_id"]
            assert r["vote_date"]<"2023-01-01"
            effects=[e for e in r["effects"] if not old or e["evidence_confidence"]=="high"]
            if not effects:
                continue
            if key in records:
                raise ValueError(f"Overlapping admitted candidate key {key}")
            actions=set()
            families=set()
            groups=set()
            pairs=set()
            prose=[]
            for e in effects:
                d=DIR[e["direction"]]
                f=FAM[(HIST_FAMILIES[e["family"]] if old else V4_FAMILIES[e["instrument"]])]
                actions.add(d)
                families.add(f)
                pairs.add(d+f)
                targets=[e["target"]] if old else e["targets"]
                groups.update(GROUP[t] for t in (TARGET_MAP.get(v,"other") for v in targets) if t in GROUP)
                prose.append(e["evidence_note"] if old else e["note"])
            records[key]={"date":r["vote_date"],"legacy":True,"anchor":False,"action":actions,
                          "family":families,"pairs":pairs,"groups":groups,
                          "quantities":quantity_mentions(" ".join(prose)),
                          "clauses":pairs.copy(),"clause_count":float(len(effects)),"second_read":False}
    assert len(records)==306, len(records)
    reviews=json.loads((root/"second_read_candidates.json").read_text())
    assert len(reviews)==59
    # D_partial only: extra detailed clause directions and exact numeric unit tags.
    # Do not override first-pass labels in A/B/C: these are separate ablations.
    for r in reviews:
        key=r["vote_id"]
        row=records[key]
        assert row["date"]==r["vote_date"] and not r["admitted"] and not r["exhaustive"]
        row["second_read"]=True
        row["clause_count"]=float(len(r["effects"]))
        row["clauses"]={DIR_FR[e["direction"]]+CLAUSE_FAM[e["instrument_family"]] for e in r["effects"]}
        # Distinguish typed quantitative clauses from raw mentions; preserve units.
        typed={}
        for e in r["effects"]:
            for n in e["numbers"]:
                if n.get("value") is None or not isinstance(n["value"],(float,int)):
                    continue
                unit=str(n.get("unit","")).lower()
                # Calendar years and calendar dates are NOT magnitudes.
                if unit in ("année","année civile ordinale") or not unit:
                    continue
                if unit=="pour cent":
                    unit="%"
                if unit=="an":
                    unit="ans"
                value=float(n["value"])
                if np.isfinite(value) and value>=0:
                    typed.setdefault(unit,[]).append(value)
        row["typed"]={u:(min(v),max(v),len(v)) for u,v in typed.items()}
    return records


def reversible(r):
    return len(r["action"])==1 and next(iter(r["action"])) in FLIP


def tags(r, arm, reverse=False):
    d=r["action"]
    pairs=r["pairs"]
    if reverse and reversible(r):
        d={FLIP[x] for x in d}
        pairs={FLIP.get(x[0],x[0])+x[1:] for x in pairs}
    result=set()
    if arm not in ("onehot","coverage_only"):
        result.update("action_"+v for v in d)
    if arm in ARMS[3:]:
        result.update("instrument_"+v for v in r["family"])
        result.update("pair_"+v for v in pairs)
    if arm in ("C_affected_groups","D_quantities","D_partial_clauses"):
        result.update("group_"+v for v in r["groups"])
    if arm=="D_partial_clauses":
        result.update("clause_"+v for v in r["clauses"])
    return result


def numeric_block(r, arm, typed_units):
    # Coverage flags form a separate control and are identical for all semantic arms.
    out=[float(r["legacy"]),float(r["anchor"]),float(r["action"]!={"u"}),
         float(bool(r["family"])),float(bool(r["groups"])),float(bool(r["quantities"])),
         float(r["second_read"]),float(np.isfinite(r["clause_count"]))]
    if arm in ("D_quantities","D_partial_clauses"):
        for u in UNITS:
            value=r["quantities"].get(u,(np.nan,np.nan,np.nan))
            out.extend(np.log1p(value))
    if arm=="D_partial_clauses":
        out.append(r["clause_count"])
        for u in typed_units:
            out.extend(np.log1p(r.get("typed",{}).get(u,(np.nan,np.nan,np.nan))))
    return out


def encoded(train, query, records, arm, reverse=False):
    tr=[records[k] for k in train]
    va=[records[k] for k in query]
    voc=sorted(set().union(*(tags(r,arm) for r in tr)))
    typed_units=sorted(set().union(*(set(r.get("typed",{})) for r in tr)))
    def block(rows, flip):
        return np.array([numeric_block(r,arm,typed_units)+[float(t in tags(r,arm,flip)) for t in voc]
                         for r in rows],dtype=float)
    return block(tr,False),block(va,reverse),voc


def self_test():
    r={"action":{"i"},"family":{"T"},"pairs":{"iT"},"groups":{"H"}}
    assert "pair_iT" in tags(r,"B_instrument")
    assert "pair_sT" in tags(r,"B_instrument",True)
    assert "instrument_T" in tags(r,"B_instrument",True)
    assert quantity_mentions("de 10 100 CHF à 25 000 CHF; 2 %")["c"]==(10100.,25000.,2)
    print("V42_SELF_TEST passed",flush=True)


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
    proto,fold,basis,heads,x,v=design
    tr,va=fold["train_ids"],fold["val_ids"]
    results={}
    dimensions={}
    for name in ARMS:
        arm="B_instrument" if name=="B_reversed_action" else name
        if name=="onehot":
            xx,vv=x,v
        else:
            extra, query, voc=encoded(tr,va,records,arm,name=="B_reversed_action")
            xx,vv=np.column_stack([x,extra]),np.column_stack([v,query])
        h=scaled_heads(proto,xx,heads,vv,"reg:squarederror")
        results[name]=reconstruct(h,basis,fold["val_idx"],fold["val_muni"])
        dimensions[name]=int(xx.shape[1])
        print("FIT",name,xx.shape,flush=True)
    return results,dimensions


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
    print("V42_SOURCE_GATE", manifest["dataset_sha256"], flush=True)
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
    records=load_legal(a.auxiliary)
    assert set(records)==set(corpus.index)
    assert all(records[k]["date"]==str(corpus.loc[k,"vote_date"].date()) for k in records)
    blocks, details, geometry, canton_rows = [], [], [], []
    dump(a.output/"coverage.json",{"objects":len(records),"legacy":sum(r["legacy"] for r in records.values()),"known_action":sum(r["action"]!={"u"} for r in records.values()),"single_reversible":sum(reversible(r) for r in records.values()),"known_instrument":sum(bool(r["family"]) for r in records.values()),"affected_group_proxy":sum(bool(r["groups"]) for r in records.values()),"quantity_mentions":sum(bool(r["quantities"]) for r in records.values()),"second_read":sum(r["second_read"] for r in records.values()),"independent_approval":0})
    with threadpool_limits(limits=2):
        for j, window in enumerate(plan["validation_windows"]):
            tick = time.monotonic()
            tr = data[data.vote_date.lt(window["start"])]
            ev = data[data.vote_date.between(window["start"], window["end"])].copy()
            outer = prepare_design(tr, ev, numeric, categorical, params, doc, extra, window["start"])
            assert outer[4].shape == [(240,365),(270,378),(282,382)][j]
            raw, dims = predict_variants(outer,records)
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
            print("V42_REFERENCE_GATE", window["name"], max_delta, flush=True)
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
            print("V42_FOLD_COMPLETE", window["name"], time.monotonic()-tick, flush=True)
            pd.DataFrame(geometry).to_csv(a.output/"dimensions.csv",index=False)
    # The candidate forecasts are all fixed before comparing outer metrics.
    predictions = pd.concat(blocks, ignore_index=True)
    assert len(predictions)==138868 and predictions.vote_id.nunique()==66 and predictions.vote_date.nunique()==23
    assert not predictions.duplicated(KEYS).any()
    pred_path = a.output / "predictions.parquet"
    predictions.to_parquet(pred_path, index=False)
    pred_hash = sha(pred_path)
    dump(a.output / "freeze.json", {"prediction_sha256": pred_hash, "script_sha256": sha(Path(__file__)),
                                    "arms": list(ARMS), "outer_population": len(predictions)})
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
    print("V42_CASES",detail[detail.vote_id.isin(["6330","6180","6130"])].to_json(orient="records"),flush=True)
    elig=detail[detail.reversible & detail.variant.isin(["B_instrument","B_reversed_action"])]
    print("V42_REVERSE",elig.groupby("variant")[list(METRICS)+["canton_corr"]].mean().reset_index().to_json(orient="records"),"n",elig.vote_id.nunique(),flush=True)
    print("V42_COVERAGE",(a.output/"coverage.json").read_text(),flush=True)
    print("V42_FOLDS",detail.groupby(["variant","fold"]).mae_pp.mean().reset_index().to_json(orient="records"),flush=True)
    for key in ("fold","domain","poll"):
        detail.groupby(["variant",key])[list(METRICS)].agg(["mean","size"]).to_csv(a.output/f"{key}_metrics.csv")
    dump(a.output/"manifest.json", {"status":"complete","prediction_sha256":pred_hash,"summary":summary.to_dict("records"),
                                 "input_sha256":manifest["dataset_sha256"],"script_sha256":sha(Path(__file__)),
                                 "source_projections_verified":True,"provisional_candidates_only":True,"new_promotion":False,"strict_forecast_ready":False})
    print("V42_SUMMARY",summary.to_json(orient="records"),flush=True)


if __name__ == "__main__":
    main()
