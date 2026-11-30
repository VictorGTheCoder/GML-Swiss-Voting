"""V29.4: supplement the historical snapshot for a future fixed replay.

No model fit or scoring. Do not expand the scoring projection to turnout counts
that the replay does not consume. Only hashes and aggregate counts are exported.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from scripts.common.config import ROOT
from scripts.integration.build_modeling_dataset import clean_outcomes
from scripts.modeling.development_boundary_v292 import (
    CUTOFF,
    OFS,
    SOURCES,
    bounded_read,
    fingerprint,
)
from scripts.modeling.municipal_v2 import write_json
from scripts.modeling.procedure_v113 import RAW
from scripts.modeling.source_snapshot_v293 import snapshot, write_checked

TYPOLOGY_FIELDS = ["municipality_id", "language_region", "urban_rural", "urban_rural_label"]


def exact_overlap(base, extra, keys, fields):
    """Fail closed on key or common-column differences, regardless of row order."""
    left = base[keys + fields].set_index(keys, verify_integrity=True).sort_index()
    right = extra[keys + fields].set_index(keys, verify_integrity=True).sort_index()
    if left.index.to_frame(index=False).isna().any().any() or right.index.to_frame(index=False).isna().any().any():
        raise ValueError("Missing overlap key")
    try:
        pd.testing.assert_frame_equal(left, right, check_exact=True)
    except AssertionError as exc:
        raise ValueError("Supplement overlap differs from pinned projection") from exc


def scoring_ballots(raw):
    """Exact replay scoring fields only, from the already isolated OFS file."""
    if list(raw.columns) != OFS or not raw.vote_date.lt(CUTOFF).all():
        raise ValueError("Unexpected or out-of-bound scoring source")
    clean, _ = clean_outcomes(raw.loc[raw.vote_date.ge("1990-01-01")])
    fields = ["municipality_id", "vote_id", "vote_date", "canton", "votes_yes", "votes_no"]
    result = clean[fields].copy()
    for key in ("municipality_id", "vote_id"):
        result[key] = result[key].astype(str)
    for key in ("votes_yes", "votes_no"):
        result[key] = result[key].astype(float)
    return result


def store(frame, path, bound=None):
    expected = {"rows": len(frame), "columns": list(frame), "projection_sha256": fingerprint(frame)}
    return {**expected, "file_sha256": write_checked(frame, path, expected, bound)}


def run(root, destination, pinned):
    sources = snapshot(root, destination, pinned["source_projections"])
    swiss = pd.read_parquet(destination / SOURCES["swissvotes"])
    typology = pd.read_parquet(destination / SOURCES["typologies"])
    procedure = bounded_read(root / SOURCES["swissvotes"], RAW)
    labels = pd.read_parquet(root / SOURCES["typologies"], columns=TYPOLOGY_FIELDS)
    exact_overlap(swiss, procedure, ["vote_key", "vote_date"], ["nrja", "nrnein", "srja", "srnein"])
    exact_overlap(typology, labels, ["municipality_id"], ["language_region", "urban_rural"])
    ballots = scoring_ballots(pd.read_parquet(destination / SOURCES["ofs"]))
    supplement = destination / "supplement"
    result = {
        "status": "complete",
        "source_snapshots": sources,
        "procedure": store(procedure, supplement / "procedure.parquet", ("vote_date", CUTOFF)),
        "typology_labels": store(labels, supplement / "typology_labels.parquet"),
        "scoring_rows": len(ballots),
        "scoring_objects": int(ballots.vote_id.nunique()),
        "scoring_last_date": str(ballots.vote_date.max().date()),
        "scoring_projection_sha256": fingerprint(ballots),
        "scoring_columns": list(ballots),
        "overlap_exact": True,
        "full_replay_isolated": False,
        "os_level_isolation": False,
        "new_fits": 0,
        "new_scores": 0,
    }
    write_json(destination / "supplement_audit.json", result)
    print("V294_AUDIT", json.dumps(result), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed")
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--pinned", type=Path, required=True)
    args = parser.parse_args()
    run(args.root, args.snapshot, json.loads(args.pinned.read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
