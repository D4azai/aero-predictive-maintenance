{{ config(materialized='incremental', post_hook=primary_key('measurement_key'), unique_key='measurement_key', incremental_strategy='delete+insert',
 indexes=[{'columns': ['measurement_key'], 'unique': true}, {'columns': ['cycle_key']}]) }}
select * from {{ ref('int_sensor_measurements') }} s
{% if is_incremental() %}
-- Source versions are immutable. New archive/transform versions get new keys.
where s.dataset_key not in (select distinct dataset_key from {{ this }})
{% endif %}
