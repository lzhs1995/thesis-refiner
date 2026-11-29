"""CLI acceptance tests: all inputs are copies of the invented fixture."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from lxml import html

PACKAGE = Path(__file__).resolve().parents[1]
SCRIPT = PACKAGE / "verify_nbs_census.py"


class CLITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="nbs-fixture-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        shutil.copytree(PACKAGE / "fixtures" / "synthetic", self.source)
        self.output = self.root / "result.json"

    def run_cli(self, code=0, error=None, output=None, region="合成地区", optimized=False):
        argv = [sys.executable, "-B"] + (["-O"] if optimized else [])
        argv += [str(SCRIPT), "--source-dir", str(self.source), "--region", region,
                 "--output", str(output or self.output)]
        result = subprocess.run(argv, text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        if error:
            self.assertIn(error, result.stderr)
        if code and output is None:
            self.assertFalse(self.output.exists(), "Rejected input produced a result")
        return result

    def receipt_change(self, key="t0101", **changes):
        path = self.source / (key + ".json")
        receipt = json.loads(path.read_text(encoding="utf-8"))
        receipt.update(changes)
        path.write_text(json.dumps(receipt), encoding="utf-8")

    def html_change(self, mutate, key="t0101"):
        path = self.source / (key + ".htm")
        doc = html.fromstring(path.read_bytes().decode("gb18030"))
        mutate(doc)
        raw = html.tostring(doc, encoding="gb18030")
        path.write_bytes(raw)
        self.receipt_change(key, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())

    def test_correct_values_and_source_unchanged(self):
        before = {p.name: p.read_bytes() for p in self.source.iterdir()}
        self.run_cli()
        result = json.loads(self.output.read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "VERIFIED_SYNTHETIC_FIXTURE")
        self.assertEqual(result["derived_urban"], 500)
        self.assertEqual(result["observations"]["全部"]["population"], 1000)
        self.assertEqual(result["observations"]["全部"]["male"], 520)
        self.assertEqual(result["observations"]["全部"]["female"], 480)
        self.assertEqual(result["observations"]["全部"]["html_row"], 7)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.source.iterdir()})

    def test_changed_sha(self):
        self.receipt_change(sha256="0" * 64)
        self.run_cli(2, "RECEIPT_SHA256")

    def test_changed_bytes(self):
        self.receipt_change(bytes=1)
        self.run_cli(2, "RECEIPT_BYTES")

    def test_bad_http(self):
        self.receipt_change(status=404)
        self.run_cli(2, "RECEIPT_HTTP")

    def test_wrong_header(self):
        self.html_change(lambda d: setattr(d.xpath("//tr")[4][2], "text", "家庭户"))
        self.run_cli(2, "HEADER")

    def test_wrong_header_span(self):
        self.html_change(lambda d: d.xpath("//tr")[2][1].set("colspan", "4"))
        self.run_cli(2, "HEADER")

    def test_wrong_title(self):
        self.html_change(lambda d: setattr(d.xpath("//tr")[0][0], "text", "表1-1 2010年人口"))
        self.run_cli(2, "TABLE_TITLE")

    def test_duplicate_region(self):
        self.html_change(lambda d: d.xpath("//table")[0].append(deepcopy(d.xpath("//tr")[-1])))
        self.run_cli(2, "REGION_UNIQUE")

    def test_missing_region(self):
        self.run_cli(2, "REGION_UNIQUE", region="不存在的地区")

    def test_noninteger_population(self):
        self.html_change(lambda d: setattr(d.xpath("//tr")[-1][4], "text", "1,000"))
        self.run_cli(2, "POPULATION_INTEGER")

    def test_sex_arithmetic(self):
        self.html_change(lambda d: setattr(d.xpath("//tr")[-1][5], "text", "521"))
        self.run_cli(2, "SEX_SUM")

    def test_urban_rural_arithmetic(self):
        def mutate(doc):
            row = doc.xpath("//tr")[-1]
            row[4].text, row[5].text = "501", "251"
        self.html_change(mutate, key="t0101c")
        self.run_cli(2, "URBAN_RURAL_SUM")

    def test_cross_table_sex_arithmetic(self):
        def mutate(doc):
            row = doc.xpath("//tr")[-1]
            row[5].text, row[6].text = "251", "249"
        self.html_change(mutate, key="t0101c")
        self.run_cli(2, "URBAN_RURAL_SUM")

    def test_wrong_year(self):
        self.receipt_change(year=2010)
        self.run_cli(2, "RECEIPT_YEAR")

    def test_wrong_year_url(self):
        self.receipt_change(final_url="https://www.stats.gov.cn/sj/pcsj/rkpc/6rp/html/t0101.htm")
        self.run_cli(2, "RECEIPT_URL_YEAR")

    def test_wrong_origin_url(self):
        self.receipt_change(url="https://example.invalid/t0101.htm")
        self.run_cli(2, "RECEIPT_URL_YEAR")

    def test_output_exists(self):
        sentinel = b"preserve this output\n"
        self.output.write_bytes(sentinel)
        self.run_cli(2, "OUTPUT_EXISTS", output=self.output)
        self.assertEqual(self.output.read_bytes(), sentinel)

    def test_output_cannot_overwrite_input(self):
        target = self.source / "t0101.htm"
        before = target.read_bytes()
        self.run_cli(2, "OUTPUT_EXISTS", output=target)
        self.assertEqual(target.read_bytes(), before)

    def test_dangling_output_symlink(self):
        self.output.symlink_to(self.root / "absent")
        self.run_cli(2, "OUTPUT_EXISTS", output=self.output)
        self.assertTrue(self.output.is_symlink())
        self.assertFalse((self.root / "absent").exists())

    def test_optimized_python_still_rejects(self):
        self.receipt_change(sha256="0" * 64)
        self.run_cli(2, "RECEIPT_SHA256", optimized=True)

    def test_mixed_fixture_flags(self):
        self.receipt_change(fixture_only=False)
        self.run_cli(2, "MIXED_FIXTURE")

    def test_duplicate_receipt_key(self):
        path = self.source / "t0101.json"
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("{", '{"status": 500,', 1), encoding="utf-8")
        self.run_cli(2, "RECEIPT_JSON")


if __name__ == "__main__":
    unittest.main()
