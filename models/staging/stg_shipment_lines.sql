-- One row per line item, typed and renamed. Every column is read as text first so that
-- no value is silently coerced; the original text of the free-text weight and freight
-- columns is kept next to the parsed number.
with source as (
    select *
    from read_csv('{{ var("raw_path") }}', header = true, all_varchar = true)
)

select
    cast(id as integer)                                        as line_id,
    "project code"                                             as project_code,
    nullif("pq #", 'Pre-PQ Process')                           as price_quote_id,
    "po / so #"                                                as order_id,
    "asn/dn #"                                                 as shipment_id,
    case when "asn/dn #" like 'ASN-%' then 'ASN' else 'DN' end as shipment_document,
    country,
    "managed by"                                               as managed_by,
    "fulfill via"                                              as fulfill_via,
    nullif("vendor inco term", 'N/A - From RDC')               as inco_term,
    coalesce("shipment mode", 'Not recorded')                  as shipment_mode,

    -- dates: two formats in the source, and text placeholders where a date is missing
    try_strptime("pq first sent to client date", '%m/%d/%Y')::date as pq_sent_date,
    try_strptime("po sent to vendor date", '%m/%d/%Y')::date       as po_sent_date,
    case
        when "pq first sent to client date" = 'Pre-PQ Process' then 'pre_pq_process'
        when "pq first sent to client date" = 'Date Not Captured' then 'not_captured'
        else 'recorded'
    end                                                        as pq_date_status,
    case
        when "po sent to vendor date" = 'N/A - From RDC' then 'from_rdc'
        when "po sent to vendor date" = 'Date Not Captured' then 'not_captured'
        else 'recorded'
    end                                                        as po_date_status,
    strptime("scheduled delivery date", '%d-%b-%y')::date      as scheduled_delivery_date,
    strptime("delivered to client date", '%d-%b-%y')::date     as delivered_date,
    strptime("delivery recorded date", '%d-%b-%y')::date       as delivery_recorded_date,

    -- product
    "product group"                                            as product_group,
    "sub classification"                                       as sub_classification,
    vendor                                                     as vendor_name,
    "item description"                                         as item_description,
    "molecule/test type"                                       as molecule_test_type,
    brand,
    dosage,
    "dosage form"                                              as dosage_form,
    "manufacturing site"                                       as manufacturing_site,

    -- quantities and money
    cast("unit of measure (per pack)" as integer)              as units_per_pack,
    cast("line item quantity" as bigint)                       as pack_quantity,
    cast("line item value" as decimal(18, 2))                  as line_value_usd,
    cast("pack price" as decimal(18, 4))                       as pack_price_usd,
    cast("unit price" as decimal(18, 4))                       as unit_price_usd,
    try_cast("line item insurance (usd)" as decimal(18, 2))    as insurance_usd,

    -- weight and freight are recorded once per shipment, on its first line
    "first line designation" = 'true'                          as is_first_line,
    "weight (kilograms)"                                       as weight_raw,
    try_cast("weight (kilograms)" as double)                   as weight_kg,
    case
        when try_cast("weight (kilograms)" as double) is not null then 'reported'
        when "weight (kilograms)" like 'See %' then 'on_first_line'
        when "weight (kilograms)" = 'Weight Captured Separately' then 'captured_separately'
        else 'other'
    end                                                        as weight_status,
    "freight cost (usd)"                                       as freight_raw,
    try_cast("freight cost (usd)" as double)                   as freight_usd,
    case
        when try_cast("freight cost (usd)" as double) is not null then 'reported'
        when "freight cost (usd)" like 'See %' then 'on_first_line'
        when trim("freight cost (usd)") = 'Freight Included in Commodity Cost' then 'included_in_commodity'
        when trim("freight cost (usd)") = 'Invoiced Separately' then 'invoiced_separately'
        else 'other'
    end                                                        as freight_status,
    -- the line a "See DN-304 (ID#:10589)" note points to
    try_cast(regexp_extract(coalesce("freight cost (usd)", ''), 'ID#:(\d+)', 1) as integer) as freight_reference_line_id
from source
