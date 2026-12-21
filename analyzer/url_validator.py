from urllib.parse import urlparse, urljoin
import ipaddress
import socket
import requests

USER_AGENT = "WebsiteIntelligenceBot/1.0 (+local analysis tool)"

class UnsafeTarget(ValueError):
    pass

def _validate_host(host: str):
    if not host:
        raise UnsafeTarget("URL has no hostname.")
    if host.lower() in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
        raise UnsafeTarget("Local hostnames are not allowed.")
    try:
        addresses = {ipaddress.ip_address(host)}
    except ValueError:
        try:
            addresses = {ipaddress.ip_address(item[4][0]) for item in socket.getaddrinfo(host, None)}
        except socket.gaierror as exc:
            raise UnsafeTarget(f"DNS lookup failed: {exc}") from exc
    for address in addresses:
        if not address.is_global:
            raise UnsafeTarget("Private, loopback, link-local, or reserved IP addresses are not allowed.")

def normalize_url(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        raise ValueError("Enter a website URL.")
    if "://" not in raw:
        raw = "https://" + raw
    parsed = urlparse(raw)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS URLs are supported.")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing embedded credentials are not supported.")
    if parsed.port not in (None, 80, 443):
        raise UnsafeTarget("Only standard HTTP/HTTPS ports (80 and 443) are allowed.")
    _validate_host(parsed.hostname or "")
    return raw

def safe_get(url: str, timeout: int = 15, max_redirects: int = 5):
    """GET with redirect-by-redirect target validation to reduce SSRF risk."""
    current = normalize_url(url)
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"})
    history = []
    for _ in range(max_redirects + 1):
        parsed = urlparse(current)
        _validate_host(parsed.hostname or "")
        response = session.get(current, timeout=timeout, allow_redirects=False, stream=True)
        history.append({"url": current, "status": response.status_code})
        if response.is_redirect or response.is_permanent_redirect:
            location = response.headers.get("Location")
            response.close()
            if not location:
                raise requests.RequestException("Redirect response did not include a Location header.")
            current = normalize_url(urljoin(current, location))
            continue
        chunks, total = [], 0
        for chunk in response.iter_content(chunk_size=16384):
            if not chunk:
                continue
            total += len(chunk)
            if total > 3_000_000:
                response.close()
                raise requests.RequestException("Response exceeded the 3 MB inspection limit.")
            chunks.append(chunk)
        response._content = b"".join(chunks)
        response.close()
        return response, history
    raise requests.RequestException("Too many redirects.")
