{{ config(post_hook=primary_key('sensor_id')) }}
select sensor_id, source_column, description, unit from {{ ref('sensor_catalog') }}
