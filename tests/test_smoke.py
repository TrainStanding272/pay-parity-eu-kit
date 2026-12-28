"""Deterministic smoke, isolation, LibreOffice parity, and JS tests for PayParity EU Kit."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

import openpyxl

REPO_ROOT = Path(__file__).resolve().parent.parent
BANNED = (
    "uk finance", "ukfinancetemplates", "cbam-calc-kit", "eudr-geo-kit",
    "agent-rules-kit", "docs.google.com", "drive.google.com", "antigravity_bridge",
)
ERR_TOKENS = ("#REF!", "#NAME?", "#VALUE!", "#DIV/0!", "#N/A", "#NUM!", "Err:")


class TestPayParityEuKit(unittest.TestCase):
    def test_meta_and_isolation(self) -> None:
        meta = json.loads((REPO_ROOT / "product_meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["slug"], "eu-pay-transparency-2023-970-gap-analyser-pack")
        self.assertEqual(meta["price_pence"], 2499)
        self.assertTrue(all(len(t) <= 19 for t in meta["tags"]))
        self.assertNotIn("\u2014", meta["name"])
        self.assertNotIn("\u2014", meta["custom_summary"])

        for p in REPO_ROOT.rglob("*"):
            if p.is_dir() or ".git" in p.parts or "dist" in p.parts:
                continue
            if p.name == "test_smoke.py" or p.suffix not in (".py", ".js", ".html", ".css", ".md", ".json", ".txt", ".xml", ".yml"):
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore").lower()
            for term in BANNED:
                self.assertNotIn(term, txt, f"Banned term '{term}' in {p}")

    def test_build_and_libreoffice_parity(self) -> None:
        subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "build_pack.py")], check=True)
        zp = REPO_ROOT / "dist" / "eu-pay-transparency-2023-970-gap-analyser-pack-v1.0.zip"
        self.assertTrue(zp.exists())
        with zipfile.ZipFile(zp) as zf:
            names = set(zf.namelist())
        self.assertIn("EU_Pay_Transparency_2023_970_Pack.xlsx", names)
        self.assertIn("QuickStart_PayParity_EU_Kit.pdf", names)

        if shutil.which("soffice"):
            with tempfile.TemporaryDirectory() as td:
                src = REPO_ROOT / "dist" / "EU_Pay_Transparency_2023_970_Pack.xlsx"
                subprocess.run(
                    ["soffice", "--headless", "--convert-to", "xlsx", "--outdir", td, str(src)],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                wb = openpyxl.load_workbook(Path(td) / src.name, data_only=True)
                for ws in wb.worksheets:
                    for row in ws.iter_rows(values_only=True):
                        for val in row:
                            if isinstance(val, str):
                                for tok in ERR_TOKENS:
                                    self.assertNotIn(tok, val, f"Formula error {tok} in {ws.title}: {val}")
                dash = wb["Dashboard"]
                self.assertEqual(dash["B5"].value, 16)          # 16 sample workers
                self.assertEqual(dash["B8"].value, 2)           # Engineering & Sales >=5% trigger
                self.assertIn("ACTION REQUIRED", str(dash["B9"].value))
                self.assertEqual(dash["B10"].value, 1)          # 1 open Art. 7 request

    def test_js_csv_analyser(self) -> None:
        js = f"""
        const m = require({json.dumps(str(REPO_ROOT / 'site' / 'app.js'))});
        const r = m.analysePayGap(m.parseCSV(m.SAMPLE_CSV));
        if (r.totalWorkers !== 16) process.exit(2);
        if (r.quartiles.length !== 4) process.exit(3);
        if (r.triggerCount !== 2) process.exit(4);
        console.log('JS_OK triggers=' + r.triggerCount + ' meanGap=' + r.meanBaseGap.toFixed(2));
        """
        res = subprocess.run(["node", "-e", js], check=True, capture_output=True, text=True)
        self.assertIn("JS_OK triggers=2", res.stdout)


if __name__ == "__main__":
    unittest.main()
