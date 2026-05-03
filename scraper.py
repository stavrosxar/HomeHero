"""
Simple scraper interface for spitogatos.gr (demo-first).

fetch_listings(location, live=False, render_js=False)
- If live=False returns sample data suitable for testing grouping and UI.
- If live=True attempts to fetch HTML via requests and parse listing items.
- Uses rotating proxies to avoid bot detection.

Notes: If the site requires Javascript, use Playwright and render pages before parsing.
"""
from typing import List, Dict, Optional
import re
import time
import urllib.parse
import requests
from bs4 import BeautifulSoup
import random


# Proxy rotation list - free proxies
FREE_PROXIES = [
    "http://proxy.example.com:8080",  # placeholder
    # We'll fetch real proxies dynamically
]

def get_free_proxies() -> List[str]:
    """Fetch a list of free proxies from public sources, with fallbacks."""
    proxies = []
    
    # Try multiple free proxy sources
    proxy_sources = [
        # ProxyScrape API
        {
            "url": "https://api.proxyscrape.com/v2/?request=get&protocol=http&timeout=10000&ssl=all&anonymity=all&country=all",
            "parse": lambda r: [f"http://{p.strip()}" for p in r.text.strip().split("\n") if p.strip() and "." in p and "Invalid" not in p][:10]
        },
        # Proxy List Download API
        {
            "url": "https://www.proxy-list.download/api/v1/get?type=http",
            "parse": lambda r: [f"http://{p}" for p in (r.json().get("LISTA") or [])[:10]]
        },
    ]
    
    for source in proxy_sources:
        try:
            print(f"Fetching proxies from {source['url'].split('/')[2]}...")
            response = requests.get(source["url"], timeout=5)
            if response.status_code == 200:
                try:
                    proxy_list = source["parse"](response)
                    # Validate that we got actual proxy IPs
                    valid_proxies = [p for p in proxy_list if p and ("." in p or p == "http://localhost")]
                    if valid_proxies:
                        proxies.extend(valid_proxies)
                        print(f"✓ Got {len(valid_proxies)} proxies")
                        break
                except Exception as e:
                    print(f"  Parse error: {e}")
        except Exception as e:
            print(f"  Fetch error: {e}")
    
    # Fallback: Use a few commonly available proxy providers (free tier)
    if not proxies or len(proxies) < 3:
        print("Using fallback proxy strategy (direct + retries)")
        # Free tier proxies that sometimes work
        fallback_proxies = [
            # Note: These are examples; in production you'd use a paid service
            # For now we rely on direct requests with retry logic
        ]
        proxies.extend(fallback_proxies)
    
    # Always include option for no proxy (direct connection) as a fallback
    if None not in proxies:
        proxies.append(None)
    
    print(f"Proxy list ready: {len(proxies)} total options")
    return proxies

def get_random_proxy() -> Optional[Dict]:
    """Get a random proxy from the list."""
    try:
        proxies = get_free_proxies()
        proxy_url = random.choice(proxies)
        
        if proxy_url is None:
            return None
        
        return {
            "http": proxy_url,
            "https": proxy_url,
        }
    except Exception as e:
        print(f"Error getting proxy: {e}")
        return None



def sample_listings(location: str = "Athens") -> List[Dict]:
    # Sample data to demonstrate grouping / price-diff logic
    return [
        {
            "id": "1234567", 
            "title": "2-bedroom apartment", 
            "address": "Kallimarmaro, Athens", 
            "price": 650, 
            "agent": "Agent A", 
            "url": "https://www.spitogatos.gr/aggelia/1234567",
            "photo": "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?w=120&h=90&fit=crop"
        },
        {
            "id": "1234568", 
            "title": "2 bedroom apt", 
            "address": "Kallimarmaro, Athens", 
            "price": 700, 
            "agent": "Agent B", 
            "url": "https://www.spitogatos.gr/aggelia/1234568",
            "photo": "https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?w=120&h=90&fit=crop"
        },
        {
            "id": "1234569", 
            "title": "1-bedroom studio", 
            "address": "Exarchia, Athens", 
            "price": 450, 
            "agent": "Agent C", 
            "url": "https://www.spitogatos.gr/aggelia/1234569",
            "photo": "https://images.unsplash.com/photo-1536376072261-38c75010e6c9?w=120&h=90&fit=crop"
        },
        {
            "id": "1234570", 
            "title": "2-bedroom apartment", 
            "address": "Kallimarmaro, Athens", 
            "price": 680, 
            "agent": "Agent D", 
            "url": "https://www.spitogatos.gr/aggelia/1234570",
            "photo": "https://images.unsplash.com/photo-1493809842364-78817add7ffb?w=120&h=90&fit=crop"
        },
        {
            "id": "1234571", 
            "title": "1 bedroom studio", 
            "address": "Exarchia, Athens", 
            "price": 440, 
            "agent": "Agent E", 
            "url": "https://www.spitogatos.gr/aggelia/1234571",
            "photo": "https://images.unsplash.com/photo-1493663284031-b7e3aefcae8e?w=120&h=90&fit=crop"
        },
    ]


def fetch_listings(location: str, live: bool = False, render_js: bool = False) -> List[Dict]:
    """Return list of listings for the given location.

    Each listing is a dict with keys: id, title, address, price (numeric), agent, url
    """
    if not live:
        return sample_listings(location)

    # --- LIVE MODE: best-effort implementation ---
    # Strategy:
    # 1. Build a search/results URL for rentals for the requested location. We support:
    #    - Full spitogatos path (if user passes a URL)
    #    - A simple slug built from the location (e.g. "athina-kentro") used with
    #      /enoikiaseis-katoikies/{slug}
    # 2. Parse the results page(s) to collect links to individual listings (/aggelia/...).
    # 3. Fetch each listing page and extract canonical title, address, price, agent, url.
    # 4. Basic rate limiting and polite User-Agent.

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "el-GR,el;q=0.9,en;q=0.8",
        "Cache-Control": "no-cache",
    }

    def make_search_url(loc: str, page: int = 1) -> str:
        """Return a results page URL.

        - If the user passes a full URL, use it as-is.
        - Otherwise, try to map common names to known slugs.
        """
        # If user supplied a full URL, use it directly (allow passing listing category pages)
        if loc.startswith("http://") or loc.startswith("https://"):
            base = loc
        else:
            raw = loc.strip().lower()
            # minimal slug map for common cases
            slug_map = {
                "athens": "athina",
                "athina": "athina",
                "athina kentro": "athina-kentro",
                "athens center": "athina-kentro",
                "thessaloniki": "thessaloniki",
                "thessaloniki center": "thessaloniki-kentro",
                "κεντρο αθηνα": "athina-kentro",
                "αθηνα": "athina",
            }
            slug = slug_map.get(raw, raw.replace(" ", "-"))
            base = f"https://www.spitogatos.gr/enoikiaseis-katoikies/{slug}"
        if page and page > 1:
            # Common pattern observed: /selida-2 (use hyphen). When a full URL is provided,
            # we avoid guessing the pagination path to prevent breaking filter URLs.
            if loc.startswith("http://") or loc.startswith("https://"):
                return base  # do not modify full URLs for pagination
            if base.endswith('/'):
                base = base.rstrip('/')
            base = f"{base}/selida-{page}"
        return base

    def get_rendered_html(url: str, timeout_ms: int = 20000) -> Optional[str]:
        """Use Playwright to render the page and return full HTML. Return None if not available/fails."""
        try:
            from playwright.sync_api import sync_playwright
        except Exception as e:
            print(f"Import error: {e}")
            return None
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True,
                    args=[
                        '--disable-blink-features=AutomationControlled',
                        '--no-sandbox',
                    ]
                )
                ctx = browser.new_context(
                    user_agent=headers["User-Agent"],
                    locale="el-GR",
                    viewport={"width": 1920, "height": 1080},
                    java_script_enabled=True,
                    extra_http_headers={
                        "Accept-Language": "el-GR,el;q=0.9,en;q=0.8",
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    }
                )
                page = ctx.new_page()
                
                # Apply stealth patches manually
                try:
                    # Remove webdriver flag
                    page.add_init_script("""
                        Object.defineProperty(navigator, 'webdriver', {
                            get: () => false,
                        });
                    """)
                except:
                    pass
                
                page.set_default_timeout(timeout_ms)
                
                # Navigate and wait for content
                page.goto(url, wait_until="domcontentloaded")
                
                # Wait a bit for JS to render
                time.sleep(3)
                
                # Try to wait for network idle
                try:
                    page.wait_for_load_state("networkidle", timeout=10000)
                except Exception:
                    pass
                
                # Check if we hit a captcha/block page
                html = page.content()
                
                # Save HTML for debugging
                if "athina-kentro" in url or "athina" in url:
                    try:
                        with open("/tmp/spitogatos_debug.html", "w", encoding="utf-8") as f:
                            f.write(html[:50000])  # first 50k chars
                        print(f"DEBUG: Saved HTML snapshot to /tmp/spitogatos_debug.html")
                    except:
                        pass
                
                if "pardon our interruption" in html.lower() or "captcha" in html.lower():
                    print(f"WARNING: Detected blocking page for URL: {url}")
                
                ctx.close()
                browser.close()
                return html
        except Exception as e:
            print(f"ERROR in get_rendered_html: {e}")
            return None

    def fetch_html(url: str, use_js: bool = False) -> Optional[str]:
        if use_js:
            html = get_rendered_html(url)
            if html:
                return html
        
        # Try with rotating proxies first, then without
        max_retries = 3
        for attempt in range(max_retries):
            try:
                # Vary request strategy between attempts
                current_headers = headers.copy()
                
                # On attempt 2+, add more realistic browser headers
                if attempt >= 1:
                    current_headers.update({
                        "Accept-Encoding": "gzip, deflate, br",
                        "Cache-Control": "max-age=0",
                        "Pragma": "no-cache",
                        "Referer": "https://www.google.com/",
                        "Sec-CH-UA": '"Not A(Brand";v="99", "Google Chrome";v="120"',
                        "Sec-Fetch-Dest": "document",
                        "Sec-Fetch-Mode": "navigate",
                        "Sec-Fetch-Site": "none",
                    })
                
                proxy_config = get_random_proxy()
                
                print(f"Attempt {attempt + 1}/{max_retries} for {url[:50]}...")
                if proxy_config:
                    print(f"  Using proxy: {proxy_config.get('http', 'direct')}")
                    resp = requests.get(url, headers=current_headers, timeout=20, proxies=proxy_config)
                else:
                    print(f"  Using direct connection (no proxy)")
                    resp = requests.get(url, headers=current_headers, timeout=20)
                
                print(f"  Response: {resp.status_code}")
                
                # Check if blocked
                if resp.status_code == 405 or "pardon our interruption" in resp.text.lower():
                    print(f"  Site returned blocking page")
                    if attempt < max_retries - 1:
                        # Exponential backoff
                        wait_time = (2 ** attempt) + random.uniform(0, 2)
                        print(f"  Waiting {wait_time:.1f}s before retry...")
                        time.sleep(wait_time)
                    continue
                
                resp.raise_for_status()
                return resp.text
            except requests.exceptions.ProxyError as e:
                print(f"  Proxy error: {e}")
                if attempt < max_retries - 1:
                    time.sleep(1 + random.uniform(0, 2))
                    continue
            except requests.exceptions.RequestException as e:
                print(f"  Connection error: {e}")
                if attempt < max_retries - 1:
                    time.sleep(1 + random.uniform(0, 2))
                    continue
            except Exception as e:
                print(f"  Unexpected error: {e}")
                if attempt < max_retries - 1:
                    time.sleep(1 + random.uniform(0, 2))
                    continue
        
        return None

    def find_listing_links_from_search(html: str) -> List[str]:
        soup = BeautifulSoup(html, "html.parser")
        hrefs = set()

        # 1) Anchors with hrefs
        for a in soup.find_all("a", href=True):
            h = a["href"]
            if any(k in h for k in ["/aggelia", "/en/aggelia", "/listing", "/for-rent", "/rent/"]):
                hrefs.add(urllib.parse.urljoin("https://www.spitogatos.gr/", h))

        # 2) Data attributes used for navigation
        for el in soup.select('[data-href], [data-url], [data-listing-url]'):
            for attr in ["data-href", "data-url", "data-listing-url"]:
                val = el.get(attr)
                if val and ("aggelia" in val or val.startswith("http")):
                    hrefs.add(urllib.parse.urljoin("https://www.spitogatos.gr/", val))

        # 3) JSON-LD embedded data
        for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
            try:
                import json
                data = json.loads(script.string or "")
                candidates = []
                if isinstance(data, dict):
                    candidates.append(data)
                elif isinstance(data, list):
                    candidates.extend(data)
                for obj in candidates:
                    # itemListElement pattern
                    items = obj.get("itemListElement") if isinstance(obj, dict) else None
                    if isinstance(items, list):
                        for it in items:
                            url = None
                            if isinstance(it, dict):
                                url = it.get("url") or (it.get("item") or {}).get("url") if isinstance(it.get("item"), dict) else None
                            if url:
                                hrefs.add(urllib.parse.urljoin("https://www.spitogatos.gr/", url))
                    # direct url
                    url = obj.get("url") if isinstance(obj, dict) else None
                    if url:
                        hrefs.add(urllib.parse.urljoin("https://www.spitogatos.gr/", url))
            except Exception:
                pass

        # 4) Regex fallback inside the raw HTML
        try:
            for m in re.findall(r"https?://www\.spitogatos\.gr/[^\"'<>\s]+", html):
                if any(seg in m for seg in ["/aggelia", "/for-rent", "/rent/"]):
                    hrefs.add(m)
        except Exception:
            pass

        return list(hrefs)

    def parse_listing_cards_from_search(html: str) -> List[Dict]:
        """Extract listing data directly from search result cards instead of visiting each page."""
        soup = BeautifulSoup(html, "html.parser")
        listings = []
        
        # Try multiple patterns for listing cards
        # Pattern 1: Common card/item containers
        cards = soup.find_all(['article', 'div'], class_=re.compile(r'listing|card|item|property|result', re.I))
        
        # Pattern 2: If no cards found, try data attributes
        if not cards:
            cards = soup.find_all(attrs={"data-id": True})
        
        # Pattern 3: Try finding any container with listing links
        if not cards:
            for a in soup.find_all("a", href=re.compile(r'/aggelia')):
                parent = a.find_parent(['article', 'div', 'li'])
                if parent and parent not in cards:
                    cards.append(parent)
        
        seen_urls = set()
        
        for card in cards:
            try:
                # Extract URL
                url = None
                link = card.find("a", href=re.compile(r'/aggelia'))
                if link:
                    url = urllib.parse.urljoin("https://www.spitogatos.gr/", link["href"])
                    if url in seen_urls:
                        continue
                    seen_urls.add(url)
                else:
                    continue
                
                # Extract ID
                listing_id = url.split("/")[-1] if url else None
                
                # Extract title - try multiple selectors
                title = None
                for sel in [
                    card.find("h2"),
                    card.find("h3"),
                    card.find(class_=re.compile(r'title', re.I)),
                    card.find(attrs={"data-title": True}),
                    link
                ]:
                    if sel:
                        title = sel.get_text(strip=True) or sel.get("data-title") or sel.get("title")
                        if title:
                            break
                
                # Extract price
                price = 0
                price_el = card.find(class_=re.compile(r'price', re.I)) or card.find(string=re.compile(r'€\s*[\d.,]+'))
                if price_el:
                    price_text = price_el if isinstance(price_el, str) else price_el.get_text()
                    price_match = re.search(r'€?\s*([\d.,]+)', price_text)
                    if price_match:
                        pnum = price_match.group(1).replace('.', '').replace(',', '.')
                        try:
                            price = float(pnum)
                        except:
                            pass
                
                # Extract address/location
                address = None
                loc_el = card.find(class_=re.compile(r'location|address|area', re.I))
                if loc_el:
                    address = loc_el.get_text(strip=True)
                
                # Extract agent
                agent = None
                agent_el = card.find(class_=re.compile(r'agent|agency|broker', re.I)) or card.find("a", href=re.compile(r'/mesites/'))
                if agent_el:
                    agent = agent_el.get_text(strip=True)
                
                # Extract photo
                photo = None
                img = card.find("img")
                if img:
                    for attr in ["src", "data-src", "data-original", "data-lazy"]:
                        src = img.get(attr)
                        if src:
                            if src.startswith("//"):
                                photo = "https:" + src
                            elif src.startswith("/"):
                                photo = urllib.parse.urljoin("https://www.spitogatos.gr/", src)
                            elif src.startswith("http"):
                                photo = src
                            if photo:
                                break
                
                if not photo:
                    photo = "https://via.placeholder.com/120x90?text=No+Photo"
                
                # Only add if we have at least a title or address
                if title or address:
                    listings.append({
                        "id": listing_id or url,
                        "title": title or "",
                        "address": address or "",
                        "price": price,
                        "agent": agent or "",
                        "url": url,
                        "photo": photo,
                    })
            except Exception as e:
                print(f"Error parsing card: {e}")
                continue
        
        return listings
        soup = BeautifulSoup(html, "html.parser")
        # title
        title = None
        h1 = soup.find("h1")
        if h1:
            title = h1.get_text(strip=True)
        if not title:
            meta_title = soup.find("meta", property="og:title")
            if meta_title and meta_title.get("content"):
                title = meta_title["content"].strip()

        # price: look for the first occurrence of a euro amount
        text = soup.get_text(separator=" ")
        price_match = re.search(r"€\s*[\d.,]+", text)
        price = 0
        if price_match:
            ptext = price_match.group(0)
            pnum = re.sub(r"[^0-9.,]", "", ptext)
            pnum = pnum.replace('.', '').replace(',', '.') if pnum.count(',') == 1 and pnum.count('.') == 0 else pnum.replace(',', '')
            try:
                price = float(pnum)
            except Exception:
                price = 0

        # agent: try to find link to /mesites/ or an element that looks like an agency
        agent = None
        agent_link = soup.find("a", href=True)
        # prefer mesites links
        mes = soup.find("a", href=re.compile(r"/mesites/"))
        if mes:
            agent = mes.get_text(strip=True)
        else:
            # fallback: look for element with 'Real Estate' like labels
            candidate = soup.find(attrs={"class": re.compile(r"agent|agency|mesit")})
            if candidate:
                agent = candidate.get_text(strip=True)

        # address: try breadcrumbs or location element
        address = None
        loc_el = soup.find(attrs={"class": re.compile(r"location|address|area|place")})
        if loc_el:
            address = loc_el.get_text(strip=True)
        else:
            # try meta description
            meta_desc = soup.find("meta", attrs={"name": "description"})
            if meta_desc and meta_desc.get("content"):
                address = meta_desc["content"].strip()

        # photo: try og:image meta first, then lazy-loaded attributes or first <img> in main content
        photo = None
        meta_img = soup.find("meta", property="og:image")
        if meta_img and meta_img.get("content"):
            photo = meta_img["content"].strip()
        def normalize_url(u: Optional[str]) -> Optional[str]:
            if not u:
                return None
            if u.startswith("//"):
                return "https:" + u
            if u.startswith("/"):
                return urllib.parse.urljoin("https://www.spitogatos.gr/", u)
            return u
        if not photo:
            main_imgs = soup.find_all("img")
            for img in main_imgs:
                src = normalize_url(img.get("src")) or normalize_url(img.get("data-src")) or normalize_url(img.get("data-original"))
                if not src:
                    # try srcset first candidate
                    srcset = img.get("srcset")
                    if srcset:
                        cand = srcset.split(",")[0].strip().split(" ")[0]
                        src = normalize_url(cand)
                if src and src.startswith("http"):
                    photo = src
                    break
        if not photo:
            photo = "https://via.placeholder.com/120x90?text=No+Photo"

        return {
            "id": url.split("/")[-1] or url,
            "title": title or "",
            "address": address or "",
            "price": price,
            "agent": agent or "",
            "url": url,
            "photo": photo,
        }

    # Pagination helpers
    def extract_current_page_num(url: str) -> int:
        # match /selida-<n> or ?selida=<n>
        m = re.search(r"/selida[-_/]([0-9]+)", url)
        if m:
            try:
                return int(m.group(1))
            except Exception:
                pass
        m = re.search(r"[?&]selida=([0-9]+)", url)
        if m:
            try:
                return int(m.group(1))
            except Exception:
                pass
        return 1

    def find_next_page_url(html: str, current_url: str) -> Optional[str]:
        soup = BeautifulSoup(html, "html.parser")
        # 1) <link rel="next">
        ln = soup.find("link", rel=lambda v: v and "next" in v)
        if ln and ln.get("href"):
            return urllib.parse.urljoin(current_url, ln["href"]) 
        # 2) <a rel="next">
        a_next = soup.find("a", rel=lambda v: v and "next" in v, href=True)
        if a_next:
            return urllib.parse.urljoin(current_url, a_next["href"]) 
        # 3) aria-label or text next
        for a in soup.find_all("a", href=True):
            txt = (a.get_text() or "").strip().lower()
            aria = (a.get("aria-label") or "").strip().lower()
            if any(k in (txt + " " + aria) for k in ["next", "επόμενη", ">", "»", "›"]):
                return urllib.parse.urljoin(current_url, a["href"]) 
        # 4) parse numeric page links and choose next greater than current
        cur = extract_current_page_num(current_url)
        candidates = []
        for a in soup.find_all("a", href=True):
            h = a["href"]
            m = re.search(r"/selida[-_/]([0-9]+)", h) or re.search(r"[?&]selida=([0-9]+)", h)
            if m:
                try:
                    n = int(m.group(1))
                    if n > cur:
                        candidates.append((n, urllib.parse.urljoin(current_url, h)))
                except Exception:
                    pass
        if candidates:
            candidates.sort(key=lambda x: x[0])
            return candidates[0][1]
        return None

    # Collect listing data with proper pagination discovery
    # NEW APPROACH: Extract data from search results instead of visiting each listing
    listings = []
    seen = set()
    max_pages_total = 5  # safety cap
    pages_fetched = 0
    next_url = make_search_url(location, 1)
    visited_pages = set()
    
    while next_url and pages_fetched < max_pages_total:
        if next_url in visited_pages:
            break
        visited_pages.add(next_url)
        try:
            html = fetch_html(next_url, use_js=render_js)
            if not html:
                break
            
            # Extract listings directly from this search page
            page_listings = parse_listing_cards_from_search(html)
            for listing in page_listings:
                url = listing.get("url")
                if url and url not in seen:
                    seen.add(url)
                    listings.append(listing)
            
            pages_fetched += 1
            print(f"Page {pages_fetched}: found {len(page_listings)} listings (total: {len(listings)})")
            
            if len(listings) >= 120:  # cap
                break
            
            # discover next page from the HTML
            nurl = find_next_page_url(html, next_url)
            next_url = nurl
            time.sleep(0.8)
        except Exception as e:
            print(f"Error fetching page: {e}")
            break

    # In live mode: if we couldn't fetch any listings, return empty list (no silent demo fallback)
    if not listings:
        return []

    return listings
