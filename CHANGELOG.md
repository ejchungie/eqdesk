# Changelog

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
