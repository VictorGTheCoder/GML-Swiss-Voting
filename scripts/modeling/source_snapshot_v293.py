"""V29.3: physically separate admitted development source files.

Only manifests are exported. This is a file-store boundary, not an OS sandbox.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from scripts.common.config import ROOT
from scripts.modeling.development_boundary_v292 import (
    CUTOFF,
    SOURCES,
    fingerprint,
    prepare,
    read_sources,
)
from scripts.modeling.municipal_v2 import digest, write_json

BOUNDS = {
    "ofs": ("vote_date", CUTOFF),
    "swissvotes": ("vote_date", CUTOFF),
    "statpop": ("available_from", CUTOFF),
    "elections": ("election_year", 2022),
}


def validate(frame, expected, bound=None):
    if list(frame.columns) != expected["columns"] or len(frame) != expected["rows"]:
        raise ValueError("Projection schema or row count differs")
    if bound is not None:
        column, cutoff = bound
        if not frame[column].notna().all() or not frame[column].lt(cutoff).all():
            raise ValueError("Out-of-bound rows in source snapshot")
    if fingerprint(frame) != expected["projection_sha256"]:
        raise ValueError("Projection fingerprint differs")


def write_checked(frame, path, expected, bound=None):
    validate(frame, expected, bound)
    if path.exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(path, index=False)
    # Deliberately unfiltered read of the NEW file only: verify physical rows.
    validate(pd.read_parquet(path), expected, bound)
    return digest(path)


def snapshot(root, destination, pinned):
    if destination.exists() or destination.resolve().is_relative_to(root.resolve()):
        raise ValueError("Snapshot must be a new separate directory")
    frames = read_sources(root)
    if set(frames) != set(pinned) or set(frames) != set(SOURCES):
        raise ValueError("Unexpected source set")
    for key, frame in frames.items():
        validate(frame, pinned[key], BOUNDS.get(key))
    return {
        key: {"file_sha256": write_checked(frame, destination / SOURCES[key],
                                          pinned[key], BOUNDS.get(key)),
              **pinned[key]}
        for key, frame in frames.items()
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed")
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pinned", type=Path, required=True)
    args = parser.parse_args()
    pinned = json.loads(args.pinned.read_text(encoding="utf-8"))
    sources = snapshot(args.root, args.snapshot, pinned["source_projections"])
    # No mixed-source root passed to downstream preparation.
    _, manifest = prepare(args.snapshot, args.output)
    if manifest["sources"] != pinned["source_projections"]:
        raise ValueError("Prepared snapshot projections differ")
    equal = manifest["dataset_sha256"] == pinned["dataset_sha256"]
    result = {
        "status": "complete" if equal else "prepared_digest_differs",
        "sources": sources,
        "prepared_rows": manifest["rows"],
        "prepared_objects": manifest["objects"],
        "prepared_dates": manifest["dates"],
        "last_date": manifest["last_date"],
        "dataset_sha256": manifest["dataset_sha256"],
        "v292_dataset_sha256": pinned["dataset_sha256"],
        "exact_prepared_bytes_equal": equal,
        "historical_source_files_separate": True,
        "os_level_isolation": False,
        "new_fits": 0,
        "new_scores": 0,
    }
    write_json(args.output / "snapshot_audit.json", result)
    print("V293_AUDIT", json.dumps(result), flush=True)
    if not equal:
        raise ValueError("Prepared parquet digest differs; equivalence not established")


if __name__ == "__main__":
    main()
