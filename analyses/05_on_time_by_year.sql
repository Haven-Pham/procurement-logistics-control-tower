-- Late rate by delivery year and fulfilment route.
select
    year(delivered_date)                                                   as delivery_year,
    fulfill_via,
    count(*)                                                               as shipments,
    sum(shipment_value_usd)                                                as value_usd,
    avg(is_late::int)                                                      as late_rate,
    median(days_late) filter (where is_late)                               as median_days_late
from {{ ref('fct_shipments') }}
group by all
order by delivery_year, fulfill_via
