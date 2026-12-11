"""Point the Power BI semantic model's DataFolder parameter at a folder of mart Parquet files.

    python scripts/set_powerbi_data_folder.py               # this checkout's data/marts
    python scripts/set_powerbi_data_folder.py --placeholder # the value kept in git

The committed value is a placeholder so that no local path ends up in the repository.
Run the script once after `export_marts.py`, open the .pbip, and click Refresh.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPRESSIONS = ROOT / "powerbi" / "Procurement_Control_Tower.SemanticModel" / "definition" / "expressions.tmdl"
PLACEHOLDER = r"C:\path\to\procurement-logistics-control-tower\data\marts"
PATTERN = re.compile(r'(expression DataFolder = ")([^"]*)(")')


def current_value(text: str) -> str:
    match = PATTERN.search(text)
    if not match:
        raise ValueError("DataFolder parameter not found in expressions.tmdl")
    return match.group(2)


def set_value(text: str, folder: str) -> str:
    current_value(text)
    return PATTERN.sub(lambda m: m.group(1) + folder.replace('"', '""') + m.group(3), text, count=1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--placeholder", action="store_true", help="restore the committed placeholder")
    group.add_argument("--folder", type=Path, help="any folder holding the mart Parquet files")
    args = parser.parse_args()

    if args.placeholder:
        folder = PLACEHOLDER
    else:
        path = (args.folder or ROOT / "data" / "marts").resolve()
        if not (path / "fct_shipments.parquet").exists():
            raise SystemExit(f"{path} has no fct_shipments.parquet: run scripts/export_marts.py first")
        folder = str(path)

    text = EXPRESSIONS.read_text(encoding="utf-8")
    EXPRESSIONS.write_text(set_value(text, folder), encoding="utf-8", newline="")
    print(f"DataFolder = {folder}")


if __name__ == "__main__":
    main()
