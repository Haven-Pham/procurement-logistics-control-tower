-- Header attributes must not vary within a shipment; otherwise taking them from the first
-- line would hide a conflict.
select shipment_id
from {{ ref('stg_shipment_lines') }}
group by shipment_id
having count(distinct country) > 1
    or count(distinct shipment_mode) > 1
    or count(distinct vendor_name) > 1
    or count(distinct fulfill_via) > 1
    or count(distinct coalesce(inco_term, '')) > 1
    or count(distinct delivered_date) > 1
