select s.measurement_key from {{ ref('fact_sensor_measurements') }} s
join {{ ref('fact_engine_cycles') }} c using (cycle_key)
where s.engine_key <> c.engine_key or s.dataset_key <> c.dataset_key or s.cycle <> c.cycle
or s.value in ('NaN'::float8, 'Infinity'::float8, '-Infinity'::float8)
