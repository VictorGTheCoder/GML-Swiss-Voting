"""Export only the pinned pre-1990 augmentation inputs on the historical store.
No evaluation outcomes or new model fitting. Existing modern design exported
for exact alignment against the local V24.1/V34 caches."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from scripts.modeling.development_boundary_v292 import SOURCES, prepare
from scripts.modeling.enrichment_experiment_v3 import baseline_features
from scripts.modeling.object_profile_v2 import ObjectProfileRegressor
from scripts.modeling.procedure_v113 import INSTITUTION, RAW, encode_extra, procedural_features
from scripts.modeling.remaining_priorities_v9 import text_features
from scripts.modeling.semantic_poll_comparison_v4 import sha
from scripts.modeling.semantic_training_v5 import PLAN

ROOT = Path("reports/generated/v39")
OUT = ROOT / "export"
PINS = Path("reports/experiments/v29_campaign")
TEXT_HASH = "f9458deb8bba815f1b7ecd7b620bb43559ae874a31733a11bdec7d4ae711f487"


def main():
    sources = ROOT / "sources"
    table, manifest = prepare(sources, ROOT / "base")
    pin = json.loads((PINS / "V29.2-results.json").read_text())
    assert manifest["sources"] == pin["source_projections"]
    assert manifest["dataset_sha256"] == pin["dataset_sha256"]
    assert len(table) == 759706 and table.vote_id.nunique() == 362
    assert table.vote_date.lt("2023-01-01").all()
    numeric, categorical = baseline_features(manifest)
    assert not any("poll" in x.lower() or "survey" in x.lower() for x in numeric + categorical)
    # Separate labels of old objects only. Object-level metadata excludes outcomes.
    old = table.loc[table.vote_date.lt("1990-01-01"),
                    ["vote_id", "vote_date", "municipality_id", "canton", "yes_share"]].copy()
    old["vote_id"] = old.vote_id.astype(str)
    old["municipality_id"] = old.municipality_id.astype(str)
    assert old.vote_id.nunique() == 56 and len(old) == 116767
    assert not old.duplicated(["vote_id", "municipality_id"]).any()
    assert old.yes_share.between(0, 1).all()
    x = table[["vote_id", "vote_date", "municipality_id", "canton", *numeric, *categorical]].copy()
    x["vote_id"] = x.vote_id.astype(str)
    x["municipality_id"] = x.municipality_id.astype(str)
    del table
    source = pd.read_parquet(sources / SOURCES["swissvotes"],
                             columns=["vote_key", "vote_date", "titel_off_f", "titel_kurz_f",
                                      *[f"d{i}e{j}" for i in (1, 2, 3) for j in (1, 2, 3)]])
    source["vote_key"] = source.vote_key.astype(str)
    source = source.set_index("vote_key", verify_integrity=True)
    meta = source.loc[x.vote_id.drop_duplicates()].copy()
    assert meta.vote_date.lt("2023-01-01").all()
    path = ROOT / "text" / "text_corpus.parquet"
    assert sha(path) == TEXT_HASH
    corpus = pd.read_parquet(path, columns=["vote_id", "vote_date", "title_text", "document_text", "usable_summary"])
    corpus["vote_id"] = corpus.vote_id.astype(str)
    corpus = corpus.set_index("vote_id", verify_integrity=True)
    assert len(corpus) == 306 and corpus.vote_date.lt("2023-01-01").all()
    t = source.loc[old.vote_id.unique()]
    s = t.titel_off_f.fillna(t.titel_kurz_f).fillna("")
    assert s.str.len().gt(0).all()
    corpus = pd.concat([corpus, pd.DataFrame({"vote_date": t.vote_date, "title_text": s,
                        "document_text": s, "usable_summary": False})], verify_integrity=True)
    procedure = procedural_features(pd.read_parquet(sources / "supplement/procedure.parquet", columns=RAW))
    procedure["vote_key"] = procedure.vote_key.astype(str)
    procedure = procedure.set_index("vote_key", verify_integrity=True)
    assert (procedure.loc[meta.index].vote_date == meta.vote_date).all()
    plan = json.loads(PLAN.read_text())
    params = plan["regressor_parameters"]
    OUT.mkdir(parents=True, exist_ok=True)
    meta.reset_index().rename(columns={"vote_key": "vote_id"}).to_csv(OUT / "metadata.csv", index=False)
    results = []
    for i, w in enumerate(plan["validation_windows"]):
        tr = x[x.vote_date.between("1990-01-01", w["start"], inclusive="left")]
        ev = x[x.vote_date.between(w["start"], w["end"])]
        assert tr.vote_date.max() < ev.vote_date.min()
        p = ObjectProfileRegressor(numeric, categorical, **params)
        p._validate_feature_lists()
        tr_obj, _, _ = p._object_table(tr)
        ev_obj, _, _ = p._object_table(ev)
        ids, queries = tr_obj.index.astype(str).tolist(), ev_obj.index.astype(str).tolist()
        assert len(ids) == [240, 270, 282][i] and len(queries) == [30, 12, 24][i]
        roster = tr[["municipality_id", "canton"]].drop_duplicates().set_index("municipality_id", verify_integrity=True).canton.sort_index()
        old_matched = old[old.municipality_id.isin(roster.index)]
        assert old_matched.canton.eq(old_matched.municipality_id.map(roster)).all()
        counts = roster.value_counts()
        audit = []
        for k, g in old.groupby("vote_id"):
            z = old_matched[old_matched.vote_id.eq(k)]
            ratio = z.canton.value_counts().reindex(counts.index, fill_value=0) / counts
            audit.append({"vote_id": k, "date": g.vote_date.iloc[0], "coverage": len(z)/len(roster),
                          "min_canton_coverage": float(ratio.min())})
        q = pd.DataFrame(audit).set_index("vote_id")
        q["eligible"] = q.coverage.ge(.95) & q.min_canton_coverage.ge(.8)
        q["selected"] = q.eligible & q.groupby("date").eligible.transform("all")
        old_ids = q.index[q.selected].tolist()
        assert len(old_ids) == 55 and "3050" not in old_ids
        q.to_csv(OUT / f"eligibility_{i}.csv")
        old_obj, _, _ = p._object_table(x[x.vote_id.isin(old_ids)])
        old_obj = old_obj.loc[old_ids]
        pre = p._make_preprocessor()
        a = pre.fit_transform(tr_obj)
        b = pre.transform(pd.concat([ev_obj, old_obj]))
        c, d = text_features(corpus, ids, queries + old_ids, "tfidf_document", 16)
        e, f = encode_extra(procedure.loc[ids], procedure.loc[queries + old_ids], INSTITUTION)
        tx, vxox = np.column_stack([a, c, e]), np.column_stack([b, d, f])
        mat = old_matched[old_matched.vote_id.isin(old_ids)].pivot(index="vote_id", columns="municipality_id",
                   values="yes_share").reindex(index=old_ids, columns=roster.index).to_numpy(float)
        assert tx.shape[1] == [365, 378, 382][i]
        assert np.isfinite(np.nanmean(mat, axis=1)).all()
        file = OUT / f"fold_{i}.npz"
        np.savez_compressed(file, train_ids=np.array(ids), validation_ids=np.array(queries),
                           old_ids=np.array(old_ids), municipalities=roster.index.to_numpy(dtype=str),
                           train_x=tx, validation_x=vxox[:len(queries)], old_x=vxox[len(queries):],
                           old_y=mat)
        results.append({"fold":w["name"],"train":len(ids),"validation":len(queries),
                        "old":len(old_ids),"municipalities":len(roster),"features":tx.shape[1],
                        "sha256":sha(file)})
        print("V39_EXPORT", results[-1], flush=True)
    (OUT / "manifest.json").write_text(json.dumps({"status":"complete","dataset_sha256":manifest["dataset_sha256"],
        "text_sha256":TEXT_HASH,"source_projections":manifest["sources"],"folds":results,
        "evaluation_outcomes_exported":False,"metadata_sha256":sha(OUT / "metadata.csv"),
        "versions":{"numpy":np.__version__, "pandas":pd.__version__}},indent=2)+"\n")


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
