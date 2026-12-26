{% macro ensure_prediction_source() %}
create schema if not exists ml;
create table if not exists ml.predictions (
 prediction_key text primary key, cycle_key text not null, model_version text not null,
 predicted_rul double precision not null check (predicted_rul >= 0),
 predicted_at timestamptz not null default now(), mlflow_run_id text not null
);
{% endmacro %}
