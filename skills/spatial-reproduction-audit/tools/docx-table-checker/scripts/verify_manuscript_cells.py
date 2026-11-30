#!/usr/bin/env python3
"""Read-only DOCX caption, header and literal cell checks against an explicit pinned CSV; standard library only."""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def plain(node):
    return ''.join(t.text or '' for t in node.iter(W + 't'))


def has_element(node, names):
    # ElementTree 叶节点的 bool 为 False，不能用 any(node.iter(tag)) 判定存在。
    return any(next(node.iter(W + name), None) is not None for name in names)


def fingerprint(path, data):
    return {'path': str(path), 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}


def inspect_tables(document_bytes):
    """表题是同一 body 内表格前最后一个非空直接段落；不按总表序绑定。"""
    with zipfile.ZipFile(io.BytesIO(document_bytes)) as archive:
        root = ET.fromstring(archive.read('word/document.xml'))
    body = root.find(W + 'body')
    if body is None:
        raise ValueError('MISSING_DOCUMENT_BODY')
    result, prior_text, prior_node = [], '', None
    for child in body:
        if child.tag == W + 'p' and plain(child).strip():
            prior_text, prior_node = plain(child).strip(), child
        elif child.tag == W + 'tbl':
            result.append({'index': len(result) + 1, 'caption': prior_text,
                           'caption_node': prior_node, 'node': child,
                           'rows': [r.findall(W + 'tc') for r in child.findall(W + 'tr')]})
            # 无新段落的相邻表不能继承上一张表的表题。
            prior_text, prior_node = '', None
    return result


def load_contract(data):
    config = json.loads(data)
    if config.get('schema_version') != 1:
        raise ValueError('UNSUPPORTED_CONFIG_SCHEMA')
    if config.get('reference_column') != 'corrected_text':
        raise ValueError('REFERENCE_COLUMN_MUST_BE_CORRECTED_TEXT')
    if not re.fullmatch('[0-9a-f]{64}', config['reference_csv']['sha256']):
        raise ValueError('INVALID_REFERENCE_SHA256')
    tables = config['tables']
    if not tables or len({x['csv_table'] for x in tables}) != len(tables):
        raise ValueError('EMPTY_OR_DUPLICATE_TABLE_BINDINGS')
    if len({x['caption'].strip() for x in tables}) != len(tables):
        raise ValueError('DUPLICATE_CAPTION_BINDINGS')
    for item in tables:
        if not item['caption'].strip() or not re.fullmatch(r'T\d+', item['csv_table']):
            raise ValueError('INVALID_TABLE_BINDING')
        headers = item['header_rows']
        if (len(headers) != 2 or any(not r for r in headers)
                or any(not isinstance(v, str) for row in headers for v in row)):
            raise ValueError('TWO_LITERAL_HEADER_ROWS_REQUIRED')
        if not isinstance(item['expected_cells'], int) or item['expected_cells'] <= 0:
            raise ValueError('INVALID_EXPECTED_CELL_COUNT')
    if sum(t['expected_cells'] for t in tables) != config['expected_total_cells']:
        raise ValueError('CONFIG_COUNT_MISMATCH')
    return config


def verify(config_path, document_path, reference_path):
    config_path, document_path = config_path.resolve(), document_path.resolve()
    config_data = config_path.read_bytes()
    config = load_contract(config_data)
    reference_path = Path(reference_path).expanduser().resolve()
    reference_data, document_data = reference_path.read_bytes(), document_path.read_bytes()
    inputs = [(config_path, config_data), (reference_path, reference_data),
              (document_path, document_data)]
    differences, readback, table_results = [], [], []

    def fail(kind, **details):
        differences.append({'kind': kind, **details})

    if hashlib.sha256(reference_data).hexdigest() != config['reference_csv']['sha256']:
        raise ValueError('REFERENCE_SHA256_MISMATCH')
    reader = csv.DictReader(io.StringIO(reference_data.decode('utf-8-sig'), newline=''))
    required = {'table', 'paper_row', 'paper_col', 'corrected_text'}
    if not required.issubset(reader.fieldnames or []):
        raise ValueError('MISSING_REFERENCE_COLUMNS')
    references, seen = list(reader), set()
    counts = Counter()
    for row in references:
        key = (row['table'], int(row['paper_row']), int(row['paper_col']))
        if key in seen or min(key[1:]) <= 0 or row['corrected_text'] is None:
            raise ValueError('DUPLICATE_OR_INVALID_REFERENCE_COORDINATE: ' + repr(key))
        if key[1] <= 2:
            raise ValueError('REFERENCE_OVERLAPS_CONFIG_HEADER: ' + repr(key))
        seen.add(key)
        counts[key[0]] += 1
    expected_counts = {t['csv_table']: t['expected_cells'] for t in config['tables']}
    if dict(counts) != expected_counts or len(references) != config['expected_total_cells']:
        raise ValueError('REFERENCE_COVERAGE_MISMATCH')

    actual_tables = inspect_tables(document_data)
    bound = {}
    for item in config['tables']:
        table_id, caption = item['csv_table'], item['caption'].strip()
        candidates = [t for t in actual_tables if t['caption'] == caption]
        summary = {'csv_table': table_id, 'expected_caption': caption,
                   'caption_matches': len(candidates), 'expected_cells': item['expected_cells']}
        table_results.append(summary)
        if len(candidates) != 1:
            fail('CAPTION_BINDING', table=table_id, expected=caption,
                 actual_matching_table_indices=[t['index'] for t in candidates])
            continue
        table = candidates[0]
        bound[table_id] = table
        summary['document_table_index'] = table['index']
        summary['actual_caption'] = table['caption']
        if len(table['rows']) != item['expected_rows']:
            fail('TABLE_ROW_COUNT', table=table_id, expected=item['expected_rows'],
                 actual=len(table['rows']))
        # 修订投影和嵌套表改变显示含义，当前简单 w:t 契约拒绝歧义。
        for node in (table['node'], table['caption_node']):
            if node is not None:
                tracked = {n.tag[len(W):] for n in node.iter()
                           if n.tag in {W + x for x in ('ins', 'del', 'moveFrom', 'moveTo',
                                                       'cellIns', 'cellDel', 'cellMerge')}}
                if tracked:
                    fail('UNSUPPORTED_TRACKED_CONTENT', table=table_id, elements=sorted(tracked))
        # 只拒绝表头/参考数值所在行的坐标歧义；合法的整行 Panel 标题可保留。
        checked_rows = {1, 2} | {int(r['paper_row']) for r in references if r['table'] == table_id}
        row_nodes = table['node'].findall(W + 'tr')
        for ri in sorted(checked_rows):
            if ri <= len(row_nodes):
                if has_element(row_nodes[ri - 1], ('gridBefore', 'gridAfter', 'hMerge')):
                    fail('UNSUPPORTED_ROW_GEOMETRY', table=table_id, row=ri)
                if ri > 2 and len(table['rows'][ri - 1]) != len(item['header_rows'][1]):
                    fail('DATA_ROW_WIDTH', table=table_id, row=ri,
                         expected=len(item['header_rows'][1]), actual=len(table['rows'][ri - 1]))
                if ri > 2:
                    for ci, cell in enumerate(table['rows'][ri - 1], 1):
                        if has_element(cell, ('gridSpan', 'vMerge', 'tbl')):
                            fail('UNSUPPORTED_REFERENCE_ROW_STRUCTURE', table=table_id, row=ri, column=ci)
        for ri, expected in enumerate(item['header_rows'], 1):
            cells = table['rows'][ri - 1] if len(table['rows']) >= ri else []
            actual = [plain(c) for c in cells]
            if len(actual) != len(expected):
                fail('HEADER_WIDTH', table=table_id, row=ri, expected=len(expected), actual=len(actual))
            for ci in range(max(len(actual), len(expected))):
                a = actual[ci] if ci < len(actual) else None
                e = expected[ci] if ci < len(expected) else None
                if a != e:
                    fail('HEADER_TEXT', table=table_id, row=ri, column=ci + 1, expected=e, actual=a)
                if ci < len(cells) and has_element(cells[ci], ('gridSpan', 'vMerge', 'tbl')):
                    fail('UNSUPPORTED_HEADER_STRUCTURE', table=table_id, row=ri, column=ci + 1)
    for row in references:
        table_id, ri, ci = row['table'], int(row['paper_row']), int(row['paper_col'])
        if table_id not in bound:
            continue
        table = bound[table_id]
        cells = table['rows'][ri - 1] if ri <= len(table['rows']) else []
        actual, cell = None, None
        if ci <= len(cells):
            cell = cells[ci - 1]
            actual = plain(cell)
            if has_element(cell, ('tbl', 'vMerge', 'gridSpan')):
                fail('UNSUPPORTED_REFERENCE_CELL_STRUCTURE', table=table_id, row=ri, column=ci)
        record = {'table': table_id, 'document_table_index': table['index'],
                  'caption': table['caption'], 'row': ri, 'column': ci,
                  'expected': row['corrected_text'], 'actual': actual,
                  'snapshot': row.get('snapshot'), 'parameter': row.get('parameter'),
                  'kind': row.get('kind'), 'matched': actual == row['corrected_text']}
        readback.append(record)
        if not record['matched']:
            fail('CELL_TEXT', **{k: v for k, v in record.items() if k not in ('kind', 'matched')})
    for path, data in inputs:
        if path.read_bytes() != data:
            fail('INPUT_CHANGED_DURING_CHECK', path=str(path))
    matched = sum(r['matched'] for r in readback)
    if len(readback) != config['expected_total_cells']:
        fail('CHECKED_CELL_COVERAGE', expected=config['expected_total_cells'], actual=len(readback))
    return {'status': 'PASS' if not differences else 'FAIL',
            'checked_at': datetime.now(timezone.utc).isoformat(),
            'verifier': fingerprint(Path(__file__).resolve(), Path(__file__).read_bytes()),
            'config': fingerprint(config_path, config_data),
            'document': fingerprint(document_path, document_data),
            'reference': fingerprint(reference_path, reference_data),
            'reference_column': 'corrected_text',
            'comparison_rule': 'literal w:t concatenation; caption trims outer whitespace only; 1-based direct w:tr/w:tc coordinates',
            'expected_cells': config['expected_total_cells'], 'checked_cells': len(readback),
            'matched_cells': matched, 'checked_tables': len(bound),
            'counts_by_reference_table': dict(counts), 'tables': table_results,
            'differences': differences, 'cell_readback': readback,
            'statistical_submissions': 0, 'word_application_actions': 0,
            'scope': 'DOCX XML display strings and configured table identity/header contract only. No model rerun, new semantic proof, Word/PDF layout, source-definition or causal-identification acceptance.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--docx', required=True, type=Path)
    parser.add_argument('--reference-csv', required=True, type=Path, help='Explicit CSV; must match config SHA256')
    parser.add_argument('--output', required=True, type=Path, help='New JSON file; existing output is never overwritten')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('OUTPUT_EXISTS: ' + str(args.output.resolve()))
    try:
        result = verify(args.config, args.docx, args.reference_csv)
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, ET.ParseError) as error:
        result = {'status': 'ERROR', 'checked_at': datetime.now(timezone.utc).isoformat(),
                  'error': str(error), 'document_path': str(args.docx.resolve()),
                  'statistical_submissions': 0, 'word_application_actions': 0}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    print(json.dumps({k: v for k, v in result.items()
                      if k in ('status', 'error', 'checked_cells', 'matched_cells', 'checked_tables', 'differences')},
                     ensure_ascii=False))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
