select p.prediction_key from {{ ref('fact_predictions') }} p
full join {{ source('ml','predictions') }} s using (prediction_key)
where p.predicted_rul is distinct from s.predicted_rul
or p.mlflow_run_id is distinct from s.mlflow_run_id
