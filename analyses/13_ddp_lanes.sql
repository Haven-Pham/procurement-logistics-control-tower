-- Where DDP is used. If almost every DDP shipment goes to one country, and that country
-- uses nothing else, the Incoterm cannot be separated from the destination.
select
    c.country_display                                                       as country,
    m.shipment_mode,
    v.vendor_label,
    count(*)                                                               as shipments,
    sum(f.shipment_value_usd)                                              as value_usd,
    avg(f.is_late::int)                                                    as late_rate,
    count(*) / sum(count(*)) over ()                                       as share_of_ddp_shipments
from {{ ref('fct_shipments') }} as f
inner join {{ ref('dim_shipment_mode') }} as m using (mode_key)
inner join {{ ref('dim_country') }} as c using (country_key)
inner join {{ ref('dim_vendor') }} as v using (vendor_key)
where f.inco_term = 'DDP'
group by all
order by shipments desc, country, shipment_mode, vendor_label
