"""Export the star schema to data/marts/*.parquet for the Power BI report.

    python scripts/export_marts.py

Run after dbt build and scripts/train_models.py. The files hold row-level data, so they
stay local (git-ignored); the Power BI project reads them through its DataFolder parameter.
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
MARTS = ROOT / "data" / "marts"
TABLES = ["dim_country", "dim_vendor", "dim_product", "dim_product_group", "dim_shipment_mode", "dim_date",
          "fct_shipment_lines"]


def as_double(con: duckdb.DuckDBPyConnection, relation: str) -> str:
    """Select list that casts DECIMAL columns to DOUBLE, which Power Query reads without fuss."""
    columns = con.execute(f"describe select * from {relation}").fetchall()
    return ", ".join(f'cast("{name}" as double) as "{name}"' if kind.startswith("DECIMAL") else f'"{name}"'
                     for name, kind, *_ in columns)


def main() -> None:
    MARTS.mkdir(parents=True, exist_ok=True)
    scores = MARTS / "shipment_scores.parquet"
    if not scores.exists():
        raise SystemExit("run scripts/train_models.py first")
    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    for table in TABLES:
        target = MARTS / f"{table}.parquet"
        con.execute(f"copy (select {as_double(con, table)} from {table}) to '{target.as_posix()}' (format parquet)")
        print(f"{table}: {con.execute(f'select count(*) from {table}').fetchone()[0]} rows")
    # shipments carry the model scores so the report can slice risk like any other measure
    target = MARTS / "fct_shipments.parquet"
    joined = f"""(
        select f.*, s.late_risk, s.risk_decile, s.period as model_period,
               s.shift_saving_usd, s.shift_extra_late_probability, s.shift_saving_rank_pct
        from fct_shipments f
        left join read_parquet('{scores.as_posix()}') s using (shipment_id)
    )"""
    con.execute(f"copy (select {as_double(con, joined)} from {joined}) to '{target.as_posix()}' (format parquet)")
    rows = con.execute(f"select count(*) from read_parquet('{target.as_posix()}')").fetchone()[0]
    print(f"fct_shipments: {rows} rows")


if __name__ == "__main__":
    main()
