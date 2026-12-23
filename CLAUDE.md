# deal-finder

Read README.md first: it has the layout and how to add a search.

- To add a search, only create `searches/<id>.json`, then run `python scripts/publish.py --sync`.
  That creates its own page at `/<id>/`. The assets and script are generic: don't add product-specific code to them.
- Text the page shows (title, headline, subtitle, labels) is in Spanish.
- Never edit `data/`, `index.html` or `<id>/index.html` by hand; use `scripts/publish.py`.
- The repo is public. No tokens, chat ids or personal details here.
- The daily scheduled task `telegram-laptop-deals` runs only the searches named in its prompt.
  Adding a page does not change it: change the daily run only when the user asks.
