with endpoints as (
 select engine_key, max(cycle) as last_cycle from {{ ref('fact_engine_cycles') }} group by engine_key
)
select c.cycle_key from {{ ref('fact_engine_cycles') }} c
join {{ ref('fact_rul_ground_truth') }} l using (cycle_key)
join {{ ref('dim_engine') }} e using (engine_key)
join endpoints p using (engine_key)
where l.ground_truth_rul < 0
or (e.split = 'train' and l.ground_truth_rul <> p.last_cycle - c.cycle)
