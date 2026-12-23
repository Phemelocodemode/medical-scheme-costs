select c.claim_no from {{ ref('stg_claims') }} c left join {{ ref('member_months') }} m using (member_no, month) where m.member_no is null
