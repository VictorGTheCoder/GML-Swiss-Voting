"""Offline readback of V30.5i. No target data, fit, or network.
Usage: python verify_v305j.py PLAN_JSON ARTIFACT_DIRECTORY
"""
import hashlib
import json
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

PINS = {
    0: (15338522806, "62f898bc26f76add33cf11d4dec3d74fe39e5a0e3696009d705101c5dc6645e9"),
    1: (15337724676, "583e9339e0ecb9c6687ee0cf1af7286e507bcd30651081047fbde245bac92046"),
    2: (15338691062, "5515a740cd2b56d7cddcace3ab449cc7cb6e92c6f65bfa337a4e4b5503e47f39"),
    3: (15338676133, "d3dece57798d29e1ed48d05049305aa34c3f873b62e6a24617018c062ceb64b9"),
}

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def verify(plan_path, artifact_dir):
    plan = json.loads(plan_path.read_text())
    expected = {(r["vote_id"], r["vote_date"], r["shard"]) for r in plan["rows"]}
    assert len(expected) == len(plan["rows"]) == 67
    rows, actual, shards = [], [], []
    for shard, (artifact, pin) in PINS.items():
        path = artifact_dir / f"github-actions-artifact-{artifact}.zip"
        assert digest(path.read_bytes()) == pin
        with zipfile.ZipFile(path) as z:
            assert set(z.namelist()) == {"manifest.json", "candidate_legal_text.jsonl"}
            mb = z.read("manifest.json")
            raw = z.read("candidate_legal_text.jsonl")
        m = json.loads(mb)
        assert m["shard"] == shard and m["version"] == "V30.5i"
        assert digest(raw) == m["candidate_corpus_sha256"]
        c = [json.loads(line) for line in raw.splitlines()]
        rr = {r["vote_id"]: r for r in m["rows"]}
        assert len(rr) == len(m["rows"]) == m["attempted"] == m["requested"]
        assert len({x["vote_id"] for x in c}) == len(c) == m["candidate_count"]
        assert not any(m[k] for k in ("new_admissions", "new_fits", "new_scores", "reserved_targets_opened"))
        assert {x["vote_id"] for x in c} == {r["vote_id"] for r in rr.values() if r["status"] == "candidate_review_required"}
        for r in rr.values():
            assert not r["admitted"] and r["vote_date"] < "2016"
            assert len(r["pdf_sha256"]) == 64
        for x in c:
            r = rr[x["vote_id"]]
            assert digest(x["legal_text"].encode()) == x["text_sha256"] == r["text_sha256"]
            for k in ("vote_date", "publication_date", "archive_id", "pdf_sha256", "first_page", "last_page", "mechanical_checks_pass"):
                assert x[k] == r[k]
            assert x["publication_date"] < x["vote_date"] and not x["admitted"]
            assert len(r["pages"]) == r["last_page"] - r["first_page"] + 1
            assert sum(y["words"] for y in r["pages"]) == r["candidate_words"]
            assert all(y["expected_printed_page"] == r["first_page"] + i for i, y in enumerate(r["pages"]))
            assert r["mechanical_checks_pass"] == all(y["footer_ok"] and y["density_ok"] for y in r["pages"])
        actual.extend((r["vote_id"], r["vote_date"], shard) for r in rr.values())
        rows.extend(rr.values())
        shards.append({"shard": shard, "artifact": artifact, "zip_sha256": pin,
                       "manifest_sha256": digest(mb), "corpus_sha256": digest(raw),
                       "candidates": len(c), "mechanical_pass": sum(r.get("mechanical_checks_pass", False) for r in rr.values()),
                       "words": sum(r.get("candidate_words", 0) for r in rr.values()),
                       "pages": sum(len(r.get("pages", [])) for r in rr.values())})
    assert len(actual) == len(set(actual)) == 67 and set(actual) == expected
    by_pdf = defaultdict(list)
    for r in rows:
        by_pdf[r["pdf_sha256"]].append(r["vote_id"])
    candidates = [r for r in rows if r["status"] == "candidate_review_required"]
    return {"shards": shards, "status_counts": dict(Counter(r["status"] for r in rows)),
            "candidate_dates": sorted({r["vote_date"] for r in candidates}),
            "unique_pdf_hashes": len(by_pdf),
            "shared_pdf_groups": sorted(sorted(v) for v in by_pdf.values() if len(v) > 1),
            "candidate_ids": sorted(r["vote_id"] for r in candidates),
            "quarantined_ids": sorted(r["vote_id"] for r in rows if r["status"] != "candidate_review_required"),
            "mechanical_failures": {r["vote_id"]: [p for p in r["pages"] if not (p["footer_ok"] and p["density_ok"])] for r in candidates if not r["mechanical_checks_pass"]}}

if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, ensure_ascii=False))
