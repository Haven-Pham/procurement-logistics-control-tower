select
    sort_order                                       as product_group_key,
    product_group,
    product_group_name,
    sort_order
from {{ ref('product_group') }}
