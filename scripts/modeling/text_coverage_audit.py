"""Explain frozen V10.8 title fallbacks without changing corpus admission.

The original matcher is reused. Source SHA-256 checks precede all table reads;
diagnostic reasons are released only after an exact replay of the frozen
document text and availability flags. This module never reads voting outcomes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import pandas as pd

REQUIRED_SOURCES = {"sources.parquet", "objects.parquet", "pages.parquet",
                    "sections.parquet", "section_links.parquet"}
MARKERS = ("en bref", "la question a laquelle", "acceptez vous", "l essentiel en bref")


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_frozen_inputs(source_root, corpus_path, manifest):
    """Check original bytes before interpreting any source; never substitute files."""
    source_root, corpus_path = Path(source_root), Path(corpus_path)
    expected = manifest.get("source_sha256", {})
    files = []
    issues = []
    if manifest.get("status") != "complete":
        issues.append("corpus_manifest_not_complete")
    absent_pins = sorted(REQUIRED_SOURCES - set(expected))
    if absent_pins:
        issues.append("required_source_hashes_missing")
    for name, wanted in expected.items():
        if Path(name).name != name or not name.endswith(".parquet"):
            files.append({"file": name, "status": "invalid_manifest_filename"})
            issues.append("invalid_source_filename")
            continue
        path = source_root / name
        actual = sha256(path) if path.is_file() else None
        status = "verified" if actual == wanted else "missing" if actual is None else "hash_mismatch"
        files.append({"file": name, "expected_sha256": wanted, "actual_sha256": actual, "status": status})
        if status != "verified":
            issues.append("source_" + status)
    wanted = manifest.get("text_corpus_sha256")
    actual = sha256(corpus_path) if corpus_path.is_file() else None
    status = "verified" if wanted and actual == wanted else "missing" if actual is None else "hash_mismatch"
    files.append({"file": "text_corpus.parquet", "expected_sha256": wanted,
                  "actual_sha256": actual, "status": status})
    if status != "verified":
        issues.append("corpus_" + status)
    return {"passed": not issues, "issues": sorted(set(issues)),
            "missing_source_pins": absent_pins, "files": files}


def _rules():
    # Deliberately lazy: hash verification does not need modeling dependencies.
    from scripts.modeling import text_v108
    return text_v108


def describe_page(page, titles, rules=None):
    """Expose the original matcher's gates; this function admits no page itself."""
    rules = rules or _rules()
    number = int(page["page_number"])
    text = rules.clean_text(page["text"])
    heading = text[:1200]
    normalized = rules.norm(heading)
    scores = {str(v): max((rules.title_match(t, heading) for t in aliases), default=0.)
              for v, aliases in titles.items()}
    hits = sorted(v for v, score in scores.items() if score >= .94)
    if number < 2:
        gate = "first_page_excluded"
    elif len(text) < 180:
        gate = "text_shorter_than_180"
    elif len(text) > 14000:
        gate = "text_longer_than_14000"
    elif not any(marker in normalized for marker in MARKERS):
        gate = "required_header_marker_missing"
    elif number > 3 + 2 * len(titles) and not any(
        marker in normalized for marker in ("acceptez vous", "la question a laquelle")
    ):
        gate = "late_page_without_explicit_question"
    else:
        gate = None
    if gate is None:
        selection = "no_title_match" if not hits else "ambiguous_title_match" if len(hits) > 1 else "candidate"
    else:
        selection = "page_filter_rejected"
    return {"page": number, "characters": len(text), "method": str(page.get("method", "")),
            "layout_gate": gate, "selection_status": selection,
            "title_hits": hits, "title_scores": scores,
            "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}


def _fallback_reason(pages, diagnostics, vote):
    if not pages:
        return "no_extracted_nonnull_pages"
    admissible_layout = [d for d in diagnostics if d["layout_gate"] is None]
    title_hits = [d for d in diagnostics if vote in d["title_hits"]]
    eligible_hits = [d for d in admissible_layout if vote in d["title_hits"]]
    if eligible_hits:
        # A unique hit would have been selected by the canonical matcher.
        if any(d["selection_status"] == "candidate" for d in eligible_hits):
            return "unexpected_unselected_candidate"
        return "ambiguous_title_matches"
    if title_hits:
        return "title_match_blocked_by_page_filters"
    if not admissible_layout:
        return "no_page_passes_layout_filters"
    return "no_title_match_in_eligible_headers"


def audit_frames(corpus, roster, swissvotes, sources, objects, pages, rules=None):
    """Reproduce the frozen constructor from metadata and explain each fallback."""
    rules = rules or _rules()
    corpus, roster, swissvotes, sources, objects, pages = [
        f.copy() for f in (corpus, roster, swissvotes, sources, objects, pages)
    ]
    if "vote_id" not in corpus:
        corpus = corpus.reset_index()
    required_corpus = {"vote_id", "vote_date", "title_text", "document_text", "usable_summary"}
    if not required_corpus.issubset(corpus):
        raise ValueError("Frozen corpus lacks required identity/text columns")
    for frame in (corpus, roster, objects):
        frame["vote_id"] = frame.vote_id.astype(str)
    for frame in (roster, swissvotes):
        frame["vote_key"] = frame.vote_key.astype(str)
    for frame in (corpus, roster, swissvotes, sources, objects):
        frame["vote_date"] = pd.to_datetime(frame.vote_date, errors="raise")
    if (corpus.vote_id.duplicated().any() or corpus.vote_date.isna().any()
            or not corpus.vote_date.between("1990-01-01", "2022-12-31").all()):
        raise ValueError("Invalid or out-of-development frozen corpus roster")
    if not corpus.usable_summary.isin([True, False, 1, 0]).all():
        raise ValueError("Invalid frozen text availability flag")
    roster = roster[roster.vote_date.between("1990-01-01", "2022-12-31")]
    roster = roster.merge(swissvotes, on=["vote_key", "vote_date"], validate="one_to_one")
    if roster.vote_id.duplicated().any() or set(roster.vote_id) != set(corpus.vote_id):
        raise ValueError("Title metadata does not reproduce the frozen object roster")
    roster = roster.merge(objects, on=["vote_id", "vote_date"], how="left", validate="one_to_one")
    sources = sources[sources.language.eq("fr") & sources.official_url.str.match(
        r"^https://(?:www\.)?bk\.admin\.ch/", na=False)]
    sources = sources[sources.vote_date.between("1990-01-01", "2022-12-31")]
    fixed = corpus.set_index("vote_id", verify_integrity=True)
    records = []
    for day, group in roster.groupby("vote_date"):
        day_sources = sources[sources.vote_date.eq(day)]
        titles = {str(r.vote_id): [str(x) for x in (r.titel_off_f, r.titel_kurz_f) if pd.notna(x)]
                  for r in group.itertuples()}
        picked, diagnostics, page_records, eligible = {}, [], [], set()
        source = None
        if len(day_sources) == 1:
            source = day_sources.iloc[0]
            eligible = set(group.loc[group.source_id.eq(source.source_id)
                                    & group.pdf_sha256.eq(source.pdf_sha256), "vote_id"])
            pp = pages[pages.source_id.eq(source.source_id)
                       & pages.pdf_sha256.eq(source.pdf_sha256) & pages.text.notna()]
            if pp.page_number.duplicated().any():
                raise ValueError("Duplicate physical page numbers in pinned source")
            page_records = pp.to_dict("records")
            picked = rules.pick_pages(page_records, titles)
            diagnostics = [describe_page(p, titles, rules) for p in page_records]
        for row in group.itertuples():
            vote = str(row.vote_id)
            title = str(row.titel_off_f if pd.notna(row.titel_off_f) else row.titel_kurz_f)
            chosen = picked.get(vote) if vote in eligible else None
            predicted_text = title + "\n" + chosen["text"] if chosen else title
            expected = fixed.loc[vote]
            matches = {
                "date_equal": bool(pd.Timestamp(expected.vote_date) == day),
                "title_equal": bool(expected.title_text == title),
                "availability_equal": bool(bool(expected.usable_summary) == bool(chosen)),
                "document_equal": bool(expected.document_text == predicted_text),
            }
            reason = None
            if not chosen:
                if len(day_sources) == 0:
                    reason = "official_french_source_missing"
                elif len(day_sources) > 1:
                    reason = "official_french_source_not_unique"
                elif pd.isna(row.source_id) or pd.isna(row.pdf_sha256):
                    reason = "object_source_link_missing"
                elif vote not in eligible:
                    reason = "object_source_identity_mismatch"
                else:
                    reason = _fallback_reason(page_records, diagnostics, vote)
            target_hit_pages = [d for d in diagnostics if vote in d["title_hits"]]
            blocked_hits = Counter(d["layout_gate"] for d in target_hit_pages if d["layout_gate"])
            title_evidence = [{"page": d["page"], "score": d["title_scores"][vote],
                               "layout_gate": d["layout_gate"], "selection_status": d["selection_status"],
                               "n_matching_titles": len(d["title_hits"])} for d in target_hit_pages]
            records.append({
                "vote_id": vote, "vote_date": str(day.date()),
                "period": "historical_before_2016" if day < pd.Timestamp("2016-01-01") else "validation_2016_2022",
                "frozen_usable_summary": bool(expected.usable_summary), "replayed_usable_summary": bool(chosen),
                **matches, "replay_exact": all(matches.values()), "fallback_reason": reason,
                "official_french_sources_on_date": int(len(day_sources)),
                "object_source_id": None if pd.isna(row.source_id) else str(row.source_id),
                "pdf_sha256": None if pd.isna(row.pdf_sha256) else str(row.pdf_sha256),
                "source_url": str(source.official_url) if source is not None else None,
                "matched_page": int(chosen["page"]) if chosen else None,
                "matched_score": float(chosen["score"]) if chosen else None,
                "same_source_extracted_pages": len(page_records),
                "pages_passing_layout_filters": sum(d["layout_gate"] is None for d in diagnostics),
                "brochure_page_filter_counts": dict(Counter(d["layout_gate"] or "passed_layout" for d in diagnostics)),
                "target_title_evidence_pages": title_evidence,
                "target_title_blocker_counts": dict(blocked_hits),
                "evidence_scope": "Matcher decision only; rejected or ambiguous pages are not adjudicated as object contents.",
            })
    mismatches = [r for r in records if not r["replay_exact"]]
    if mismatches:
        return {"status": "blocked_replay_mismatch", "replay_exact": False,
                "objects": len(records), "mismatch_count": len(mismatches),
                "mismatches": [{k: r[k] for k in ("vote_id", "date_equal", "title_equal", "availability_equal", "document_equal")}
                               for r in mismatches],
                "fallbacks": [], "objects_replay": [],
                "note": "No causal attribution of frozen fallbacks was released: current reconstruction differs."}
    fallbacks = sorted([r for r in records if not r["frozen_usable_summary"]],
                       key=lambda r: (r["vote_date"], r["vote_id"]))
    summaries = []
    for period in ("all", "historical_before_2016", "validation_2016_2022"):
        rr = records if period == "all" else [r for r in records if r["period"] == period]
        ff = [r for r in rr if not r["frozen_usable_summary"]]
        summaries.append({"period": period, "objects": len(rr), "matched": len(rr) - len(ff),
                          "fallbacks": len(ff), "reasons": dict(Counter(r["fallback_reason"] for r in ff))})
    return {"status": "complete", "replay_exact": True, "objects": len(records),
            "mismatch_count": 0, "summary": summaries, "fallbacks": fallbacks,
            "objects_replay": records,
            "evidence": {"matching_rules": "scripts.modeling.text_v108.pick_pages",
                         "requires_source_identity_verification": True,
                         "aliases": "Original official and short Swissvotes titles; exact frozen output replay verified.",
                         "historical_publication_certified": False,
                         "page_semantics_manually_validated": False,
                         "scope": "Explanation of frozen admission, not a replacement corpus or an error verdict."}}


def _write_report(output, report):
    output = Path(output)
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Preserve the existing coverage audit")
    output.mkdir(parents=True, exist_ok=True)
    (output / "audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    if report.get("status") == "complete":
        for key, name in (("fallbacks", "fallbacks.csv"), ("objects_replay", "object_replay.csv")):
            rows = []
            for row in report[key]:
                rows.append({k: json.dumps(v, ensure_ascii=False, sort_keys=True) if isinstance(v, (dict, list)) else v
                             for k, v in row.items()})
            pd.DataFrame(rows).to_csv(output / name, index=False)


def run(source_root, corpus_path, manifest_path, output, *, roster_path=None, swissvotes_path=None):
    source_root, corpus_path, manifest_path, output = map(Path, (source_root, corpus_path, manifest_path, output))
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Preserve the existing coverage audit")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    verification = verify_frozen_inputs(source_root, corpus_path, manifest)
    report = {"schema_version": 1, "verification": verification,
              "status": "blocked_source_identity", "fallbacks": []}
    if not verification["passed"]:
        _write_report(output, report)
        return report
    roster_path = Path(roster_path) if roster_path is not None else source_root.parent / "municipal_v3/object_features.csv"
    swissvotes_path = Path(swissvotes_path) if swissvotes_path is not None else source_root.parent / "swissvotes/swissvotes_clean.parquet"
    missing = [str(p) for p in (roster_path, swissvotes_path) if not p.is_file()]
    if missing:
        report.update(status="blocked_missing_title_metadata", missing_metadata=missing,
                      note="Original matching needs official and short titles; corpus title alone is insufficient for an exact replay.")
        _write_report(output, report)
        return report
    try:
        corpus = pd.read_parquet(corpus_path, columns=["vote_id", "vote_date", "title_text", "document_text", "usable_summary"])
        roster = pd.read_csv(roster_path, usecols=["vote_id", "vote_key", "vote_date"],
                             dtype={"vote_id": str, "vote_key": str})
        swissvotes = pd.read_parquet(swissvotes_path, columns=["vote_key", "vote_date", "titel_kurz_f", "titel_off_f"],
                                     filters=[("vote_date", "<", pd.Timestamp("2023-01-01"))])
        sources = pd.read_parquet(source_root / "sources.parquet",
                                  columns=["source_id", "pdf_sha256", "vote_date", "official_url", "language"])
        objects = pd.read_parquet(source_root / "objects.parquet", columns=["vote_id", "vote_date", "source_id", "pdf_sha256"])
        pages = pd.read_parquet(source_root / "pages.parquet", columns=["source_id", "pdf_sha256", "page_number", "text", "method", "status"])
        result = audit_frames(corpus, roster, swissvotes, sources, objects, pages)
        report.update(result)
        # These title metadata were not pinned separately in V10.8. Record the
        # admitted projections, not unprojected Swissvotes outcomes.
        report["title_metadata"] = {
            "not_separately_pinned_in_original_manifest": True,
            "swissvotes_projection_sha256": hashlib.sha256(swissvotes.to_json(orient="split", date_format="iso").encode()).hexdigest(),
            "roster_projection_sha256": hashlib.sha256(roster.to_json(orient="split", date_format="iso").encode()).hexdigest(),
            "outcome_columns_read": False,
        }
    except Exception as exc:
        report.update(status="blocked_audit_error", error_type=type(exc).__name__, error=str(exc), fallbacks=[])
    _write_report(output, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source-root", "corpus", "manifest", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--roster", type=Path)
    parser.add_argument("--swissvotes", type=Path)
    args = parser.parse_args()
    result = run(args.source_root, args.corpus, args.manifest, args.output,
                 roster_path=args.roster, swissvotes_path=args.swissvotes)
    print(json.dumps({"status": result["status"], "replay_exact": result.get("replay_exact"),
                      "summary": result.get("summary"), "issues": result["verification"]["issues"]},
                     ensure_ascii=False, allow_nan=False))
    if result["status"] != "complete":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
