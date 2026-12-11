-- One row per shipment: delivery performance, lead times, weight and freight.
-- days_late is negative when a shipment arrived before its scheduled date.
with s as (
    select * from {{ ref('int_shipments') }}
)

select
    s.shipment_id,
    s.shipment_document,
    s.order_id,
    s.project_code,
    c.country_key,
    v.vendor_key,
    m.mode_key,
    s.fulfill_via,
    coalesce(s.inco_term, 'N/A (from RDC)')                         as inco_term,
    s.main_product_group,
    s.product_group_count,

    cast(strftime(s.scheduled_delivery_date, '%Y%m%d') as integer)  as scheduled_date_key,
    cast(strftime(s.delivered_date, '%Y%m%d') as integer)           as delivered_date_key,
    s.pq_sent_date,
    s.po_sent_date,
    s.scheduled_delivery_date,
    s.delivered_date,
    s.delivery_recorded_date,

    date_diff('day', s.scheduled_delivery_date, s.delivered_date)   as days_late,
    s.delivered_date > s.scheduled_delivery_date                     as is_late,
    date_diff('day', s.po_sent_date, s.delivered_date)              as po_to_delivery_days,
    date_diff('day', s.po_sent_date, s.scheduled_delivery_date)     as planned_lead_days,
    date_diff('day', s.delivered_date, s.delivery_recorded_date)    as recording_lag_days,

    s.line_count,
    s.shipment_value_usd,
    s.pack_quantity,
    s.insurance_usd,
    s.weight_kg,
    s.weight_status,
    s.freight_usd,
    s.freight_status,
    case when s.freight_status = 'reported' and s.shipment_value_usd > 0
         then s.freight_usd / s.shipment_value_usd end               as freight_pct_of_value,
    case when s.freight_status = 'reported' and s.weight_kg > 0
         then s.freight_usd / s.weight_kg end                        as freight_usd_per_kg
from s
left join {{ ref('dim_country') }} as c using (country)
left join {{ ref('dim_vendor') }} as v using (vendor_name)
left join {{ ref('dim_shipment_mode') }} as m using (shipment_mode)
