{{ config(materialized='view') }}
-- Retrospective academic KPI only. Never feed this relation into inference.
select c.cycle_key, c.engine_key, c.dataset_key, c.cycle, l.ground_truth_rul,
 case when l.ground_truth_rul <= 30 then 'within_30_cycles'
 when l.ground_truth_rul <= 60 then 'within_60_cycles' else 'over_60_cycles' end as retrospective_rul_band
from {{ ref('fact_engine_cycles') }} c join {{ ref('fact_rul_ground_truth') }} l using (cycle_key)
