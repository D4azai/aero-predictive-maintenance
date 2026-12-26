-- Every prediction must have a tracked producing run; no alerts until policy is implemented.
select prediction_key from {{ ref('fact_predictions') }}
where mlflow_run_id is null or model_version is null or predicted_rul < 0
union all select alert_key from {{ ref('fact_maintenance_alerts') }}
