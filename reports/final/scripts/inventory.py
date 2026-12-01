"""Profile projected sources and original model inputs on the 306 training objects."""

import json
import sys
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from scripts.modeling.development_boundary_v292 import SOURCES, read_sources
from scripts.modeling.procedure_v113 import INSTITUTION, RAW, match_procedure
from scripts.modeling.enrichment_experiment_v3 import baseline_features

base = Path(sys.argv[1])
corpus = pd.read_parquet(sys.argv[2])
table = pd.read_parquet(base / "dataset.parquet")
table = table[table.vote_date.ge("1990-01-01")]
obj = table.drop_duplicates("vote_id").set_index("vote_id")
manifest = json.loads((base / "data_manifest.json").read_text())
num, cat = baseline_features(manifest)
sv = pd.read_parquet(ROOT / "data/processed" / SOURCES["swissvotes"], columns=RAW)
extra = match_procedure(table, sv[sv.vote_date.lt("2023-01-01")])
obj.index = obj.index.astype(str)
obj = obj.join(extra[INSTITUTION], validate="one_to_one").join(
    corpus.assign(vote_id=corpus.vote_id.astype(str)).set_index("vote_id")[["document_text", "usable_summary"]],
    validate="one_to_one",
)
rows = []
for family, names in [
    ("Numérique", num),
    ("Catégorie", cat),
    ("Institution", INSTITUTION),
    ("Document", ["document_text", "usable_summary"]),
]:
    for col in names:
        rows.append([family, col, len(obj), obj[col].isna().sum(), obj[col].nunique()])
pd.DataFrame(rows, columns=["Bloc", "Variable", "Objets", "Absents", "Distincts"]).to_csv(
    HERE / "tables/variables.csv", index=False
)
sources = read_sources(ROOT / "data/processed")
rows = []
for name, frame in sources.items():
    path = ROOT / "data/processed" / SOURCES[name]
    for col in pq.read_schema(path).names:
        rows.append([name, col, len(frame), int(frame[col].isna().sum()) if col in frame else None, col in frame])
pd.DataFrame(
    rows, columns=["source", "champ_initial_prepare", "lignes_projection", "manquants_projection", "lu_dans_projection"]
).to_csv(HERE / "tables/champs_sources.csv", index=False)
pd.DataFrame(
    {"nom": table.columns, "type": table.dtypes.astype(str).values, "manquants_1990_2022": table.isna().sum().values}
).to_csv(HERE / "tables/schema_base.csv", index=False)
