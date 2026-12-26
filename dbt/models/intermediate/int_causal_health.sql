-- Descriptive changes relative to each engine's first observed sensor-2 value.
-- No labels, endpoint cycle counts, future rows, or test-derived fitting.
select cycle_key, engine_key, cycle,
 sensor_02 - first_value(sensor_02) over (
 partition by engine_key order by cycle rows between unbounded preceding and current row
 ) as sensor_02_change_from_start,
 avg(sensor_02) over (partition by engine_key order by cycle rows between 9 preceding and current row)
 as sensor_02_trailing_mean_10,
 sensor_02 - lag(sensor_02) over (partition by engine_key order by cycle) as sensor_02_cycle_change
from {{ ref('stg_cycles') }}
