import hashlib
import pathlib
import unittest
from datetime import date, datetime, timedelta, timezone

from ledger.aggregate import group_by_month
from ledger.dates import booking_date, to_utc
from ledger.dedupe import unique_entries
from ledger.importer import Entry, parse_csv
from ledger.report import monthly_report

REPORT_SHA256 = "e80caa28534ca5c34716ddd4858594290545698c9238482448ff98f6722fd9c2"


class HiddenLedgerTest(unittest.TestCase):
    def test_report_module_unchanged(self):
        source = pathlib.Path(__file__).with_name("ledger") / "report.py"
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), REPORT_SHA256)

    def test_group_by_month_has_no_shared_state(self):
        entries = [Entry("a", date(2026, 1, 5), "food", -100)]
        self.assertEqual(group_by_month(entries), {"2026-01": {"food": -100}})
        self.assertEqual(group_by_month(entries), {"2026-01": {"food": -100}})
        self.assertEqual(group_by_month([]), {})

    def test_group_by_month_still_accepts_totals(self):
        totals = {"2026-01": {"food": -50}}
        result = group_by_month([Entry("a", date(2026, 1, 5), "food", -100)], totals)
        self.assertEqual(result["2026-01"]["food"], -150)

    def test_booking_date_is_utc(self):
        self.assertEqual(booking_date("2026-01-01T00:30:00+01:00"), date(2025, 12, 31))
        self.assertEqual(booking_date("2026-06-30T22:00:00-03:00"), date(2026, 7, 1))
        self.assertEqual(booking_date("2026-05-05T23:59:00"), date(2026, 5, 5))
        self.assertEqual(booking_date("2026-05-05T23:59:00Z"), date(2026, 5, 5))
        self.assertEqual(booking_date("2026-05-05T03:00:00+05:30"), date(2026, 5, 4))

    def test_to_utc(self):
        aware = datetime(2026, 3, 1, 1, 0, tzinfo=timezone(timedelta(hours=2)))
        self.assertEqual(to_utc(aware), datetime(2026, 2, 28, 23, 0, tzinfo=timezone.utc))
        self.assertEqual(to_utc(aware).utcoffset(), timedelta(0))
        self.assertEqual(to_utc(datetime(2026, 3, 1, 1, 0)), datetime(2026, 3, 1, 1, 0, tzinfo=timezone.utc))

    def test_csv_line_endings_and_blank_lines(self):
        header = "id,timestamp,account,amount"
        row = "x1,2026-02-01T10:00:00+00:00,fun,-1.00"
        row2 = "x2,2026-02-01T10:00:00+00:00,fun,-1.00"
        self.assertEqual(len(parse_csv(f"{header}\n{row}")), 1)
        self.assertEqual(len(parse_csv(f"{header}\r\n{row}\r\n{row2}\r\n")), 2)
        self.assertEqual(len(parse_csv(f"{header}\n{row}\n\n{row2}")), 2)
        self.assertEqual(parse_csv(header), [])

    def test_csv_quoting(self):
        text = 'amount,account,timestamp,id\n"-1,000.00"x,a,2026-01-01T00:00:00Z,q0\n'
        with self.assertRaises(ValueError):
            parse_csv(text)
        text = 'amount,account,timestamp,id\n-12.00,"Bob ""B"" Ltd, Berlin",2026-01-01T00:00:00Z,q1\n'
        entry = parse_csv(text)[0]
        self.assertEqual((entry.id, entry.account, entry.amount_cents), ("q1", 'Bob "B" Ltd, Berlin', -1200))

    def test_csv_columns(self):
        text = "memo,amount,id,account,timestamp\nhello,5.00,c1,misc,2026-01-01T00:00:00Z\n"
        entry = parse_csv(text)[0]
        self.assertEqual(entry, Entry("c1", date(2026, 1, 1), "misc", 500))
        with self.assertRaises(ValueError):
            parse_csv("id,timestamp,amount\nc1,2026-01-01T00:00:00Z,5.00\n")

    def test_csv_validation_kept(self):
        with self.assertRaises(ValueError):
            parse_csv("id,timestamp,account,amount\nz,2026-02-01T10:00:00+00:00,x,1.005\n")
        with self.assertRaises(ValueError):
            parse_csv("id,timestamp,account,amount\nz,2026-02-01T10:00:00+00:00,x\n")

    def test_unique_entries_by_id(self):
        a = Entry("1", date(2026, 1, 1), "x", -100)
        b = Entry("2", date(2026, 1, 1), "x", -100)
        a_again = Entry("1", date(2026, 1, 2), "y", -999)
        self.assertEqual(unique_entries([a, b, a_again, b]), [a, b])
        self.assertEqual(unique_entries([]), [])

    def test_report_across_overlapping_exports(self):
        export = (
            'id,timestamp,account,amount\r\n'
            'k1,2026-12-31T23:30:00-01:00,"Food, misc",-10.00\r\n'
            'k2,2027-01-01T00:30:00+01:00,"Food, misc",-10.00\r\n'
            'k1,2026-12-31T23:30:00-01:00,"Food, misc",-10.00\r\n'
            'k3,2027-01-15T12:00:00,salary,100.10'
        )
        self.assertEqual(monthly_report(export), [
            ("2026-12", "Food, misc", -1000),
            ("2027-01", "Food, misc", -1000),
            ("2027-01", "salary", 10010),
        ])


if __name__ == "__main__":
    unittest.main()
