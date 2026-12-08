"""V2.14: Optuna search of the six XGBoost heads, scored on inner windows only.

Run from the extracted V24.1 package (same layout as v2.1-imputation/measure.py):
    python /path/to/tune.py [n_trials]
"""
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import optuna
import pandas as pd
from xgboost import XGBRegressor

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v2.1-imputation"))
import measure as m  # noqa: E402  (loads sources/*.py helpers from the package cwd)

SEED = 20261123
INNER = 0.2  # newest 20% of each fold's training objects = inner validation
V2 = {"n_estimators": 300, "max_depth": 6, "learning_rate": .03, "reg_lambda": 26.39595644479291,
          "subsample": .8, "colsample_bytree": .8, "min_child_weight": 1.0}


def head_params(p, j):
    # commune errors show one dominant residual direction (language/left vs UDC split):
    # let each head carry its own shrinkage instead of one shared reg_lambda
    q = {k: v for k, v in p.items() if not k.startswith("lambda_scale_")}
    q["reg_lambda"] = p["reg_lambda"] * p.get(f"lambda_scale_{j}", 1.0)
    return q


def fit(x, z, t, p):
    out, mu, sd = [], t.mean(0), t.std(0)
    for j in range(t.shape[1]):
        if sd[j] <= 1e-10:
            out.append(np.full(len(z), mu[j]))
            continue
        model = XGBRegressor(objective="reg:squarederror", base_score=0.0, tree_method="hist",
                             random_state=SEED, n_jobs=2, **head_params(p, j))  # thread count changes results; V24.1 used 2
        model.fit(x, (t[:, j] - mu[j]) / sd[j])
        out.append(mu[j] + sd[j] * model.predict(z))
    return np.column_stack(out)


def structural_mse(h, t, f):
    # exact commune-level squared error of the reconstructed profiles (before clipping/anchoring)
    err = (h[:, :1] - t[:, :1]) + (h[:, 1:] - t[:, 1:]) @ f["basis"]
    return float((err ** 2).mean())


def inner_fold(p, f):
    order = np.argsort(f["train_ids"].astype(int))  # Swissvotes numbers are chronological
    cut = int(len(order) * (1 - INNER))
    a, b = order[:cut], order[cut:]
    x, t = f["train_x"], f["heads"]
    return structural_mse(fit(x[a], x[b], t[a], p), t[b], f)


def inner_score(p, folds):
    with ThreadPoolExecutor(len(folds)) as pool:  # xgboost releases the GIL
        return float(np.mean(list(pool.map(lambda f: inner_fold(p, f), folds))))


def objective(trial, folds):
    p = {"n_estimators": trial.suggest_int("n_estimators", 100, 1500, log=True),
             "max_depth": trial.suggest_int("max_depth", 2, 8),
             "learning_rate": trial.suggest_float("learning_rate", .005, .2, log=True),
             "reg_lambda": trial.suggest_float("reg_lambda", .1, 300, log=True),
             "min_child_weight": trial.suggest_float("min_child_weight", 1, 30, log=True),
             "subsample": trial.suggest_float("subsample", .4, 1),
             "colsample_bytree": trial.suggest_float("colsample_bytree", .2, 1)}
    for j in range(folds[0]["heads"].shape[1]):
        p[f"lambda_scale_{j}"] = trial.suggest_float(f"lambda_scale_{j}", .1, 10, log=True)
    return inner_score(p, folds)


def dev_scores(p, i, f):
    """Full V2 pipeline (clip + poll anchoring + multiscale) on the 66 dev objects, once."""
    objects = pd.read_csv(m.D / "objects_raw.csv", dtype={"vote_id": str}).set_index("vote_id")
    raw = pd.read_csv(m.D / "validation_predictions.csv.gz", dtype={"vote_id": str, "municipality_id": str})
    anchors = pd.read_csv(m.D / "poll_anchors.csv", dtype={"vote_id": str}).set_index("vote_id")
    x, z = f["train_x"].copy(), f["validation_x"].copy()
    # V2.1 imputation (zero) for political directions, as in the V2.1 notebook
    train, val = objects.loc[f["train_ids"]], objects.loc[f["validation_ids"]]
    for j, n in enumerate(f["feature_names"]):
        if n.startswith("numeric__political_direction_"):
            c = n.removeprefix("numeric__")
            x[:, j], z[:, j] = m.enc(train[c], val[c], "zero")
    h = fit(x, z, f["heads"], p)
    profiles = f["basis_mean"][None, :] + h[:, 1:] @ f["basis"]
    mp, ids, rows = pd.Index(f["municipalities"]), pd.Index(f["validation_ids"]), []
    for vote, g in raw[raw.vote_id.isin(f["validation_ids"])].groupby("vote_id", sort=False):
        g = g.sort_values("municipality_id")
        v, ix = ids.get_loc(vote), mp.get_indexer(g.municipality_id)
        pr = np.full(len(g), h[v, 0])
        pr[ix >= 0] += profiles[v, ix[ix >= 0]]
        pr = np.clip(pr, 0, 1)
        a = anchors.loc[vote]
        pred = m.anchor(pr, g, g, m.margin(a, ["language_de", "language_fr", "language_it"]),
                        m.margin(a, ["habitat_rural", "habitat_medium", "habitat_large"]))
        score, _ = m.multiscale(g.yes_share, pred, g.weight, g.votes_yes, g.votes_no, g.canton)
        rows.append({"fold": i, "vote_id": vote, "vote_date": g.vote_date.iloc[0], **score})
    return rows


if __name__ == "__main__":
    n_trials = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    manifest = json.loads(Path("manifest.json").read_text())
    for path, h in manifest["files_sha256"].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == h, path
    folds = [dict(np.load(m.D / f"fold_{i}.npz", allow_pickle=False)) for i in range(3)]
    out = Path(__file__).parent

    study = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=SEED),
                                study_name="v2.14", storage=f"sqlite:///{out / 'study.db'}", load_if_exists=True)
    study.enqueue_trial({**V2, **{f"lambda_scale_{j}": 1.0 for j in range(folds[0]["heads"].shape[1])}},
                        skip_if_exists=True)
    study.optimize(lambda t: objective(t, folds), n_trials=n_trials)
    study.trials_dataframe().to_csv(out / "trials.csv", index=False)

    v2_inner = inner_score({**V2}, folds)
    best = study.best_params
    print("INNER v2 %.6g best %.6g" % (v2_inner, study.best_value), flush=True)

    # one dev evaluation per config; paired bootstrap by date as in v2.1
    df = pd.DataFrame([{"config": name, **r} for name, p in (("v2.1", V2), ("best", best))
                       for i, f in enumerate(folds) for r in dev_scores(p, i, f)])
    df.to_csv(out / "object_metrics.csv", index=False)
    piv = df.pivot(index=["vote_date", "vote_id"], columns="config", values="mae_pp")
    assert abs(piv["v2.1"].mean() - 6.945022) < 2e-4, piv["v2.1"].mean()  # V2.1 replay gate
    delta = piv["best"] - piv["v2.1"]
    groups = [g.to_numpy() for _, g in delta.groupby(level=0)]
    rng = np.random.default_rng(SEED)
    draws = [np.concatenate([groups[k] for k in rng.integers(0, len(groups), len(groups))]).mean()
             for _ in range(10000)]
    summary = {"inner_v2": v2_inner, "inner_best": study.best_value, "best_params": best,
               "dev_mae_v2.1": piv["v2.1"].mean(), "dev_mae_best": piv["best"].mean(),
               "delta_ci95": list(np.quantile(draws, [.025, .975])), "n_trials": len(study.trials)}
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=float))
    print(json.dumps(summary, indent=2, default=float), flush=True)
