"""
Simple Flask app to query listings and show grouped results.

- GET / : form
- POST /search : run fetch_listings(location, live) and group results
"""
from flask import Flask, request, render_template_string
from scraper import fetch_listings
from utils import group_listings

app = Flask(__name__)

INDEX_HTML = """
<!doctype html>
<title>Search Listings</title>
<h1>Search Rental Listings</h1>
<form action="/search" method="post">
  <p>
    <label>Location: <input type="text" name="location" required></label>
  </p>
  <p>
    <label>Mode: 
      <select name="mode">
        <option value="demo">Demo (sample data)</option>
        <option value="live">Live (scrape real data)</option>
      </select>
    </label>
  </p>
  <p style="max-width:720px; color:#555; font-size:0.95em;">
    Tip: For the most reliable results in Live mode, paste a full Spitogatos results URL (e.g. a listings page for a specific area). Example:<br>
    <code>https://www.spitogatos.gr/enoikiaseis-katoikies/athina-kentro</code>
  </p>
  <p>
    <label>
      <input type="checkbox" name="render_js"> Use JS rendering (Playwright)
    </label>
  </p>
  <p>
    <button type="submit">Search</button>
  </p>
</form>
"""

RESULT_HTML = """
<!doctype html>
<title>Results</title>
<h1>Results for {{location}} (mode={{mode}})</h1>
{% if render_js %}
  <p style="color:#2a6;">JS rendering enabled</p>
{% endif %}
{% if mode == 'demo' %}
  <p style="color:#a65;">
    Demo mode: links are illustrative and may not exist. Switch to Live mode and paste a real Spitogatos results URL for clickable listings.
  </p>
{% else %}
  {% if total == 0 %}
    <p style="color:#a65;">No live listings found on the provided page. Try pasting a full Spitogatos results URL for your target area.</p>
  {% endif %}
{% endif %}
<p>Found {{total}} listings grouped into {{groups|length}} groups.</p>
{% for g in groups %}
  <div style="border:1px solid #ccc; padding:8px; margin:8px; display:flex; align-items:flex-start;">
    <div style="margin-right:16px;">
      {% set photo = g.representative.photo if g.representative.photo else 'https://via.placeholder.com/120x90?text=No+Photo' %}
      <img src="{{ photo }}" alt="photo" style="width:120px; height:90px; object-fit:cover; border:1px solid #aaa;" loading="lazy" />
    </div>
    <div>
      <strong>Representative:</strong> {{ g.representative.title }} — {{ g.representative.address }}<br>
      <strong>Price range:</strong> {{ g.min_price }} — {{ g.max_price }} (diff {{ g.price_diff }})<br>
      <strong>Average price:</strong> {{ g.avg_price }}<br>
      <strong>Agent price breakdown:</strong>
      <ul>
        {% for agent, prices in g.agent_prices.items() %}
          <li>{{ agent }}: {{ prices | join(', ') }} {% if prices | length > 1 %}(min: {{ prices | min }}, max: {{ prices | max }}, diff: {{ (prices | max) - (prices | min) }}){% endif %}</li>
        {% endfor %}
      </ul>
      {% if g.price_diff > 0 %}
        <span style="color:#c00; font-weight:bold;">Price difference: {{ g.price_diff }} ({{ ((g.price_diff / g.avg_price) * 100) | round(1) }}%)</span><br>
      {% endif %}
      <em>Members:</em>
      <ul>
        {% for m in g.members %}
          {% if mode == 'live' %}
            <li>{{ m.agent }}: {{ m.price }} — <a href="{{ m.url }}" target="_blank" rel="noopener">link</a></li>
          {% else %}
            <li>{{ m.agent }}: {{ m.price }} — <span style="opacity:.7">(demo)</span></li>
          {% endif %}
        {% endfor %}
      </ul>
    </div>
  </div>
{% endfor %}
<p><a href="/">Back</a></p>
"""



@app.route("/", methods=["GET"])
def index():
    return render_template_string(INDEX_HTML)


@app.route("/search", methods=["POST"])
def search():
  location = request.form.get("location", "")
  mode = request.form.get("mode", "demo")
  live = mode == "live"
  render_js = bool(request.form.get("render_js"))
  listings = fetch_listings(location, live=live, render_js=render_js)
  
  # Debug: log first 3 listings to see what data we're getting
  if listings:
    print(f"\n=== DEBUG: First 3 listings ===")
    for i, lst in enumerate(listings[:3]):
      print(f"Listing {i+1}:")
      print(f"  Title: {lst.get('title', 'N/A')[:100]}")
      print(f"  Address: {lst.get('address', 'N/A')[:100]}")
      print(f"  Price: {lst.get('price', 'N/A')}")
      print(f"  Agent: {lst.get('agent', 'N/A')[:50]}")
      print(f"  URL: {lst.get('url', 'N/A')}")
    print("================================\n")
  
  if live and not listings:
    # Render an empty-results page with guidance for live mode
    groups = []
    return render_template_string(
      RESULT_HTML,
      location=location,
      mode=mode,
      render_js=render_js,
      groups=groups,
      total=0,
    )
  # Add photo field to each listing (demo: use a placeholder, live: try to extract from listing)
  for l in listings:
    if "photo" not in l:
      # Try to guess photo URL from known keys (demo: none, live: add if present)
      l["photo"] = l.get("photo") or l.get("image") or "https://via.placeholder.com/120x90?text=No+Photo"
  groups = group_listings(listings)
  # propagate photo to representative for UI
  for g in groups:
    if "photo" not in g["representative"]:
      g["representative"]["photo"] = g["representative"].get("photo") or "https://via.placeholder.com/120x90?text=No+Photo"
  return render_template_string(RESULT_HTML, location=location, mode=mode, render_js=render_js, groups=groups, total=len(listings))


if __name__ == "__main__":
    app.run(debug=True)
