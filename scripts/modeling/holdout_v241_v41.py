"""Frozen comparison of V24.1 and V41 (50/50 PLS2-10 mean) on 2023-2024.

Explicit user-authorized opening of the reserved period. Earlier V2 work had
already exposed 2023-2025, so this is NOT a pristine independent test.
No search, refitting on test outcomes or rolling test-history features.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from scripts.common.config import ROOT
from scripts.integration.build_modeling_dataset import (
    DEMOGRAPHICS,
    FLAGS,
    OBJECT_FIELDS,
    SOURCES,
    asof_join,
    clean_outcomes,
)
from scripts.modeling.acquire_v9 import TEXT_ROOT
from scripts.modeling.audit_xgboost_capacity import reconstruct
from scripts.modeling.development_boundary_v292 import OFS, SWISS, TITLES, compare_control, prepare
from scripts.modeling.enrichment_experiment_v3 import baseline_features
from scripts.modeling.enrichment_v1089 import anchor
from scripts.modeling.ensemble_v1010 import KEYS, read_artifact
from scripts.modeling.expectations_v101 import multiscale
from scripts.modeling.hybrid_pls_level_v41 import fit_pls, hybrid_heads, prepare_design
from scripts.modeling.isolated_replay_v296 import verify_auxiliary, verify_supplement
from scripts.modeling.political_features_v2 import SOURCE_FIELDS, add_political_features
from scripts.modeling.poll_anchor import add_poll_features
from scripts.modeling.poll_calibration_v8 import prior_poll_data
from scripts.modeling.procedure_v113 import INSTITUTION, RAW, match_procedure, parse_date
from scripts.modeling.robust_v241 import scaled_heads
from scripts.modeling.semantic_poll_comparison_v4 import sha
from scripts.modeling.semantic_training_v5 import PLAN
from scripts.modeling.spatial_margins_v81 import CROSSWALK, REGIONS
from scripts.modeling.text_v108 import pick_pages

START = pd.Timestamp("2023-01-01")
END = pd.Timestamp("2025-01-01")
FILTER = [("vote_date", ">=", START), ("vote_date", "<", END)]
MODELS = ("v241", "v41")
METRICS = ("mae_pp", "centered_mae_pp", "national_mae_pp", "canton_mae_pp")


def dump(path, x):
    path.write_text(json.dumps(x, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")


def test_procedure(raw):
    # Identical V11.3 institutional formulas; only the allowed date boundary
    # differs. No vote outcomes or post-vote procedural data are read.
    day = pd.to_datetime(raw.vote_date)
    parliament = parse_date(raw["dat-parl"])
    known = parliament.lt(day)
    pa = pd.to_numeric(raw["pa-iv"], errors="coerce").astype(float)
    out = raw[["vote_key", "vote_date"]].copy()
    out["vote_key"] = out.vote_key.astype(str)
    out["parliamentary_initiative"] = pa.where(pa.isin([0, 1]) & known)
    shares = {}
    for chamber, seats in (("nr",200),("sr",46)):
        y = pd.to_numeric(raw[chamber+"ja"], errors="coerce").astype(float)
        n = pd.to_numeric(raw[chamber+"nein"], errors="coerce").astype(float)
        total = y+n
        valid = known & y.ge(0) & n.ge(0) & total.gt(0) & total.le(seats)
        shares[chamber] = (y/total.where(valid)).where(valid)
        out[chamber+"_binary_seat_fraction"] = (total/seats).where(valid)
    out["chamber_share_gap"] = (shares["nr"]-shares["sr"]).abs()
    return out


def query_table(root):
    # OFS keys/eligibility flags establish the scoring roster only. No vote
    # counts or shares are read here. Validity flags are not predictors.
    keys = [*KEYS,"vote_key","canton"]
    ev = pd.read_parquet(root/SOURCES["ofs"], columns=list(dict.fromkeys(keys+FLAGS)), filters=FILTER)
    for flag in FLAGS:
        ev = ev.loc[ev[flag].eq(False).fillna(False)].copy()
    ev = ev[keys].copy()
    for c in ("vote_id","municipality_id","vote_key"):
        ev[c] = ev[c].astype(str)
    if ev.empty or ev.duplicated(KEYS).any() or not ev.vote_date.between(START,END,inclusive="left").all():
        raise ValueError("Invalid test roster")
    fields = list(dict.fromkeys([*SWISS,*SOURCE_FIELDS,*TITLES,*RAW]))
    import pyarrow.parquet as pq
    names = set(pq.read_schema(root/SOURCES["swissvotes"]).names)
    sv = pd.read_parquet(root/SOURCES["swissvotes"], columns=[c for c in fields if c in names], filters=FILTER)
    sv["vote_key"] = sv.vote_key.astype(str)
    meta = sv[["vote_key","vote_date",*OBJECT_FIELDS]].rename(columns=OBJECT_FIELDS)
    for col in OBJECT_FIELDS.values():
        meta[col] = meta[col].astype("string")
    ev = ev.merge(meta,on=["vote_key","vote_date"],how="left",validate="many_to_one",indicator=True)
    if not ev._merge.eq("both").all():
        raise ValueError("Test Swissvotes keys/dates mismatch")
    ev = ev.drop(columns="_merge")
    ev["feature_cutoff"] = ev.vote_date-pd.Timedelta(days=1)
    stats = pd.read_parquet(root/SOURCES["statpop"],
                          columns=["municipality_id","year","available_from",*DEMOGRAPHICS],
                          filters=[("available_from","<",END)])
    stats = stats.rename(columns={"year":"statpop_year","available_from":"statpop_selection_from",
                                   **{c:"statpop_"+c for c in DEMOGRAPHICS}})
    ev = asof_join(ev,stats,"statpop_selection_from")
    ev, _ = add_political_features(ev,sv)
    ev["municipality_id"] = ev.municipality_id.astype(str)
    ev = ev.sort_values(["vote_date","vote_id","municipality_id"]).reset_index(drop=True)
    proc = ev[["vote_id","vote_key","vote_date"]].drop_duplicates()
    proc = proc.merge(test_procedure(sv[RAW]),on=["vote_key","vote_date"],validate="one_to_one",how="left")
    if len(proc)!=ev.vote_id.nunique():
        raise ValueError("Test procedure roster mismatch")
    return ev,sv,proc.set_index("vote_id")[INSTITUTION]


def test_corpus(ev, sv, output):
    roster = ev[["vote_id","vote_key","vote_date"]].drop_duplicates()
    roster = roster.merge(sv[["vote_key","vote_date","titel_off_f","titel_kurz_f"]],
                          on=["vote_key","vote_date"],validate="one_to_one")
    src = pd.read_parquet(TEXT_ROOT/"sources.parquet",columns=["source_id","pdf_sha256","vote_date","official_url","language"])
    src["vote_date"] = pd.to_datetime(src.vote_date)
    src = src[src.vote_date.between(START,END,inclusive="left") & src.language.eq("fr")
              & src.official_url.str.match(r"^https://(?:www\.)?bk\.admin\.ch/",na=False)]
    obj = pd.read_parquet(TEXT_ROOT/"objects.parquet",columns=["vote_id","vote_date","source_id","pdf_sha256"])
    obj["vote_date"] = pd.to_datetime(obj.vote_date)
    obj["vote_id"] = obj.vote_id.astype(str)
    obj = obj[obj.vote_date.between(START,END,inclusive="left")]
    roster = roster.merge(obj,on=["vote_id","vote_date"],how="left",validate="one_to_one")
    pages = pd.read_parquet(TEXT_ROOT/"pages.parquet",
                           columns=["source_id","pdf_sha256","page_number","text","method","status"],
                           filters=[("source_id","in",src.source_id.unique().tolist())]) if len(src) else pd.DataFrame()
    rows, evidence = [], []
    for day, group in roster.groupby("vote_date"):
        approved = {}
        ds = src[src.vote_date.eq(day)]
        if len(ds)==1:
            source = ds.iloc[0]
            eligible = group[group.source_id.eq(source.source_id) & group.pdf_sha256.eq(source.pdf_sha256)]
            aliases = {str(r.vote_id):[str(t) for t in (r.titel_off_f,r.titel_kurz_f) if pd.notna(t)] for r in group.itertuples()}
            p = pages[pages.source_id.eq(source.source_id) & pages.pdf_sha256.eq(source.pdf_sha256) & pages.text.notna()]
            if p.page_number.duplicated().any():
                raise ValueError("Ambiguous brochure page numbers")
            approved = {k:v for k,v in pick_pages(p.to_dict("records"),aliases).items() if k in set(eligible.vote_id)}
        for r in group.itertuples():
            title = str(r.titel_off_f if pd.notna(r.titel_off_f) else r.titel_kurz_f)
            match = approved.get(r.vote_id)
            rows.append({"vote_id":r.vote_id,"vote_date":day,"title_text":title,
                         "document_text":title+"\n"+match["text"] if match else title,"usable_summary":bool(match)})
            evidence.append({"vote_id":r.vote_id,"vote_date":str(day.date()),"title":title,
                             "matched":bool(match),"page":match["page"] if match else None,
                             "source_url":str(ds.iloc[0].official_url) if match else None,
                             "pdf_sha256":str(ds.iloc[0].pdf_sha256) if match else None})
    pd.DataFrame(evidence).to_csv(output/"test_document_coverage.csv",index=False)
    return pd.DataFrame(rows).set_index("vote_id",verify_integrity=True)


def bootstrap(detail, model, metric):
    p = detail.pivot(index=["vote_date","vote_id"],columns="variant",values=metric)
    dif = (p["v241"]-p[model]).to_numpy()
    days, idx = np.unique(p.index.get_level_values("vote_date"),return_inverse=True)
    rng = np.random.default_rng(20261130)
    draws = rng.integers(0,len(days),size=(5000,len(days)))
    result = [np.average(dif,weights=np.bincount(d,minlength=len(days))[idx]) for d in draws]
    return [float(v) for v in np.quantile(result,[.025,.975])]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base","sources","auxiliary","output","audit-dir"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists() and any(a.output.iterdir()):
        raise FileExistsError("Preserve earlier test evaluation")
    a.output.mkdir(parents=True,exist_ok=True)
    dump(a.output/"protocol.json",{
        "train_start":"1990-01-01","train_end":"2022-12-31",
        "test_start":"2023-01-01","test_end":"2024-12-31",
        "models":["V24.1","V41 blend_pls2_xgb_10 (50/50 level; five original contrasts)"],
        "selected_before_test":True,"no_test_tuning":True,"old_v2_test_exposure":True,
        "geographic_poll_policy":"Archived regional/settlement sources end in 2022; no unavailable margins invented",
        "primary_metric":"Macro-object municipal MAE in percentage points",
        "source_code_sha256":sha(Path(__file__))})
    verify_auxiliary(a.auxiliary,json.loads((a.audit_dir/"V29.5c-results.json").read_text()))
    verify_supplement(a.sources,json.loads((a.audit_dir/"V29.4-results.json").read_text()))
    table, manifest = prepare(a.sources,a.base)
    pin = json.loads((a.audit_dir/"V29.2-results.json").read_text())
    assert manifest["sources"]==pin["source_projections"]
    compare_control(table,read_artifact(a.auxiliary/"frozen",["yes_share","reference_weight"]))
    numeric,categorical=baseline_features(manifest)
    assert (len(numeric),len(categorical))==(19,23)
    tr=table[table.vote_date.ge("1990-01-01")].copy()
    del table
    tr["vote_id"]=tr.vote_id.astype(str)
    tr["municipality_id"]=tr.municipality_id.astype(str)
    assert tr.vote_date.max()<START and tr.vote_id.nunique()==306
    root=ROOT/"data/processed"
    ev,sv,extra_test=query_table(root)
    assert not set(tr.vote_id).intersection(ev.vote_id)
    assert ev.vote_id.nunique()==15 and ev.vote_date.nunique()==5
    extra_train=match_procedure(tr,pd.read_parquet(a.sources/"supplement/procedure.parquet",columns=RAW))[INSTITUTION]
    extra=pd.concat([extra_train,extra_test],verify_integrity=True)
    doc=pd.read_parquet(a.auxiliary/"text/text_corpus.parquet").set_index("vote_id",verify_integrity=True)
    doc.index=doc.index.astype(str)
    doc["vote_date"]=pd.to_datetime(doc.vote_date)
    doc=doc[["title_text","vote_date","document_text","usable_summary"]]
    testdoc=test_corpus(ev,sv,a.output)
    doc=pd.concat([doc,testdoc],verify_integrity=True)
    print("TEST_INPUT",json.dumps({"train_objects":tr.vote_id.nunique(),"test_objects":ev.vote_id.nunique(),
                                   "test_rows":len(ev),"test_dates":ev.vote_date.nunique(),
                                   "test_brochures":int(testdoc.usable_summary.sum())}),flush=True)
    # National source already captured with date/title-reviewed mappings.
    poll_path=ROOT/"data/external/polls/srg_gfs_polls.csv"
    national=pd.read_csv(poll_path,dtype={"vote_key":str})
    national=national[pd.to_datetime(national.vote_date).between(START,END,inclusive="left")].copy()
    ev,poll_audit=add_poll_features(ev,national)
    typ=pd.read_parquet(a.sources/"supplement/typology_labels.parquet")
    typ["municipality_id"]=typ.municipality_id.astype(str)
    typ["language"]=typ.language_region.astype(str).map(REGIONS).fillna("other")
    typ["urban"]=typ.urban_rural.astype(str).map(CROSSWALK).fillna("other")
    ev=ev.merge(typ[["municipality_id","language","urban"]],on="municipality_id",validate="many_to_one",how="left")
    ev[["language","urban"]]=ev[["language","urban"]].fillna("other")
    ev["weight"]=(ev.statpop_pop_total*(1-ev.statpop_share_foreign)*(1-ev.statpop_share_0_19)).fillna(0)
    params=json.loads(PLAN.read_text())["regressor_parameters"]
    # Use exactly the validated V41 design and estimator with fixed cutoff.
    with threadpool_limits(limits=2):
        design=prepare_design(tr,ev,numeric,categorical,params,doc,extra,START)
        proto,fold,basis,heads,x,v,full_x,full_v=design
        assert x.shape[0]==306 and v.shape[0]==15
        original=scaled_heads(proto,x,heads,v,"reg:squarederror")
        pls,_,_=fit_pls(full_x,heads,40)
        xx,vv=pls.transform(full_x)[:,:10],pls.transform(full_v)[:,:10]
        level=scaled_heads(proto,xx,heads[:,:1],vv,"reg:squarederror")[:,0]
        hybrid=hybrid_heads(original,.5*(original[:,0]+level))
        raw_a=reconstruct(original,basis,fold["val_idx"],fold["val_muni"])
        raw_b=reconstruct(hybrid,basis,fold["val_idx"],fold["val_muni"])
    ev=ev.assign(raw_v241=raw_a,raw_v41=raw_b)
    blocks,coverage=[],[]
    for vote,g in ev.groupby("vote_id",sort=False):
        g=g.sort_values("municipality_id").copy()
        day=g.vote_date.iloc[0]
        key=g.vote_key.iloc[0]
        rows=national[national.vote_key.eq(key)]
        prior=prior_poll_data(rows,day) if len(rows) else None
        if bool(g.poll_available.iloc[0]) != (prior is not None):
            raise ValueError("National poll admissibility mismatch")
        if prior is not None:
            assert g.weight.sum()>0
            target=prior["frozen"]
            f=pd.DataFrame({"v8_reference":np.full(len(g),target)})
        else:
            target=None
            f=None
        # Exact same anchor function. Regional and settlement archives have
        # no admitted 2023-2024 observations. Missing-margin fallback is None.
        b=g[KEYS+["weight","canton","raw_v241","raw_v41"]].copy()
        b["v241"]=anchor(g.raw_v241.to_numpy(float),g,f,None,None)
        b["v41"]=anchor(g.raw_v41.to_numpy(float),g,f,None,None)
        b["poll_available"]=prior is not None
        if prior is not None:
            for model in MODELS:
                assert abs(np.average(b[model],weights=b.weight)-target)<1e-8
        blocks.append(b)
        coverage.append({"vote_id":vote,"vote_key":key,"vote_date":str(day.date()),
                         "poll_available":prior is not None,"waves":len(rows),
                         "national_target":target,"language_available":False,"settlement_available":False,
                         "brochure_available":bool(testdoc.loc[vote,"usable_summary"])})
    forecasts=pd.concat(blocks,ignore_index=True)
    assert len(forecasts)==len(ev) and not forecasts.duplicated(KEYS).any()
    pred=a.output/"predictions_frozen.parquet"
    forecasts.to_parquet(pred,index=False)
    pd.DataFrame(coverage).to_csv(a.output/"coverage.csv",index=False)
    freeze={"prediction_sha256":sha(pred),"training_data_sha256":manifest["dataset_sha256"],
            "historical_corpus_sha256":sha(a.auxiliary/"text/text_corpus.parquet"),
            "national_poll_source_sha256":sha(poll_path),"design_shape":list(x.shape),
            "objects":int(forecasts.vote_id.nunique()),"dates":int(forecasts.vote_date.nunique()),
            "rows":len(forecasts),"test_targets_read_before_freeze":False,
            "contrast_heads_identical":True}
    dump(a.output/"freeze.json",freeze)
    print("TEST_FREEZE",json.dumps(freeze),flush=True)

    # First read of reserved vote counts, only after the prediction file is frozen.
    raw=pd.read_parquet(root/SOURCES["ofs"],columns=OFS,filters=FILTER)
    actual,exclusions=clean_outcomes(raw)
    for c in ("vote_id","municipality_id"):
        actual[c]=actual[c].astype(str)
    scored=forecasts.merge(actual[KEYS+["yes_share","votes_yes","votes_no"]],
                           on=KEYS,how="inner",validate="one_to_one")
    if len(scored)!=len(actual):
        raise ValueError("Test eligible outcomes missing predictions")
    details=[]
    for vote,g in scored.groupby("vote_id"):
        for model in (*MODELS,"raw_v241","raw_v41"):
            metrics,_=multiscale(g.yes_share,g[model],g.weight,g.votes_yes,g.votes_no,g.canton.astype(str))
            details.append({"variant":model,"vote_id":vote,"vote_date":str(g.vote_date.iloc[0].date()),
                            "poll_available":bool(g.poll_available.iloc[0]),**metrics})
    detail=pd.DataFrame(details)
    detail.to_csv(a.output/"object_metrics.csv",index=False)
    scored.to_parquet(a.output/"scored_predictions.parquet",index=False)
    summary=detail.groupby("variant")[list(METRICS)].mean().reset_index()
    summary.to_csv(a.output/"summary.csv",index=False)
    date=detail.groupby(["variant","vote_date"])[list(METRICS)].mean().reset_index()
    date.to_csv(a.output/"date_metrics.csv",index=False)
    result={"status":"complete","rows":len(scored),"objects":scored.vote_id.nunique(),
            "dates":scored.vote_date.nunique(),"prediction_rows":len(forecasts),
            "excluded_after_freeze":len(forecasts)-len(scored),"exclusions":exclusions,
            "poll_objects":sum(r["poll_available"] for r in coverage),
            "brochure_objects":int(testdoc.usable_summary.sum()),
            "language_objects":0,"settlement_objects":0,
            "gain_ci_date_bootstrap":bootstrap(detail,"v41","mae_pp"),
            "max_model_difference_pp":float(100*np.abs(scored.v41-scored.v241).max()),
            "summary":summary.to_dict("records"),"date_metrics":date.to_dict("records"),
            "coverage":coverage,"strict_forecast_ready":False,"independent_final_test":False}
    assert sha(pred)==freeze["prediction_sha256"]
    dump(a.output/"manifest.json",result)
    print("HOLDOUT_SUMMARY",json.dumps(result,ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
