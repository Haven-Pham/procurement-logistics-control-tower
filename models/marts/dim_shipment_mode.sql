select
    sort_order                                       as mode_key,
    shipment_mode,
    mode_group,
    sort_order
from {{ ref('shipment_mode') }}
