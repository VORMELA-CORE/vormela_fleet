# Contributing

Thank you for helping. Open an issue first for anything bigger than a small fix, so the work is not wasted.

1. Branch from `version-16`; never push to it directly. Name the branch `fix-...` or `feat-...`.
2. `cd apps/vormela_fleet && pre-commit install`: Ruff, Prettier and ESLint run on each commit.
3. Run the tests on a disposable site, never one with real data ([how](docs/qa/LOCAL_TESTING.md)):
   `bench --site <test site> run-tests --app vormela_fleet`.
4. Use conventional commits: `feat:`, `fix:`, `test:`, `docs:`, `chore:`.
5. Open a pull request. CI must pass.

Standard Frappe and ERPNext first: a new DocType or field needs an entry in
[STANDARD_VS_CUSTOM_REGISTER.md](docs/architecture/STANDARD_VS_CUSTOM_REGISTER.md). Rental allocation is written only in
`availability.py` (see [ADR-0002](docs/architecture/decisions/ADR-0002-allocation-ledger.md)).

Code is short and readable, with comments only where the reason is not obvious.
