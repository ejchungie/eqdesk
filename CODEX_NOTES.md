# Codex working notes

Reviewed `CODEMAP.md` and `README.md` on 2026-12-06. No `CODEMAP_FILES.md` is present.

- Purpose: generic Mongo-backed desk infrastructure; consuming applications interpret research and provide portfolio targets.
- Flow: consumer strategy + providers → `Book` → allocations/portfolio → `PaperBook`/ledger; checks gate whether results can be trusted.
- Database boundary: only `database/mongodb.py` should speak to MongoDB. Feeds are injected; `eqdesk` itself does not download market data.
- Change hotspots: `strategy/constituents.py`, `book/book.py`, `brokers/paper_book.py`, `pipeline/price_updater.py`, and `checks/`.
- Known limits: only volume-ranked universes are implemented; Japan costs are placeholders; stored dates mix ISO text and datetimes, so use plain-day helpers.
- Verification: `pytest` from the repo root needs no MongoDB for the current tests.
