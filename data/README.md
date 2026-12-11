# Data

## Source

**Supply Chain Shipment Pricing Data**, published by USAID on its open data portal
(dataset `a3rc-nmf6`). It holds 10,324 line items shipped to 43 countries between 2006
and 2015 under the Supply Chain Management System (SCMS) project, run for PEPFAR by the
Partnership for Supply Chain Management: antiretroviral drugs (ARV), HIV rapid test kits
(HRDT) and smaller volumes of malaria products.

data.usaid.gov has been taken offline. `scripts/download_data.py` fetches the file the
portal served on 29 January 2025 from the Internet Archive:

`https://web.archive.org/web/20250129185137id_/https://data.usaid.gov/api/views/a3rc-nmf6/rows.csv?accessType=DOWNLOAD`

and checks its SHA-256 (`c9ca9530539e7dbf37b377f3fcd383e1faa81c8e41c707e280b20a485508a537`),
so every run starts from the same bytes.

## License and what this repository does with it

The portal published the dataset under the
[Creative Commons Attribution-NoDerivatives 4.0 International](https://creativecommons.org/licenses/by-nd/4.0/)
license. Attribution: *USAID, Supply Chain Shipment Pricing Data (SCMS delivery history),
data.usaid.gov dataset a3rc-nmf6.*

Because the license does not allow sharing adapted versions of the data, this repository:

- does **not** contain the raw file or any cleaned, row-level copy of it (`data/raw/`,
  the DuckDB warehouse and `data/marts/` are git-ignored and rebuilt locally);
- publishes only **aggregated** results (counts, totals, rates and model metrics) in
  `reports/`, and an aggregated Power BI report;
- keeps the Power BI project as a model definition without data: anyone who wants to
  open it runs the pipeline first and refreshes against their own local copy.

The code in this repository is MIT-licensed; that license does not extend to the data.

## Files created locally

| Path | Made by | Contents |
|---|---|---|
| `data/raw/scms_delivery_history.csv` | `scripts/download_data.py` | The unmodified source file |
| `data/warehouse.duckdb` | `dbt build` | Staging, intermediate and mart models |
| `data/marts/*.parquet` | `scripts/export_marts.py` | Star schema tables that Power BI loads |
