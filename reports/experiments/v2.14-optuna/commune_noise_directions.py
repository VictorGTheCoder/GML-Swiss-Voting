import numpy as np
import pandas as pd

pd.set_option("display.width", 200)
# 1) noise floor on test (has real vote counts): E|y_obs - y_true| for binomial noise
t = pd.read_parquet("reports/final/evidence/test/scored_predictions.parquet")
t["n"] = (t.votes_yes + t.votes_no).astype(float)
t["y"] = t.yes_share.astype(float)
t["floor"] = 100 * np.sqrt(2/np.pi) * np.sqrt(t.y*(1-t.y)/t.n)
t["ae"] = 100*(t.v241 - t.y).abs()
print("test: MAE %.2f, binomial noise floor %.2f pp; ratio voters/weight median %.2f" % (
    t.groupby("vote_id").ae.mean().mean(), t.groupby("vote_id").floor.mean().mean(), (t.n/t.weight).median()))
t["nbin"] = pd.qcut(t.n, 10)
print(t.groupby("nbin", observed=True)[["ae","floor"]].mean().round(2).to_string())

# 2) dev: same floor using weight*turnout ratio
p = pd.read_parquet("reports/final/evidence/dev/predictions.parquet")
s = pd.read_parquet("data/processed/modeling/municipal_structured.parquet")
p["y"] = p.yes_share.astype(float)
p["e"] = 100*(p.replay-p.y)
ratio = (t.n/t.weight).median()
p["floor"] = 100*np.sqrt(2/np.pi)*np.sqrt(p.y*(1-p.y)/(p.reference_weight*ratio).clip(lower=1))
print("\ndev: MAE %.2f, est. noise floor %.2f" % (p.e.abs().mean(), p.floor.mean()))
# 3) amplitude: per object slope of centered truth on centered prediction (>1 = predictions too flat)
p["pc"] = p.replay - p.groupby("vote_id").replay.transform("mean")
p["yc"] = p.y - p.groupby("vote_id").y.transform("mean")
sl = p.groupby("vote_id").apply(lambda g: (g.pc*g.yc).sum()/(g.pc**2).sum(), include_groups=False)
print("\nper-object amplitude slope: median %.2f, IQR %.2f-%.2f, share>1: %.0f%%" % (sl.median(), sl.quantile(.25), sl.quantile(.75), 100*(sl>1).mean()))
# 4) top residual direction: which communes load on it
p["r"] = p.e - p.groupby("vote_id").e.transform("mean")
R = p.pivot_table(index="municipality_id", columns="vote_id", values="r").dropna()
U, S_, Vt = np.linalg.svd(R - R.mean(0), full_matrices=False)
f = s.sort_values("vote_date").groupby("municipality_id").last()
L = pd.DataFrame(U[:, :3]*S_[:3], index=R.index, columns=["sv1","sv2","sv3"]).join(f[["statpop_pop_total","statpop_share_foreign","party_share_udc","party_share_ps","party_share_verts","party_share_plr","party_share_pvl","statpop_share_65_plus"]])
L["fr"] = (f.language_region.astype(str)=="2").astype(float)
L["it"]=(f.language_region.astype(str)=="3").astype(float)
L["urban"] = f.urban_rural.astype(float)
L["logpop"]=np.log(L.statpop_pop_total)
print("\nSpearman of residual SV loadings with commune features")
print(L.drop(columns=["sv1","sv2","sv3","statpop_pop_total"]).corrwith(L.sv1, method="spearman").to_frame("sv1")
      .join(L.drop(columns=["sv1","sv2","sv3","statpop_pop_total"]).corrwith(L.sv2, method="spearman").rename("sv2"))
      .join(L.drop(columns=["sv1","sv2","sv3","statpop_pop_total"]).corrwith(L.sv3, method="spearman").rename("sv3")).round(2).to_string())
print("\nobjects most on sv1:", pd.Series(Vt[0], R.columns).abs().sort_values(ascending=False).head(8).round(2).to_dict())
