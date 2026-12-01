"""Recalculate tables and vector figures from archived, scored municipality rows."""

from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
TAB = HERE / "tables"
FIG = HERE / "figures"
TAB.mkdir(exist_ok=True)
FIG.mkdir(exist_ok=True)
plt.rcParams.update(
    {
        "font.size": 9,
        "svg.fonttype": "none",
        "svg.hashsalt": "gml-v241",
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)
stats = pd.read_parquet(
    ROOT / "data/processed/ofs-votes/votes_communes.parquet",
    columns=["vote_id", "municipality_id", "municipality_name", "canton", "votes_yes", "votes_no"],
)
keys = ["vote_id", "municipality_id"]
for k in keys:
    stats[k] = stats[k].astype(str)
titles = (
    pd.read_parquet(ROOT / "data/processed/swissvotes/swissvotes_clean.parquet", columns=["vote_key", "titel_kurz_f"])
    .set_index("vote_key")
    .titel_kurz_f
)
summaries, objects, examples, territories = [], [], [], []
periods = [("dev", "predictions", "replay", "2016–2022"), ("test", "scored_predictions", "v241", "2023–2024")]
for phase, filename, final, period in periods:
    source = HERE / "evidence" / phase
    a = pd.read_parquet(source / (filename + ".parquet")).rename(columns={"reference_weight": "weight"})
    for k in keys:
        a[k] = a[k].astype(str)
    a = a.drop(columns=["votes_yes", "votes_no", "canton"], errors="ignore").merge(
        stats, on=keys, how="left", validate="one_to_one"
    )
    a["ballots"] = a.votes_yes + a.votes_no
    np.testing.assert_allclose(a.yes_share, a.votes_yes / a.ballots)
    a["constant"] = 0.5
    variants = {
        "constant": "Constante 50 %",
        "structural": "Structure seule",
        "margins_only": "Marges seules",
        "national_only": "National seul",
        "raw_v241": "Structure seule",
        final: "V24.1",
    }
    archived = pd.read_csv(source / "object_metrics.csv", dtype={"vote_id": str})
    for col, name in variants.items():
        if col not in a:
            continue
        e = (a[col] - a.yes_share) * 100
        b = a.assign(
            err=e,
            absolute=e.abs(),
            centered=(e - e.groupby(a.vote_id).transform("mean")).abs(),
            weighted=a.weight * a[col],
        )
        grouped = b.groupby("vote_id")
        m = grouped.agg(
            mae_pp=("absolute", "mean"),
            centered_mae_pp=("centered", "mean"),
            biais=("err", "mean"),
            n=("err", "size"),
            vote_date=("vote_date", "first"),
        )

        def aggregated(g):
            return 100 * (g.weighted.sum() / g.weight.sum() - g.votes_yes.sum() / g.ballots.sum()).abs()

        m["national_mae_pp"] = aggregated(grouped)
        m["canton_mae_pp"] = aggregated(b.groupby(["vote_id", "canton"])).groupby("vote_id").mean()
        metrics = ["mae_pp", "centered_mae_pp", "national_mae_pp", "canton_mae_pp"]
        if col != "constant":
            ref = archived.query("variant == @col").set_index("vote_id").loc[m.index]
            np.testing.assert_allclose(m[metrics].to_numpy(float), ref[metrics].to_numpy(float), atol=1e-8, rtol=0)
        summaries.append([period, name, *m[metrics].mean()])
        if col == final:
            spatial = b.groupby("vote_id")[[col, "yes_share"]].std()
            m["amplitude_relative"] = spatial[col] / spatial.yes_share
            m["correlation_spatiale"] = b.groupby("vote_id")[[col, "yes_share"]].corr().xs(col, level=1)["yes_share"]
            m["titre"] = titles.reindex(m.index).values
            assert m.titre.notna().all()
            objects.append(m.assign(periode=period).reset_index())
            a["erreur"] = e.abs()
            territories.append(b.groupby(["vote_id", "canton"]).absolute.mean().groupby("canton").mean().rename(period))
            examples.append(
                a[a.vote_id.eq("6620") & a.municipality_name.isin(["Lausanne", "Zürich", "Bern", "Lugano"])].copy()
            )
            if phase == "dev":
                bins = np.arange(0, 101, 5)
                counts, edges = np.histogram(100 * a.yes_share, bins)
                pd.DataFrame({"de": edges[:-1], "a": edges[1:], "effectif": counts}).to_csv(
                    TAB / "distribution.csv", index=False
                )
                fig, ax = plt.subplots(figsize=(5.9, 2.25), layout="constrained")
                ax.stairs(counts, edges, fill=True, color="#346681")
                ax.set(xlabel="Part communale de oui (%)", ylabel="Couples commune–objet", xlim=(0, 100))
                fig.savefig(FIG / "distribution.svg", metadata={"Date": None})
                plt.close(fig)
pd.DataFrame(summaries, columns=["Période", "Configuration", "Commune", "Centrée", "Suisse", "Canton"]).to_csv(
    TAB / "scores.csv", index=False, float_format="%.2f", decimal=","
)
o = pd.concat(objects)
o.to_csv(TAB / "objets.csv", index=False)
t = pd.concat(territories, axis=1)
t.to_csv(TAB / "cantons.csv")
ex = examples[-1][["municipality_name", "votes_yes", "votes_no", "yes_share", "v241", "erreur"]].copy()
ex[["yes_share", "v241"]] *= 100
ex.columns = ["Commune", "Oui", "Non", "Observé (%)", "Estimé (%)", "Écart (pt)"]
ex.to_csv(TAB / "exemples.csv", index=False, float_format="%.2f", decimal=",")
for col, xlab, file in [
    ("mae_pp", "Erreur absolue moyenne par objet (points)", "dispersion"),
    ("biais", "Erreur signée moyenne par objet (points)", "biais"),
]:
    fig, ax = plt.subplots(figsize=(3.25, 2.45), layout="constrained")
    for period, marker in zip(o.periode.unique(), ["o", "^"]):
        vals = np.sort(o.loc[o.periode.eq(period), col])
        ax.plot(vals, 100 * np.arange(1, len(vals) + 1) / len(vals), marker, ms=3, label=period)
    ax.legend(frameon=False, fontsize=8)
    ax.set(xlabel=xlab, ylabel="Objets cumulés (%)", ylim=(0, 103))
    fig.savefig(FIG / (file + ".svg"), metadata={"Date": None})
    plt.close(fig)
print(o.groupby("periode").mae_pp.describe().to_string())
print(ex.to_string(index=False))
# Sens majoritaire local comparé aux seuls autres suffrages du canton.
dev = pd.read_parquet(HERE / "evidence/dev/predictions.parquet", columns=keys)
for k in keys:
    dev[k] = dev[k].astype(str)
votes = dev.merge(stats, on=keys, validate="one_to_one")
net = votes.votes_yes - votes.votes_no
rest = net.groupby([votes.vote_id, votes.canton]).transform("sum") - net
usable = net.ne(0) & rest.ne(0)
votes["oppose"] = (net * rest).lt(0)
cases = votes.loc[usable].groupby(["municipality_id", "municipality_name", "canton"]).oppose.agg(["sum", "count"])
cases["fraction"] = cases["sum"] / cases["count"]
cases.sort_values("fraction", ascending=False).to_csv(TAB / "majorites_opposees.csv")
domains = (
    pd.read_csv(HERE / "evidence/dev/object_metrics.csv")
    .query('variant=="replay"')
    .groupby("domain")
    .mae_pp.agg(["count", "mean"])
)
domains.to_csv(TAB / "domaines.csv")

# Same bin edges and colour scale for both observed-versus-predicted maps.
from matplotlib.colors import BoundaryNorm
from matplotlib.cm import ScalarMappable

profiles = pd.read_parquet(HERE / "evidence/dev/predictions.parquet", columns=["vote_id", "yes_share", "replay"])
fig, axes = plt.subplots(1, 2, figsize=(6.2, 2.85), layout="constrained", sharex=True, sharey=True)
edges = np.arange(0, 101, 2)
norm = BoundaryNorm([1, 3, 6, 11, 21, 41, 81, 161, 321], 256, clip=True)
bins = []
for ax, vid, title in zip(
    axes, ["6190", "6210"], ["Loi sur les jeux d’argent", "Initiative pour des aliments équitables"]
):
    subset = profiles[profiles.vote_id.astype(str).eq(vid)]
    counts, _, _ = np.histogram2d(100 * subset.yes_share, 100 * subset.replay, bins=(edges, edges))
    for i, j in zip(*np.nonzero(counts)):
        bins.append([vid, edges[i], edges[j], int(counts[i, j])])
    ax.pcolormesh(edges, edges, np.ma.masked_equal(counts.T, 0), cmap="Blues", norm=norm, rasterized=False)
    ax.plot([0, 100], [0, 100], ":", color="#383838", lw=1)
    ax.set(aspect="equal", xlim=(0, 100), ylim=(0, 100), xlabel="Part observée (%)", title=title)
    ax.title.set_fontsize(8)
axes[0].set_ylabel("Part prédite (%)")
fig.colorbar(
    ScalarMappable(norm=norm, cmap="Blues"), ax=axes, label="Communes par case", ticks=[1, 6, 21, 81, 321], shrink=0.80
)
fig.savefig(FIG / "profils.svg", metadata={"Date": None})
plt.close(fig)
pd.DataFrame(bins, columns=["vote_id", "observe_de_pct", "predit_de_pct", "communes"]).to_csv(
    TAB / "profils.csv", index=False
)
