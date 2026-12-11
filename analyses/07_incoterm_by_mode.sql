-- Direct-drop shipments: late rate by Incoterm within each mode. Under DDP the vendor
-- arranges and pays for delivery; under EXW and FCA the buyer's freight forwarder does.
select
    m.shipment_mode,
    f.inco_term,
    count(*)                                                               as shipments,
    avg(f.is_late::int)                                                    as late_rate
from {{ ref('fct_shipments') }} as f
inner join {{ ref('dim_shipment_mode') }} as m using (mode_key)
where f.fulfill_via = 'Direct Drop'
group by all
having count(*) >= 20
order by m.shipment_mode, f.inco_term
