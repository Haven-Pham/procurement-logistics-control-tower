-- Country lanes served by both air and surface (truck or ocean): weighted freight rate
-- and late rate for each mode group. Feeds the mode-shift scenario.
with lanes as (
    select
        c.country_display                                                  as country,
        m.mode_group,
        count(*)                                                           as shipments,
        sum(f.weight_kg)                                                   as weight_kg,
        sum(f.freight_usd) / sum(f.weight_kg)                              as usd_per_kg,
        avg(f.is_late::int)                                                as late_rate
    from {{ ref('fct_shipments') }} as f
    inner join {{ ref('dim_shipment_mode') }} as m using (mode_key)
    inner join {{ ref('dim_country') }} as c using (country_key)
    where f.freight_usd_per_kg is not null and m.mode_group in ('Air', 'Surface')
    group by all
)
select
    a.country,
    a.shipments                                                            as air_shipments,
    a.weight_kg                                                            as air_weight_kg,
    a.usd_per_kg                                                           as air_usd_per_kg,
    a.late_rate                                                            as air_late_rate,
    s.shipments                                                            as surface_shipments,
    s.usd_per_kg                                                           as surface_usd_per_kg,
    s.late_rate                                                            as surface_late_rate
from lanes as a
inner join lanes as s on s.country = a.country and s.mode_group = 'Surface'
where a.mode_group = 'Air' and a.shipments >= 10 and s.shipments >= 10
order by a.weight_kg desc, a.country
