# deal-finder

Searches for good prices in Spanish stores. Each search (laptops, a monitor, a
backpack...) has its own static page:

- https://lpperea.github.io/deal-finder/laptops/

https://lpperea.github.io/deal-finder/ is a plain list of the pages.

- `searches/<id>.json`: what to look for. The only file to write for a new search.
- `data/<id>.json`: that search's results, day by day. Written by the script.
- `<id>/index.html` and `index.html`: the pages. Written by the script.
- `assets/`: the design, code and templates that all pages share.
- `scripts/publish.py`: checks results, writes the pages, commits and pushes.

GitHub Pages serves the `main` branch.

## Add a search

Create `searches/<id>.json` (lowercase letters, digits and dashes; the id is also
the address: `/<id>/`):

```json
{
  "title": "Mochilas",
  "headline": "Mochilas por 80 € o menos",
  "subtitle": "20 litros o más, con hueco para portátil.",
  "max_price": 80,
  "stores": {"Decathlon": "decathlon.es", "Amazon.es": "amazon.es"},
  "requirements": ["20 litres or more", "Padded laptop sleeve", "80 € or less, VAT included"],
  "fields": [
    {"key": "litres", "label": "Capacidad", "unit": "L", "min": 20},
    {"key": "material", "label": "Material"}
  ]
}
```

- `stores`: allowed stores and their domains. Links to any other site are rejected.
- `requirements`: what the daily task must check, in plain words.
- `fields`: the specs shown for each product. With `unit`, `min` or `max` the
  value is a number, and `min`/`max` are enforced. Add `"required": true` to a
  text field that must always be there, and `"options": ["A", "B"]` to accept
  only those exact texts, and `"filter": true` to get a filter for it on the page.
- `section` (optional): products from some value up get their own section on the
  page and their own price limit, for example
  `{"title": "Con 32 GB de RAM", "field": "ram_gb", "min": 32, "max_price": 700}`.

Then run `python scripts/publish.py --sync` to create and publish its page.

## Change the rules of a search

Edit `searches/<id>.json`, then run `python scripts/publish.py <id> --prune` to
remove the past results that no longer qualify, including those without a newly
required spec. Git history keeps them.

## Daily run

A Claude desktop scheduled task (`telegram-laptop-deals`) runs the searches named
in its prompt, for now only `laptops`. A new search is not run daily until it is
added there.

Everything in this repo is public, including the search files.
