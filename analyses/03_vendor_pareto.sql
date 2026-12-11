-- Direct-drop vendors ranked by spend, with cumulative share and the concentration index
-- (HHI, sum of squared percentage shares: below 1,500 is unconcentrated).
with v as (
    select
        d.vendor_label,
        count(*)                                                           as shipments,
        sum(f.shipment_value_usd)                                          as value_usd,
        avg(f.is_late::int)                                                as late_rate
    from {{ ref('fct_shipments') }} as f
    inner join {{ ref('dim_vendor') }} as d using (vendor_key)
    where not d.is_rdc
    group by d.vendor_label
),
ranked as (
    select
        *,
        value_usd / sum(value_usd) over ()                                 as value_share,
        row_number() over (order by value_usd desc, vendor_label)                        as spend_rank
    from v
)
select
    spend_rank,
    vendor_label,
    shipments,
    value_usd,
    value_share,
    sum(value_share) over (order by spend_rank)                            as cumulative_share,
    late_rate,
    sum(power(value_share * 100, 2)) over ()                               as vendor_hhi
from ranked
order by spend_rank
