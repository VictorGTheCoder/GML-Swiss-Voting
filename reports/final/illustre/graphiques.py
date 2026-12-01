"""Figures du rapport illustré. Toutes les valeurs tracées viennent du projet."""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
LONG = HERE.parent
DATA = HERE.parents[2] / "data"
FIG = HERE / "figures"
FIG.mkdir(exist_ok=True)
TEAL = "#126862"
BLUE = "#355684"
ORANGE = "#a24d21"
GRAY = "#c9d0d3"
BLACK = "#183436"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.labelcolor": BLACK,
        "text.color": BLACK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#a8b4b6",
        "ytick.major.size": 0,
        "svg.fonttype": "none",
        "svg.hashsalt": "guide-v241",
    }
)


def local(name):
    return pd.read_csv(HERE / "donnees" / (name + ".csv"))


def panel(h, n=1, widths=None):
    fig, axs = plt.subplots(1, n, figsize=(7.45, h), layout="constrained", width_ratios=widths, squeeze=False)
    return fig, axs[0]


def save(fig, name):
    fig.savefig(FIG / (name + ".svg"), metadata={"Date": None})
    plt.close(fig)


def fr(v):
    return f"{v:.1f}".replace(".", ",")


def bars(ax, labels, values, unit, color=TEAL):
    ax.barh(labels, values, color=color, height=0.60)
    ax.invert_yaxis()
    ax.set_xlabel(unit)
    ax.set_xlim(0, max(values) * 1.22)
    for k, v in enumerate(values):
        ax.annotate(str(v), (v, k), xytext=(4, 0), textcoords="offset points", va="center", fontsize=8)


def linked(ax, names, v1, v2, labels, xlabel, limits):
    ys = np.arange(len(names))
    ax.hlines(ys, v1, v2, color=GRAY, lw=2)
    ax.scatter(v1, ys, marker="o", s=38, facecolors="white", edgecolors=BLUE, lw=1.6, label=labels[0], zorder=3)
    ax.scatter(v2, ys, marker="D", s=20, color=ORANGE, label=labels[1], zorder=4)
    ax.set(yticks=ys, yticklabels=names, xlabel=xlabel, xlim=limits)
    ax.invert_yaxis()
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1), ncols=2, frameon=False, fontsize=8)
    ax.grid(axis="x", alpha=0.14)


# Même population dans chaque comparaison.
sc = pd.read_csv(LONG / "tables/scores.csv", decimal=",")
fig, (ax,) = panel(2.05)
for i, (period, g) in enumerate(sc.groupby("Période", sort=False)):
    vals = g.set_index("Configuration").loc[["Constante 50 %", "Structure seule", "V24.1"], "Commune"]
    y = np.arange(3) + (i - 0.5) * 0.34
    ax.barh(y, vals, height=0.29, color=[BLUE, TEAL][i], hatch=["///", ""][i], edgecolor="white", label=period)
    for yy, v in zip(y, vals):
        ax.text(v + 0.13, yy, fr(v), va="center", fontsize=8)
ax.set(
    yticks=range(3),
    yticklabels=["Toujours prévoir 50 %", "Profil sans sondages", "Modèle complet"],
    xlim=(0, 16),
    xlabel="Erreur moyenne (points de pourcentage)",
)
ax.invert_yaxis()
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncols=2, frameon=False)
save(fig, "performance")
ex = pd.read_csv(LONG / "tables/exemples.csv", decimal=",")
fig, (ax,) = panel(2.00)
linked(ax, ex.Commune, ex["Estimé (%)"], ex["Observé (%)"], ["Prévision", "Dépouillement"], "Part de oui (%)", (45, 90))
save(fig, "communes")

# Forme de l'objet et consignes nationales.
obj = local("objets").query('champ=="object_legal_form"').set_index("code").objets
s = local("consignes").set_index("acteur")
assert (s.sum(axis=1) == 306).all()
fig, (ax, bx) = panel(3.35, 2, [1, 1.5])
bars(
    ax,
    ["Initiative", "Réf. facultatif", "Réf. obligatoire", "Contre-projet"],
    obj.loc[[3, 2, 1, 4]].tolist(),
    "Nombre d’objets",
)
names = [
    "PLR",
    "PDC",
    "PS",
    "UDC",
    "PEV",
    "Verts",
    "PVL",
    "PBD",
    "Centre",
    "Conseil fédéral",
    "Parlement",
    "Conseil national",
    "Conseil des États",
]
start = np.zeros(len(s))
for label, values, color, hatch in [
    ("Oui", s.yes, TEAL, ""),
    ("Non", s.no, ORANGE, ""),
    ("Autre¹", 306 - s.yes - s.no, GRAY, "//"),
]:
    bx.barh(names, values, left=start, height=0.70, label=label, color=color, hatch=hatch)
    start += values
bx.invert_yaxis()
bx.set(xlabel="Nombre d’objets", xlim=(0, 306), xticks=[0, 100, 200, 306])
bx.legend(loc="lower center", bbox_to_anchor=(0.48, 1), ncols=3, frameon=False, fontsize=8)
save(fig, "politique")
domnames = [
    "Institutions",
    "Affaires extérieures",
    "Sécurité",
    "Économie",
    "Agriculture",
    "Finances publiques",
    "Énergie",
    "Transports",
    "Environnement",
    "Société",
    "Formation",
    "Culture",
]
dom = local("objets").query('champ=="object_domain_1"').set_index("code").objets.sort_index()
fig, (ax,) = panel(2.0)
order = dom.sort_values(ascending=False)
xs = np.arange(len(order))
ax.bar(xs, order, color=BLUE, width=0.64)
for x, v in zip(xs, order):
    ax.text(x, v + 1, str(v), ha="center", fontsize=8)
ax.set(
    xticks=xs, xticklabels=[domnames[int(i) - 1] for i in order.index], ylabel="Objets", ylim=(0, order.max() * 1.16)
)
ax.tick_params(axis="x", labelrotation=32, labelsize=8)
for lab in ax.get_xticklabels():
    lab.set_ha("right")
save(fig, "themes")

c = local("brochures")
fig, (ax,) = panel(1.8)
period = ["1990–99", "2000–09", "2010–19", "2020–22"]
ax.barh(period, c["sum"], color=TEAL, label="Titre + page de brochure")
ax.barh(period, c["count"] - c["sum"], left=c["sum"], color=GRAY, hatch="//", label="Titre seul")
for i, row in c.iterrows():
    ax.text(row["sum"] / 2, i, str(row["sum"]), ha="center", va="center", color="white")
    ax.text(row["count"] + 1, i, f"{row['count']} objets", va="center", fontsize=8)
ax.invert_yaxis()
ax.set(xlim=(0, 115), xlabel="Nombre d’objets")
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncol=2, frameon=False)
save(fig, "texte")
communes = ["Lausanne", "Bern", "Zürich", "Lugano", "Ederswiler", "Schelten"]
typ = pd.read_parquet(DATA / "processed/typologies/commune_typologies.parquet")
prediction = pd.read_parquet(
    LONG / "evidence/dev/predictions.parquet",
    columns=["municipality_id", "yes_share", "replay"],
    filters=[("vote_id", "=", "6210")],
)
locales = (
    prediction.merge(typ[["municipality_id", "commune_name"]], on="municipality_id", validate="one_to_one")
    .set_index("commune_name").loc[communes]
)
fig, (ax,) = panel(2.75)
linked(ax, communes, 100 * locales.replay, 100 * locales.yes_share,
       ["Prévision", "Dépouillement"], "Part de oui (%)", (0, 100))
save(fig, "aliments_equitables")

pop = pd.read_parquet(DATA / "processed/statpop/statpop_features.parquet").query("year==2021")
sel = (
    pop.merge(typ[["municipality_id", "commune_name"]], on="municipality_id", validate="one_to_one")
    .set_index("commune_name")
    .loc[["Lausanne", "Bern", "Zürich", "Lugano"]]
)
w = sel.pop_total * (1 - sel.share_foreign) * (1 - sel.share_0_19)
test = pd.read_parquet(LONG / "evidence/test/scored_predictions.parquet")
w_check = test[test.vote_id.astype(str).eq("6620")].set_index("municipality_id").loc[sel.municipality_id, "weight"]
np.testing.assert_allclose(w, w_check)
fig, (ax, bx) = panel(2.25, 2)
y = np.arange(len(sel))
for off, values, label, color in [
    (-0.17, sel.share_foreign, "Nationalité étrangère", BLUE),
    (0.17, sel.share_0_19, "0–19 ans", ORANGE),
]:
    ax.barh(y + off, 100 * values, height=0.31, label=label, color=color)
for off, values, label, color in [(-0.17, sel.pop_total, "Population", BLUE), (0.17, w, "Poids estimé", TEAL)]:
    bx.barh(y + off, values / 1000, height=0.31, label=label, color=color)
for sub in [ax, bx]:
    sub.set_yticks(y, sel.index)
    sub.invert_yaxis()
    sub.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncols=1, frameon=False, fontsize=8)
ax.set_xlabel("Part de la population (%)")
bx.set_xlabel("Milliers de personnes")
save(fig, "population")
fig, (ax, bx) = panel(2.1, 2)
bars(
    ax,
    ["Allemand", "Français", "Italien", "Romanche"],
    typ.language_region_label.value_counts().loc[["Allemand", "Français", "Italien", "Romanche"]].tolist(),
    "Communes par région linguistique",
    BLUE,
)
bars(
    bx,
    ["Urbaines", "Intermédiaires", "Rurales"],
    [int(typ.urban_rural.astype(str).eq(k).sum()) for k in ["1", "2", "3"]],
    "Communes par type d’habitat",
)
save(fig, "territoire")

national = pd.read_csv(DATA / "external/polls/srg_gfs_polls.csv").query("vote_key==6620").sort_values("wave")
ref = pd.read_csv(LONG / "evidence/test/object_metrics.csv").query('vote_id==6620 and variant=="v241"').iloc[0]
fig, (ax,) = panel(2.15)
labels = ["1ʳᵉ vague\n1ᵉʳ mai", "2ᵉ vague\n27 mai", "Ancrage\n18 juin", "Dépouillement\n18 juin"]
vals = list(national.yes_total) + [100 * ref.national_prediction, 100 * ref.national_observed]
ax.bar(labels, vals, color=[BLUE, BLUE, TEAL, ORANGE], width=0.52)
for i, v in enumerate(vals):
    ax.text(i, v + 2, fr(v) + " %", ha="center")
ax.set(ylim=(0, 100), ylabel="Oui (%)")
save(fig, "vagues")
m = local("marges").set_index("region").loc[["de", "fr", "it", "large", "medium", "rural"]]
fig, (ax,) = panel(2.15)
r = 100 * m.yes_total / (m.yes_total + m.no_total)
ax.bar(np.arange(6), r, color=[BLUE] * 3 + [TEAL] * 3, width=0.58)
ax.set(
    xticks=range(6),
    xticklabels=["Alémanique", "Romande", "Italienne", "Grand centre", "Intermédiaire", "Rural"],
    ylim=(0, 100),
    ylabel="Oui parmi les décidés (%)",
)
for i, v in enumerate(r):
    ax.text(i, v + 2, fr(v), ha="center")
ax.axvline(2.5, ls=":", color=GRAY)
save(fig, "marges")

detail = pd.read_csv(LONG / "evidence/test/object_metrics.csv").pivot(
    index="vote_id", columns="variant", values="mae_pp"
)
short = [
    "Imposition minimale (OCDE)",
    "Loi sur le climat",
    "Loi COVID-19",
    "13ᵉ rente AVS",
    "Initiative sur les rentes",
    "Allègement des primes",
    "Frein aux coûts de santé",
    "Intégrité physique",
    "Énergies renouvelables",
    "Biodiversité",
    "Prévoyance professionnelle",
    "Réseau autoroutier",
    "Sous-location",
    "Résiliation pour besoin propre",
    "Financement des soins",
]
assert list(detail.index) == list(range(6620, 6770, 10))
detail["label"] = short
detail = detail.sort_values("v241")
fig, (ax,) = panel(4.5)
linked(
    ax,
    detail.label,
    detail.raw_v241,
    detail.v241,
    ["Sans sondage", "Avec sondage national"],
    "Erreur communale moyenne (points)",
    (0, 30),
)
ax.grid(axis="y", alpha=0.1)
save(fig, "test")

# Lignes historiques observées, sélection explicite de six communes et trois objets.
hist = pd.read_parquet(
    DATA / "processed/ofs-votes/votes_communes.parquet", columns=["vote_id", "municipality_name", "yes_share"]
)
hist = hist[hist.vote_id.astype(str).isin(["6190", "6210", "6220"]) & hist.municipality_name.isin(communes)]
grid = (
    hist.assign(id_objet=hist.vote_id.astype(str))
    .pivot(index="id_objet", columns="municipality_name", values="yes_share")
    .loc[["6190", "6210", "6220"], communes]
)
fig, (ax,) = panel(1.70)
arr = grid.to_numpy(float) * 100
ax.imshow(arr, vmin=0, vmax=100, aspect="auto", cmap="Blues")
ax.set(
    xticks=range(6),
    xticklabels=communes,
    yticks=range(3),
    yticklabels=["Jeux d’argent", "Aliments équitables", "Souveraineté alimentaire"],
)
for (i, j), val in np.ndenumerate(arr):
    ax.text(j, i, f"{val:.0f} %", ha="center", va="center", color="white" if val >= 58 else BLACK)
save(fig, "historique")

d = local("chambres").iloc[0]
fig, (ax, bx) = panel(1.95, 2)
for j, (ch, yes, no, cap) in enumerate(
    [("Conseil national", d.nrja, d.nrnein, 200), ("Conseil des États", d.srja, d.srnein, 46)]
):
    ax.barh(j, 100 * yes / cap, color=TEAL, label="Oui" if j == 0 else None)
    ax.barh(j, 100 * no / cap, left=100 * yes / cap, color=ORANGE, label="Non" if j == 0 else None)
    ax.barh(
        j,
        100 * (cap - yes - no) / cap,
        left=100 * (yes + no) / cap,
        color=GRAY,
        hatch="//",
        label="Autres" if j == 0 else None,
    )
ax.set(
    yticks=[0, 1], yticklabels=["Conseil national", "Conseil des États"], xlim=(0, 100), xlabel="Part des sièges (%)"
)
ax.invert_yaxis()
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncols=3, frameon=False, fontsize=8)
support = [d["ja-lager"], d["nein-lager"], 100 - d["ja-lager"] - d["nein-lager"]]
bx.barh(["Camp du oui", "Camp du non", "Reste"], support, color=[TEAL, ORANGE, GRAY])
bx.invert_yaxis()
bx.set(xlabel="Poids électoral national (%)", xlim=(0, 100))
for i, val in enumerate(support):
    bx.text(val + 2, i, fr(val), va="center")
save(fig, "institutions")

# Indicateurs enregistrés pour les périodes représentées dans le guide.
assert ((detail.v241 < detail.raw_v241).sum(), len(detail)) == (10, 15)
assert np.isclose(detail.v241.mean(), 8.460138711796723)
assert int(c["sum"].sum()) == 217 and int(c["count"].sum()) == 306

# Les 48 champs avant encodage : couverture sur les 306 objets et exemple réel.
fields = pd.read_csv(LONG / "tables/variables.csv").merge(
    local("fiche"), left_on="Variable", right_on="champ", validate="one_to_one"
)
assert len(fields) == 48
actors = dict(zip(s.index, names))
fixed = {
    "political_nr_yes_fraction": "Oui · Conseil national",
    "political_sr_yes_fraction": "Oui · Conseil des États",
    "political_national_yes_electoral_share": "Poids du camp oui",
    "political_national_no_electoral_share": "Poids du camp non",
    "political_national_binary_coverage": "Poids des deux camps",
    "political_national_yes_fraction_known": "Oui parmi les camps",
    "object_legal_form": "Forme juridique",
    "parliamentary_initiative": "Initiative parlementaire",
    "chamber_share_gap": "Écart entre chambres",
    "nr_binary_seat_fraction": "Sièges oui/non · CN",
    "sr_binary_seat_fraction": "Sièges oui/non · CE",
    "document_text": "Texte (longueur)",
    "usable_summary": "Page admise",
}
for j in range(1, 4):
    fixed[f"object_domain_{j}"] = f"Domaine {j}"
    for k in [2, 3]:
        fixed[f"political_domain_d{j}e{k}"] = f"Domaine {j} · niveau {k}"
groups = [
    ("Consigne → direction", [f"political_direction_{k}" for k in actors]),
    ("Parlement et camps", [k for k in fixed if k.startswith("political_") and "domain" not in k]),
    ("Texte officiel", ["document_text", "usable_summary"]),
    ("Procédure", ["object_legal_form", "parliamentary_initiative"]),
    ("Consigne → catégorie", [f"political_recommendation_{k}" for k in actors]),
    ("Thèmes déclarés", [k for k in fixed if "domain" in k]),
    ("Votes aux chambres", ["chamber_share_gap", "nr_binary_seat_fraction", "sr_binary_seat_fraction"]),
]
fields = fields.set_index("champ")
assert sorted(sum((ks for _, ks in groups), [])) == sorted(fields.index)
fig, axes = panel(6.0, 2)
for ax, blocks in zip(axes, [groups[:4], groups[4:]]):
    ax.axis("off")
    ax.set(xlim=(0, 1), ylim=(35, 0))
    y = 1
    ax.text(0.60, 0, "Présence¹", fontsize=8, ha="center")
    ax.text(0.98, 0, "Exemple²", fontsize=8, ha="right")
    for title, ks in blocks:
        y += 0.40
        ax.text(0, y, title, weight="bold", color=TEAL, fontsize=9)
        y += 1.2
        for k in ks:
            rec = fields.loc[k]
            v = rec.valeur
            if k.startswith("political_direction_"):
                label = actors[k.removeprefix("political_direction_")]
                value = "—" if pd.isna(v) else ("+1" if float(v) > 0 else "−1")
            elif k.startswith("political_recommendation_"):
                label = actors[k.removeprefix("political_recommendation_")]
                value = {"yes": "oui", "no": "non", "free_vote": "vote libre", "not_existing": "inexistant"}[v]
            else:
                label = fixed[k]
                if pd.isna(v):
                    value = "—"
                elif k == "usable_summary":
                    value = "oui"
                elif k == "object_legal_form":
                    value = "initiative"
                elif k == "parliamentary_initiative":
                    value = "non"
                elif k == "document_text":
                    value = str(v).replace(" caractères", " car.")
                elif "domain" in k:
                    value = str(v)
                else:
                    value = fr(100 * float(v)) + (" pt" if k == "chamber_share_gap" else " %")
            ax.text(0, y, label, va="center", fontsize=8)
            ax.barh(y, 0.20, left=0.50, height=0.30, color="#e1e8e7")
            ax.barh(y, 0.20 * (1 - rec.Absents / 306), left=0.50, height=0.30, color=TEAL)
            ax.text(0.99, y, value, ha="right", va="center", fontsize=8)
            y += 1
save(fig, "champs")

# Capture V2 du 23 novembre et résultats nationaux provisoires de l’OFS.
scrutin = pd.read_csv(HERE / "donnees/votation_20261129.csv", decimal=",")
fig, (ax,) = panel(3.2)
ax.axvline(50, color="#536261", lw=1.1, ls="--")
linked(
    ax,
    scrutin["Objet"],
    scrutin["Prévision"],
    scrutin["OFS"],
    ["Prévision V2", "Dépouillement OFS"],
    "Part de oui (%)",
    (20, 65),
)
ax.set_xticks(np.arange(20, 66, 5))
save(fig, "votation_20261129")

axes = local("axes_v241")
fig, (ax,) = panel(2.25)
bars(ax, [f"Axe {k}" for k in axes.axe], axes.variance_pct, "Part de la variance pondérée (%)")
for label, value in zip(ax.texts, axes.variance_pct):
    label.set_text(fr(value) + " %")
ax.set_xlim(0, 50)
ax.set_xticks(np.arange(0, 51, 10))
ax.grid(axis="x", alpha=0.14)
save(fig, "axes_v241")
