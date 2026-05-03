# Spitogatos Rentals Demo

This is a small demo web app that fetches rental listings (demo mode) and groups similar listings (to identify duplicate/similar listings from different agents) and highlights price differences.

## Important Notes

- **Demo Mode**: This project includes a `demo` mode with sample data so you can try the grouping and web UI immediately without scraping.
- **Live Scraping Status**: Live scraping of `spitogatos.gr` is **blocked by the site's bot detection**. See [Live Scraping Limitations](#live-scraping-limitations) below.

## What's Included

- `app.py` — Flask web UI and endpoints.
- `scraper.py` — `fetch_listings(location, live=False, render_js=False)`; returns sample data when `live=False`.
- `utils.py` — grouping/deduplication algorithm using fuzzy matching.
- `requirements.txt` — Python dependencies.
- `.gitignore` — ignores venv, __pycache__, Playwright cache, etc.


## Quick Start (macOS/Linux, bash/zsh)

### 1. Create and activate a virtualenv

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Run the app

```bash
python3 app.py
```

### 3. Try the demo

Open http://127.0.0.1:5000 in your browser:
- Enter a location (e.g., "Athens", "Athina", or "Kallithea")
- Select **Demo Mode** (enabled by default)
- Click **Search**

You'll see grouped rental listings with price comparisons.

## Grouping Algorithm

The app uses a **union-find clustering** approach with **fuzzy matching** to group similar listings:

1. **Normalize text**: Remove punctuation, convert to lowercase, preserve units (m²)
2. **Pairwise comparison**: Compare each listing's title and address using token-set fuzzy matching
3. **Multi-factor matching**: Only group if:
   - Combined similarity score ≥ 90% **AND**
   - Either title score ≥ 85% **OR** address score ≥ 85%
4. **Price-aware**: Won't group listings with >30% price difference unless match is near-perfect (≥95% combined)
5. **Group statistics**: Shows min/max/avg price, price difference, agent breakdown

## Live Scraping Limitations

### Current Status: ❌ Blocked

The site (`spitogatos.gr`) actively detects and blocks automated requests with a "Pardon Our Interruption" page.

### What We've Tried

✅ Implemented:
- Headless browser rendering (Playwright) with stealth patches
- Custom User-Agent and browser-like headers
- Request retries with exponential backoff
- **Rotating proxies** (attempted; free proxy sources either unavailable or ineffective)
- Extended wait times and network idle detection
- Scroll actions to trigger lazy loading

❌ Still Blocked:
- Spitogatos.gr returns HTTP 200 but serves a blocking page (not IP-based blocking alone)
- Application-level bot detection is detecting request patterns, not just IP/User-Agent

### Workarounds & Alternatives

1. **Use Demo Mode** (Current):
   - Demo mode has sample rental data
   - Perfect for testing grouping and UI logic
   - No bot detection issues

2. **Manual URL Paste** (Recommended for testing):
   - Visit https://www.spitogatos.gr in your browser
   - Load a search results page (e.g., rentals in Athens)
   - Copy the URL from your browser address bar
   - In the app, enter the full URL as the location and enable **Live Mode**
   - The app will attempt to extract listings from your manually-loaded search results page

3. **Playwright + Headless Session** (For development):
   - Enable **JS Rendering** option in the UI
   - This uses Playwright but may still be blocked if bot detection is sophisticated

4. **Contact the Site**:
   - If you need regular live scraping, consider contacting spitogatos.gr to request an API or partner access
   - Some sites offer legal data access for business partners

5. **Paid Rotating Proxy Service** (Advanced):
   - Services like Bright Data, Apify, or Oxylabs offer IP rotation + browser fingerprinting
   - Requires paid subscription but significantly more reliable
   - Would require integrating their Python SDK

## Project Structure

```
HomeHero/
├── app.py              # Flask app, routes, UI templates
├── scraper.py          # Fetch & parse listings (live + demo)
├── utils.py            # Grouping algorithm (union-find + fuzzy match)
├── requirements.txt    # Python dependencies
├── .gitignore          # Git ignore patterns
└── README.md           # This file
```

## Technical Details

### Fuzzy Matching

The app uses [RapidFuzz](https://github.com/maxbachmann/RapidFuzz) for token-set matching:
- Handles minor spelling variations
- Robust to word order differences
- Threshold: 85% minimum for title/address

### Photo Extraction

Listings include photos when available:
- Tries multiple image attributes: `src`, `data-src`, `data-original`, `data-lazy`
- Handles protocol-relative URLs (`//`) and absolute paths
- Falls back to placeholder if not found

### Pagination

The scraper automatically discovers pagination via:
- `<link rel="next">` elements
- Numeric page links (`/selida-2`, etc.)
- `aria-label` attributes
- Regex pattern matching in HTML

## Legal & Terms of Service

- Respect the target site's `robots.txt`
- Obey the site's terms of service
- Use appropriate request delays to avoid overloading servers
- When in doubt, contact the site owner for permission

This project is for **educational and demonstration purposes**. Use responsibly.