-- One row per destination country.
select
    c.country_display                                                       as country,
    c.region,
    count(*)                                                               as shipments,
    sum(f.shipment_value_usd)                                              as value_usd,
    avg((f.fulfill_via = 'From RDC')::int)                                 as rdc_share,
    avg(f.is_late::int)                                                    as late_rate,
    median(f.days_late) filter (where f.is_late)                           as median_days_late,
    sum(f.freight_usd) filter (where f.freight_status = 'reported')
        / sum(f.shipment_value_usd) filter (where f.freight_status = 'reported') as freight_pct_of_value
from {{ ref('fct_shipments') }} as f
inner join {{ ref('dim_country') }} as c using (country_key)
group by all
order by value_usd desc, country
