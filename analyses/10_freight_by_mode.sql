-- Freight cost by mode, on shipments where both freight and weight are reported.
select
    m.shipment_mode,
    m.mode_group,
    count(*)                                                               as shipments,
    sum(f.weight_kg)                                                       as weight_kg,
    sum(f.freight_usd)                                                     as freight_usd,
    sum(f.freight_usd) / sum(f.weight_kg)                                  as usd_per_kg_weighted,
    median(f.freight_usd_per_kg)                                           as usd_per_kg_median,
    quantile_cont(f.freight_usd_per_kg, 0.25)                              as usd_per_kg_p25,
    quantile_cont(f.freight_usd_per_kg, 0.75)                              as usd_per_kg_p75,
    sum(f.freight_usd) / sum(f.shipment_value_usd)                         as freight_pct_of_value,
    avg(f.is_late::int)                                                    as late_rate
from {{ ref('fct_shipments') }} as f
inner join {{ ref('dim_shipment_mode') }} as m using (mode_key)
where f.freight_usd_per_kg is not null
group by m.shipment_mode, m.mode_group, m.sort_order
order by m.sort_order
