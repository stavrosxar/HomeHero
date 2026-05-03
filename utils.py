"""Grouping utilities: improved clustering for similar listings.

This module implements a pairwise-similarity clustering using RapidFuzz and a
union-find (disjoint set) structure. It's more robust than a greedy
representative-first approach because it links items that match each other
directly and forms connected components.

Public API:
  - group_listings(listings, threshold=80)

Each returned group is a dict with keys:
  - representative: chosen canonical listing (longest title by default)
  - members: list of listings in the group
  - min_price, max_price, price_diff, avg_price
  - agent_prices: mapping agent -> list of prices seen for that agent in the group
  - size: number of members
"""

from typing import List, Dict, Any
from rapidfuzz import fuzz
import re


def normalize_text(s: str) -> str:
    if not s:
        return ""
    # Preserve more structure for better matching
    s = s.lower().strip()
    # Normalize unicode quotes
    s = re.sub(r"[\u2018\u2019\u201c\u201d]", "'", s)
    # Keep numbers, letters, spaces, and key punctuation (.,/-) intact
    # Remove only truly irrelevant characters
    s = re.sub(r"[^\w\s\-.,/m²]+", " ", s)
    # Normalize whitespace
    s = re.sub(r"\s+", " ", s)
    return s


class UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, a: int) -> int:
        p = self.parent
        while p[a] != a:
            p[a] = p[p[a]]
            a = p[a]
        return a

    def union(self, a: int, b: int) -> None:
        ra = self.find(a)
        rb = self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def group_listings(listings: List[Dict[str, Any]], threshold: int = 85) -> List[Dict]:
    """Cluster similar listings using pairwise fuzzy similarity.

    Parameters
    - listings: list of dicts (each must contain 'title' and/or 'address' and 'price' and 'agent')
    - threshold: rapidfuzz.token_set_ratio threshold (0-100) to consider two items similar
      (raised to 85 for stricter matching)

    Returns a list of group summaries.
    """
    n = len(listings)
    if n == 0:
        return []

    # Extract and normalize keys - use title and address separately for better precision
    keys = []
    for it in listings:
        title = normalize_text(it.get("title", ""))
        address = normalize_text(it.get("address", ""))
        
        # Debug: log if we have empty or very short data
        if len(title) < 10 and len(address) < 10:
            print(f"WARNING: Listing has minimal data - title: '{title[:50]}', address: '{address[:50]}', url: {it.get('url', 'N/A')}")
        
        # Store both separately for multi-stage matching
        keys.append((title, address, title + " " + address))

    uf = UnionFind(n)

    # Pairwise comparisons with stricter criteria
    for i in range(n):
        for j in range(i + 1, n):
            title_a, addr_a, combined_a = keys[i]
            title_b, addr_b, combined_b = keys[j]
            
            # Skip if both listings have insufficient data
            if (not title_a or len(title_a) < 5) and (not addr_a or len(addr_a) < 5):
                continue
            if (not title_b or len(title_b) < 5) and (not addr_b or len(addr_b) < 5):
                continue
            
            # Don't group if combined text is too short (likely missing data)
            if len(combined_a) < 10 or len(combined_b) < 10:
                continue
            
            # Multi-factor matching:
            # 1. Title similarity must be high
            title_score = fuzz.token_set_ratio(title_a, title_b) if (title_a and title_b and len(title_a) >= 5 and len(title_b) >= 5) else 0
            
            # 2. Address similarity should also be considered
            addr_score = fuzz.token_set_ratio(addr_a, addr_b) if (addr_a and addr_b and len(addr_a) >= 5 and len(addr_b) >= 5) else 0
            
            # 3. Combined score
            combined_score = fuzz.token_set_ratio(combined_a, combined_b)
            
            # Much stricter matching - BOTH conditions must be met:
            # 1. Combined score must be very high (>=90, not 85)
            # 2. At least one of: title score >=85 OR address score >=85
            match = False
            if combined_score >= 90:
                if title_score >= 85 or addr_score >= 85:
                    match = True
            
            # Additional check: if prices are vastly different (>30%), require near-perfect match
            price_a = float(listings[i].get("price") or 0)
            price_b = float(listings[j].get("price") or 0)
            if price_a > 0 and price_b > 0:
                price_ratio = max(price_a, price_b) / min(price_a, price_b)
                if price_ratio > 1.3 and combined_score < 95:
                    # Different prices require near-perfect match
                    match = False
            
            if match:
                uf.union(i, j)

    # collect groups
    groups_map = {}
    for idx in range(n):
        r = uf.find(idx)
        groups_map.setdefault(r, []).append(listings[idx])

    out = []
    for members in groups_map.values():
        prices = [float(m.get("price") or 0) for m in members]
        min_p = min(prices) if prices else 0
        max_p = max(prices) if prices else 0
        avg_p = sum(prices) / len(prices) if prices else 0

        # build agent -> prices map
        agent_prices: Dict[str, List[float]] = {}
        for m in members:
            ag = m.get("agent") or "Unknown"
            agent_prices.setdefault(ag, []).append(float(m.get("price") or 0))

        # choose representative: the member with the longest title (heuristic)
        rep = max(members, key=lambda x: len(str(x.get("title") or "")))

        out.append({
            "representative": rep,
            "members": members,
            "min_price": min_p,
            "max_price": max_p,
            "price_diff": max_p - min_p,
            "avg_price": avg_p,
            "agent_prices": agent_prices,
            "size": len(members),
        })

    # sort groups by price_diff descending then size
    out.sort(key=lambda g: (g["price_diff"], g["size"]), reverse=True)
    return out
