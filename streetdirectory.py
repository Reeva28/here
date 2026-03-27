"""
StreetDirectory Integration Module
Validates places against StreetDirectory API
"""

import re
import logging
from difflib import SequenceMatcher
import requests

logger = logging.getLogger(__name__)


def _normalize(value):
    """Normalize text to lowercase, alphanumeric only"""
    text = str(value or "").lower().strip()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def _tokens(value):
    """Tokenize and filter text"""
    ignore = {"singapore", "sg", "restaurant", "cafe", "bar", "hotel", "pte", "ltd"}
    return [t for t in _normalize(value).split() if t not in ignore]


def _similarity(left, right):
    """Calculate simple similarity ratio"""
    return int(SequenceMatcher(None, _normalize(left), _normalize(right)).ratio() * 100)


def _token_similarity(left, right):
    """Calculate token set similarity"""
    l = " ".join(sorted(_tokens(left)))
    r = " ".join(sorted(_tokens(right)))
    if not l or not r:
        return 0
    return int(SequenceMatcher(None, l, r).ratio() * 100)


def _match_score(query, candidate):
    """Calculate weighted match score"""
    return int((_similarity(query, candidate) * 0.45) + (_token_similarity(query, candidate) * 0.55))


def _is_confident_match(query, candidate, threshold=86):
    """Determine if match is confident enough"""
    score = _match_score(query, candidate)
    if score < threshold:
        return False, score

    q_set = set(_tokens(query))
    c_set = set(_tokens(candidate))
    if not q_set or not c_set:
        return False, score

    if len(q_set) == 1:
        q = next(iter(q_set))
        for token in c_set:
            if token == q:
                return True, score
            if len(q) >= 4 and len(token) >= 4 and (token.startswith(q[:4]) or q.startswith(token[:4])):
                return True, score
        return False, score

    overlap = len(q_set & c_set)
    return overlap >= max(1, len(q_set) - 1), score


class StreetDirectoryClient:
    """Client for StreetDirectory API"""
    
    def __init__(self):
        self.api_url = "https://www.streetdirectory.com/api/search/main/"
        self.web_url = "https://www.streetdirectory.com/asia_travel/search"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": "https://www.streetdirectory.com/",
        }
        self.session = requests.Session()

    def search_api(self, query):
        """Search StreetDirectory API"""
        try:
            response = self.session.get(
                self.api_url,
                params={"q": query, "limit": 10, "start": 0},
                headers=self.headers,
                timeout=15,
            )
            response.raise_for_status()
            content_type = (response.headers.get("content-type") or "").lower()
            text = response.text.strip()

            if "json" not in content_type or text.lower() == "array":
                return None

            data = response.json()
            if isinstance(data, dict):
                return data
            return None
        except Exception as e:
            logger.debug(f"StreetDirectory API search failed: {e}")
            return None

    def search_web_candidates(self, query):
        """Search StreetDirectory web for candidates"""
        try:
            response = self.session.get(
                self.web_url,
                params={"q": query, "d": 1},
                headers={"User-Agent": self.headers["User-Agent"]},
                timeout=15,
            )
            response.raise_for_status()
            html = response.text

            pattern = re.compile(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.IGNORECASE | re.DOTALL)
            candidates = []
            seen = set()
            for href, inner in pattern.findall(html):
                if not (
                    "/asiatravel/singaporemap/business/" in href.lower()
                    or "/asia_travel/travel/" in href.lower()
                    or "/asia_travel/search/?q=" in href.lower()
                ):
                    continue

                label = re.sub(r"<[^>]+>", " ", inner)
                label = re.sub(r"\s+", " ", label).strip()
                if len(label) < 2:
                    continue

                key = _normalize(label)
                if key and key not in seen:
                    seen.add(key)
                    candidates.append(label)

                if len(candidates) >= 50:
                    break

            return candidates
        except Exception as e:
            logger.debug(f"StreetDirectory web search failed: {e}")
            return []


def validate_place(name, postal_code=None):
    """
    Validate whether a place can be found on StreetDirectory.

    Returns one of:
    - Verified
    - Potential Extra (Name Mismatch)
    - Extra (Not Found - Likely Closed)
    - Unknown (...)
    - Error: ...
    """
    if not str(name or "").strip():
        return "Unknown (No Place Name)"

    query = f"{name} {postal_code}" if postal_code else name
    client = StreetDirectoryClient()

    # Prefer JSON API if available.
    api_data = client.search_api(query)
    if api_data:
        results = api_data.get("results") or []
        if results:
            top_label = str(results[0].get("v") or results[0].get("name") or "").strip()
            if top_label:
                ok, score = _is_confident_match(name, top_label, threshold=86)
                if ok:
                    return "Verified"
                return f"Potential Extra (Name Mismatch: {top_label}, score={score})"
        return "Extra (Not Found - Likely Closed)"

    # Fallback: parse web search results.
    candidates = client.search_web_candidates(query)
    if not candidates:
        return "Unknown (StreetDirectory Search Unavailable)"

    best_name = ""
    best_score = -1
    for candidate in candidates:
        score = _match_score(name, candidate)
        if score > best_score:
            best_score = score
            best_name = candidate

    if best_name:
        ok, score = _is_confident_match(name, best_name, threshold=86)
        if ok:
            return "Verified"
        return f"Potential Extra (Name Mismatch: {best_name}, score={score})"

    return "Extra (Not Found - Likely Closed)"
