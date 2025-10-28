# Spitogatos Rentals Demo

This is a small demo web app that fetches rental listings (demo mode) and groups similar listings (to identify duplicate/similar listings from different agents) and highlights price differences.

Important notes
- This project includes a `demo` mode with sample data so you can try the grouping and web UI immediately.
- Live scraping of `spitogatos.gr` requires inspecting their HTML and obeying robots.txt and terms of service. The scraper has a `live` placeholder that shows where selectors need to be tuned; use a headless browser (Playwright) if the site requires JS rendering.

What's included
- `app.py` — Flask web UI and endpoints.
- `scraper.py` — `fetch_listings(location, live=False)`; returns sample data when `live=False`.
- `utils.py` — grouping/deduplication algorithm using fuzzy matching.
- `requirements.txt` — Python dependencies.
- `.gitignore` — ignores venv and __pycache__.

Quick start (macOS, zsh)

1. Create and activate a virtualenv

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Run the app

```bash
python app.py
```

3. Open http://127.0.0.1:5000 in your browser. Enter a location and select `demo` mode to see sample grouped results.

Next steps to enable live scraping
- Inspect `https://www.spitogatos.gr` search results for the correct query parameters and HTML structure.
- Update the selectors in `scraper.py` or switch to Playwright if content is loaded dynamically.
- Respect `robots.txt` and the website's terms of service.

If you want, I can attempt wiring the live scraping next (I will inspect the site's HTML structure and implement selectors or add Playwright). Tell me whether you want me to proceed with live scraping now.