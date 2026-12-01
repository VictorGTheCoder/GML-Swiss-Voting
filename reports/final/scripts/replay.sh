#!/usr/bin/env bash
# À lancer dans l'environnement Python de requirements-experiments.txt.
set -euo pipefail
root=$(git rev-parse --show-toplevel)
cd "$root"
work=$(mktemp -d "${TMPDIR:-/tmp}/gml-v241-XXXXXXXX")
printf 'Répertoire des résultats : %s\n' "$work"
repo=VictorGTheCoder/GML-Swiss-Voting
gh run download 45367633898 -R "$repo" -n v1089-acquisition-text -D "$work/input/text"
gh run download 45292731014 -R "$repo" -n poll-acquisition-v81 -D "$work/input/settlement"
gh run download 45293115635 -R "$repo" -n national-fusion-v81 -D "$work/input/fusion"
gh run download 46060624437 -R "$repo" -n v241-robust-heads -D "$work/input/frozen"
node experiments/municipal_v29/auxiliary_poll_boundary_v295a.mjs . "$work/polls"
node experiments/municipal_v29/auxiliary_semantic_boundary_v295b.mjs . "$work/semantics"
python -m scripts.modeling.auxiliary_store_v295c --root "$work/input" --polls "$work/polls" --semantics "$work/semantics" --output "$work/store"
python -m scripts.modeling.replay_supplement_v294 --snapshot "$work/sources" --pinned reports/experiments/v29_campaign/V29.2-results.json
python -m scripts.modeling.isolated_replay_v296 --base "$work/base" --sources "$work/sources" --auxiliary "$work/store" --output "$work/dev" --audit-dir reports/experiments/v29_campaign
python reports/final/scripts/inventory.py "$work/base" "$work/input/text/text_corpus.parquet"
revision=ddfd4d96a2f6fb3704c191f9438948cd355541b1
mkdir "$work/holdout-code"
git archive "$revision" scripts experiments/municipal_v5 reports/experiments/v29_campaign | tar -x -C "$work/holdout-code"
ln -s "$root/data" "$work/holdout-code/data"
cd "$work/holdout-code"
python -m scripts.modeling.holdout_v241_v41 --base "$work/test-base" --sources "$work/sources" --auxiliary "$work/store" --output "$work/test" --audit-dir reports/experiments/v29_campaign
cd "$root"
python reports/final/scripts/check_replay.py "$work/dev" "$work/test"
