{{ config(post_hook=primary_key('prediction_key')) }}
-- depends_on: {{ ref('fact_engine_cycles') }}
select prediction_key, cycle_key, model_version, predicted_rul, predicted_at, mlflow_run_id
from {{ source('ml', 'predictions') }}
