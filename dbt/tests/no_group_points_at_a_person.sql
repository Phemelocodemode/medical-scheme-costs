select region, age_band, conditions, members from {{ ref('cover') }} where members < 50
