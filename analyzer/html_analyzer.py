from bs4 import BeautifulSoup


def _unique_headers(headers):
    seen = {}
    result = []
    for index, header in enumerate(headers, start=1):
        name = header.strip() or f"Column {index}"
        count = seen.get(name, 0) + 1
        seen[name] = count
        result.append(name if count == 1 else f"{name} ({count})")
    return result


def inspect_html(html: str, content_type: str):
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    headings = [h.get_text(" ", strip=True) for h in soup.find_all(["h1", "h2", "h3"])[:30]]
    links = soup.find_all("a", href=True)
    images = soup.find_all("img")
    tables = soup.find_all("table")
    text = soup.get_text(" ", strip=True)
    main = soup.find("main") or soup.find("article") or soup.body
    main = main or soup
    main_text = main.get_text(" ", strip=True)

    # Preserve the order of headings, paragraphs and list items for a readable preview.
    content_items = []
    content_tags = ["h1", "h2", "h3", "h4", "h5", "h6", "p", "li"]
    for element in main.find_all(content_tags):
        if element.name == "li" and element.find_parent("li"):
            continue
        value = element.get_text(" ", strip=True)
        if value:
            content_items.append({
                "No.": len(content_items) + 1,
                "Element": element.name,
                "Extracted content": value,
            })

    # Parse actual HTML tables separately, preserving their column headings.
    extracted_tables = []
    for table_index, table in enumerate(tables, start=1):
        table_rows = []
        for tr in table.find_all("tr"):
            cells = tr.find_all(["th", "td"], recursive=False)
            values = [cell.get_text(" ", strip=True) for cell in cells]
            if values:
                table_rows.append(values)

        if not table_rows:
            continue

        header_index = next(
            (i for i, tr in enumerate(table.find_all("tr"))
             if tr.find("th", recursive=False)),
            0
        )
        raw_headers = table_rows.pop(header_index) if header_index < len(table_rows) else []
        width = max([len(raw_headers)] + [len(row) for row in table_rows] + [1])
        headers = _unique_headers(
            raw_headers + [f"Column {i}" for i in range(len(raw_headers) + 1, width + 1)]
        )
        structured_rows = []
        for row in table_rows:
            padded = row + [""] * (width - len(row))
            structured_rows.append(dict(zip(headers, padded[:width])))

        if structured_rows:
            caption = table.find("caption")
            extracted_tables.append({
                "table_number": table_index,
                "caption": caption.get_text(" ", strip=True) if caption else f"HTML table {table_index}",
                "columns": headers,
                "rows": structured_rows,
            })

    return {
        "content_type": content_type,
        "title": title,
        "meta_description": (soup.find("meta", attrs={"name": "description"}) or {}).get("content", ""),
        "html_bytes": len(html.encode("utf-8", errors="ignore")),
        "text_characters": len(text),
        "main_text_characters": len(main_text),
        "main_text": main_text,
        "content_items": content_items,
        "extracted_tables": extracted_tables,
        "heading_count": len(soup.find_all(["h1", "h2", "h3"])),
        "headings": headings,
        "link_count": len(links),
        "image_count": len(images),
        "table_count": len(tables),
        "form_count": len(soup.find_all("form")),
        "sample_links": [a.get("href") for a in links[:20]],
        "has_main_or_article": bool(soup.find("main") or soup.find("article")),
    }
