select run_id as dataset_key,
 metadata->'provenance'->>'subset' as dataset_name,
 (metadata->'provenance'->>'synthetic')::boolean as is_synthetic,
 metadata->'provenance'->>'archive_sha256' as archive_sha256,
 metadata->>'transform_version' as transform_version,
 metadata->'provenance'->>'source' as source_url
from {{ source('silver', 'runs') }}
