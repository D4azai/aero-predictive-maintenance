select h.cycle_key from {{ ref('mart_engine_health') }} h
join {{ ref('stg_cycles') }} c using (cycle_key)
where (c.cycle = 1 and (h.sensor_02_change_from_start <> 0 or h.sensor_02_cycle_change is not null))
or h.sensor_02_trailing_mean_10 is null
