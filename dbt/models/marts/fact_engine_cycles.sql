{{ config(post_hook=primary_key('cycle_key')) }}
select cycle_key, engine_key, dataset_key, cycle, setting_1, setting_2, setting_3
from {{ ref('stg_cycles') }}
