# NBS 2000 census: offline four-table validator

Validate a locally downloaded set of **four specific National Bureau of Statistics of China HTML tables** for one explicitly selected region. This tool makes no network requests and has no workbook dependency.

Supported tables are 1-1 (all), 1-1a (city), 1-1b (town), and 1-1c (rural), from the fifth population census. The source contract is the year **2000**, not the download or publication year. It is a fixed-layout validator, not a general census crawler, parser, or proof of comparability across years or administrative boundaries.

## Install and run

Python 3.10+ and `lxml` are required. Run these commands from this directory:

```sh
python3 -m pip install -r requirements.txt
python3 verify_nbs_census.py --source-dir fixtures/synthetic --region '合成地区' --output synthetic-result.json
python3 -B -m unittest discover -s tests -v
```

The example creates a **new** JSON file. Choose another output filename for a second run, or manage the first output yourself. All three CLI options are required. The output parent directory must already exist. There are no default paths or default regions.

For downloaded files, provide your own directory and exact region label:

```sh
python3 verify_nbs_census.py --source-dir ./downloaded-four-tables --region '合计' --output national-result.json
```

The source directory must contain exactly the required names below (unrelated extra files are ignored):

| HTML | Receipt | Scope |
|---|---|---|
| `t0101.htm` | `t0101.json` | All / 全部 |
| `t0101a.htm` | `t0101a.json` | City / 城市 |
| `t0101b.htm` | `t0101b.json` | Town / 镇 |
| `t0101c.htm` | `t0101c.json` | Rural / 乡村 |

The HTML bytes must decode as GB18030, which covers the downloaded pages' Chinese text. UTF-8 JSON receipts must contain these fields (values below describe the synthetic fixture, **not an actual download**):

```json
{
  "url": "https://www.stats.gov.cn/sj/pcsj/rkpc/5rp/html/t0101.htm",
  "final_url": "https://www.stats.gov.cn/sj/pcsj/rkpc/5rp/html/t0101.htm",
  "status": 200,
  "retrieved_utc": "2000-01-01T00:00:00+00:00",
  "bytes": 1234,
  "sha256": "<64-character SHA-256 of the exact HTML bytes>",
  "year": 2000,
  "fixture_only": true
}
```

`bytes` and `sha256` above are illustrative; the supplied fixture receipts contain their actual file lengths and hashes. `year` is optional but, when present, must be integer 2000. `fixture_only` is optional (default false) and must agree across all four receipts. Every supplied fixture sets it to true. `retrieved_utc` must be an ISO timestamp with a UTC offset. Real downloaded receipts should record the actual retrieval, not reuse fixture metadata.

Both URLs must exactly match the official [all](https://www.stats.gov.cn/sj/pcsj/rkpc/5rp/html/t0101.htm), [city](https://www.stats.gov.cn/sj/pcsj/rkpc/5rp/html/t0101a.htm), [town](https://www.stats.gov.cn/sj/pcsj/rkpc/5rp/html/t0101b.htm), or [rural](https://www.stats.gov.cn/sj/pcsj/rkpc/5rp/html/t0101c.htm) URL, including HTTPS and the `5rp` path. Duplicate JSON keys are rejected.

## What is checked

- Exact HTML byte count and SHA-256 against each receipt; declared HTTP status 200; exact source and final URLs; timestamp and optional year.
- Exactly one table, exact title and scope, and the six header rows' text and column/row spans. Whitespace is ignored.
- Exactly one occurrence of the selected region per table, in a 17-cell unmerged data row. No region alias or boundary mapping is inferred.
- The **population / total / total, male, female** columns: physical HTML cells 5, 6, and 7 (one-based), including family and collective households. Counts must be nonnegative integers, and male + female must equal the population in each table.
- All = city + town + rural separately for population, males, and females. Derived urban population is city + town.

The output records the exact table titles, selected HTML row/cell locators, counts, source URLs, HTML/receipt hashes and lengths, checks, and limitations. Input files are never edited. Outputs are exclusively created: existing files, directories, and symlinks are rejected. Exit code 0 means successful local validation and output creation; malformed inputs, validation failures, missing files, or output errors return nonzero (normally 2). Validation does not rely on Python `assert`, so `python3 -O` keeps the checks active. A write I/O failure can leave a partial newly created output; a nonzero exit must never be treated as a successful result.

## Evidence limits

An offline receipt is a declaration, not an independently authenticated download. Hash agreement proves only that the supplied HTML and supplied receipt agree. It cannot detect coordinated alteration of both files or prove that the declared HTTP status was observed. This tool performs no online verification.

The miniature fixture uses an invented region and invented counts. Its URLs and timestamp are simulated metadata solely for testing this contract. Its result is explicitly `VERIFIED_SYNTHETIC_FIXTURE`; it is not official population evidence. Other successful inputs receive `VERIFIED_LOCAL_SOURCE_CONSISTENCY`.

Only the selected region's three population columns are numerically checked. Other regions, household totals, sex ratios, and family/collective subtotals are outside the numerical checks. The validator cannot establish geographic comparability, educational-variable definitions, workbook joins, or model validity. Layout changes are rejected for review, not silently guessed.

Tests use small copies of the synthetic fixture and exercise success, SHA/length/HTTP failures, incorrect titles/header hierarchy, missing/duplicate regions, noninteger counts, sex and urban/rural arithmetic, incorrect years/URLs, and existing output protection. No real research data are distributed here.
