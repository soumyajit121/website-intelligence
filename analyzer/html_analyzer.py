from bs4 import BeautifulSoup

def inspect_html(html: str, content_type: str):
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    headings = [h.get_text(" ", strip=True) for h in soup.find_all(["h1", "h2", "h3"])[:30]]
    links = soup.find_all("a", href=True)
    images = soup.find_all("img")
    tables = soup.find_all("table")
    text = soup.get_text(" ", strip=True)
    main = soup.find("main") or soup.find("article") or soup.body
    main_text = main.get_text(" ", strip=True) if main else text
    return {
        "content_type": content_type,
        "title": title,
        "meta_description": (soup.find("meta", attrs={"name": "description"}) or {}).get("content", ""),
        "html_bytes": len(html.encode("utf-8", errors="ignore")),
        "text_characters": len(text),
        "main_text_characters": len(main_text),
        "main_text": main_text,
        "heading_count": len(soup.find_all(["h1", "h2", "h3"])),
        "headings": headings,
        "link_count": len(links),
        "image_count": len(images),
        "table_count": len(tables),
        "form_count": len(soup.find_all("form")),
        "sample_links": [a.get("href") for a in links[:20]],
        "has_main_or_article": bool(soup.find("main") or soup.find("article")),
    }
