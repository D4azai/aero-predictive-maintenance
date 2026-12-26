{{ config(post_hook=primary_key('dataset_key')) }}
select * from {{ ref('stg_runs') }}
