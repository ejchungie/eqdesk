# eqdesk: notes for coding agents

Public package (MIT), built on factorframe. Start with [README.md](README.md) (what it does, quickstart,
MongoDB layout) and [CODEMAP.md](CODEMAP.md) (every file, where to change what).

## Rules
- **Branches:** `main` (releases), `ai_dev` (agents), `dev` (maintainer). Agents commit only on `ai_dev`;
  merges into `main` use `git merge --no-ff` and happen only on the maintainer's OK.
- **Docs move with code:** a commit that adds, moves, renames or splits a file updates CODEMAP.md; a
  change to a public class or function updates its docstring and, if users see it, the README.
- **Order of changes:** a change that needs factorframe lands there first and is released; then this
  repo raises its `factorframe` requirement.
- **Keep it small:** plain functions and dataclasses over deep class trees; files under 300 lines. Only
  `database/mongodb.py` talks to MongoDB; no network access in the package (data feeds are passed in).
- **Releases:** SemVer tags `vX.Y.Z` with a CHANGELOG entry; a tag on `main` publishes to PyPI
  (`.github/workflows/publish.yml`).
- **Before every commit:** `pytest` passes and the pre-commit checks pass (gitleaks, nbstripout, and
  the maintainer's local content check). Examples use made-up names only (e.g. `demo_TEST`).
- Never commit data files, `.env` files or credentials.

## Facts
- Python 3.13+, Poetry build (`pyproject.toml`), source in `src/eqdesk`.
- Tests: `pytest` from the repo root, about 3 s, fakes instead of MongoDB.
