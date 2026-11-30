"""V29.3: physically separate admitted development source files.

Only manifests are exported. This is a file-store boundary, not an OS sandbox.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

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


def compare_prepared(left, right):
    """Exact logical comparison of two admitted prepared files, column by column.

    Never export row values or assertion messages. Nulls at the same positions
    are equivalent; finite numeric values must agree exactly, with no tolerance.
    """
    left_meta, right_meta = pq.ParquetFile(left), pq.ParquetFile(right)
    names = left_meta.schema_arrow.names
    same_schema = left_meta.schema_arrow.equals(right_meta.schema_arrow, check_metadata=False)
    same_rows = left_meta.metadata.num_rows == right_meta.metadata.num_rows
    if not same_schema or not same_rows:
        return {"equal": False, "schema_equal": same_schema, "row_count_equal": same_rows,
                "columns_checked": 0, "different_columns": []}
    different = []
    for name in names:
        a = pd.read_parquet(left, columns=[name])[name]
        b = pd.read_parquet(right, columns=[name])[name]
        try:
            pd.testing.assert_series_equal(a, b, check_exact=True)
        except AssertionError:
            different.append(name)
    return {"equal": not different, "schema_equal": True, "row_count_equal": True,
            "columns_checked": len(names), "different_columns": different}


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
    table, manifest = prepare(args.snapshot, args.output)
    del table
    if manifest["sources"] != pinned["source_projections"]:
        raise ValueError("Prepared snapshot projections differ")
    equal = manifest["dataset_sha256"] == pinned["dataset_sha256"]
    # Regenerate the V29.2 filtered control in the same environment.
    # This reads only its allowlisted historical projections, not reserved rows.
    direct_output = args.output / "direct_control"
    table, direct = prepare(args.root, direct_output)
    del table
    if direct["sources"] != pinned["source_projections"]:
        raise ValueError("Direct control projections differ")
    comparison = compare_prepared(direct_output / "dataset.parquet", args.output / "dataset.parquet")
    direct_matches_pin = direct["dataset_sha256"] == pinned["dataset_sha256"]
    same_run_bytes = direct["dataset_sha256"] == manifest["dataset_sha256"]
    result = {
        "status": ("complete" if equal and comparison["equal"] else
                   "same_run_content_equal_historical_digest_unresolved" if comparison["equal"] else
                   "prepared_content_differs"),
        "sources": sources,
        "prepared_rows": manifest["rows"],
        "prepared_objects": manifest["objects"],
        "prepared_dates": manifest["dates"],
        "last_date": manifest["last_date"],
        "dataset_sha256": manifest["dataset_sha256"],
        "v292_dataset_sha256": pinned["dataset_sha256"],
        "exact_prepared_bytes_equal": equal,
        "direct_control_sha256": direct["dataset_sha256"],
        "direct_control_matches_historical_pin": direct_matches_pin,
        "same_run_bytes_equal": same_run_bytes,
        "same_run_content_comparison": comparison,
        "historical_byte_gate_passed": equal,
        "historical_source_files_separate": True,
        "os_level_isolation": False,
        "new_fits": 0,
        "new_scores": 0,
    }
    write_json(args.output / "snapshot_audit.json", result)
    print("V293_AUDIT", json.dumps(result), flush=True)
    if not comparison["equal"]:
        raise ValueError("Prepared logical content differs; equivalence not established")
    # Success of this diagnostic is not success of the original historical byte gate.


if __name__ == "__main__":
    main()
