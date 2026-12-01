import ast, json, hashlib, time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor, __version__
from threadpoolctl import threadpool_limits
D=Path("data")
MODES=("median","mean","zero","native_nan")
LANGUAGES=("de","fr","it")
URBAN_LABELS=("rural","medium","large")
def load_functions(path, names):
    tree=ast.parse(Path(path).read_text())
    body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert len(body)==len(names)
    exec(compile(ast.Module(body=body,type_ignores=[]),path,"exec"),globals())
load_functions("sources/regional_anchor_v8.py",["shift_to"])
load_functions("sources/spatial_margins_v81.py",["contrast_system","observation_system","joint_adjust"])
load_functions("sources/enrichment_v1089.py",["anchor"])
load_functions("sources/expectations_v101.py",["multiscale"])
def enc(a,b,m):
    a,b=np.asarray(a,float).copy(),np.asarray(b,float).copy()
    if m!="native_nan":
        known=a[np.isfinite(a)]
        fill=0 if not len(known) or m=="zero" else (np.median(known) if m=="median" else np.mean(known))
        a[np.isnan(a)]=fill
        b[np.isnan(b)]=fill
    if not np.isfinite(a).any(): return a,b
    s=StandardScaler().fit(a[:,None])
    return s.transform(a[:,None]).ravel(),s.transform(b[:,None]).ravel()
def fit(x,z,t):
    result=[]
    mu,sd=t.mean(0),t.std(0)
    for j in range(t.shape[1]):
        if sd[j]<=1e-10:
            result.append(np.full(len(z),mu[j]))
            continue
        model=XGBRegressor(objective="reg:squarederror",base_score=0.0,tree_method="hist",n_estimators=300,max_depth=6,learning_rate=.03,reg_lambda=26.39595644479291,subsample=.8,colsample_bytree=.8,random_state=20261123,n_jobs=2)
        model.fit(x,(t[:,j]-mu[j])/sd[j])
        result.append(mu[j]+sd[j]*model.predict(z))
    return np.column_stack(result)
def margin(r,cols):
    a=r[cols].to_numpy(float)
    if np.isnan(a).all(): return None
    assert np.isfinite(a).all()
    return a
def run_fold(i):
    with threadpool_limits(limits=2):
        f=dict(np.load(D/f"fold_{i}.npz",allow_pickle=False))
        objects=pd.read_csv(D/"objects_raw.csv",dtype={"vote_id":str}).set_index("vote_id",verify_integrity=True)
        raw=pd.read_csv(D/"validation_predictions.csv.gz",dtype={"vote_id":str,"municipality_id":str})
        anchors=pd.read_csv(D/"poll_anchors.csv",dtype={"vote_id":str}).set_index("vote_id",verify_integrity=True)
        q=raw[raw.vote_id.isin(f["validation_ids"])].copy()
        assert q.vote_id.nunique()==len(f["validation_ids"])
        train=objects.loc[f["train_ids"]]; val=objects.loc[f["validation_ids"]]
        xx,zz=f["train_x"],f["validation_x"]
        columns=[(j,n.removeprefix("numeric__")) for j,n in enumerate(f["feature_names"]) if n.startswith("numeric__political_direction_")]
        assert len(columns)==13, columns
        for j,c in columns:
            a,b=enc(train[c],val[c],"median")
            np.testing.assert_allclose(a,xx[:,j],atol=1e-7,rtol=1e-7)
            np.testing.assert_allclose(b,zz[:,j],atol=1e-7,rtol=1e-7)
        print("MATRIX_GATE",i,len(columns),len(train),len(val),flush=True)
        r=[]
        for m in MODES:
            x,z=xx.copy(),zz.copy()
            if m!="median":
                for j,c in columns: x[:,j],z[:,j]=enc(train[c],val[c],m)
            h=fit(x,z,f["heads"])
            profiles=f["basis_mean"][None,:]+h[:,1:]@f["basis"]
            mp=pd.Index(f["municipalities"]); ids=pd.Index(f["validation_ids"])
            max_raw,max_final=0.,0.
            for vote,g in q.groupby("vote_id",sort=False):
                g=g.sort_values("municipality_id")
                v=ids.get_loc(vote)
                ix=mp.get_indexer(g.municipality_id)
                p=np.full(len(g),h[v,0],dtype=float)
                known=ix>=0
                p[known]+=profiles[v,ix[known]]
                p=np.clip(p,0,1)
                a=anchors.loc[vote]
                lm=margin(a,["language_de","language_fr","language_it"])
                um=margin(a,["habitat_rural","habitat_medium","habitat_large"])
                assert bool(g.poll_available.iloc[0])==bool(a.national_available)
                pred=anchor(p,g,g,lm,um)
                max_raw=max(max_raw,float(np.max(np.abs(p-g.raw_prediction.to_numpy()))))
                max_final=max(max_final,float(np.max(np.abs(pred-g.prediction.to_numpy()))))
                score,_=multiscale(g.yes_share,pred,g.weight,g.votes_yes,g.votes_no,g.canton)
                r.append({"fold":i,"variant":m,"vote_id":vote,"vote_date":g.vote_date.iloc[0],**score,"structural_mae_pp":float(100*np.abs(p-g.yes_share).mean()),"poll":bool(a.national_available),"n":len(g)})
            if m=="median":
                print("BASELINE_GATE",i,max_raw,max_final,flush=True)
                assert max_final<=2e-6 and max_raw<=2e-6,(i,max_raw,max_final)
            df=pd.DataFrame(r)
            scores=df[df.variant==m][["mae_pp","centered_mae_pp","national_mae_pp","canton_mae_pp","structural_mae_pp"]].mean().to_dict()
            print("FOLD",i,m,json.dumps(scores),flush=True)
        pd.DataFrame(r).to_csv(f"../fold_{i}_results.csv",index=False)
        return r
if __name__=="__main__":
    print("XGBoost",__version__,flush=True)
    manifest=json.loads(Path("manifest.json").read_text())
    for p,h in manifest["files_sha256"].items():
        assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,p
    print("HASH_GATE",len(manifest["files_sha256"]),flush=True)
    with ProcessPoolExecutor(max_workers=3) as executor:
        rows=sum(list(executor.map(run_fold,range(3))),[])
    df=pd.DataFrame(rows)
    df.to_csv("../object_metrics.csv",index=False)
    assert len(df)==264 and df.groupby("variant").n.sum().eq(138868).all()
    metrics=["mae_pp","centered_mae_pp","national_mae_pp","canton_mae_pp","structural_mae_pp"]
    summary=df.groupby("variant",sort=False)[metrics].mean().reindex(MODES)
    assert abs(summary.loc["median","mae_pp"]-6.950427808889042)<2e-4
    summary["delta_mae_pp"]=summary.mae_pp-summary.loc["median","mae_pp"]
    pivot=df.pivot(index=["vote_date","vote_id"],columns="variant",values="mae_pp")
    deltas=pivot.sub(pivot["median"],axis=0)
    groups=[g.to_numpy() for _,g in deltas.groupby(level=0)]
    rng=np.random.default_rng(20261123)
    draws=np.array([np.concatenate([groups[k] for k in rng.integers(0,len(groups),len(groups))]).mean(0) for _ in range(10000)])
    for j,m in enumerate(deltas.columns):
        summary.loc[m,["ci_low","ci_high"]]=np.quantile(draws[:,j],[.025,.975])
    summary.to_csv("../summary.csv")
    df.groupby(["variant","fold"])[metrics].mean().to_csv("../fold_metrics.csv")
    print("SUMMARY\n"+summary.to_string(),flush=True)
    print("FOLDS\n"+df.groupby(["variant","fold"]).mae_pp.mean().unstack().to_string(),flush=True)
    print("POLL\n"+df.groupby(["variant","poll"]).mae_pp.mean().unstack().to_string(),flush=True)
