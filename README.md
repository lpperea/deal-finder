# laptop-deals

A static page with laptops at 400 € or less in Spanish stores:
https://lpperea.github.io/laptop-deals/

- `index.html`: the page. It reads `data/deals.json`; there is no build step.
- `data/deals.json`: every search, with each laptop's details and product link.
- `scripts/publish.py`: checks one day's results, adds them to the data file, commits and pushes.

A daily scheduled task does the search and runs `scripts/publish.py --file day.json`.
GitHub Pages serves the `main` branch.

To view it locally: `python -m http.server 8123`, then open http://localhost:8123.
