-- Direct-drop vendors with at least 30 shipments.
select
    v.vendor_label,
    count(*)                                                               as shipments,
    sum(f.shipment_value_usd)                                              as value_usd,
    avg((not f.is_late)::int)                                              as on_time_rate,
    median(f.days_late) filter (where f.is_late)                           as median_days_late,
    avg((f.inco_term = 'DDP')::int)                                        as ddp_share,
    mode(f.inco_term)                                                      as main_inco_term,
    median(f.po_to_delivery_days)                                          as median_po_to_delivery_days,
    sum(f.freight_usd) filter (where f.freight_status = 'reported')
        / sum(f.shipment_value_usd) filter (where f.freight_status = 'reported') as freight_pct_of_value
from {{ ref('fct_shipments') }} as f
inner join {{ ref('dim_vendor') }} as v using (vendor_key)
where not v.is_rdc
group by all
having count(*) >= 30
order by value_usd desc, vendor_label
