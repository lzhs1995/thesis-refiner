#!/usr/bin/env python3
"""Offline release-boundary checks on synthetic files; no office or model runtime."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

PACKAGE = Path(__file__).resolve().parents[1]
CLI = PACKAGE / 'scripts/verify_manuscript_cells.py'
spec = importlib.util.spec_from_file_location('example', PACKAGE / 'examples/make_example.py')
example = importlib.util.module_from_spec(spec)
spec.loader.exec_module(example)
W = example.W


class PortableContract(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='docx-cell-check-')
        self.root = Path(self.temp.name)
        self.bundle = self.root / 'input'
        example.build(self.bundle)
        self.output = self.root / 'result.json'

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, reference=True):
        argv = [sys.executable, '-B', str(CLI), '--docx', str(self.bundle / 'manuscript.docx'),
                '--config', str(self.bundle / 'config.json'), '--output', str(self.output)]
        if reference:
            argv += ['--reference-csv', str(self.bundle / 'reference.csv')]
        result = subprocess.run(argv, cwd=self.root, capture_output=True, text=True, timeout=15)
        payload = json.loads(self.output.read_text()) if self.output.is_file() else None
        return result, payload

    def mutate(self, callback):
        path = self.bundle / 'manuscript.docx'
        with ZipFile(path) as archive:
            root = ET.fromstring(archive.read('word/document.xml'))
        callback(root.find(W + 'body'))
        path.unlink()  # 只替換本測試新建的合成檔。
        example.write_docx(path, root)

    def assert_failure(self, expected):
        result, payload = self.run_cli()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(payload['status'], 'FAIL')
        self.assertIn(expected, {d['kind'] for d in payload['differences']})
        return payload

    def test_relocated_explicit_inputs_and_unreferenced_panel(self):
        # 從另一 cwd 執行；故意放入不可用舊 path，證明只能用明確 CLI 輸入。
        config_path = self.bundle / 'config.json'
        config = json.loads(config_path.read_text())
        config['reference_csv']['path'] = 'missing-legacy-reference.csv'
        config_path.write_text(json.dumps(config))
        result, payload = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((payload['status'], payload['checked_tables'], payload['checked_cells']), ('PASS', 2, 9))
        self.assertEqual(payload['matched_cells'], 9)

    def test_reference_is_required_even_with_config_path(self):
        config_path = self.bundle / 'config.json'
        config = json.loads(config_path.read_text())
        config['reference_csv']['path'] = str(self.bundle / 'reference.csv')
        config_path.write_text(json.dumps(config))
        result, payload = self.run_cli(reference=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn('--reference-csv', result.stderr)
        self.assertIsNone(payload)

    def test_reference_digest_rejects_different_content(self):
        path = self.bundle / 'reference.csv'
        path.write_bytes(path.read_bytes() + b'\n')
        result, payload = self.run_cli()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(payload['error'], 'REFERENCE_SHA256_MISMATCH')

    def test_output_cannot_overwrite_input_or_existing_receipt(self):
        self.output = self.bundle / 'config.json'
        original = self.output.read_bytes()
        result, _ = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn('OUTPUT_EXISTS', result.stderr)
        self.assertEqual(self.output.read_bytes(), original)

    def test_caption_and_table_reorder_retains_identity(self):
        def edit(body):
            title_a, table_a, title_b, table_b = list(body)[1:5]
            for element in [title_a, table_a, title_b, table_b]:
                body.remove(element)
            for index, element in enumerate([title_b, table_b, title_a, table_a], 1):
                body.insert(index, element)
        self.mutate(edit)
        result, payload = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([t['document_table_index'] for t in payload['tables']], [2, 1])

    def test_duplicate_caption_rejected(self):
        def edit(body):
            list(body)[3].find('.//' + W + 't').text = 'Table A — Synthetic estimates'
        self.mutate(edit)
        self.assert_failure('CAPTION_BINDING')

    def test_wrong_header_with_identical_numeric_cells_rejected(self):
        def edit(body):
            body.find(W + 'tbl').findall(W + 'tr')[1].findall(W + 'tc')[1].find('.//' + W + 't').text = 'Different estimand'
        self.mutate(edit)
        payload = self.assert_failure('HEADER_TEXT')
        self.assertEqual(payload['matched_cells'], 9)

    def test_literal_number_and_stars_are_not_normalized(self):
        def edit(body):
            body.find(W + 'tbl').findall(W + 'tr')[3].findall(W + 'tc')[1].find('.//' + W + 't').text = '1.25'
        self.mutate(edit)
        payload = self.assert_failure('CELL_TEXT')
        wrong = next(d for d in payload['differences'] if d['kind'] == 'CELL_TEXT')
        self.assertEqual((wrong['table'], wrong['row'], wrong['column'], wrong['expected'], wrong['actual']), ('T1', 4, 2, '1.250*', '1.25'))

    def test_merged_header_rejected(self):
        def edit(body):
            cell = body.find(W + 'tbl').find(W + 'tr').find(W + 'tc')
            ET.SubElement(ET.SubElement(cell, W + 'tcPr'), W + 'gridSpan', {W + 'val': '2'})
        self.mutate(edit)
        self.assert_failure('UNSUPPORTED_HEADER_STRUCTURE')

    def test_merged_reference_row_label_rejected(self):
        def edit(body):
            cell = body.find(W + 'tbl').findall(W + 'tr')[3].find(W + 'tc')
            ET.SubElement(ET.SubElement(cell, W + 'tcPr'), W + 'vMerge')
        self.mutate(edit)
        self.assert_failure('UNSUPPORTED_REFERENCE_ROW_STRUCTURE')

    def test_tracked_cell_merge_rejected(self):
        def edit(body):
            cell = body.find(W + 'tbl').findall(W + 'tr')[3].find(W + 'tc')
            ET.SubElement(ET.SubElement(cell, W + 'tcPr'), W + 'cellMerge', {W + 'id': '1'})
        self.mutate(edit)
        self.assert_failure('UNSUPPORTED_TRACKED_CONTENT')

    def test_missing_row_and_column_rejected(self):
        def edit(body):
            table = body.find(W + 'tbl')
            row = table.findall(W + 'tr')[3]
            row.remove(row.findall(W + 'tc')[-1])
            table.remove(table.findall(W + 'tr')[-1])
        self.mutate(edit)
        payload = self.assert_failure('TABLE_ROW_COUNT')
        self.assertIn('DATA_ROW_WIDTH', {d['kind'] for d in payload['differences']})


if __name__ == '__main__':
    unittest.main(verbosity=2)
