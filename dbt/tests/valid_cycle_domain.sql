select c.cycle_key from {{ ref('fact_engine_cycles') }} c
join {{ ref('dim_engine') }} e using (engine_key)
where c.cycle <= 0 or e.engine_id <= 0 or e.split not in ('train','test')
