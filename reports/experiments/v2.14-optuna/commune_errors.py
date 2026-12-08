import numpy as np
import pandas as pd

pd.set_option("display.width", 200)
p = pd.read_parquet("reports/final/evidence/dev/predictions.parquet")
s = pd.read_parquet("data/processed/modeling/municipal_structured.parquet")
p["y"] = p.yes_share.astype(float)
p["e"] = 100 * (p.replay - p.y)          # signed error, pp
p["ae"] = p.e.abs()
# split error: object-wide bias (national level) vs commune residual
p["obj_bias"] = p.groupby("vote_id").e.transform("mean")
p["r"] = p.e - p.obj_bias
cols = ["municipality_id","vote_id","canton","statpop_pop_total","statpop_share_foreign","statpop_share_65_plus",
        "party_share_udc","party_share_ps","party_share_plr","party_share_verts","urban_rural","language_region",
        "history_n_objects","object_legal_form","object_domain_1"]
d = p.merge(s[cols], on=["municipality_id","vote_id"], how="left")
print("join coverage", d.canton.notna().mean(), "MAE", d.groupby("vote_id").ae.mean().mean())

c = d.groupby("municipality_id").agg(mae=("ae","mean"), bias=("r","mean"), sd=("r","std"), n=("ae","size"),
        pop=("statpop_pop_total","median"), canton=("canton","last"), lang=("language_region","last"),
        urban=("urban_rural","last"), foreign=("statpop_share_foreign","median"), old=("statpop_share_65_plus","median"),
        udc=("party_share_udc","median"), ps=("party_share_ps","median"), verts=("party_share_verts","median"),
        hist=("history_n_objects","min"), weight=("reference_weight","median"))
c["abs_bias"] = c.bias.abs()
print("\ncommunes", len(c), "objects/commune min", c.n.min())
print("\n== worst 25 communes")
print(c.sort_values("mae", ascending=False).head(25).round(2).to_string())

c["pop_bin"] = pd.qcut(c["pop"], 10)
print("\n== by population decile: MAE, |bias| (persistent), sd (noise)")
print(c.groupby("pop_bin", observed=True)[["mae","abs_bias","sd"]].mean().round(2).to_string())
for k in ["lang","urban","canton"]:
    print(f"\n== by {k}")
    print(c.groupby(k)[["mae","abs_bias","sd"]].agg(["mean"]).round(2).assign(n=c.groupby(k).size()).sort_values(("mae","mean"),ascending=False).to_string())

# what share of commune error is persistent bias vs per-object noise
print("\nvar(r) total %.2f, var of commune means %.2f -> persistent share %.0f%%" %
      (d.r.var(), c.bias.var(), 100 * c.bias.var() / d.r.var()))

print("\n== Spearman with commune MAE / persistent bias")
num = ["pop","foreign","old","udc","ps","verts","hist","weight"]
print(pd.DataFrame({"mae": c[num].corrwith(c.mae, method="spearman"),
                    "abs_bias": c[num].corrwith(c.abs_bias, method="spearman"),
                    "bias(signed)": c[num].corrwith(c.bias, method="spearman")}).round(3).to_string())

# sampling noise floor: binomial sd of yes share given voters (reference_weight ~ valid votes?)
w = d.reference_weight.clip(lower=1)
d["noise_pp"] = 100 * np.sqrt(d.y * (1 - d.y) / w)
print("\nmedian reference_weight", w.median(), "| mean binomial noise pp", d.noise_pp.mean().round(2))

# is the residual low-rank? (would more PCA heads help)
R = d.pivot_table(index="municipality_id", columns="vote_id", values="r").dropna()
sv = np.linalg.svd(R.to_numpy() - R.to_numpy().mean(0), compute_uv=False) ** 2
print("\nresidual matrix", R.shape, "variance share of top 10 SVs:", np.round(sv[:10] / sv.sum(), 3))

# persistence over time: does a commune's bias in fold 1 predict its bias in fold 3?
d["period"] = pd.cut(d.vote_date, pd.to_datetime(["2016-01-01","2019-01-01","2021-01-01","2023-01-01"]), labels=["16-18","19-20","21-22"])
b = d.groupby(["municipality_id","period"], observed=True).r.mean().unstack()
print("\ncommune bias correlation across periods\n", b.corr().round(2).to_string())

print("\n== objects with largest commune residual (centered MAE)")
o = d.groupby("vote_id").agg(date=("vote_date","first"), mae=("ae","mean"), resid=("r", lambda x: x.abs().mean()),
        bias=("obj_bias","first"), form=("object_legal_form","first"), dom=("object_domain_1","first"))
print(o.sort_values("resid", ascending=False).head(12).round(2).to_string())
print(o.groupby("form")[["mae","resid"]].mean().round(2).assign(n=o.groupby("form").size()).to_string())
c.drop(columns="pop_bin").to_csv("commune_errors.csv")
