{{ config(materialized='view') }}
select h.*, d.dataset_key, d.split, d.engine_id,
 'descriptive_sensor_change_not_calibrated_health_score'::text as indicator_type
from {{ ref('int_causal_health') }} h join {{ ref('dim_engine') }} d using (engine_key)
