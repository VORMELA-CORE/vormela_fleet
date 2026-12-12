# Publishing the documentation

**Status: published** at <https://arc.vormelacore.com/fleet> since 2026-12-11, as the "Vormela Fleet" space of a
Frappe Wiki site (`arc.vormelacore.com`, wiki 3.7) on the Vormela Core production bench.

The space is git-synced: it imports every Markdown file and picture under `docs/user/` (`README.md` is the landing
content, the numbered chapters are the pages, a chapter's first heading is its title). Guests may read; only wiki
managers may edit, and edits belong in this repository, not in the wiki.

To update the site after a change to `docs/user/`:

1. Regenerate the pictures if the interface changed (`docs/user/capture_screenshots.py`).
2. Re-sync the space. While this repository is private the wiki cannot read it from GitHub, so sync from a copy of
   the folder on the server, in `bench --site arc.vormelacore.com console`:

   ```python
   from wiki.wiki.git_sync import LocalFolder, sync_space
   space = frappe.db.get_value("Wiki Space", {"route": "fleet"})
   sync_space(space, folder=LocalFolder("/path/to/docs/user", docs_subdir="docs/user"))
   ```

   Once the public repository exists, `sync_space(space)` reads it directly.

Keep `docs/user/` self-contained: the wiki imports only that folder, so a link to another part of the repository
does not work there.
