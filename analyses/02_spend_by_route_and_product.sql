-- Where the money goes: fulfilment route and product group.
select
    f.fulfill_via,
    p.product_group,
    p.product_group_name,
    count(distinct f.shipment_id)                                          as shipments,
    sum(f.line_value_usd)                                                  as value_usd,
    sum(f.line_value_usd) / sum(sum(f.line_value_usd)) over ()             as value_share
from {{ ref('fct_shipment_lines') }} as f
inner join {{ ref('dim_product') }} as p using (product_key)
group by all
order by value_usd desc, fulfill_via, product_group
