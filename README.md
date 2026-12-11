# Procurement & Logistics Control Tower (採購與物流控制塔)

[![ci](https://github.com/Haven-Pham/procurement-logistics-control-tower/actions/workflows/ci.yml/badge.svg)](https://github.com/Haven-Pham/procurement-logistics-control-tower/actions/workflows/ci.yml)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-3776AB)
![dbt + DuckDB](https://img.shields.io/badge/dbt-DuckDB-FF694B)
![Power BI](https://img.shields.io/badge/Power%20BI-PBIP%20%2F%20TMDL-F2C811)
![License: MIT (code)](https://img.shields.io/badge/license-MIT%20(code)-lightgrey)

[繁體中文摘要](#繁體中文摘要)

An end-to-end analytics project on real public procurement data. It covers 7,030 shipments of HIV and malaria commodities, worth $1.63 billion, sent to 43 countries in 2006–2015 under USAID's Supply Chain Management System (SCMS). A **dbt + DuckDB** pipeline cleans and tests the data. **SQL analyses** and two **LightGBM models** answer the planning questions. The results are delivered as a **Power BI semantic model and report**, an **Excel workbook** and static figures.

![Executive overview](reports/screenshots/01_executive_overview.png)

## Business questions

1. **Spend and suppliers:** where does the money go, and how concentrated is the vendor base?
2. **Delivery:** which routes, modes and lanes deliver late, and is the Incoterm to blame?
3. **Freight:** what does each mode cost per kg, and can a model price a shipment's freight before the invoice arrives?
4. **Mode choice:** how much would moving air shipments to surface freight save, and what does it cost in late deliveries?
5. **Risk:** can late deliveries be flagged when a shipment is scheduled, and does a model beat a simple rule?

## Key findings

**1. The regional warehouse route carries most of the spend and most of the delay.** Two thirds of spend (67%) flows through regional distribution centres (RDC). RDC shipments were late 16.2% of the time, against 6.8% for vendor direct drops. In 2013–2015, RDC shipments accounted for 80% of all late deliveries. The RDC late rate climbed from 3% in 2009 to 29–36% in 2014–2015, while direct drops stayed at or below 12%.

![Late rate by route](reports/figures/late_rate_by_route.png)

**2. Surface freight costs about a third as much as air, but is late much more often.** Weighted freight cost is $5.26/kg by air, against $1.59/kg by truck and $1.85/kg by ocean (air is 3.2× the surface rate). Late rates run the other way: 9.0% for air, 24.0% for truck and 14.5% for ocean.

![Cost vs reliability by mode](reports/figures/mode_cost_vs_late.png)

**3. The DDP Incoterm looks like a cause of delay, but the data cannot show that.** Within the same shipment mode, DDP shipments were late 17.5% of the time vs 4.6% for other terms. The gap grows to +31 pp when vendor, mode and year are held equal (Mantel–Haenszel stratified difference). However, 94% of DDP shipments go to South Africa, and South Africa uses no other term. Once country and mode are held equal, the gap is −1.7 pp. This is a lane or programme effect to raise with the vendors serving South Africa, not evidence for changing Incoterms.

![DDP gap by stratum](reports/figures/ddp_gap_by_stratum.png)

**4. Direct-drop spend is moderately concentrated.** The top 3 vendors hold 57% of direct-drop spend, and 7 of 72 vendors reach 80% (HHI 1,396). On-time rates differ widely among the large vendors: from 83.5% for Aurobindo to 99.2% for Mylan.

**5. A freight model prices shipments far better than a rate card.** The model is trained on shipments scheduled up to 2012 and tested on 2,042 shipments from 2013–2015:

| | Median abs. error | Within ±25% | R² (log) |
|---|---|---|---|
| Median $/kg by country and mode (rate card) | 57.7% | 22.3% | 0.24 |
| LightGBM | 37.4% | 33.7% | 0.67 |

Weight explains half of the prediction (51% of mean |SHAP|), followed by country (13%). After a Duan smearing correction for the log model, it under-predicts total test-period freight by 11% ($25.2M vs $28.2M).

**6. Moving the right air shipments to surface saves about $600K a year.** The candidates are 2,389 air shipments to countries with at least 10 air and 10 surface shipments. Each is priced twice by the freight model (as air, and as the country's usual surface mode) and ranked by saving.

| Air shipments moved | Saving per year | Extra late shipments (10 yrs) | Saving per extra late shipment |
|---|---|---|---|
| Top 10% (239) | $395K | 25 | $156K |
| Top 25% (597) | $600K | 57 | $106K |
| Top 50% (1,194) | $692K | 136 | $51K |

The saving flattens after the top quarter, while the delay cost keeps rising. Moving the top 25% pays off as long as one late shipment costs less than about $106K. The Excel workbook lets a planner enter their own cost of a late shipment.

![Mode shift trade-off](reports/figures/mode_shift_tradeoff.png)

**7. The late-risk model is useful but does not beat a simple lane rule; this is reported as found.** Test years 2013–2015 had 2,349 shipments, 16.2% of them late. The model variant was picked on the 2012 validation year, before the test years were scored.

| | AUC | Average precision | Precision, top 10% | Precision, top 20% |
|---|---|---|---|---|
| Lane late rate (country × mode × route) | 0.725 | 0.307 | 31.9% | 33.8% |
| LightGBM (all features, regularised) | 0.737 | 0.293 | 31.5% | 29.6% |

The model's top three risk deciles hold 55% of late shipments, and its bottom three are late only 1.8% of the time. However, the lane rule does as well at the top of the list. **Recommendation:** plan by lane, and use the model's drivers (vendor 34%, country 20% of mean |SHAP|) to explain why a lane is risky.

![Late rate by risk decile](reports/figures/late_risk_by_decile.png)

## Recommendations

1. **Review RDC performance first.** RDC is two thirds of spend and accounted for 80% of recent late shipments. Track RDC on-time rate as its own KPI, separately from vendor delivery.
2. **Run a mode-shift pilot on the top-ranked lanes**, starting with Rwanda, Haiti and Tanzania (about $3.7M of the 10-year saving). Pick a cut-off by stating the cost of a late shipment rather than a share.
3. **Treat South Africa DDP delays as a lane problem.** Work with the vendors serving that lane instead of changing Incoterms programme-wide.
4. **Use the freight model to accrue freight** on shipments whose invoices are pending. It beats a rate card per shipment, but correct for its 11% under-prediction on totals.

## Power BI

The report is saved as a **Power BI Project (PBIP)**. The semantic model is in TMDL and the report in PBIR, so every measure, relationship and visual can be reviewed as text in git.

- **Star schema:** 8 tables loaded from the dbt marts (Parquet). There are 2 facts (shipments, shipment lines) and 6 dimensions, joined by 14 relationships. One of them, to the scheduled date, is kept inactive so that the delivery date drives time filters.
- **39 DAX measures in 5 folders:**
  - spend and concentration (Pareto, HHI);
  - delivery (on-time vs target);
  - freight;
  - the mode-shift scenario;
  - late-delivery risk (precision, recall and lift at a chosen threshold).
- **Calculation group** "Time Comparison" with four items: Current, Prior Year, YoY change and YoY % (each with its own format string).
- **Field parameter** "Breakdown" switches charts between country, region, vendor, mode, product group, route and Incoterm.
- **What-if parameters:** air shipments moved, risk threshold and on-time target.
- **Row-level security:**
  - "Regional Manager" (dynamic): `USERPRINCIPALNAME()` is matched to a region mapping table.
  - "Sub-Saharan Africa Only" (static).
- **6 report pages:** Executive Overview, Spend & Vendors, Delivery Performance, Freight & Mode Choice, Late-Delivery Risk and Country View.

| | |
|---|---|
| ![Spend & Vendors](reports/screenshots/02_spend_vendors.png) | ![Delivery Performance](reports/screenshots/03_delivery_performance.png) |
| ![Freight & Mode Choice](reports/screenshots/04_freight_mode_choice.png) | ![Late-Delivery Risk](reports/screenshots/05_late_delivery_risk.png) |

The repository carries **no data**. To open the report, run the pipeline (below), then point the model at your local Parquet files and refresh:

```bash
python scripts/set_powerbi_data_folder.py      # sets the DataFolder parameter to this checkout's data/marts
# open powerbi/Procurement_Control_Tower.pbip in Power BI Desktop and click Refresh
python scripts/set_powerbi_data_folder.py --placeholder   # before committing
```

## Pipeline

```
download_data.py ─► data/raw (CSV, SHA-256 checked, git-ignored)
                    │
dbt build ──────────► staging ─► intermediate ─► marts (DuckDB)   seeds: country, mode, product group
                    │                                              61 tests: keys, accepted values,
                    │                                              reconciliation to source totals
dbt compile + run_analyses.py ─► reports/tables/*.csv (aggregates only)
train_models.py ───► freight model, late-risk model, mode-shift scenario
export_marts.py ───► data/marts/*.parquet (git-ignored) ─► Power BI
make_figures.py, build_excel.py ─► reports/figures, reports/procurement_control_tower.xlsx
```

**How the data is cleaned:**
- **Weight and freight** are shipment-level values recorded only on a shipment's first line. Other lines point to it ("See DN-304 (ID#:10589)"). The marts keep them once per shipment. A test checks that every reference points to a first line.
- **Freight by line** is allocated by value share. A test checks that the allocation adds back to the shipment total.
- **Text placeholders** in numeric fields ("Freight Included in Commodity Cost", "Invoiced Separately", "Weight Captured Separately", "Pre-PQ Process") become explicit status columns, not zeros.
- **Reconciliation:** row counts and value totals in the marts are tested against the raw file.

**Modelling choices:**
- **Time split:** train on shipments scheduled up to 2012 (2012 is the validation year for early stopping and model selection), test on 2013–2015.
- **Baselines:** each model is compared with a simple baseline (a rate card or the lane late rate).
- **Metrics:** AUC and average precision are written in NumPy, and SHAP values come from LightGBM's `pred_contrib`. Unit tests check the metrics against brute-force answers.

## Repository structure

```
├── models/          dbt: staging, intermediate, marts (+ schema tests)
├── seeds/           country → region/ISO3, shipment mode groups, product groups
├── tests/           dbt singular tests (reconciliation, freight references, allocation)
├── analyses/        13 SQL analyses (compiled by dbt, run by scripts/run_analyses.py)
├── scripts/         download, analyses, models, Parquet export, figures, Excel, Power BI helper
├── tests_py/        pytest: metric functions, Power BI project checks (no local paths, valid JSON)
├── powerbi/         PBIP: TMDL semantic model + PBIR report (no data)
├── reports/
│   ├── tables/      aggregate results (CSV)
│   ├── figures/     README charts
│   ├── screenshots/ Power BI pages
│   └── procurement_control_tower.xlsx
└── data/README.md   source, license and why no data is committed
```

## Reproducing

```bash
pip install -r requirements.txt
python scripts/download_data.py
dbt build --profiles-dir .
dbt compile --profiles-dir . --select "path:analyses"
python scripts/run_analyses.py
python scripts/train_models.py
python scripts/export_marts.py
python scripts/make_figures.py
python scripts/build_excel.py
pytest tests_py
```

CI runs the same steps on every push. It also checks that the published analysis tables come out byte-for-byte the same.

## Limitations

- The data ends in September 2015, and the RDC network has changed since then. The findings describe that programme, not current USAID operations.
- "Late" compares the delivered date with the scheduled date. Rescheduled dates are not recorded, so a shipment that was rescheduled and then delivered on time still counts as on time.
- Freight is recorded for 6,198 of 7,030 shipments. The rest have it bundled into the commodity price (593) or invoiced separately (239), so freight ratios use reported freight only.
- The mode-shift scenario prices surface freight with a model and assumes each lane's surface vs air late rates still apply. It is a ranking tool, not a quote.
- The DDP analysis is observational. Matching on country leaves few DDP shipments to compare (26 with country × mode), so the −1.7 pp gap comes with wide uncertainty.

## Data and license

- **Source:** USAID, *Supply Chain Shipment Pricing Data* (data.usaid.gov, dataset `a3rc-nmf6`). It is retrieved from the Internet Archive copy of 29 January 2025, because data.usaid.gov is offline. The file is verified by SHA-256.
- **Data license:** CC BY-ND 4.0. Neither the source file nor any cleaned or row-level version is committed or published. The repository holds only code and aggregate results. See [data/README.md](data/README.md).
- **Code license:** MIT, covering the code, SQL, Power BI project files and documentation.

## 繁體中文摘要

本專案以美國國際開發署（USAID）公開的醫療物資採購資料為基礎。資料涵蓋 2006–2015 年運往 43 國、共 7,030 批、總值 16.3 億美元的貨件。專案以 **dbt + DuckDB** 建立資料管線（61 項資料測試），以 **SQL** 與兩個 **LightGBM** 模型分析，成果交付為 **Power BI 語意模型與報表**（TMDL/PBIR、39 個 DAX 量值、計算群組、欄位參數、模擬參數、動態列層級安全性）以及 Excel 工作簿。

**主要發現**
- **區域配銷中心（RDC）：** 占採購金額 67%，延遲率 16.2%，遠高於供應商直送的 6.8%。2013–2015 年的延遲貨件中有 80% 來自 RDC。
- **運輸方式：** 空運每公斤運費 5.26 美元，約為海陸運的 3.2 倍；但卡車延遲率達 24.0%，空運僅 9.0%。
- **DDP 貿易條件：** 表面上延遲較多，但 94% 的 DDP 貨件運往南非。固定國家與運輸方式後，差異為 −1.7 個百分點，屬於特定航線（計畫）的問題，無法證明是貿易條件造成。
- **運費預測模型：** 中位絕對誤差 37.4%，優於費率表的 57.7%。
- **空轉海陸運：** 將節省最多的前 25% 空運貨件改走海陸運，每年約可節省 60 萬美元，代價是十年內約增加 57 批延遲。
- **延遲風險模型：** AUC 0.737，略高於航線延遲率規則的 0.725，但在高風險名單的精確度上並未勝過該規則。建議以航線為單位規劃，並以模型的特徵重要性說明風險來源。

**資料授權：** 原始資料採 CC BY-ND 4.0 授權，本儲存庫不收錄原始或清理後的逐筆資料，僅公開程式碼與彙總結果。
