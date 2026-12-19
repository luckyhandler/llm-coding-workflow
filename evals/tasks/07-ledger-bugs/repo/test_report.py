import unittest

from ledger.report import monthly_report

EXPORT = """timestamp,id,amount,account
2026-03-02T09:15:00+01:00,t1,-45.20,groceries
2026-03-15T12:00:00+01:00,t2,3200.00,salary
2026-03-20T08:00:00Z,t3,-3.50,coffee
2026-03-20T08:00:00Z,t4,-3.50,coffee
2026-03-15T12:00:00+01:00,t2,3200.00,salary
2026-03-31T23:30:00-02:00,t5,-12.80,groceries
2026-04-01T08:00:00+02:00,t6,-950.00,"Rent, flat 2"
"""

EXPECTED = [
    ("2026-03", "coffee", -700),
    ("2026-03", "groceries", -4520),
    ("2026-03", "salary", 320000),
    ("2026-04", "Rent, flat 2", -95000),
    ("2026-04", "groceries", -1280),
]


class MonthlyReportTest(unittest.TestCase):
    def test_report(self):
        self.assertEqual(monthly_report(EXPORT), EXPECTED)

    def test_report_is_repeatable(self):
        self.assertEqual(monthly_report(EXPORT), monthly_report(EXPORT))

    def test_export_without_trailing_newline(self):
        self.assertEqual(monthly_report(EXPORT.rstrip("\n")), EXPECTED)


if __name__ == "__main__":
    unittest.main()
