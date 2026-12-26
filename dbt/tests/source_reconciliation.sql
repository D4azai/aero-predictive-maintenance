select 1 where
 (select count(*) from {{ source('silver','measurements') }}) <>
 (select count(*) from {{ ref('fact_engine_cycles') }})
 or (select count(*) from {{ source('silver','labels') }}) <>
 (select count(*) from {{ ref('fact_rul_ground_truth') }})
