"""Audit the historical documentary gap from two immutable artifact ZIPs."""
import csv
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

PINS = (
    "92af3a8fa72aacd6458917e1d7c2378fbc795b835dec033d1e73239b8f2aed69",
    "58e2b80b46763d3cbc0adb944585a9d8efe6ced5e13d4ed7e84a31cbc5fad494",
)
ROSTER = "v296_replay/audit_roster.csv"
WINDOWS = (("1990-01-01", "2015-12-31"), ("2016-01-01", "2018-12-31"),
           ("2019-01-01", "2020-12-31"), ("2021-01-01", "2022-12-31"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_csv(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8"))))


def audit(replay, text):
    for path, expected in zip((replay, text), PINS, strict=True):
        require(sha(Path(path).read_bytes()) == expected, "Artifact digest mismatch")
    with zipfile.ZipFile(replay) as z:
        rb = z.read(ROSTER)
    with zipfile.ZipFile(text) as z:
        pb = z.read("page_matches.csv")
        manifest = json.loads(z.read("manifest.json"))
        require(sha(pb) == manifest["matches_sha256"], "Page match hash mismatch")
        require(sha(z.read("text_corpus.parquet")) == manifest["text_corpus_sha256"],
                "Corpus hash mismatch")
    roster = read_csv(rb)
    require(len(roster) == 306 and len({r["vote_id"] for r in roster}) == 306,
            "Roster cardinality mismatch")
    require(all(set(r) == {"vote_id", "vote_date", "usable_summary"}
                and r["usable_summary"] in {"True", "False"}
                and WINDOWS[0][0] <= r["vote_date"] <= WINDOWS[-1][1] for r in roster),
            "Roster schema or date mismatch")
    matches = read_csv(pb)
    mkeys = {(r["vote_id"], r["vote_date"]) for r in matches}
    rkeys = {(r["vote_id"], r["vote_date"]) for r in roster if r["usable_summary"] == "True"}
    require(len(matches) == len(mkeys) and mkeys == rkeys, "Page/roster support mismatch")
    periods = []
    for start, end in WINDOWS:
        rows = [r for r in roster if start <= r["vote_date"] <= end]
        missing = [r for r in rows if r["usable_summary"] == "False"]
        periods.append({"start": start, "end": end, "objects": len(rows),
                        "dates": len({r["vote_date"] for r in rows}),
                        "matched": len(rows)-len(missing), "missing": len(missing),
                        "missing_dates": len({r["vote_date"] for r in missing})})
    require([x["objects"] for x in periods] == [240, 30, 12, 24], "Fold population changed")
    pilot = [r for r in roster if r["vote_id"] in {str(i*10) for i in range(365, 373)}]
    require(len(pilot) == 8 and all(r["usable_summary"] == "False" for r in pilot),
            "Pilot no longer matches uncovered support")
    expected_dates = ["1990-09-23"]*4 + ["1991-03-03"]*2 + ["1991-06-02"]*2
    require([r["vote_date"] for r in sorted(pilot, key=lambda r: r["vote_id"])] == expected_dates,
            "Pilot date mismatch")
    return {"zip_sha256": list(PINS), "roster_sha256": sha(rb), "matches_sha256": sha(pb),
            "objects": len(roster), "matched": len(matches), "periods": periods,
            "pilot": pilot, "new_admissions": 0, "new_scores": 0}


if __name__ == "__main__":
    print(json.dumps(audit(*sys.argv[1:]), indent=2))
