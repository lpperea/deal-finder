# deal-finder

Read README.md first: it has the layout and how to add or pause a search.

- To add a search, only create `searches/<id>.json`, then run `python scripts/publish.py --sync`.
  The page and script are generic: don't add product-specific code to them.
- Text the page shows (title, headline, subtitle, labels) is in Spanish.
- Never edit `data/` by hand; use `scripts/publish.py`.
- The repo is public. No tokens, chat ids or personal details here.
- The Claude desktop scheduled task `telegram-laptop-deals` runs every active search each morning.
