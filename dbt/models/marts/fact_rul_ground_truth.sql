{{ config(post_hook=primary_key('cycle_key')) }}
select * from {{ ref('stg_rul_labels') }}
