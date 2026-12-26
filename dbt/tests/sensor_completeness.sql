select c.cycle_key from {{ ref('fact_engine_cycles') }} c
left join {{ ref('fact_sensor_measurements') }} s using (cycle_key)
group by c.cycle_key having count(s.sensor_id) <> 21
