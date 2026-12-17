"""Test planındaki (docs/03_test_plani.md) otomatik senaryolar. Çalıştırma: python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from data.generate_tickets import CATEGORIES, generate  # noqa: E402
from src import automation, classifier, pipeline  # noqa: E402
from src.llm_triage import SCHEMA  # noqa: E402

SMALL = pd.DataFrame(generate(n=1500, seed=1))


class TestData(unittest.TestCase):
    def test_tc01_reproducible(self):
        self.assertEqual(generate(n=200, seed=5), generate(n=200, seed=5))

    def test_tc02_required_fields_and_priorities(self):
        self.assertFalse(SMALL.isna().any().any())
        self.assertTrue(set(SMALL["oncelik"]) <= {"P1", "P2", "P3", "P4"})
        self.assertTrue(set(SMALL["kategori"]) <= set(CATEGORIES))

    def test_tc03_closed_after_opened(self):
        self.assertTrue((pd.to_datetime(SMALL["kapanis_zamani"]) >= pd.to_datetime(SMALL["acilis_zamani"])).all())


class TestSQL(unittest.TestCase):
    def test_tc04_tc05_queries_run(self):
        queries = pipeline.load_queries()
        self.assertGreaterEqual(len(queries), 5)
        con = pipeline.to_sqlite(SMALL)
        for name, sql in queries.items():
            with self.subTest(sorgu=name):
                self.assertGreater(len(pd.read_sql_query(sql, con)), 0)
        kpi = pd.read_sql_query(queries["genel_kpi"], con)
        self.assertEqual(int(kpi.loc[0, "toplam_kayit"]), len(SMALL))


class TestAutomation(unittest.TestCase):
    def test_tc06_score_range(self):
        t = automation.score(SMALL, months_covered=10)
        self.assertTrue(t["otomasyon_puani"].between(0, 100).all())

    def test_tc07_zero_coverage_zero_saving(self):
        original = dict(automation.SOLUTIONS)
        try:
            automation.SOLUTIONS["Donanım Arızası"] = (0.0, "-")
            t = automation.score(SMALL, months_covered=10)
            self.assertEqual(t.loc["Donanım Arızası", "yillik_tasarruf_saat"], 0)
        finally:
            automation.SOLUTIONS.clear()
            automation.SOLUTIONS.update(original)


class TestModel(unittest.TestCase):
    def test_tc08_model_beats_manual(self):
        ev = classifier.train_and_evaluate(pd.DataFrame(generate(n=4000, seed=3)))
        self.assertGreaterEqual(ev.accuracy, 0.90)
        self.assertGreater(ev.accuracy, ev.manual_accuracy)


class TestEndToEnd(unittest.TestCase):
    def test_tc09_tc10_outputs(self):
        pipeline.run()
        for f in ["ITSM_Otomasyon_Analizi.xlsx", "dashboard.html", "ozet.json"]:
            p = ROOT / "outputs" / f
            self.assertTrue(p.exists() and p.stat().st_size > 0, f)
        from openpyxl import load_workbook
        ws = load_workbook(ROOT / "outputs" / "ITSM_Otomasyon_Analizi.xlsx")["Otomasyon Fırsatları"]
        self.assertTrue(str(ws["F2"].value).startswith("="))


class TestLLMSchema(unittest.TestCase):
    def test_tc11_schema_strict(self):
        self.assertEqual(set(SCHEMA["required"]), set(SCHEMA["properties"]))
        self.assertFalse(SCHEMA["additionalProperties"])


if __name__ == "__main__":
    unittest.main()
