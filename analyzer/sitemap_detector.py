import xml.etree.ElementTree as ET
from urllib.parse import urlparse
from .url_validator import safe_get

def inspect_sitemaps(page_url: str, robots_sitemaps=None):
    parsed = urlparse(page_url)
    candidates = list(robots_sitemaps or [])
    candidates += [f"{parsed.scheme}://{parsed.netloc}/sitemap.xml",
                   f"{parsed.scheme}://{parsed.netloc}/sitemap_index.xml"]
    checked, found = [], []
    for url in list(dict.fromkeys(candidates))[:8]:
        try:
            response, _ = safe_get(url, timeout=10)
            checked.append({"url": url, "status": response.status_code})
            if response.status_code == 200 and ("xml" in response.headers.get("Content-Type", "").lower() or response.text.lstrip().startswith("<?xml") or "<urlset" in response.text[:1000] or "<sitemapindex" in response.text[:1000]):
                root = ET.fromstring(response.content)
                count = sum(1 for elem in root.iter() if elem.tag.endswith("}loc") or elem.tag == "loc")
                found.append({"url": url, "location_count": count})
        except Exception as exc:
            checked.append({"url": url, "error": str(exc)[:180]})
    return {"checked": checked, "found": found, "available": bool(found)}
