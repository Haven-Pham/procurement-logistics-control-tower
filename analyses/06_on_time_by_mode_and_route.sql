-- Late rate by shipment mode within each fulfilment route.
select
    m.shipment_mode,
    f.fulfill_via,
    count(*)                                                               as shipments,
    avg(f.is_late::int)                                                    as late_rate,
    median(f.days_late) filter (where f.is_late)                           as median_days_late,
    quantile_cont(f.days_late, 0.9) filter (where f.is_late)               as p90_days_late
from {{ ref('fct_shipments') }} as f
inner join {{ ref('dim_shipment_mode') }} as m using (mode_key)
group by all
order by m.shipment_mode, f.fulfill_via
