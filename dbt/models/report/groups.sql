select distinct group_key, region, age_band, conditions from {{ ref('cover') }}
