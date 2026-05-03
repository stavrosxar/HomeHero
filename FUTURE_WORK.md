# FUTURE_WORK.md

## Summer 2026 Resumption Checklist

### Pre-Work (First Day Back)
- [ ] Clone/pull latest from GitHub
- [ ] Set up venv and install dependencies
- [ ] Verify demo mode still works: `python3 app.py`
- [ ] Review PROJECT_SUMMARY.md and this file

### Option A: Implement Paid Proxy Integration (Estimated 3-4 hours)

#### Step 1: Choose Provider
- **Bright Data** (recommended)
  - Pros: Reliable, good support, Python SDK
  - Cons: Pricey ($50-500/mo)
  - SDK: `pip install brightdata`
  
- **Apify**
  - Pros: Actor marketplace, browser automation included
  - Cons: More complex API
  - SDK: `pip install apify-client`
  
- **Oxylabs**
  - Pros: Good for residential proxies
  - Cons: Limited Python support (REST API only)
  - SDK: HTTP-only, can use `requests`

#### Step 2: Modify `scraper.py`
Location: Lines 50-85 (proxy functions)

Replace:
```python
def get_free_proxies() -> List[str]:
    # Current implementation
    ...
```

With:
```python
PROXY_PROVIDER = "bright_data"  # or "apify" or "oxylabs"
PROXY_API_KEY = os.getenv("PROXY_API_KEY", "")

def get_premium_proxies() -> List[str]:
    """Fetch proxies from paid service."""
    if PROXY_PROVIDER == "bright_data":
        from brightdata import BrightData
        bd = BrightData(api_key=PROXY_API_KEY)
        proxies = bd.get_rotating_proxies(
            count=50,
            pool_size="medium",
            country="gr"  # Greece IP for spitogatos
        )
        return [f"http://{p}" for p in proxies]
    # Add other providers...
```

#### Step 3: Test
```bash
export PROXY_API_KEY="your-key-here"
python3 -c "from scraper import fetch_listings; print(len(fetch_listings('athina', live=True)))"
```

#### Step 4: Monitor Success
- Add logging to track blocking vs successful fetches
- Start with small test (1-2 searches) before full run

### Option B: Implement Manual URL Paste Flow (Estimated 2-3 hours)

#### Step 1: Update app.py INDEX_HTML
Add instructions above the search form:

```html
<div class="instructions">
  <h3>Live Mode Instructions</h3>
  <p>To use Live Mode:</p>
  <ol>
    <li>Visit <a href="https://www.spitogatos.gr" target="_blank">spitogatos.gr</a> in your browser</li>
    <li>Search for rentals in your desired area</li>
    <li>Copy the full URL from your browser's address bar</li>
    <li>Paste it below and select "Live Mode"</li>
    <li>Click Search</li>
  </ol>
</div>
```

#### Step 2: Update RESULT_HTML
Add success indicator:

```html
{% if live and listings %}
  <div class="success-message">
    ✓ Successfully extracted {{ listings|length }} listing(s) from the search results page
  </div>
{% elif live and not listings %}
  <div class="error-message">
    ✗ No listings found. The site may have changed its layout or the page was blocked.
    Try copy-pasting a fresh search results URL.
  </div>
{% endif %}
```

#### Step 3: Test with Manual URLs
1. Go to spitogatos.gr in browser
2. Search for "Αθήνα" rentals
3. Copy resulting URL
4. Paste in app with Live Mode + JS Rendering enabled
5. Verify listings extract

### Option C: Contact Spitogatos for API (Estimated 1-2 weeks)

#### Step 1: Research
- Check if they have a business inquiry form
- Look for tech/partnerships contact email
- Review their terms of service

#### Step 2: Craft Email
```
Subject: API Access Request for Rental Listing Aggregation

Dear Spitogatos Team,

I'm developing a rental listing comparison tool that would benefit users
by aggregating listings from multiple sources, including spitogatos.gr.

I'm interested in discussing API access or partnership opportunities.
Would someone from your team be available for a brief conversation?

Best regards,
Stavros Charakopoulos
```

#### Step 3: Once Approved
- Request API documentation
- Build integration in `scraper.py`
- Replace HTTP scraping with API calls

---

## Testing & Validation

### For Any Chosen Option

```bash
# Test 1: Verify scraping works
python3 << 'EOF'
from scraper import fetch_listings
listings = fetch_listings("athina-kentro", live=True)
print(f"Found {len(listings)} listings")
for listing in listings[:3]:
    print(f"  - {listing['title']}: €{listing['price']}")
EOF

# Test 2: Verify grouping still works
python3 << 'EOF'
from scraper import fetch_listings
from utils import group_listings
listings = fetch_listings("athina-kentro", live=True)
groups = group_listings(listings)
print(f"Grouped into {len(groups)} groups")
EOF

# Test 3: Run web app
python3 app.py
# Open http://127.0.0.1:5000 and test manually
```

---

## Known Blocking Points

### Issue: "Pardon Our Interruption" still appears
**Solution**: 
1. Check if proxy is actually being used: Add logging to `fetch_html()`
2. Verify proxy credentials are correct
3. Try different proxy pool (geographic region)
4. Increase request delays between pages

### Issue: Listings extracted but incomplete (missing photos/prices)
**Solution**:
1. Site may have changed HTML structure
2. Update selectors in `parse_listing_cards_from_search()`
3. Run HTML inspector: `print(resp.text[:5000])`
4. Adjust regex/selector patterns

### Issue: Grouping too aggressive or too lenient
**Solution**:
1. Adjust threshold in `group_listings()` call (currently 85%)
2. Test with sample data first: `sample_listings("test")`
3. Review fuzzy match scores in debug output

---

## Deployment Considerations

### When Ready to Deploy
1. Add error handling for proxy failures
2. Implement request rate limiting (don't hammer site)
3. Add logging/monitoring
4. Set up cron job for regular updates (if persistent database)
5. Add user authentication if multi-user

### Environment Variables to Set
```bash
export PROXY_API_KEY="your-key"
export PROXY_PROVIDER="bright_data"  # or "apify"
export FLASK_ENV="production"
export FLASK_DEBUG=0
```

### Docker Deployment (Optional)
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python3", "app.py"]
```

---

## Documentation Updates Needed

After implementing your chosen solution:

1. Update README.md section "Live Scraping Limitations" → "Live Scraping Now Available"
2. Add specific instructions for chosen method
3. Update requirements.txt with any new dependencies
4. Add troubleshooting section to README
5. Document any new environment variables in .env.example file

---

## Performance Optimization Ideas

Once Live Mode works, consider:

1. **Caching**: Store results for 1-6 hours
   ```python
   @cache.cached(timeout=3600)
   def fetch_listings_cached(location):
       return fetch_listings(location, live=True)
   ```

2. **Database**: SQLite for historical tracking
   ```python
   # Track price changes over time
   db.add_listing_snapshot(listing_id, price, date)
   ```

3. **Async Scraping**: Use asyncio for concurrent requests
   ```python
   async def fetch_listings_async(locations):
       tasks = [fetch_listings(loc, live=True) for loc in locations]
       return await asyncio.gather(*tasks)
   ```

4. **Batch Processing**: Process multiple searches in one run
   ```python
   locations = ["athina", "thessaloniki", "rodos"]
   for loc in locations:
       listings = fetch_listings(loc, live=True)
       # Process...
   ```

---

## Success Criteria for Resumption

- [ ] Live scraping returns > 0 listings for test search
- [ ] Grouping still identifies duplicates correctly
- [ ] Web UI displays results without errors
- [ ] All commits pushed to GitHub
- [ ] README updated with new approach

---

**Good luck! You've built something solid here. Come back fresh in summer.** 🏖️
