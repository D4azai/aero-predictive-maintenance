select l.cycle_key from {{ ref('fact_rul_ground_truth') }} l
full join {{ ref('stg_rul_labels') }} s using (cycle_key)
where l.ground_truth_rul is distinct from s.ground_truth_rul
