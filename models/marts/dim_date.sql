-- Calendar covering every date in the data, by whole years.
with bounds as (
    select
        make_date(year(min(least(coalesce(pq_sent_date, delivered_date), coalesce(po_sent_date, delivered_date), scheduled_delivery_date, delivered_date))), 1, 1) as first_day,
        make_date(year(max(greatest(scheduled_delivery_date, delivered_date, delivery_recorded_date))), 12, 31) as last_day
    from {{ ref('stg_shipment_lines') }}
),

days as (
    select unnest(generate_series(first_day, last_day, interval 1 day))::date as date_day
    from bounds
)

select
    cast(strftime(date_day, '%Y%m%d') as integer)    as date_key,
    date_day                                         as date,
    year(date_day)                                   as year,
    quarter(date_day)                                as quarter,
    'Q' || quarter(date_day)                         as quarter_label,
    month(date_day)                                  as month,
    strftime(date_day, '%b')                         as month_short,
    strftime(date_day, '%Y-%m')                      as year_month,
    year(date_day) * 100 + month(date_day)           as year_month_sort,
    isodow(date_day)                                 as iso_weekday
from days
