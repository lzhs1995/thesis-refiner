#!/usr/bin/env python3
"""Offline, bounded validator for four NBS 2000 census population tables."""

from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys

from lxml import etree, html


SCHEMA = "nbs-five-census-four-table-validation-v1"
BASE_URL = "https://www.stats.gov.cn/sj/pcsj/rkpc/5rp/html/"
TABLES = (("", "全部"), ("a", "城市"), ("b", "镇"), ("c", "乡村"))
# Each tuple is (visible text without whitespace, colspan, rowspan).
HEADER = (
    tuple(("", 1, 1) for _ in range(16)) + (("单位:人，%", 1, 1),),
    (("", 1, 1), ("户数", 3, 1), ("人口数", 12, 1), ("家庭户", 1, 1)),
    (("地区别", 1, 1), ("合计", 1, 2), ("家庭户", 1, 2), ("集体户", 1, 2),
     ("合计", 4, 1), ("家庭户", 4, 1), ("集体户", 4, 1), ("平均每", 1, 1)),
    (("", 1, 1), ("合计", 1, 1), ("男", 1, 1), ("女", 1, 1), ("性别比", 1, 1),
     ("小计", 1, 1), ("男", 1, 1), ("女", 1, 1), ("性别比", 1, 1),
     ("小计", 1, 1), ("男", 1, 1), ("女", 1, 1), ("性别比", 1, 1),
     ("户人数", 1, 1)),
    tuple(("", 1, 1) for _ in range(17)),
)


class ValidationError(ValueError):
    """An input failed the bounded source contract."""


def require(condition: bool, code: str, detail: str) -> None:
    if not condition:
        raise ValidationError(f"{code}: {detail}")


def compact(text: str) -> str:
    return "".join(text.split())


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def unique_json(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        require(key not in result, "RECEIPT_JSON", f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def row_signature(row: etree._Element) -> tuple:
    result = []
    for cell in row.xpath("./td|./th"):
        spans = (cell.get("colspan", "1"), cell.get("rowspan", "1"))
        require(all(re.fullmatch(r"[1-9][0-9]*", s) for s in spans),
                "HEADER_SPAN", "invalid cell span")
        result.append((compact(cell.text_content()), int(spans[0]), int(spans[1])))
    return tuple(result)


def read_table(source_dir: Path, suffix: str, scope: str, region: str) -> dict:
    key = "t0101" + suffix
    raw = (source_dir / (key + ".htm")).read_bytes()
    receipt_raw = (source_dir / (key + ".json")).read_bytes()
    receipt = json.loads(receipt_raw.decode("utf-8"), object_pairs_hook=unique_json)
    require(isinstance(receipt, dict), "RECEIPT_JSON", f"{key}: expected an object")
    digest = sha256(raw)
    require(receipt.get("sha256") == digest, "RECEIPT_SHA256", f"{key}: HTML digest differs")
    require(type(receipt.get("bytes")) is int and receipt["bytes"] == len(raw),
            "RECEIPT_BYTES", f"{key}: HTML byte count differs")
    require(type(receipt.get("status")) is int and receipt["status"] == 200,
            "RECEIPT_HTTP", f"{key}: declared HTTP status must be 200")
    expected_url = BASE_URL + key + ".htm"
    require(receipt.get("url") == expected_url and receipt.get("final_url") == expected_url,
            "RECEIPT_URL_YEAR", f"{key}: expected the exact NBS fifth-census URL")
    if "year" in receipt:
        require(type(receipt["year"]) is int and receipt["year"] == 2000,
                "RECEIPT_YEAR", f"{key}: optional year must be 2000")
    fixture = receipt.get("fixture_only", False)
    require(type(fixture) is bool, "RECEIPT_FIXTURE", f"{key}: fixture_only must be Boolean")
    retrieved = receipt.get("retrieved_utc")
    require(isinstance(retrieved, str), "RECEIPT_TIME", f"{key}: retrieved_utc must be text")
    try:
        timestamp = datetime.fromisoformat(retrieved.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError(f"RECEIPT_TIME: {key}: invalid ISO timestamp") from exc
    require(timestamp.utcoffset() is not None and timestamp.utcoffset().total_seconds() == 0,
            "RECEIPT_TIME", f"{key}: timestamp must specify UTC")

    document = html.fromstring(raw.decode("gb18030"), parser=html.HTMLParser(no_network=True))
    tables = document.xpath("//table")
    require(len(tables) == 1, "TABLE_COUNT", f"{key}: expected exactly one table")
    rows = tables[0].xpath(".//tr")
    require(len(rows) >= 7, "HEADER_ROWS", f"{key}: table has too few rows")
    title = f"表1-1{suffix}省、自治区、直辖市的户数、人口数和性别比"
    if suffix:
        title += f"({scope})"
    require(row_signature(rows[0]) == ((title, 17, 1),),
            "TABLE_TITLE", f"{key}: wrong table title, scope or span")
    for row_number, (row, expected) in enumerate(zip(rows[1:6], HEADER), start=2):
        require(row_signature(row) == expected, "HEADER",
                f"{key}: wrong text or hierarchy at HTML row {row_number}")

    matches = []
    for row_number, row in enumerate(rows[6:], start=7):
        cells = row.xpath("./td|./th")
        if cells and compact(cells[0].text_content()) == region:
            matches.append((row_number, row))
    require(len(matches) == 1, "REGION_UNIQUE",
            f"{key}: region {region!r} occurs {len(matches)} times; expected exactly one")
    row_number, row = matches[0]
    signature = row_signature(row)
    require(len(signature) == 17 and all(c[1:] == (1, 1) for c in signature),
            "DATA_COLUMNS", f"{key}: selected row must have 17 unmerged cells")
    texts = [c[0] for c in signature]
    require(all(re.fullmatch(r"[0-9]+", value) for value in texts[4:7]),
            "POPULATION_INTEGER", f"{key}: total, male and female must be nonnegative integers")
    population, male, female = map(int, texts[4:7])
    require(male + female == population, "SEX_SUM", f"{key}: male + female != population")
    return {
        "scope": scope, "table": title, "year": 2000, "region": region,
        "unit": "人", "population": population, "male": male, "female": female,
        "population_source_text": texts[4], "html_row": row_number,
        "html_cells_1_based": {"population": 5, "male": 6, "female": 7},
        "column_path": ["人口数", "合计", "合计/男/女"],
        "population_includes": ["家庭户", "集体户"],
        "receipt": {"filename": key + ".json", "sha256": sha256(receipt_raw),
                    "bytes": len(receipt_raw), "declared_http_status": receipt["status"],
                    "url": receipt["url"], "final_url": receipt["final_url"],
                    "retrieved_utc": retrieved, "fixture_only": fixture},
        "html": {"filename": key + ".htm", "sha256": digest, "bytes": len(raw)},
        "checks": {"receipt": "PASS", "header": "PASS", "unique_region": "PASS", "sex_sum": "PASS"},
    }


def verify(source_dir: Path, region: str) -> dict:
    region = compact(region)
    require(bool(region), "REGION", "region cannot be blank")
    observations = {scope: read_table(source_dir, suffix, scope, region) for suffix, scope in TABLES}
    flags = {obs["receipt"]["fixture_only"] for obs in observations.values()}
    require(len(flags) == 1, "MIXED_FIXTURE", "all four receipts must agree on fixture_only")
    for field in ("population", "male", "female"):
        subtotal = sum(observations[scope][field] for scope in ("城市", "镇", "乡村"))
        require(observations["全部"][field] == subtotal, "URBAN_RURAL_SUM",
                f"{field}: all != city + town + rural")
    fixture = flags.pop()
    urban = observations["城市"]["population"] + observations["镇"]["population"]
    return {
        "schema": SCHEMA,
        "status": "VERIFIED_SYNTHETIC_FIXTURE" if fixture else "VERIFIED_LOCAL_SOURCE_CONSISTENCY",
        "fixture_only": fixture, "year": 2000, "region": region,
        "source_contract": "NBS fifth population census, volume 1, tables 1-1 / 1-1a / 1-1b / 1-1c",
        "observations": observations, "derived_urban": urban, "unit": "人",
        "formula": "城市人口 + 镇人口",
        "checks": {"urban_rural_population_sum": "PASS", "urban_rural_male_sum": "PASS",
                   "urban_rural_female_sum": "PASS"},
        "limits": [
            "Offline consistency checks only: receipt metadata and hashes do not independently authenticate a download.",
            "Synthetic fixture metadata, including URLs and timestamps, is simulated and is not a download receipt." if fixture
            else "HTTP status and retrieval timestamp are receipt declarations; no network request was made.",
            "Only the selected region's three population columns are numerically checked; other rows and columns are not validated.",
            "This contract is limited to these four 2000 census HTML tables; it does not establish later-year or boundary comparability.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True, help="Directory containing four HTML files and four JSON receipts")
    parser.add_argument("--region", required=True, help="Exact region label; whitespace is ignored")
    parser.add_argument("--output", type=Path, required=True, help="New JSON file; existing paths are never overwritten")
    args = parser.parse_args(argv)
    try:
        require(not os.path.lexists(args.output), "OUTPUT_EXISTS", "output path already exists")
        require(args.source_dir.is_dir(), "SOURCE_DIR", "source directory does not exist")
        result = verify(args.source_dir, args.region)
        payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        # Exclusive creation also protects against another writer appearing after validation.
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(payload)
        print(json.dumps({"status": result["status"], "output": str(args.output)}, ensure_ascii=False))
        return 0
    except (ValidationError, OSError, UnicodeError, ValueError, etree.LxmlError) as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
