"""Extraire les petites tables graphiques des entrées déjà admises de V24.1."""

import json
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from scripts.modeling.procedure_v113 import INSTITUTION, RAW, match_procedure
from scripts.modeling.local_profiles_v7 import historical_matrix, metric_basis
from scripts.modeling.semantic_training_v5 import PLAN
from scripts.modeling.temporal_drift_v6 import recency_weights


def save(frame, name):
    frame.to_csv(HERE / "donnees" / (name + ".csv"), index=False)


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("base", type=Path, help="Dossier de dataset.parquet du replay")
parser.add_argument("store", type=Path, help="Magasin auxiliaire admis")
args = parser.parse_args()
a = pd.read_parquet(args.base / "dataset.parquet").query('vote_date >= "1990" and vote_date < "2023"')
obj = a.drop_duplicates("vote_id").sort_values("vote_id").set_index("vote_id")
assert len(obj) == 306
axis_dates = a.drop_duplicates("vote_id").set_index("vote_id").vote_date
with threadpool_limits(limits=2):
    communes, level, contrasts = historical_matrix(a, axis_dates.index)
    weights = recency_weights(axis_dates, "2023-01-01", 5)
    seed = json.loads(PLAN.read_text())["regressor_parameters"]["random_state"]
    basis, coordinates = metric_basis(contrasts, level, weights, np.ones(len(communes)), 5, seed)
    centered = np.nan_to_num(contrasts, nan=0.0) - basis.mean_
    total = (weights[:, None] * centered**2).sum()
    explained = 100 * (weights[:, None] * coordinates[:, 1:]**2).sum(axis=0) / total
save(pd.DataFrame({"axe": range(1, 6), "variance_pct": explained}), "axes_v241")

polit = (
    obj.loc[:, obj.columns.str.startswith("political_recommendation_")].apply(lambda c: c.value_counts()).fillna(0).T
)
polit.index = polit.index.str.removeprefix("political_recommendation_")
save(polit.rename_axis("acteur").reset_index(), "consignes")
rows = []
for field in ["object_legal_form", "object_domain_1"]:
    for value, n in obj[field].value_counts().items():
        rows.append([field, value, n])
save(pd.DataFrame(rows, columns=["champ", "code", "objets"]), "objets")
c = pd.read_parquet(args.store / "text/text_corpus.parquet")
assert set(c.vote_id) == set(obj.index)
g = c.groupby(c.vote_date.dt.year // 10 * 10).usable_summary.agg(["sum", "count"])
save(g.rename_axis("annee").reset_index(), "brochures")
sv = pd.read_parquet(ROOT / "data/processed/swissvotes/swissvotes_clean.parquet")
fields = ["nrja", "nrnein", "srja", "srnein", "ja-lager", "nein-lager", "pa-iv"]
save(sv[sv.vote_key.eq("6210")][["vote_key", *fields]], "chambres")
settle = pd.read_csv(args.store / "settlement/settlement_polls.csv")
lang = pd.read_csv(ROOT / "data/external/polls_regional_v8/regional_polls.csv")
margins = pd.concat([lang, settle]).query("vote_key==6380 and wave==2")
save(margins[["region", "yes_total", "no_total", "undecided"]], "marges")

# Une ligne réellement présentée au prétraitement, avant l'encodage.

ex = obj.loc["6210"].copy()
extra = match_procedure(a, sv.loc[sv.vote_date.lt("2023-01-01"), RAW])
for k in INSTITUTION:
    ex[k] = extra.loc["6210", k]
doc = c[c.vote_id.eq("6210")].iloc[0]
ex["usable_summary"] = doc.usable_summary
ex["document_text"] = f"{len(doc.document_text)} caractères"
keys = pd.read_csv(HERE.parent / "tables/variables.csv").Variable
save(ex.reindex(keys).rename_axis("champ").rename("valeur").reset_index(), "fiche")
