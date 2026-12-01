"""Compare a fresh fit with the two scored archives at identical keys."""

import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parents[1]
keys = ["vote_date", "vote_id", "municipality_id"]
report = {}
for phase, path, filename, columns in [
    (
        "dev",
        sys.argv[1],
        "predictions.parquet",
        ["yes_share", "reference_weight", "replay", "national_only", "margins_only", "structural"],
    ),
    ("test", sys.argv[2], "scored_predictions.parquet", ["yes_share", "weight", "raw_v241", "v241"]),
]:
    paths = [here / "evidence" / phase / filename, Path(path) / filename]
    archive, current = [pd.read_parquet(p).set_index(keys, verify_integrity=True).sort_index() for p in paths]
    pd.testing.assert_index_equal(archive.index, current.index)
    deltas = {}
    for c in columns:
        delta = (archive[c] - current[c]).abs()
        assert delta.notna().all()
        deltas[c] = float(delta.max())
        np.testing.assert_allclose(archive[c].to_numpy(float), current[c].to_numpy(float), atol=2e-6, rtol=0)
    report[phase] = {
        "rows": len(current),
        "max_absolute_delta": deltas,
        "parquet_sha256": [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths],
    }
print(json.dumps(report, indent=2))
