#!/usr/bin/env python3
"""Create a small, wholly synthetic DOCX/CSV/config bundle using the standard library."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ET.register_namespace('w', W[1:-1])


def paragraph(text):
    p = ET.Element(W + 'p')
    ET.SubElement(ET.SubElement(p, W + 'r'), W + 't').text = text
    return p


def write_docx(path, root):
    # 固定 ZIP 時間，使相同合成內容可產生相同位元組。
    members = {
        '[Content_Types].xml': b'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
        '_rels/.rels': b'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
        'word/document.xml': ET.tostring(root, encoding='utf-8', xml_declaration=True),
    }
    with ZipFile(path, 'x') as archive:
        for name, value in members.items():
            info = ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, value)


def build(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    root = ET.Element(W + 'document')
    body = ET.SubElement(root, W + 'body')
    body.append(paragraph('Synthetic example / 合成範例 — no research observations'))
    definitions = [
        ('T1', 'Table A — Synthetic estimates',
         [['Term', 'Synthetic model A', 'Synthetic model B'],
          ['Statistic', 'Estimate', 'Estimate'],
          ['Panel: fabricated display strings'],
          ['alpha', '1.250*', '-0.500'],
          ['標籤 beta', '(0.125)', '(0.250)']], {3}),
        ('T2', 'Table B — Synthetic counts',
         [['Group', 'Synthetic A', 'Synthetic B'],
          ['Quantity', 'Count', 'Count'],
          ['N', '8', '8']], set()),
    ]
    csv_buffer = io.StringIO(newline='')
    writer = csv.writer(csv_buffer, lineterminator='\n')
    writer.writerow(['table', 'paper_row', 'paper_col', 'corrected_text'])
    tables = []
    for tid, caption, rows, panel_rows in definitions:
        body.append(paragraph(caption))
        table = ET.SubElement(body, W + 'tbl')
        grid = ET.SubElement(table, W + 'tblGrid')
        for _ in range(3):
            ET.SubElement(grid, W + 'gridCol', {W + 'w': '2400'})
        count = 0
        for ri, values in enumerate(rows, 1):
            row = ET.SubElement(table, W + 'tr')
            for ci, value in enumerate(values, 1):
                cell = ET.SubElement(row, W + 'tc')
                if ri in panel_rows:
                    props = ET.SubElement(cell, W + 'tcPr')
                    ET.SubElement(props, W + 'gridSpan', {W + 'val': '3'})
                cell.append(paragraph(value))
                if ri > 2 and ri not in panel_rows:
                    writer.writerow([tid, ri, ci, value])
                    count += 1
        tables.append({'csv_table': tid, 'caption': caption, 'expected_rows': len(rows),
                       'header_rows': rows[:2], 'expected_cells': count})
    ET.SubElement(body, W + 'sectPr')
    reference = csv_buffer.getvalue().encode('utf-8')
    (output / 'reference.csv').write_bytes(reference)
    config = {'schema_version': 1, 'reference_csv': {'sha256': hashlib.sha256(reference).hexdigest()},
              'reference_column': 'corrected_text', 'expected_total_cells': sum(t['expected_cells'] for t in tables),
              'tables': tables, 'provenance': {'kind': 'synthetic', 'note': 'Fabricated strings only; this is not an empirical model result.'}}
    (output / 'config.json').write_text(json.dumps(config, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    write_docx(output / 'manuscript.docx', root)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path, help='New directory; must not exist')
    args = parser.parse_args()
    build(args.output_dir)
    print('Created synthetic manuscript.docx, reference.csv and config.json')
