"""V29.2: development-only preparation, without changing the frozen pipeline.

The parquet reader projects and filters before materializing pandas frames.
This is a logical row boundary, not a claim of physical isolation of mixed
parquet row groups. Strict physical isolation requires a separate source store.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from scripts.common.config import ROOT
from scripts.integration.build_modeling_dataset import (
    DEMOGRAPHICS,
    FLAGS,
    OBJECT_FIELDS,
    SOURCES,
    TYPOLOGIES,
    build,
)
from scripts.modeling.direction_features_v2 import add_direction_features
from scripts.modeling.ensemble_v1010 import KEYS, read_artifact
from scripts.modeling.municipal_v2 import BASE_CATEGORICAL, BASE_NUMERIC, digest, write_json
from scripts.modeling.political_features_v2 import SOURCE_FIELDS, add_political_features

CUTOFF = pd.Timestamp("2023-01-01")
OFS = ["municipality_id", "vote_id", "vote_key", "vote_date", "canton",
       "votes_yes", "votes_no", *FLAGS]
SWISS = ["vote_key", "swissvotes_id", "vote_date", "is_tiebreak_question", *OBJECT_FIELDS]
TITLES = ["titel_off_f", "titre_off_f", "titel_kurz_f"]


def bounded_read(path, required, optional=(), *, date_column="vote_date", cutoff=CUTOFF):
    """No unfiltered fallback, no result columns outside the explicit projection."""
    names = set(pq.read_schema(path).names)
    if not set(required).issubset(names) or date_column not in required:
        raise ValueError("Missing required development source fields")
    columns = list(dict.fromkeys([*required, *(c for c in optional if c in names)]))
    frame = pd.read_parquet(path, engine="pyarrow", columns=columns,
                            filters=[(date_column, "<", cutoff)])
    if frame.empty or not frame[date_column].lt(cutoff).all():
        raise ValueError("Empty or out-of-bound development source")
    return frame


def fingerprint(frame):
    """Fingerprint only the admitted rows/columns, not mixed-file target bytes."""
    h = hashlib.sha256()
    h.update(json.dumps([(c, str(t)) for c, t in frame.dtypes.items()]).encode())
    h.update(pd.util.hash_pandas_object(frame, index=False).to_numpy().tobytes())
    return h.hexdigest()


def read_sources(root):
    paths = {k: root / relative for k, relative in SOURCES.items()}
    return {
        "ofs": bounded_read(paths["ofs"], OFS),
        "swissvotes": bounded_read(paths["swissvotes"], SWISS, [*SOURCE_FIELDS, *TITLES]),
        "statpop": bounded_read(paths["statpop"], ["municipality_id", "year",
                                "available_from", *DEMOGRAPHICS], date_column="available_from"),
        "elections": bounded_read(paths["elections"], ["municipality_id", "election_year",
                                  "party_code", "party_share", "is_special_unit"],
                                  date_column="election_year", cutoff=2022),
        "typologies": pd.read_parquet(paths["typologies"], columns=["municipality_id", *TYPOLOGIES]),
    }


def prepare(root, output):
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Preserve prior audit")
    frames = read_sources(root)
    table, audit = build(frames, start="1981-01-01")
    if not table.vote_date.lt(CUTOFF).all():
        raise ValueError("Out-of-bound prepared observations")
    table["log_population"] = np.log1p(table.statpop_pop_total.astype(float))
    table, political = add_political_features(table, frames["swissvotes"])
    table, direction = add_direction_features(table, frames["swissvotes"])
    # Polls are not needed here: semantic_training_v5 adds its own expanded
    # poll snapshot after the projected dataset read. No fit in this audit.
    output.mkdir(parents=True, exist_ok=True)
    table.to_parquet(output / "dataset.parquet", index=False)
    manifest = {
        "mode": "retrospective_development_boundary_v292",
        "strict_forecast_ready": False, "cutoff_exclusive": str(CUTOFF.date()),
        "dataset_sha256": digest(output / "dataset.parquet"),
        "sources": {k: {"rows": len(v), "columns": list(v), "projection_sha256": fingerprint(v)}
                    for k, v in frames.items()},
        "audit": audit, "political": political, "direction": direction,
        "baseline_numeric": BASE_NUMERIC, "baseline_categorical": BASE_CATEGORICAL,
        "rows": len(table), "objects": int(table.vote_id.nunique()),
        "dates": int(table.vote_date.nunique()),
        "last_date": str(table.vote_date.max().date()),
    }
    write_json(output / "data_manifest.json", manifest)
    return table, manifest


def compare_control(table, control):
    """Historical population, observed scoring targets and ex-ante weights only."""
    ev = table.loc[table.vote_date.ge("2016-01-01")].copy()
    ev["vote_id"] = ev.vote_id.astype(str)
    ev["municipality_id"] = ev.municipality_id.astype(str)
    ev["weight"] = (ev.statpop_pop_total * (1 - ev.statpop_share_foreign)
                    * (1 - ev.statpop_share_0_19)).fillna(0)
    ev = ev.set_index(KEYS, verify_integrity=True).sort_index()
    if not ev.index.equals(control.index) or len(ev) != 138868:
        raise ValueError("Historical population differs from pinned control")
    if not np.allclose(ev.yes_share, control.yes_share, atol=1e-12, rtol=0):
        raise ValueError("Historical scoring targets changed")
    if not np.allclose(ev.weight, control.reference_weight, atol=1e-8, rtol=0):
        raise ValueError("Historical ex-ante weights changed")
    return {"rows": len(ev), "objects": int(ev.index.get_level_values("vote_id").nunique()),
            "dates": int(ev.index.get_level_values("vote_date").nunique()),
            "max_target_delta": float(np.max(np.abs(ev.yes_share - control.yes_share))),
            "max_weight_delta": float(np.max(np.abs(ev.weight - control.reference_weight)))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--control", type=Path, required=True)
    args = parser.parse_args()
    table, manifest = prepare(args.root, args.output)
    control = read_artifact(args.control, ["yes_share", "reference_weight"])
    comparison = compare_control(table, control)
    result = {"status": "complete", "prepared_rows": manifest["rows"],
              "prepared_objects": manifest["objects"], "prepared_dates": manifest["dates"],
              "last_date": manifest["last_date"], "comparison": comparison,
              "dataset_sha256": manifest["dataset_sha256"],
              "source_projections": manifest["sources"],
              "full_feature_equivalence": "not tested: no archived feature table",
              "new_fits": 0, "new_scores": 0, "strict_physical_isolation": False}
    write_json(args.output / "audit.json", result)
    print("V292_AUDIT", json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
