# Changelog

## 0.3.0 (unreleased)

- Removed FactorFrame and factor-strategy ownership from eqdesk.
- Added the generic `BookStrategy` contract; factor-aware books and strategy interpretation now belong to the consuming application.
- Moved factor-aware book behavior and tests into the consuming application.
- Removed research-specific input, statement, and year-gap checks from eqdesk.
- Universal checks now live in allocation, price, ledger, and execution registries.

## 0.1.3 (2026-12-04)

- `checks/year_gaps.py`: `year_gaps(rows, source)` lists tickers with a year of no data between their first and
  last year (late starts and early stops aren't gaps); `factor_rows` keeps rows with a factor value; `YearGapError`.
- `Book.check_year_gaps(factors)`: the final check before a load is saved; raises `YearGapError` on any price or
  factor year gap. Cleaning gap tickers out is left to the caller.

## 0.1.3 (2026-12-04)

- `checks/year_gaps.py`: `year_gaps(rows, source)` lists tickers with a year of no data between their first and
  last year (late starts and early stops aren't gaps); `factor_rows` keeps rows with a factor value; `YearGapError`.
- `Book.check_year_gaps(factors)`: the final check before a load is saved; raises `YearGapError` on any price or
  factor year gap. Cleaning gap tickers out is left to the caller.

## 0.1.2 (2026-12-03)

- Works with factorframe 0.2 (seven optional statement columns in `FinancialsDataSchema`):
  `factorframe>=0.1.1,<0.3`. No code changes.

## 0.1.1 (2026-12-03)

- Docs: README user guide with a runnable quickstart and the MongoDB layout, CODEMAP.md, CLAUDE.md
  for coding agents, and docstrings on every module and public class. No code changes.
- Packaging: PyPI metadata (authors, links, classifiers) and a publish workflow (tag on main → PyPI by trusted publishing).
- Depends on factorframe from PyPI (`factorframe>=0.1.1,<0.2`) instead of a git URL.

## 0.1.0 (2026-12-03)

- First release: strategies, Book, providers, MongoDb wrapper, paper broker and ledger, price updater,
  book checks.
