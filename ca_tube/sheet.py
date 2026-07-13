"""Stage 1: fetch the day's facts from ca-bot's Google Sheet.

Uses the zero-auth CSV export of a link-readable sheet, so no Google API
credentials are needed. Writes facts.json into the day folder.
"""

import csv
import io
import json
from datetime import datetime

import requests

from . import config

CSV_URL = "https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"

# Date formats ca-bot rows might use
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%d %B %Y")


def _parse_date(raw: str):
    raw = raw.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def _find_col(headers: list[str], wanted: str) -> str | None:
    for h in headers:
        if h.strip().lower() == wanted.strip().lower():
            return h
    return None


def fetch_facts(date_str: str) -> list[dict]:
    """Return the sheet rows for date_str as a list of fact dicts."""
    sheet_id = config.require("SHEET_ID")
    gid = config.get("SHEET_GID", "0")
    url = CSV_URL.format(sheet_id=sheet_id, gid=gid)
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()

    reader = csv.DictReader(io.StringIO(resp.text))
    headers = reader.fieldnames or []
    date_col = _find_col(headers, config.get("SHEET_DATE_COL", "date"))
    fact_col = _find_col(headers, config.get("SHEET_FACT_COL", "fact"))
    source_col = _find_col(headers, config.get("SHEET_SOURCE_COL", "source"))
    category_col = _find_col(headers, config.get("SHEET_CATEGORY_COL", "category"))
    if not fact_col:
        raise SystemExit(
            f"Fact column {config.get('SHEET_FACT_COL', 'fact')!r} not found in "
            f"sheet headers: {headers}. Fix SHEET_FACT_COL in .env."
        )

    target = datetime.strptime(date_str, "%Y-%m-%d").date()
    facts = []
    for row in reader:
        text = (row.get(fact_col) or "").strip()
        if not text:
            continue
        if date_col:
            row_date = _parse_date(row.get(date_col) or "")
            if row_date is not None and row_date != target:
                continue
        facts.append(
            {
                "fact": text,
                "source": (row.get(source_col) or "").strip() if source_col else "",
                "category": (row.get(category_col) or "").strip() if category_col else "",
            }
        )
    return facts


def run(date_str: str) -> None:
    out = config.day_dir(date_str) / "facts.json"
    facts = fetch_facts(date_str)
    if not facts:
        raise SystemExit(
            f"No facts found for {date_str}. Check the sheet has rows for today "
            "and SHEET_* column names in .env match the headers."
        )
    out.write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[sheet] {len(facts)} facts -> {out}")
