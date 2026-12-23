# deal-finder

Daily searches for good prices in Spanish stores, on one static page:
https://lpperea.github.io/deal-finder/

Each search (laptops, a monitor, a backpack...) is one file. A daily scheduled
task runs every active search and publishes what it finds.

- `searches/<id>.json`: what to look for. The only file to write for a new search.
- `data/<id>.json`: that search's results, day by day. Written by the script.
- `data/index.json`: the list of searches for the page. Written by the script.
- `index.html`: the page. No build step; GitHub Pages serves `main`.
- `scripts/publish.py`: checks results against the search, then commits and pushes.

## Add a search

Create `searches/<id>.json` (lowercase letters, digits and dashes; the id is also
the link: `/#<id>`):

```json
{
  "title": "Mochilas",
  "headline": "Mochilas por 80 € o menos",
  "subtitle": "20 litros o más, con hueco para portátil.",
  "active": true,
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
  text field that must always be there.

Then run `python scripts/publish.py --sync` to put it on the page.

## Pause a search

Set `"active": false` and run `--sync`. Its results stay on the page.

Everything in this repo is public, including the search files.
