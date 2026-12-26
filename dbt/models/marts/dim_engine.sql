{{ config(post_hook=primary_key('engine_key')) }}
select distinct engine_key, dataset_key, split, engine_id from {{ ref('stg_cycles') }}
