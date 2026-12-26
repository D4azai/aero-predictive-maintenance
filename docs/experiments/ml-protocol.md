# FD001 Remaining Useful Life experiment protocol

NASA C-MAPSS contains simulated degradation trajectories, not operational aircraft observations. This experiment predicts uncapped remaining cycles. No RUL cap, label smoothing, test-driven threshold tuning or random cycle-level split is used.

## Selection and evaluation

Seed 42 selects 80 fitting engines and 20 held-out engines with GroupShuffleSplit. A seed-42 cutoff is sampled for each held-out engine from approximately one-third of its trajectory to the penultimate cycle. Validation uses one endpoint per truncated engine, so long engines do not dominate selection. Cutoffs depend only on the development training trajectories; no official test distributions or labels inform them. Exact engine IDs and cutoffs are saved in protocol.json.

All four candidates use identical rows and features. A mean-target DummyRegressor is the baseline, followed by ordinary Linear Regression, a 100-tree Random Forest (depth 12, minimum leaf 5), and XGBoost (250 trees, depth 4, learning rate 0.05, row/column sampling 0.8). No hyperparameter search is performed in this milestone. Choose lowest validation endpoint RMSE, then refit that configuration on all 100 training engines. Only then read and evaluate the 100 official test endpoints. Replays of the frozen experiment are reproducibility checks, not additional tuning opportunities. Validation metrics have uncertainty because only 20 engines and one split are used.

## Features and preprocessing

Inputs are cycle age, three settings and 21 numbered sensors. Engine ID is grouping metadata, not an input. Per-engine causal means and standard deviations use trailing windows of 5 and 15 observations; lags are 1 and 5 cycles; trend is the current-minus-five-cycles-ago sensor change divided by five. Windows include the present observation and never future values. Early missing lag/std values are imputed with training medians. VarianceThreshold removes features with variance ≤1e-10, and StandardScaler uses training means/scales. Each candidate owns its own sklearn Pipeline. The final pipeline refits preprocessing on full development training data only.

Statistical artifacts include training-only sensor descriptive statistics and correlations. Feature importance is validation permutation importance using negative RMSE, three repeats and seed 42; correlated features can share importance, so this is not causal attribution. No feature pruning is performed after looking at permutation results.

## Metrics

MAE and RMSE are in cycles; R² is dimensionless. For error d = predicted − actual, NASA penalty is exp(−d/13)−1 if d<0 and exp(d/10)−1 otherwise. Both sum and mean penalties are reported. Overestimation receives the larger penalty. Scores are uncapped; summed NASA scores across different sample sizes are not directly comparable. Predictions are clipped only at zero for all candidates and final inference.

## Reproducibility and scope

Python 3.11, NumPy 1.26.4, sklearn 1.6.1 and XGBoost 2.1.4 form the pinned CPU baseline; XGBoost's 2.1.4 release explicitly supports sklearn 1.6. MLflow 2.22.0 tracks runs, metrics and artifacts. The ML environment is isolated from dbt, Spark and Airflow. Random Forest and XGBoost use two CPU threads. Model binaries, prediction CSVs and raw experimental artifacts remain under ignored data/gold/ml; only documented measured summaries and publication figures belong in Git.

LSTM is optional and deferred: this milestone measures the four required tabular candidates first. No claim is made about LSTM performance. Multiple group folds, confidence intervals, operating-condition normalization for FD002–FD004 and production model governance remain future work.

## Inference and publication

`predict_history` loads a trusted project-produced joblib artifact and recomputes identical features from each engine's observed history. Supply one dataset/split per call; identifiers must not collide across datasets. Never load untrusted joblib files. PostgreSQL `ml.predictions` receives actual final endpoint inference with model version and MLflow run ID. dbt exposes these as Gold facts. Maintenance alerts remain empty until an explicit policy is implemented; the existing priority mart uses illustrative thresholds, not aviation-certified guidance.

References: [XGBoost 2.1.4 compatibility release notes](https://xgboost.readthedocs.io/en/release_3.3.0/changes/v2.1.0.html) and the [PHM Society discussion of the asymmetric 13/10 scoring convention](https://www.papers.phmsociety.org/index.php/ijphm/article/download/5083/3056). The exact sign convention is stated above and unit-tested to avoid ambiguity.
