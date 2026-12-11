-- Size of the data set and headline service level.
select
    (select count(*) from {{ ref('fct_shipment_lines') }})                    as line_items,
    count(*)                                                                as shipments,
    count(distinct order_id)                                                as orders,
    count(distinct country_key)                                             as countries,
    (select count(*) from {{ ref('dim_vendor') }} where not is_rdc)         as direct_vendors,
    min(delivered_date)                                                     as first_delivery,
    max(delivered_date)                                                     as last_delivery,
    sum(shipment_value_usd)                                                 as value_usd,
    avg((not is_late)::int)                                                 as on_time_rate,
    sum(shipment_value_usd) filter (where is_late) / sum(shipment_value_usd) as late_value_share,
    sum(freight_usd) filter (where freight_status = 'reported')             as reported_freight_usd,
    sum(freight_usd) filter (where freight_status = 'reported')
        / sum(shipment_value_usd) filter (where freight_status = 'reported') as freight_pct_of_value
from {{ ref('fct_shipments') }}
