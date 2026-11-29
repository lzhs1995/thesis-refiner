# DOCX Table Cell Checker

[繁體中文](README.zh-TW.md)

Check named DOCX tables against an independently prepared CSV and table contract. The tool reads ZIP/XML with Python's standard library; it does not launch Word, fit models, or access the network. Python 3.10 or later is recommended.

## Run the included synthetic example

From this package directory:

```sh
python3 -B scripts/verify_manuscript_cells.py \
  --docx examples/synthetic/manuscript.docx \
  --config examples/synthetic/config.json \
  --reference-csv examples/synthetic/reference.csv \
  --output output/example.json
```

Expected: `PASS`, two tables and nine literal cells. The example includes fabricated numbers, stars, labels, Unicode text and an unreferenced merged Panel row. It contains no research observations. The output must be new; choose another path for another run.

To generate the same three inputs in a new location:

```sh
python3 -B examples/make_example.py --output-dir output/new-input
python3 -B scripts/verify_manuscript_cells.py \
  --docx output/new-input/manuscript.docx \
  --config output/new-input/config.json \
  --reference-csv output/new-input/reference.csv \
  --output output/new-result.json
```

All four checker arguments are required. Relative paths resolve from the current working directory. An old `reference_csv.path` field in a config is ignored: the reference can only come from `--reference-csv`, and its SHA-256 must still match the config. There is no built-in manuscript or reference dataset.

## Bind another document

Prepare the reference from an accepted external source, not by copying the document being checked. Create a config using [the example](examples/synthetic/config.json):

| Field | Contract |
|---|---|
| `schema_version` | `1` |
| `reference_csv.sha256` | SHA-256 of the exact CSV bytes |
| `reference_column` | `corrected_text` |
| `expected_total_cells` | Exact number of reference records |
| `tables[].csv_table` | Unique `T` followed by digits, matching the CSV's `table` column |
| `tables[].caption` | Unique full caption; only outer whitespace is trimmed |
| `tables[].expected_rows` | Total number of direct table rows, including both header rows |
| `tables[].header_rows` | Exactly two literal arrays of cell strings, including empty labels |
| `tables[].expected_cells` | Exact number of reference records for that table |

The UTF-8 CSV requires `table,paper_row,paper_col,corrected_text`. Coordinates are **one-based direct `w:tr`/`w:tc` positions**, not visual grid positions; rows 1–2 belong to the config headers. Quote commas, quotes and line breaks using standard CSV rules. Optional `snapshot`, `parameter` and `kind` columns are copied into the readback. Include row labels in the reference when they form part of the intended identity check. Unlisted data-cell text is not compared.

The caption is the last nonempty direct body paragraph before a top-level table. An adjacent table without a new paragraph cannot inherit that caption. Tables may move together with their captions without changing their CSV identities. Nested tables and tables inside text boxes or wrappers are not selected as top-level tables by this contract.

The checker compares concatenated `w:t` strings literally. It does not convert numbers, remove stars, round values or normalize internal whitespace. Duplicate/missing captions, wrong row counts, wrong headers, missing cells, reference count/digest mismatches and changed inputs fail. Header/reference rows with ambiguous grid offsets, merges or nested tables are rejected. Tracked content and cell-merge revisions in a selected table or caption are rejected; an unreferenced merged Panel row may remain. These checks preserve table meaning instead of merely comparing numbers.

## Results and boundaries

Exit `0` means `PASS`; exit `1` means a recorded `FAIL` or input `ERROR`. Missing arguments or an existing output return `2`. Other unexpected I/O failures also exit nonzero. A new JSON receipt records input hashes, bindings, all checked values and differences. Outputs contain your local paths and checked text; keep private receipts outside any published package. Existing outputs are never overwritten.

`PASS` means the configured XML strings and table contract match the pinned reference. It does not prove the reference is scientifically correct, all document cells were covered, the model was reproduced, or Word/PDF appearance is correct. Hidden text, fields, line-break rendering and other display behaviors require a separate review. This tool does not accept/reject revisions or alter the DOCX.

## Focused offline checks

```sh
python3 -B tests/test_cli.py
```

Twelve synthetic CLI checks cover relocation with explicit inputs, mandatory reference selection, digest and output protection, caption-based reordering, duplicate captions, changed headers with unchanged numbers, literal formatting, merge/revision refusals and missing rows/columns. They create temporary fixtures and remove only those fixtures. No application, network or research workflow is invoked. Existing project-specific suites are not bundled or required.

This distributable contains code and synthetic examples only. Private compatibility receipts and source provenance are maintained outside it.
