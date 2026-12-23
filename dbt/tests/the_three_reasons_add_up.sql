select * from {{ ref('why_up') }} where abs(cost_2025 + people + use + price - cost_2026) > 0.01
