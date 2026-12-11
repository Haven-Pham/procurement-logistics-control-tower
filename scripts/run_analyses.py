"""Run the compiled SQL in analyses/ against the warehouse and save each result to reports/tables.

    dbt build --profiles-dir .
    dbt compile --profiles-dir . --select "path:analyses"
    python scripts/run_analyses.py

Every query returns aggregates only, so the tables can be published under the data license.
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
COMPILED = ROOT / "target" / "compiled" / "procurement_logistics" / "analyses"
TABLES = ROOT / "reports" / "tables"


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    paths = sorted(COMPILED.glob("*.sql"))
    if not paths:
        raise SystemExit("no compiled analyses: run dbt compile first")
    connection = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    connection.execute("set threads = 1")  # same summation order on every machine
    for path in paths:
        frame = connection.execute(path.read_text(encoding="utf-8")).df()
        numeric = frame.select_dtypes("number").columns
        frame[numeric] = frame[numeric].round(4)
        frame.to_csv(TABLES / f"{path.stem}.csv", index=False)
        print(f"{path.stem}: {len(frame)} rows")


if __name__ == "__main__":
    main()
