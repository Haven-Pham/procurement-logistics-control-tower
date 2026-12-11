-- Every "See DN-# (ID#:#)" note must point to the first line of the same shipment, and
-- reported weights and freight must appear only on first lines.
select l.line_id, l.shipment_id, r.shipment_id as referenced_shipment, r.is_first_line
from {{ ref('stg_shipment_lines') }} as l
left join {{ ref('stg_shipment_lines') }} as r on r.line_id = l.freight_reference_line_id
where (l.freight_status = 'on_first_line'
       and (r.line_id is null or r.shipment_id <> l.shipment_id or not r.is_first_line))
   or (not l.is_first_line and (l.freight_status = 'reported' or l.weight_status = 'reported'))
