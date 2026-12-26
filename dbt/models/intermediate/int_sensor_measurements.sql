select c.dataset_key, c.engine_key, c.cycle_key, c.cycle, s.sensor_id, s.value,
 c.cycle_key || ':' || s.sensor_id::text as measurement_key
from {{ ref('stg_cycles') }} c
cross join lateral (values
{% for i in range(1,22) %}({{ i }}, sensor_{{ '%02d'|format(i) }}){{ ',' if not loop.last }}{% endfor %}
) s(sensor_id, value)
