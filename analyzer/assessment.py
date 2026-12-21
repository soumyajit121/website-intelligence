def make_assessment(http_status, robots, html_info, js_info, sitemap, pagination):
    reasons = []
    if http_status in (401, 403, 429):
        status = "Restricted / rate-limited"
        reasons.append(f"HTTP {http_status} indicates access is restricted or rate-limited.")
    elif http_status >= 400:
        status = "Failed"
        reasons.append(f"HTTP {http_status} was returned.")
    elif robots.get("can_fetch") is False:
        status = "Crawling disallowed by robots.txt"
        reasons.append("robots.txt disallows this user-agent for the tested URL.")
    elif html_info.get("main_text_characters", 0) < 100 and js_info.get("likely_javascript_rendering"):
        status = "Conditionally accessible — browser rendering likely required"
        reasons.append("The initial HTML contains little text and suggests client-side rendering.")
    elif html_info.get("text_characters", 0) >= 100:
        status = "Accessible — HTML content detected"
        reasons.append("The server returned extractable HTML text.")
    else:
        status = "Inconclusive"
        reasons.append("A response was received, but meaningful page text was not detected.")
    if sitemap.get("available"):
        reasons.append("A sitemap was discovered.")
    if pagination.get("detected"):
        reasons.append("Pagination clues were detected; validate links before crawling.")
    return {"status": status, "reasons": reasons}
