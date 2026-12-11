-- How complete the source is: what the free-text weight, freight and date fields hold.
select 'freight (shipment)' as field, freight_status as status, count(*) as rows
from {{ ref('fct_shipments') }} group by all
union all
select 'weight (shipment)', weight_status, count(*) from {{ ref('fct_shipments') }} group by all
union all
select 'freight (line)', freight_status, count(*) from {{ ref('stg_shipment_lines') }} group by all
union all
select 'PO sent date (line)', po_date_status, count(*) from {{ ref('stg_shipment_lines') }} group by all
union all
select 'price quote date (line)', pq_date_status, count(*) from {{ ref('stg_shipment_lines') }} group by all
union all
select 'shipment mode (shipment)', case when m.shipment_mode = 'Not recorded' then 'not recorded' else 'recorded' end, count(*)
from {{ ref('fct_shipments') }} as f inner join {{ ref('dim_shipment_mode') }} as m using (mode_key) group by all
union all
select 'line insurance (line)', case when insurance_usd is null then 'missing' else 'recorded' end, count(*)
from {{ ref('fct_shipment_lines') }} group by all
union all
select 'scheduled dates (shipment)', case when scheduled_delivery_date <> earliest_scheduled_date then 'two dates, later kept' else 'one date' end, count(*)
from {{ ref('int_shipments') }} group by all
order by field, rows desc, status
