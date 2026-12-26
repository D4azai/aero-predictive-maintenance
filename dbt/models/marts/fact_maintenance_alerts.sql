-- No operational alerts are invented from ground-truth labels.
{{ config(post_hook=primary_key('alert_key')) }}
select null::text as alert_key, prediction_key, cycle_key,
 null::text as rule_version, null::text as priority, null::timestamptz as generated_at
from {{ ref('fact_predictions') }} where false
