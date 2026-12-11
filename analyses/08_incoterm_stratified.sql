-- Is DDP still later once vendor, mode and year are held equal? Mantel-Haenszel risk
-- difference: compare DDP with other Incoterms inside each stratum, then average the
-- differences with weights n_ddp * n_other / n. Strata without both kinds drop out.
{% set stratifications = [
    ["shipment_mode"],
    ["vendor_key"],
    ["vendor_key", "shipment_mode"],
    ["vendor_key", "shipment_mode", "delivery_year"],
    ["country_key", "shipment_mode"],
    ["country_key", "shipment_mode", "delivery_year"],
    ["vendor_key", "shipment_mode", "country_key"],
] %}
with base as (
    select
        f.vendor_key,
        f.country_key,
        m.shipment_mode,
        year(f.delivered_date)                                             as delivery_year,
        (f.inco_term = 'DDP')::int                                         as is_ddp,
        f.is_late::int                                                     as is_late
    from {{ ref('fct_shipments') }} as f
    inner join {{ ref('dim_shipment_mode') }} as m using (mode_key)
    where f.fulfill_via = 'Direct Drop'
)
select * exclude (stratum_order)
from (
{% for keys in stratifications %}
{% if not loop.first %}union all{% endif %}
select
    {{ loop.index }}                                                       as stratum_order,
    '{{ keys | join(" x ") }}'                                             as held_equal,
    sum(n1 * n0 / n * (x1 / n1 - x0 / n0)) / sum(n1 * n0 / n)              as late_rate_difference,
    count(*)                                                               as strata,
    sum(n)                                                                 as shipments,
    sum(n1)                                                                as ddp_shipments,
    sum(x1) / sum(n1)                                                      as ddp_late_rate,
    sum(x0) / sum(n0)                                                      as other_late_rate
from (
    select
        count(*)::double                                                   as n,
        sum(is_ddp)::double                                                as n1,
        sum(1 - is_ddp)::double                                            as n0,
        sum(is_late * is_ddp)::double                                      as x1,
        sum(is_late * (1 - is_ddp))::double                                as x0
    from base
    group by {{ keys | join(", ") }}
    having sum(is_ddp) > 0 and sum(1 - is_ddp) > 0
)
{% endfor %}
)
order by stratum_order
