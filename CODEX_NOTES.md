# Codex working notes

Reviewed `CODEMAP.md` and `README.md` on 2026-12-06. No `CODEMAP_FILES.md` is present.

- Purpose: the Mongo-backed desk layer on top of pure `factorframe`; it turns strategies and feeds into persistent books and paper trading.
- Flow: strategy + providers → `Book` → normalized data/allocations/portfolio → `PaperBook`/ledger; checks gate whether results can be trusted.
- Database boundary: only `database/mongodb.py` should speak to MongoDB. Feeds are injected; `eqdesk` itself does not download market data.
- Change hotspots: `strategy/constituents.py`, `book/book.py`, `brokers/paper_book.py`, `pipeline/price_updater.py`, and `checks/`.
- Known limits: only volume-ranked universes are implemented; Japan costs are placeholders; stored dates mix ISO text and datetimes, so use plain-day helpers.
- Verification: `pytest` from the repo root needs no MongoDB for the current tests.
