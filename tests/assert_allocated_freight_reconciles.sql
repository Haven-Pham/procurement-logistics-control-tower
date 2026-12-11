-- Freight allocated to lines must add back to each shipment's reported freight.
with allocated as (
    select shipment_id, sum(allocated_freight_usd) as allocated
    from {{ ref('fct_shipment_lines') }}
    group by shipment_id
)
select s.shipment_id, s.freight_usd, a.allocated
from {{ ref('fct_shipments') }} as s
inner join allocated as a using (shipment_id)
where s.freight_status = 'reported' and abs(s.freight_usd - a.allocated) > 0.01
   or s.freight_status <> 'reported' and a.allocated is not null
