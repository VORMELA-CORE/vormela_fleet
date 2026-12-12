# 11. Administrators' guide

## Upgrade guidance

Needs a System Manager with server access. Supported versions: Frappe and ERPNext 16.61 or newer, MariaDB.

1. Take a backup: `bench --site <site> backup --with-files`.
2. Read the release notes for the new version.
3. Pull the app: `git -C apps/vormela_fleet pull --ff-only`.
4. `bench --site <site> migrate`. Schema and data changes are idempotent patches; running them twice is safe.
5. Restart (`bench restart`, or your process manager).
6. Check one contract, one report and the home page.

Always give `--site`; never migrate every site of a shared bench in one go.

Upgrading changes no record by itself, except adding what a release lists (for example the Month unit in 0.0.1). The
example data is not touched.

## Customization guidance

Prefer the standard tools before any code:

- **Customize Form** to add a field to a Vormela document, **Print Format Builder** to copy and change a print format,
  **Workflow**, **Notification** and **Custom Report** as in ERPNext. Add rather than remove fields; do not edit
  Vormela's own print formats (a copy survives upgrades).
- Use **Charge Item** in Fleet Settings to choose how extras are invoiced.
- Changes to rules, prices or availability need code and must go through a custom app that hooks into
  Vormela Fleet. Never edit `apps/frappe`, `apps/erpnext` or this app on a live site.
- Only `availability.py` writes allocations. Do not add rows to **Fleet Allocation** by hand or script.
