"""Guard the provenance boundary and distinguish rejection from semantic error."""
import hashlib
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from scripts.modeling.text_coverage_audit import (
    REQUIRED_SOURCES,
    audit_frames,
    describe_page,
    run,
    verify_frozen_inputs,
)


def simple_rules(picked=None):
    """Inject elementary matching for unit tests; runtime uses text_v108 itself."""
    return SimpleNamespace(
        clean_text=str,
        norm=lambda value: " ".join(value.lower().split()),
        title_match=lambda title, header: float(title.lower() in header.lower()),
        pick_pages=lambda pages, titles: picked or {},
    )


def frames():
    dates = pd.to_datetime(["2010-01-01", "2010-01-01"])
    page_text = "Titre officiel A — en bref. " + "Contexte descriptif. " * 14
    corpus = pd.DataFrame({"vote_id": ["a", "b"], "vote_date": dates,
                           "title_text": ["Titre officiel A", "Titre officiel B"],
                           "document_text": ["Titre officiel A\n" + page_text, "Titre officiel B"],
                           "usable_summary": [True, False]})
    roster = pd.DataFrame({"vote_id": ["a", "b"], "vote_key": ["1", "2"], "vote_date": dates})
    swiss = pd.DataFrame({"vote_key": ["1", "2"], "vote_date": dates,
                          "titel_off_f": ["Titre officiel A", "Titre officiel B"],
                          "titel_kurz_f": ["Titre court A", "Titre court B"]})
    sources = pd.DataFrame({"source_id": ["s"], "pdf_sha256": ["h"], "vote_date": [dates[0]],
                            "official_url": ["https://www.bk.admin.ch/example.pdf"], "language": ["fr"]})
    objects = pd.DataFrame({"vote_id": ["a", "b"], "vote_date": dates,
                            "source_id": ["s", "s"], "pdf_sha256": ["h", "h"]})
    pages = pd.DataFrame({"source_id": ["s"], "pdf_sha256": ["h"], "page_number": [2],
                          "text": [page_text], "method": ["native"], "status": ["EXTRACTED"]})
    chosen = {"a": {"text": page_text, "page": 2, "score": 1., "method": "native"}}
    return (corpus, roster, swiss, sources, objects, pages), simple_rules(chosen)


def test_source_mismatch_stops_before_any_parquet_read_and_emits_blocked_report():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / "sources"
        source.mkdir()
        pins = {}
        for name in REQUIRED_SOURCES:
            payload = (name + " is deliberately not parquet").encode()
            (source / name).write_bytes(payload)
            pins[name] = hashlib.sha256(payload).hexdigest()
        corpus = root / "corpus.parquet"
        corpus.write_bytes(b"also not parquet")
        manifest = {"status": "complete", "source_sha256": pins,
                    "text_corpus_sha256": hashlib.sha256(corpus.read_bytes()).hexdigest()}
        assert verify_frozen_inputs(source, corpus, manifest)["passed"]
        (source / "pages.parquet").write_bytes(b"wrong edition")
        path = root / "manifest.json"
        path.write_text(json.dumps(manifest))
        result = run(source, corpus, path, root / "output")
        assert result["status"] == "blocked_source_identity"
        assert "source_hash_mismatch" in result["verification"]["issues"]
        assert result["fallbacks"] == []
        assert (root / "output/audit.json").is_file()
        assert not (root / "output/fallbacks.csv").exists()


def test_page_obstacles_separate_title_ambiguity_from_layout_and_length():
    rules = simple_rules()
    titles = {"a": ["Unique A"], "b": ["Unique B"]}
    text = "Unique A en bref " + "Description " * 20
    p = {"page_number": 2, "text": text, "method": "native"}
    assert describe_page(p, titles, rules)["selection_status"] == "candidate"
    no_marker = {**p, "text": text.replace("en bref", "contexte")}
    diagnosis = describe_page(no_marker, titles, rules)
    assert diagnosis["layout_gate"] == "required_header_marker_missing"
    assert diagnosis["title_hits"] == ["a"]
    ambiguous = describe_page({**p, "text": text + " Unique B"}, titles, rules)
    assert ambiguous["selection_status"] == "ambiguous_title_match"
    short = describe_page({**p, "text": "Unique A en bref"}, titles, rules)
    assert short["layout_gate"] == "text_shorter_than_180"
    late = describe_page({**p, "page_number": 20}, titles, rules)
    assert late["layout_gate"] == "late_page_without_explicit_question"


def test_exact_replay_is_required_before_releasing_fallback_reasons():
    data, rules = frames()
    result = audit_frames(*data, rules=rules)
    assert result["status"] == "complete" and result["replay_exact"]
    assert len(result["fallbacks"]) == 1
    assert result["fallbacks"][0]["fallback_reason"] == "no_title_match_in_eligible_headers"
    assert result["summary"][1]["fallbacks"] == 1
    serialized = json.dumps(result, allow_nan=False)
    assert "Contexte descriptif" not in serialized
    # Identical admission flags are not sufficient: exact text must also match.
    data[0].loc[0, "document_text"] += " Changed source text"
    blocked = audit_frames(*data, rules=rules)
    assert blocked["status"] == "blocked_replay_mismatch"
    assert blocked["fallbacks"] == []
    assert blocked["mismatches"][0]["availability_equal"]
    assert not blocked["mismatches"][0]["document_equal"]


def test_absent_source_is_not_misreported_as_title_or_ocr_failure():
    data, _ = frames()
    corpus, roster, swiss, sources, objects, pages = data
    corpus["usable_summary"] = False
    corpus["document_text"] = corpus.title_text
    result = audit_frames(corpus, roster, swiss, sources.iloc[:0], objects, pages, rules=simple_rules())
    assert result["status"] == "complete"
    assert {r["fallback_reason"] for r in result["fallbacks"]} == {"official_french_source_missing"}
    assert all(not r["target_title_evidence_pages"] for r in result["fallbacks"])
    # Source exists, but a mismatched object hash is a separate provenance gate.
    objects["pdf_sha256"] = "different"
    result = audit_frames(corpus, roster, swiss, sources, objects, pages, rules=simple_rules())
    assert result["status"] == "complete"
    assert {r["fallback_reason"] for r in result["fallbacks"]} == {"object_source_identity_mismatch"}
