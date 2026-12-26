select engine_key from {{ ref('dim_engine') }}
where engine_key <> dataset_key || ':' || split || ':' || engine_id::text
