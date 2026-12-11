select
    row_number() over (order by country)             as country_key,
    country,
    country_display,
    iso3,
    region
from {{ ref('country_region') }}
