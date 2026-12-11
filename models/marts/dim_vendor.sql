-- Vendors. Goods shipped from a regional distribution centre (RDC) carry the vendor name
-- "SCMS from RDC", so the original manufacturer is not known for those lines.
with vendors as (
    select
        vendor_name,
        count(*)                                     as line_count,
        min(year(delivered_date))                    as first_delivery_year,
        max(year(delivered_date))                    as last_delivery_year
    from {{ ref('stg_shipment_lines') }}
    group by vendor_name
)

select
    row_number() over (order by vendor_name)        as vendor_key,
    vendor_name,
    vendor_name = 'SCMS from RDC'                    as is_rdc,
    case when vendor_name = 'SCMS from RDC'
         then 'Regional distribution centre (RDC)'
         else vendor_name end                        as vendor_label,
    line_count,
    first_delivery_year,
    last_delivery_year
from vendors
