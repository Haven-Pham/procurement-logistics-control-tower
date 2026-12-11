-- Line, shipment and source totals must agree to the cent, and no line may be lost.
with src as (
    select count(*) as n, sum(cast("line item value" as decimal(18, 2))) as value_usd
    from read_csv('{{ var("raw_path") }}', header = true, all_varchar = true)
),
lines as (
    select count(*) as n, sum(line_value_usd) as value_usd from {{ ref('fct_shipment_lines') }}
),
shipments as (
    select sum(line_count) as n, sum(shipment_value_usd) as value_usd from {{ ref('fct_shipments') }}
)
select *
from src, lines, shipments
where src.n <> lines.n or src.n <> shipments.n
   or src.value_usd <> lines.value_usd or src.value_usd <> shipments.value_usd
