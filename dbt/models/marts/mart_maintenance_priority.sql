{{ config(materialized='view') }}
select p.prediction_key, p.cycle_key, p.model_version, p.predicted_rul,
 case when p.predicted_rul <= 30 then 'high' when p.predicted_rul <= 60 then 'medium'
 else 'low' end as illustrative_priority
from {{ ref('fact_predictions') }} p
-- Thresholds are illustrative, not approved aviation maintenance policy.
