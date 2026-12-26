select run_id as dataset_key, split, engine_id, cycle,
 run_id || ':' || split || ':' || engine_id::text as engine_key,
 run_id || ':' || split || ':' || engine_id::text || ':' || cycle::text as cycle_key,
 setting_1, setting_2, setting_3,
 {% for i in range(1,22) %}sensor_{{ '%02d'|format(i) }}{{ ',' if not loop.last }}{% endfor %}
from {{ source('silver', 'measurements') }}
