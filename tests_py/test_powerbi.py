"""Guards on the committed Power BI project: no local paths, valid JSON, every page listed."""
import json
from pathlib import Path

import set_powerbi_data_folder as folder

ROOT = Path(__file__).resolve().parent.parent
POWERBI = ROOT / "powerbi"


def test_committed_data_folder_is_placeholder():
    text = folder.EXPRESSIONS.read_text(encoding="utf-8")
    assert folder.current_value(text) == folder.PLACEHOLDER


def test_set_value_round_trip():
    text = 'expression DataFolder = "C:\\x" meta [IsParameterQuery = true]\n'
    changed = folder.set_value(text, r"D:\data\marts")
    assert folder.current_value(changed) == r"D:\data\marts"
    assert changed.endswith("meta [IsParameterQuery = true]\n")


def test_no_user_paths_in_power_bi_files():
    for path in POWERBI.rglob("*"):
        if path.is_file() and path.suffix in {".tmdl", ".json", ".pbir", ".pbism", ".pbip"}:
            text = path.read_text(encoding="utf-8").lower()
            assert "\\users\\" not in text and "/users/" not in text, path


def test_report_json_parses_and_pages_match():
    report = POWERBI / "Procurement_Control_Tower.Report" / "definition"
    for path in report.rglob("*.json"):
        json.loads(path.read_text(encoding="utf-8"))
    pages = json.loads((report / "pages" / "pages.json").read_text(encoding="utf-8"))
    folders = {p.name for p in (report / "pages").iterdir() if p.is_dir()}
    assert set(pages["pageOrder"]) == folders
