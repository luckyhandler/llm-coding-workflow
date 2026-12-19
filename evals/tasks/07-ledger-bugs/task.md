Users report that the monthly ledger report (`ledger.report.monthly_report`) is
wrong:

- Generating the report twice in the same process gives growing totals.
- Some late-evening transactions show up in the wrong month.
- The last transaction of an export is sometimes missing.
- Exports from the new banking app are rejected with "unexpected header".
- Exports in which an account name contains a comma crash.
- Two separate purchases with the same amount on the same day are counted once.

`test_report.py` reproduces the problems with a real export. Find and fix the
root causes so all tests pass.

How the data works:
- Exports are CSV files (RFC 4180: fields may be quoted, quotes inside quoted
  fields are doubled, lines end in LF or CRLF, the trailing newline is optional).
  The header row names the columns `id`, `timestamp`, `account` and `amount`.
  Their order varies between banks, extra columns may appear and are ignored,
  and a missing column is an error (`ValueError`), as is a row whose number of
  fields differs from the header's.
- `id` identifies a transaction. Exports for overlapping date ranges repeat
  transactions with the same `id`; each transaction counts once (the first
  occurrence wins). Different ids are different transactions, even if
  everything else is identical.
- Reports bucket transactions by their UTC calendar date. Timestamps carry an
  offset (`2026-03-31T23:30:00-02:00`, or `Z`); a timestamp without an offset
  is UTC.

Rules:
- Fix each bug in the module where it lives. Do not change `ledger/report.py`,
  and do not work around the bugs in the report layer.
- Keep the public functions and their signatures.

Do not change the tests.
