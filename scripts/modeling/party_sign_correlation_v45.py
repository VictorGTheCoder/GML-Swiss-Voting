"""V45: descriptive association of signed policy axes with party recommendations.

No municipal outcomes, no vote result fields, no model fit or test-period read.
V43 annotations are provisional, not independently reviewed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact

ROOT = Path("experiments/municipal_v43")
SOURCE = Path("data/processed/swissvotes/swissvotes_clean.parquet")
PARTIES = {"PLR":"fdp", "PDC":"cvp", "PS":"sps", "UDC":"svp", "PEV":"evp",
           "Verts":"gps", "PVL":"glp", "PBD":"bdp", "Centre":"mitte"}
START, END = pd.Timestamp("1990-01-01"), pd.Timestamp("2023-01-01")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collapse(states):
    states = set(states)
    if "x" in states or {"+", "-"} <= states:
        return "x"
    if "?" in states:
        return "?"
    if "+" in states:
        return "+"
    if "-" in states:
        return "-"
    return "="


def load():
    roster = pd.read_csv(ROOT/"source_roster.tsv", sep="\t", dtype=str)
    assert len(roster)==306 and roster.vote_id.is_unique
    roster["vote_date"] = pd.to_datetime(roster.vote_date)
    assert roster.vote_date.between(START, END, inclusive="left").all()
    book = json.loads((ROOT/"codebook.json").read_text())
    rows = []
    seen = set()
    for line in (ROOT/"signed_policy_candidates.txt").read_text().splitlines():
        if not line.strip():
            continue
        key,*tokens = line.split()
        assert key not in seen
        seen.add(key)
        leaves = {}
        for token in tokens:
            axis,state = token[:-1],token[-1]
            assert axis in book["leaves"] and axis not in leaves and state in {"+","-","?","=","x"}
            leaves[axis]=state
        groups = {}
        for axis,state in leaves.items():
            groups.setdefault(axis.split(".")[0],[]).append(state)
            rows.append({"vote_id":key,"level":"subtheme","axis":axis,"state":state})
        for axis,states in groups.items():
            rows.append({"vote_id":key,"level":"domain","axis":axis,"state":collapse(states)})
    assert seen==set(roster.vote_id)
    # Select only historical identity, date, nine explicit recommendations.
    columns = ["vote_key","vote_date"]+["p-"+p for p in PARTIES.values()]
    party = pd.read_parquet(SOURCE,columns=columns,filters=[("vote_date",">=",START),("vote_date","<",END)])
    party["vote_key"]=party.vote_key.astype(str)
    party=party.rename(columns={"vote_key":"vote_id"})
    assert party.vote_id.is_unique
    party=roster.merge(party,on=["vote_id","vote_date"],how="left",validate="one_to_one",indicator=True)
    assert party._merge.eq("both").all()
    party=party.drop(columns="_merge")
    for label,code in PARTIES.items():
        vals=pd.to_numeric(party["p-"+code],errors="coerce")
        party[label]=vals.map({1:1.,2:-1.})
    long=pd.DataFrame(rows).merge(party[["vote_id","vote_date",*PARTIES]],on="vote_id",validate="many_to_one")
    long["sign"]=long.state.map({"+":1.,"-":-1.})
    return party,long


def phi(a,b,c,d):
    # + sign/yes; + sign/no; - sign/yes; - sign/no.
    den=float((a+b)*(c+d)*(a+c)*(b+d))
    return float((a*d-b*c)/np.sqrt(den)) if den>0 else np.nan


def bh(values):
    values=np.asarray(values,float)
    order=np.argsort(values)
    ranks=np.arange(1,len(values)+1)
    ordered=np.minimum.accumulate((values[order]*len(values)/ranks)[::-1])[::-1].clip(0,1)
    out=np.empty_like(values)
    out[order]=ordered
    return out


def pair_stats(long):
    rows=[]
    for (level,axis),g in long.groupby(["level","axis"],sort=True):
        for party in PARTIES:
            sub=g.dropna(subset=["sign",party])
            a=int((sub.sign.eq(1)&sub[party].eq(1)).sum())
            b=int((sub.sign.eq(1)&sub[party].eq(-1)).sum())
            c=int((sub.sign.eq(-1)&sub[party].eq(1)).sum())
            d=int((sub.sign.eq(-1)&sub[party].eq(-1)).sum())
            n=a+b+c+d
            # Fixed minimum, not chosen based on correlation.
            eligible=n>=6 and min(a+b,c+d,a+c,b+d)>=2
            r=phi(a,b,c,d)
            p=float(fisher_exact([[a,b],[c,d]]).pvalue) if eligible else np.nan
            rows.append({"level":level,"axis":axis,"party":party,"n":n,
                         "signed_plus":a+b,"signed_minus":c+d,"party_yes":a+c,"party_no":b+d,
                         "plus_yes":a,"plus_no":b,"minus_yes":c,"minus_no":d,
                         "phi":r,"eligible":eligible,"p_fisher_nominal":p})
    frame=pd.DataFrame(rows)
    frame["q_bh_nominal"]=np.nan
    for level in ("domain","subtheme"):
        mask=frame.level.eq(level)&frame.eligible
        frame.loc[mask,"q_bh_nominal"]=bh(frame.loc[mask,"p_fisher_nominal"].to_numpy())
    return frame


def pooled_stats(long,pairs):
    rows=[]
    for level in ("domain","subtheme"):
        for party in PARTIES:
            supported=pairs.loc[pairs.level.eq(level)&pairs.party.eq(party)&pairs.eligible,"axis"].tolist()
            valid=long.loc[long.level.eq(level)&long.axis.isin(supported)].dropna(subset=["sign",party])
            if valid.empty:
                continue
            # Pooled within-axis Pearson: de-mean both variables separately per
            # axis. Direction may vary across policy axes, so cancellation
            # is possible. Do not treat the stacked rows as independent.
            x=valid.sign-valid.groupby("axis").sign.transform("mean")
            y=valid[party]-valid.groupby("axis")[party].transform("mean")
            r=float(np.dot(x,y)/np.sqrt(np.dot(x,x)*np.dot(y,y)))
            p=pairs.loc[pairs.level.eq(level)&pairs.party.eq(party)&pairs.eligible]
            rows.append({"level":level,"party":party,"axes":len(supported),
                         "rows":len(valid),"unique_objects":valid.vote_id.nunique(),
                         "within_axis_r":r,"mean_abs_phi":float(p.phi.abs().mean()),
                         "weighted_abs_phi":float(np.average(p.phi.abs(),weights=p.n))})
    return pd.DataFrame(rows)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    a=parser.parse_args()
    if a.output.exists() and any(a.output.iterdir()):
        raise FileExistsError("Preserve earlier results")
    a.output.mkdir(parents=True,exist_ok=True)
    assert phi(3,0,0,3)==1 and phi(0,3,3,0)==-1
    party,long=load()
    pairs=pair_stats(long)
    pooled=pooled_stats(long,pairs)
    pairs.to_csv(a.output/"pair_correlations.csv",index=False)
    pooled.to_csv(a.output/"within_axis_correlations.csv",index=False)
    # Descriptive contingency tables; only historical vote/date, annotations,
    # and explicit party recommendations. Never export actual vote outcomes.
    long.to_csv(a.output/"signed_party_rows.csv",index=False)
    elig=pairs[pairs.eligible].copy()
    coverage=[]
    for level,g in pairs.groupby("level"):
        e=g[g.eligible]
        coverage.append({"level":level,"axes":int(g.axis.nunique()),"tested_pairs":len(e),
                         "tested_axes":int(e.axis.nunique()),"median_abs_phi":float(e.phi.abs().median()),
                         "pairs_abs_phi_ge_0_5":int(e.phi.abs().ge(.5).sum()),
                         "pairs_q_lt_0_05":int(e.q_bh_nominal.lt(.05).sum())})
    examples=elig.assign(abs_phi=elig.phi.abs()).sort_values(["level","abs_phi","n"],ascending=[True,False,False])
    # Output the most supported combinations and the strongest eligible
    # associations. All pair counts and corrections remain available.
    def records(df):
        return json.loads(df.to_json(orient="records",double_precision=12))
    result={"status":"complete","objects":len(party),"dates":int(party.vote_date.nunique()),
            "source_sha256":digest(SOURCE),
            "annotation_sha256":{p:digest(ROOT/p) for p in ("source_roster.tsv","signed_policy_candidates.txt","codebook.json")},
            "coverage":coverage,"recommendation_coverage":{p:int(party[p].notna().sum()) for p in PARTIES},
            "pooled":records(pooled),
            "examples":records(examples.groupby("level",sort=False).head(12)),
            "tax_income":records(pairs[pairs.axis.eq("tax.income")]),
            "mig_entry":records(pairs[pairs.axis.eq("mig.entry")]),
            "soc_retirement":records(pairs[pairs.axis.eq("soc.retirement")]),
            "known_sign_objects":int(long.loc[long.sign.notna(),"vote_id"].nunique()),
            "no_vote_outcomes_read":True,"provisional_annotations":True,
            "eligibility":"n >= 6, >= 2 in both sign classes and both recommendation classes",
            "limitations":"Fisher and BH nominal, not date-cluster adjusted; correlations descriptive. Multi-axis objects repeat across axes. Missing/nonbinary recommendations and unknown/mixed/maintenance signs excluded. V43 labels not independently reviewed. Within-axis phi measures association, not equivalence or predictive sufficiency."}
    (a.output/"manifest.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("V45_SUMMARY",json.dumps(result,allow_nan=False),flush=True)


if __name__=="__main__":
    main()
