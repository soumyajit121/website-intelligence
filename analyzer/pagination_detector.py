from urllib.parse import urljoin, urlparse, parse_qs
from bs4 import BeautifulSoup
import re

NEXT_WORDS = {"next", "next page", "older", "older posts", "›", "»", "→"}
LOAD_WORDS = {"load more", "show more", "view more"}

def inspect_pagination(html: str, page_url: str):
    soup = BeautifulSoup(html, "html.parser")
    candidates = []
    for a in soup.find_all("a", href=True):
        label = " ".join(a.get_text(" ", strip=True).lower().split())
        rel = " ".join(a.get("rel", [])).lower()
        aria = (a.get("aria-label") or "").lower()
        classes = " ".join(a.get("class", [])).lower()
        href = a["href"]
        score = 0
        if "next" in rel.split():
            score += 5
        if label in NEXT_WORDS or "next page" in label or "next" in aria:
            score += 4
        if "pagination" in classes or "page-numbers" in classes:
            score += 1
        if score:
            candidates.append({"type": "next_link", "label": label or aria or "Next", "url": urljoin(page_url, href), "confidence": min(score / 5, 1.0)})
    for element in soup.find_all(["button", "a"]):
        label = " ".join(element.get_text(" ", strip=True).lower().split())
        aria = (element.get("aria-label") or "").lower()
        if label in LOAD_WORDS or aria in LOAD_WORDS:
            candidates.append({"type": "load_more", "label": label or aria, "url": None, "confidence": 0.8})
    query_keys = parse_qs(urlparse(page_url).query).keys()
    page_param = next((key for key in query_keys if key.lower() in {"page", "p", "paged", "offset", "start"}), None)
    numbered = []
    for a in soup.find_all("a", href=True):
        label = a.get_text(" ", strip=True)
        classes = " ".join(a.get("class", [])).lower()
        if label.isdigit() and ("pagination" in classes or a.find_parent(class_=re.compile("pagination", re.I))):
            numbered.append({"label": label, "url": urljoin(page_url, a["href"])})
    return {
        "detected": bool(candidates or numbered or page_param),
        "next_candidates": candidates[:10],
        "numbered_pages": numbered[:20],
        "page_query_parameter": page_param,
        "note": "Detection is heuristic. Review candidate links before crawling.",
    }
