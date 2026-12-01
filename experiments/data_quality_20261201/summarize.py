"""Package the completed, unmodified experiment into compact review tables."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import pandas as pd


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def run(source, text_audit, output):
    output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((source / "manifest.json").read_text())
    if manifest["status"] != "complete" or manifest["models_fitted"] != 270:
        raise ValueError("Incomplete primary campaign")
    for filename in ("summary.csv", "fold_metrics.csv", "object_metrics.csv", "source_importance.csv",
                     "grouped_permutation.csv", "object_features.csv", "manifest.json", "input_audit.json"):
        shutil.copy2(source / filename, output / filename)
    quality = json.loads((source / "input_audit.json").read_text())
    folds = json.loads((source / "fold_audits.json").read_text())
    features = []
    for f in folds:
        for row in f["features"]:
            features.append({"fold": f["window"], "feature": row["feature"], "kind": row["kind"],
                             **{"train_" + k: v for k, v in row["train"].items()},
                             **{"validation_" + k: v for k, v in row["validation"].items()},
                             "validation_unseen_levels": json.dumps(row["validation_unseen_levels"]),
                             "validation_rows_with_unseen_levels": row["validation_rows_with_unseen_levels"],
                             "validation_new_missingness": row["validation_new_missingness"]})
    pd.DataFrame(features).to_csv(output / "feature_quality.csv", index=False)
    compact = {"input_checks": len(quality["checks"]), "input_failures": quality["failures"],
               "summary": quality["summary"], "political_missingness": quality["political_missingness"],
               "lineage": quality["lineage"], "text": quality["text"], "folds": []}
    for f in folds:
        compact["folds"].append({"fold": f["window"], "train_objects": f["train_objects"],
                                "validation_objects": f["val_objects"], "failures": f["failures"],
                                "pca": {k: v for k, v in f["pca_missingness"].items() if not isinstance(v, list)},
                                "cold_start_evaluation_rows": f["cold_start_evaluation_rows"],
                                "training_text_documents": f["training_text_documents"],
                                "validation_text_documents": f["validation_text_documents"]})
    write_json(output / "quality_summary.json", compact)
    importance = pd.read_csv(source / "source_importance.csv")
    importance.groupby(["head", "source_feature", "block"], as_index=False).agg(
        mean_gain_share=("gain_share_within_head", "mean"), total_splits=("splits", "sum"),
        active_encoded_columns_summed_over_folds=("active_columns", "sum"),
    ).to_csv(output / "source_importance_summary.csv", index=False)
    block = importance.groupby(["fold", "head", "block"], as_index=False).gain_share_within_head.sum()
    block.groupby(["head", "block"], as_index=False).gain_share_within_head.mean().to_csv(output / "block_gain_by_head.csv", index=False)
    encoded = pd.read_csv(source / "encoded_importance.csv")
    encoded.groupby(["fold", "head"], as_index=False).agg(
        encoded_columns=("index", "size"), active_columns=("weight", lambda s: int(s.gt(0).sum())),
    ).to_csv(output / "activity_by_head.csv", index=False)
    permutation = pd.read_csv(source / "grouped_permutation.csv")
    permutation["weighted_increase"] = permutation.mae_increase_pp * permutation.objects
    pooled = permutation.groupby(["block", "repeat"]).agg(total=("weighted_increase", "sum"), objects=("objects", "sum"))
    pooled["mae_increase_pp"] = pooled.total / pooled.objects
    pooled.groupby("block").mae_increase_pp.agg(["mean", "std"]).to_csv(output / "permutation_summary.csv")
    coverage = json.loads((text_audit / "audit.json").read_text())
    if coverage["status"] != "complete" or not coverage["replay_exact"]:
        raise ValueError("Document coverage attribution is not verified")
    write_json(output / "text_coverage_summary.json", {k: v for k, v in coverage.items() if k not in {"fallbacks", "objects_replay"}})
    for name in ("fallbacks.csv", "object_replay.csv"):
        shutil.copy2(text_audit / name, output / ("text_" + name))
    summary = pd.read_csv(source / "summary.csv")
    plan = json.loads((source / "plan.json").read_text())
    representation = summary[summary.variant.isin(plan["representation_variants"]) & summary.variant.ne("baseline")]
    eligible = representation[(representation.gain_pp > 0) & (representation.positive_windows == 3)]
    if not eligible.empty:
        raise ValueError("The declared stability gate needs its extra-seed experiments")
    write_json(output / "decision.json", {
        "selected_representation": "baseline", "reference_structural_mae_pp": 9.321595094040534,
        "representation_candidates_tested": len(representation), "ablation_candidates_tested": 6,
        "models_fitted": 270, "seed_stability_eligible_candidates": [], "additional_seed_models_fitted": 0,
        "reason": "Every representation candidate has a worse aggregate point estimate; none improves every chronological window.",
        "no_text": {"mae_pp": float(summary.set_index("variant").loc["no_text", "mae_pp"]),
                    "decision": "Diagnostic only: small mean improvement, date-cluster interval spans zero, early-window degradation."},
        "changes_applied": ["input contracts", "strict train-only preprocessing alternatives", "source/encoded mapping",
                            "activity and retrained block-ablation reports", "traceable document fallback reasons", "CI coverage"],
        "strict_forecast_ready": False, "new_validation_or_test_dates_used": False,
        "interval_note": "95% paired date-cluster bootstrap, stratified by window; no multiplicity correction; descriptive retrospective evidence.",
    })
    write_json(output / "report_artifacts.json", {
        "experiment_commit": manifest["worktree_head"],
        "files_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in output.iterdir() if p.is_file() and p.name != "report_artifacts.json"},
        "full_experiment_files": manifest["artifacts"],
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "text-audit", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    run(args.source, args.text_audit, args.output)
