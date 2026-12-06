import unittest

from diagnose import build_report
from logparser import parse


class ReportTest(unittest.TestCase):
    def test_unconfirmed_entries_are_labelled_separately(self):
        def answer(question, query):
            return "查無資料", [], [(0.55, "某條目\n內容")]

        report = build_report("x.log", parse(["ERROR boom"]), answer)
        self.assertIn("可能相關（未確認，未用於上面的診斷）：某條目（0.55）", report)
        self.assertNotIn("參考知識", report)


if __name__ == "__main__":
    unittest.main()
