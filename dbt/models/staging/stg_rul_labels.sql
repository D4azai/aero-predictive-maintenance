select run_id || ':' || split || ':' || engine_id::text || ':' || cycle::text as cycle_key,
 rul as ground_truth_rul
from {{ source('silver', 'labels') }}
