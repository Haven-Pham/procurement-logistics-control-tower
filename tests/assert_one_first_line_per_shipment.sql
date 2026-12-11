-- The source records weight and freight on exactly one "first line" per shipment.
select shipment_id, count(*) filter (where is_first_line) as first_lines
from {{ ref('stg_shipment_lines') }}
group by shipment_id
having count(*) filter (where is_first_line) <> 1
