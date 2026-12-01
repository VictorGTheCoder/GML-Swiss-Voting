# Independent municipal estimators — prespecified experiment

Hypothesis: direct municipal estimators can predict historical local contrasts that a five-dimensional geographic basis omits. Development only: 66 objects, 23 dates, 138868 rows, three unchanged chronological V24.1 folds. No 2023+ outcomes; no model promotion. Replay V24.1 to 2e-6 per row using the pinned isolated source and auxiliary stores. Same object features, mean head, weights and poll calibration; identical evaluation population.

Fixed candidates:
- Independent Ridge per municipality, alpha 100, actual observed training targets only. Columns sharing an observation mask use an equivalent multioutput solve.
- Independent compact XGBoost per municipality, 80 trees, depth 2, eta .05, lambda 30, max_bin 64, one thread; remaining parameters from V24.1, standardized targets. Compact settings chosen before scores to manage cost and overfitting; not a test of all possible XGB hyperparameters.
- PCA5 plus half of a Ridge correction (alpha 100) learned from historical residuals outside the PCA span. This tests missing geographic dimensions, not cross-fitted errors of the XGBoost heads.
- PCA15, identical V24.1 head settings, shared baseline mean.

Predict contrasts rather than independent total levels to isolate geographic structure. Missing historical municipal observations are excluded from local fits; unseen municipalities fall back to the shared mean. No target vote observations in predictions. Identical clipping and anchor per variant. Report macro-object municipal MAE, centered MAE, national/canton MAE, paired date bootstrap and fold/domain metrics. The development dates are already reused, so improvements are exploratory only. No individual-level inference, targeting, or production deployment.

Status: protocol and implementation prepared; actual results depend on successful workflow execution. No score claimed before execution.
