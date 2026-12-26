# FD001 measured results

Uncapped RUL; 20 validation endpoints and 100 official test endpoints. Model selection used validation only. No test-driven retuning was performed.

| Model | Validation MAE | RMSE | R² | NASA sum |
|---|---:|---:|---:|---:|
| mean_baseline | 54.577 | 61.119 | -1.364 | 56318.997 |
| linear_regression | 23.379 | 30.235 | 0.421 | 1172.146 |
| random_forest | 14.994 | 20.960 | 0.722 | 212.302 |
| xgboost | 16.242 | 21.986 | 0.694 | 286.338 |

Selected model: **random_forest**.

## Final official test evaluation

- mae: 19.269065
- rmse: 27.152618
- r2: 0.573063
- nasa_score: 58073.990116
- nasa_score_mean: 580.739901

Overestimation fraction: 63.0%.
Median absolute error: 15.629 cycles.
95th percentile absolute error: 51.088 cycles.
Selected nonconstant development features: 123.
MLflow final run: `ad6ba4f9b6294822876d21852348f403`.
Dataset version: `nasa-FD001-74bef434a34db25c7bf72e668ea4cd52afe5f2cf8e44367c55a82bfd91a5a34f-v1`.

The single 20-engine validation split does not establish statistical superiority or state-of-the-art performance. Test errors are descriptive and were not used to change the selected model. LSTM was not run.

![Comparison and test errors](figures/fd001_results.png)

![Permutation importance](figures/fd001_importance.png)

Error-tail analysis: the largest overestimate is 108.199 cycles; the largest single penalty contributes 86.1% of the total NASA score. This model should not be treated as an operational maintenance decision system.

Training-only statistical analysis: the strongest absolute Pearson correlations among raw sensor pairs were sensor_09/sensor_14 (0.965), sensor_11/sensor_12 (-0.846), sensor_04/sensor_11 (0.828). These correlations were descriptive; they did not trigger post-test feature changes.

## Airflow container replay

The unchanged protocol was replayed under Linux in the Airflow ML environment. Random Forest was selected again and reproduced the final test metrics to floating-point precision (run `4f8db72a593c4617a68ff25fa25f4d4f`). Baseline and Linear Regression validation metrics also matched. XGBoost differed: validation MAE 18.693033, RMSE 25.467705, R² 0.589478 and NASA sum 494.979606 versus local macOS RMSE 21.986254. The exact cause of this native/platform difference has not been isolated. Bitwise cross-platform reproducibility is therefore not claimed. Both runs and their environment/source metadata are retained; no parameters were changed based on the replay or test results. The machine-readable replay summary is `fd001-container-replay.json`.
