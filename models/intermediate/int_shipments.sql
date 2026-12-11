-- One row per shipment (ASN or DN). Header attributes, weight and freight come from the
-- shipment's first line, which is where the source records them; money and quantities
-- are summed over all of its lines.
with lines as (
    select * from {{ ref('stg_shipment_lines') }}
),

first_line as (
    select * from lines where is_first_line
),

totals as (
    select
        shipment_id,
        count(*)                                      as line_count,
        sum(line_value_usd)                           as shipment_value_usd,
        sum(pack_quantity)                            as pack_quantity,
        sum(insurance_usd)                            as insurance_usd,
        count(insurance_usd)                          as lines_with_insurance,
        -- 10 shipments carry two scheduled dates; the later one is the promise that stood
        max(scheduled_delivery_date)                  as scheduled_delivery_date,
        min(scheduled_delivery_date)                  as earliest_scheduled_date,
        min(po_sent_date)                             as po_sent_date,
        min(pq_sent_date)                             as pq_sent_date,
        count(distinct product_group)                 as product_group_count,
        arg_max(product_group, line_value_usd)        as main_product_group
    from lines
    group by shipment_id
)

select
    f.shipment_id,
    f.shipment_document,
    f.order_id,
    f.project_code,
    f.price_quote_id,
    f.country,
    f.managed_by,
    f.fulfill_via,
    f.inco_term,
    f.shipment_mode,
    f.vendor_name,
    f.pq_date_status,
    f.po_date_status,
    f.delivered_date,
    f.delivery_recorded_date,
    f.weight_kg,
    f.weight_status,
    f.freight_usd,
    f.freight_status,
    t.line_count,
    t.shipment_value_usd,
    t.pack_quantity,
    t.insurance_usd,
    t.lines_with_insurance,
    t.scheduled_delivery_date,
    t.earliest_scheduled_date,
    t.po_sent_date,
    t.pq_sent_date,
    t.product_group_count,
    t.main_product_group
from first_line as f
inner join totals as t using (shipment_id)
