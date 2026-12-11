-- One row per line item. Shipment freight is allocated to its lines by value share
-- (equally when the whole shipment has no recorded value), so line-level spend views
-- can include freight without double counting.
with lines as (
    select * from {{ ref('stg_shipment_lines') }}
),

shipments as (
    select shipment_id, freight_usd, freight_status, shipment_value_usd, line_count
    from {{ ref('int_shipments') }}
)

select
    l.line_id,
    l.shipment_id,
    l.order_id,
    p.product_key,
    v.vendor_key,
    c.country_key,
    m.mode_key,
    l.fulfill_via,
    cast(strftime(l.delivered_date, '%Y%m%d') as integer)          as delivered_date_key,
    l.delivered_date,
    l.manufacturing_site,
    l.pack_quantity,
    l.units_per_pack,
    l.pack_quantity * l.units_per_pack                              as unit_quantity,
    l.line_value_usd,
    l.pack_price_usd,
    l.unit_price_usd,
    l.insurance_usd,
    case
        when s.freight_status <> 'reported' then null
        when s.shipment_value_usd > 0 then s.freight_usd * l.line_value_usd / s.shipment_value_usd
        else s.freight_usd / s.line_count
    end                                                             as allocated_freight_usd
from lines as l
inner join shipments as s using (shipment_id)
left join {{ ref('dim_product') }} as p
    on  p.item_description = l.item_description
    and p.product_group = l.product_group
    and p.brand is not distinct from l.brand
    and p.dosage is not distinct from l.dosage
    and p.dosage_form is not distinct from l.dosage_form
    and p.molecule_test_type is not distinct from l.molecule_test_type
    and p.sub_classification is not distinct from l.sub_classification
    and p.units_per_pack is not distinct from l.units_per_pack
left join {{ ref('dim_vendor') }} as v using (vendor_name)
left join {{ ref('dim_country') }} as c using (country)
left join {{ ref('dim_shipment_mode') }} as m using (shipment_mode)
