-- Products, one row per distinct item description with its classification.
with items as (
    select distinct
        item_description,
        product_group,
        sub_classification,
        molecule_test_type,
        brand,
        dosage,
        dosage_form,
        units_per_pack
    from {{ ref('stg_shipment_lines') }}
)

select
    row_number() over (order by i.product_group, i.item_description) as product_key,
    i.item_description,
    i.product_group,
    g.product_group_name,
    g.sort_order                                     as product_group_sort,
    i.sub_classification,
    i.molecule_test_type,
    i.brand,
    i.dosage,
    i.dosage_form,
    i.units_per_pack
from items as i
left join {{ ref('product_group') }} as g using (product_group)
