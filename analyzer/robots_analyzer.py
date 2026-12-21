from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse
from .url_validator import safe_get, USER_AGENT

def inspect_robots(page_url: str):
    parsed = urlparse(page_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    result = {"url": robots_url, "available": False, "status": None, "can_fetch": None, "sitemaps": [], "note": ""}
    try:
        response, _ = safe_get(robots_url, timeout=10)
        result["status"] = response.status_code
        if response.status_code == 200:
            text = response.text[:500_000]
            parser = RobotFileParser()
            parser.set_url(robots_url)
            parser.parse(text.splitlines())
            result["available"] = True
            result["can_fetch"] = parser.can_fetch(USER_AGENT, page_url)
            result["sitemaps"] = [
                line.split(":", 1)[1].strip()
                for line in text.splitlines()
                if line.lower().startswith("sitemap:") and ":" in line
            ]
            result["note"] = "Parsed robots.txt. Check the site's terms and applicable rules as well."
        elif response.status_code in (401, 403):
            result["note"] = "robots.txt could not be accessed; do not assume permission."
        else:
            result["note"] = f"robots.txt returned HTTP {response.status_code}."
    except Exception as exc:
        result["note"] = f"Could not inspect robots.txt: {exc}"
    return result
