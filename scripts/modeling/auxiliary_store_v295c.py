"""V29.5c: gate the remaining historical replay artifacts; no fitting."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.modeling.spatial_margins_v81 import load_settlement

KEYS = ["vote_id", "municipality_id", "vote_date"]
CUTOFF = pd.Timestamp("2023-01-01")
PINS = {
    "text": (45367633898, 14906199977, "v1089-acquisition-text",
             "58e2b80b46763d3cbc0adb944585a9d8efe6ced5e13d4ed7e84a31cbc5fad494"),
    "settlement": (45292731014, 14873834489, "poll-acquisition-v81",
                   "957bc315c3c674c2e5d0d70b120b24388538f6e36dd30211e01faf9a15c3eae6"),
    "fusion": (45293115635, 14875157414, "national-fusion-v81",
               "074b027cb8c70c34bb9bc3eb2a608be5247c4675a2694c56c6fd4197064621ab"),
    "frozen": (46060624437, 15228766542, "v241-robust-heads",
               "93b6c94bbb7605e9a1f431540a04d4cfa0644a020831915aab8e93cb152002d7"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def checked(path, expected):
    require(isinstance(expected, str) and digest(path) == expected,
            f"Manifest file hash mismatch: {path.name}")
    return path


def dates(frame):
    d = pd.to_datetime(frame.vote_date, errors="raise")
    require(d.notna().all() and d.lt(CUTOFF).all(), "Nonhistorical or missing date")
    return d


def roster_match(frame, roster):
    d = dates(frame)
    expected = frame.vote_id.astype(str).map(roster)
    require(expected.notna().all() and expected.eq(d).all(), "Object/date mismatch")


def validate_keys(frame, roster, rows=138868, objects=66, days=23):
    roster_match(frame, roster)
    d = frame.assign(vote_id=frame.vote_id.astype(str),
                     municipality_id=frame.municipality_id.astype(str),
                     vote_date=dates(frame))
    require(frame[KEYS].notna().all().all(), "Missing prediction key")
    require(not d.duplicated(KEYS).any(), "Duplicate prediction key")
    require(len(d) == rows and d.vote_id.nunique() == objects
            and d.vote_date.nunique() == days, "Prediction population mismatch")
    require(d.vote_date.ge("2016-01-01").all(), "Unexpected prediction period")
    return d.set_index(KEYS, verify_integrity=True).sort_index()


def historical_parquet(path, roster, columns, predictions=True):
    # Inspect dates and identities before admitting any target-bearing columns.
    k = KEYS if predictions else ["vote_id", "vote_date"]
    meta = pd.read_parquet(path, columns=k)
    if predictions:
        validate_keys(meta, roster)
    else:
        roster_match(meta, roster)
        require(len(meta) == 306 and not meta.vote_id.astype(str).duplicated().any(),
                "Text corpus population mismatch")
    return pd.read_parquet(path, columns=columns) if columns is not None else meta


def copy_checked(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    require(not dst.exists(), "Preserve prior output")
    shutil.copyfile(src, dst)
    expected = digest(src)
    checked(dst, expected)
    return expected


def load_manifest(path):
    return json.loads(path.read_text(encoding="utf-8"))


def run(root, polls, semantics, output):
    require(not output.exists(), "Preserve prior audit")
    pm = load_manifest(polls / "manifest.json")
    sm = load_manifest(semantics / "manifest.json")
    for directory, m, suffix, expected in (
        (polls, pm, ".csv", {"objects", "current", "historical", "regional"}),
        (semantics, sm, ".json", {"history", "current"}),
    ):
        hashes = m["projection_sha256"]
        require(set(hashes) == expected, "Unexpected tracked projections")
        for key, sha in hashes.items():
            checked(directory / (key + suffix), sha)
    objects = pd.read_csv(polls / "objects.csv", dtype={"vote_id": str, "vote_key": str})
    require(len(objects) == 362 and objects.vote_id.is_unique
            and objects.vote_key.is_unique, "Unexpected roster")
    roster = pd.Series(dates(objects).to_numpy(), index=objects.vote_id)
    by_key = pd.Series(dates(objects).to_numpy(), index=objects.vote_key)

    manifests = {name: load_manifest(root / name / "manifest.json") for name in PINS}
    acq, fusion, text, frozen = (manifests[n] for n in ("settlement", "fusion", "text", "frozen"))
    settlement_path = checked(root / "settlement" / "settlement_polls.csv",
                              acq["hashes"]["settlement_polls.csv"])
    raw = pd.read_csv(settlement_path, dtype={"vote_key": str})
    require(len(raw) > 0 and raw.vote_key.map(by_key).eq(dates(raw)).all(),
            "Settlement roster mismatch")
    national = pd.read_csv(polls / "current.csv", dtype={"vote_key": str})
    settlement = load_settlement(settlement_path, national)
    meta = ["survey_start", "survey_end", "source_url", "chart_title"]
    j = settlement.merge(national[["vote_key", "wave", *meta]], on=["vote_key", "wave"],
                         how="left", validate="many_to_one", suffixes=("", "_national"))
    require(all(j[c].eq(j[c + "_national"]).all() for c in meta),
            "Settlement additional metadata mismatch")

    require(fusion["status"] == text["status"] == frozen["status"] == "complete",
            "Incomplete historical artifact")
    require(fusion["same_date_excluded"] is True
            and fusion["comparison_targets_loaded"] is False
            and frozen["comparison_targets_loaded"] is False,
            "Unexpected artifact protocol declaration")
    checked(root / "settlement" / "manifest.json", fusion["acquisition_sha"])
    corpus = checked(root / "text" / "text_corpus.parquet", text["text_corpus_sha256"])
    require(frozen["corpus_sha256"] == digest(corpus), "Frozen corpus mismatch")
    corpus_meta = historical_parquet(corpus, roster, None, predictions=False)

    fp = checked(root / "fusion" / "national_predictions.parquet", fusion["prediction_hash"])
    bp = checked(root / "frozen" / "predictions.parquet", frozen["prediction_sha256"])
    f = validate_keys(historical_parquet(fp, roster, KEYS + ["yes_share"]), roster)
    b = validate_keys(historical_parquet(
        bp, roster, KEYS + ["yes_share", "reference", "reference_weight", "scaled_squared"]
    ), roster)
    require(f.index.equals(b.index), "Frozen/fusion key mismatch")
    require(np.array_equal(f.yes_share.to_numpy(), b.yes_share.to_numpy()),
            "Frozen/fusion target mismatch")
    require(b[["yes_share", "reference", "scaled_squared"]].apply(
        lambda x: x.between(0, 1).all()).all(), "Invalid historical proportions")
    require(np.isfinite(b.reference_weight).all() and b.reference_weight.ge(0).all(),
            "Invalid historical weights")

    files = {}
    for name, path in (("settlement", settlement_path), ("fusion", fp),
                       ("text", corpus), ("frozen", bp)):
        for src in (path, root / name / "manifest.json"):
            relative = Path(name) / src.name
            files[str(relative)] = copy_checked(src, output / relative)
    for name, directory in (("polls", polls), ("semantics", semantics)):
        for src in sorted(directory.iterdir()):
            if src.is_file():
                relative = Path(name) / src.name
                files[str(relative)] = copy_checked(src, output / relative)
    result = {
        "status": "passed_artifact_admission_only",
        "pins": PINS,
        "historical_cutoff_exclusive": str(CUTOFF.date()),
        "settlement_rows": len(settlement),
        "settlement_waves": int(len(settlement) / 3),
        "settlement_objects": int(settlement.vote_key.nunique()),
        "corpus_objects": len(corpus_meta),
        "prediction_rows": len(b),
        "prediction_objects": int(b.index.get_level_values("vote_id").nunique()),
        "prediction_dates": int(b.index.get_level_values("vote_date").nunique()),
        "target_match_exact": True,
        "files_sha256": files,
        "strict_forecast_ready": False,
        "full_replay_isolated": False,
        "new_fits": 0,
        "new_scores": 0,
    }
    (output / "audit.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("V295C_AUDIT", json.dumps(result), flush=True)


def self_test():
    d = pd.DataFrame({"vote_id": ["1"], "municipality_id": ["10"],
                      "vote_date": [pd.Timestamp("2022-09-25")]})
    roster = pd.Series([pd.Timestamp("2022-09-25")], index=["1"])
    validate_keys(d, roster, 1, 1, 1)
    cases = [
        (d.assign(vote_date=pd.Timestamp("2023-01-01")), "Nonhistorical"),
        (d.assign(vote_date=pd.NaT), "Nonhistorical"),
        (d.assign(vote_id="2"), "Object/date mismatch"),
        (pd.concat([d, d]), "Duplicate prediction key"),
        (d.assign(municipality_id=None), "Missing prediction key"),
    ]
    for bad, message in cases:
        try:
            validate_keys(bad, roster, 1, 1, 1)
        except ValueError as exc:
            require(message in str(exc), f"Wrong rejection: {exc}")
        else:
            raise AssertionError(f"Accepted invalid input: {message}")
    with tempfile.TemporaryDirectory() as tmp:
        a = Path(tmp) / "a"
        b = Path(tmp) / "b"
        a.write_bytes(b"historical")
        expected = copy_checked(a, b)
        checked(b, expected)
        b.write_bytes(b"altered")
        try:
            checked(b, expected)
        except ValueError:
            pass
        else:
            raise AssertionError("Accepted altered file")
    print("V295C_SELF_TEST 7 passed", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    for arg in ("root", "polls", "semantics", "output"):
        parser.add_argument("--" + arg, type=Path)
    a = parser.parse_args()
    if a.self_test:
        self_test()
    else:
        require(all(x is not None for x in (a.root, a.polls, a.semantics, a.output)),
                "All source/output paths required")
        run(a.root, a.polls, a.semantics, a.output)


if __name__ == "__main__":
    main()
