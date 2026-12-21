import csv
import io
import json
from datetime import datetime, timezone
import streamlit as st
from analyzer.url_validator import normalize_url, safe_get, UnsafeTarget
from analyzer.robots_analyzer import inspect_robots
from analyzer.html_analyzer import inspect_html
from analyzer.javascript_detector import inspect_javascript
from analyzer.sitemap_detector import inspect_sitemaps
from analyzer.pagination_detector import inspect_pagination
from analyzer.assessment import make_assessment


def rows_to_csv(rows):
    if not rows:
        return ""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


st.set_page_config(page_title="Website Intelligence", page_icon="🔎", layout="wide")

st.title("🔎 Website Intelligence")
st.caption("Website scrapeability analyzer · Version 1")
st.info("Use only on websites you are authorized to inspect. This version inspects one page and previews its readable content; it does not yet crawl multiple pages or extract structured product/catalog records.")

with st.sidebar:
    st.header("Inspection settings")
    timeout = st.slider("Request timeout (seconds)", 5, 30, 15)
    st.caption("Response body limit: 3 MB · Redirect limit: 5")
    st.markdown("---")
    st.caption("Next module: pagination-aware crawler and structured extraction.")

url_input = st.text_input("Website URL", placeholder="https://example.com/catalog")
analyze = st.button("Analyze website", type="primary", use_container_width=True)

if analyze:
    if not url_input.strip():
        st.error("Enter a website URL.")
        st.stop()
    try:
        normalized = normalize_url(url_input)
        with st.spinner("Inspecting website, robots.txt, sitemap and extracting page content..."):
            response, redirects = safe_get(normalized, timeout=timeout)
            content_type = response.headers.get("Content-Type", "")
            if "html" not in content_type.lower() and not response.text.lstrip().startswith(("<!doctype html", "<html")):
                st.warning(f"The response does not appear to be HTML. Content-Type: {content_type or 'unknown'}")
            html = response.text
            robots = inspect_robots(response.url)
            html_info = inspect_html(html, content_type)
            js_info = inspect_javascript(html)
            sitemap = inspect_sitemaps(response.url, robots.get("sitemaps", []))
            pagination = inspect_pagination(html, response.url)
            assessment = make_assessment(response.status_code, robots, html_info, js_info, sitemap, pagination)
            report = {
                "analyzed_at_utc": datetime.now(timezone.utc).isoformat(),
                "input_url": url_input,
                "final_url": response.url,
                "http_status": response.status_code,
                "redirect_history": redirects,
                "robots": robots,
                "html": html_info,
                "javascript": js_info,
                "sitemap": sitemap,
                "pagination": pagination,
                "assessment": assessment,
            }
            st.session_state["inspection_report"] = report
    except (ValueError, UnsafeTarget) as exc:
        st.error(f"URL validation failed: {exc}")
        st.stop()
    except Exception as exc:
        st.error(f"Inspection failed: {type(exc).__name__}: {exc}")
        st.stop()

report = st.session_state.get("inspection_report")
if report:
    assessment = report["assessment"]
    html_report = report["html"]
    page_text = html_report.get("main_text", "")
    content_rows = html_report.get("content_items", [])

    # Fallback: retain useful text even when the page has no paragraph or heading elements.
    if not content_rows and page_text.strip():
        content_rows = [{"No.": 1, "Element": "page text", "Extracted content": page_text}]

    st.divider()
    st.subheader("Inspection result")
    st.markdown(f"### {assessment['status']}")
    st.write(" ".join(assessment["reasons"]))

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("HTTP status", report["http_status"])
    c2.metric("Extracted content rows", f"{len(content_rows):,}")
    c3.metric("Links detected", html_report["link_count"])
    c4.metric("Pagination detected", "Yes" if report["pagination"]["detected"] else "No")

    st.subheader("📊 Extracted content preview")
    st.write("**Page title:**", html_report["title"] or "Not found")
    st.write("**Source URL:**", report["final_url"])

    if content_rows:
        st.dataframe(content_rows, use_container_width=True, hide_index=True)
        st.download_button(
            "Download extracted content (CSV)",
            data=rows_to_csv(content_rows),
            file_name="extracted_page_content.csv",
            mime="text/csv",
            type="primary",
        )
    else:
        st.warning("No readable page content was found in the server-returned HTML.")

    extracted_tables = html_report.get("extracted_tables", [])
    if extracted_tables:
        st.subheader("Website data tables")
        for table_info in extracted_tables:
            with st.expander(table_info["caption"], expanded=True):
                table_rows = table_info["rows"]
                st.dataframe(table_rows, use_container_width=True, hide_index=True)
                st.download_button(
                    f"Download {table_info['caption']} (CSV)",
                    data=rows_to_csv(table_rows),
                    file_name=f"website_table_{table_info['table_number']}.csv",
                    mime="text/csv",
                    key=f"download_table_{table_info['table_number']}",
                )

    tabs = st.tabs(["Overview", "JavaScript", "Robots & Sitemap", "Pagination"])
    with tabs[0]:
        st.write("**Meta description:**", html_report["meta_description"] or "Not found")
        st.write("**Content type:**", html_report["content_type"])
        st.write("**Headings found:**")
        st.write(html_report["headings"] or "No headings found")
        st.write("**Sample links:**")
        st.write(html_report["sample_links"] or "No links found")
        st.write("**Redirect history:**")
        st.write(report["redirect_history"] or "No redirects")
    with tabs[1]:
        st.metric("External scripts", report["javascript"]["external_script_count"])
        st.write("**Framework hints:**", report["javascript"]["framework_hints"] or "None detected")
        st.write("**Likely JavaScript rendering:**", report["javascript"]["likely_javascript_rendering"])
        st.info(report["javascript"]["recommendation"])
    with tabs[2]:
        st.write("**robots.txt:**", report["robots"]["note"])
        st.write("**Can this URL be fetched by this bot?**", report["robots"]["can_fetch"])
        st.write("**Sitemaps found:**")
        st.write(report["sitemap"]["found"] or "No sitemap found")
    with tabs[3]:
        st.write("**Pagination detected:**", report["pagination"]["detected"])
        st.write("**Next-page candidates:**")
        st.write(report["pagination"]["next_candidates"] or "None found")
        st.write("**Numbered pages:**")
        st.write(report["pagination"]["numbered_pages"] or "None found")
        st.write("**Query parameter clue:**", report["pagination"]["page_query_parameter"])

    with st.expander("Advanced: view or download the technical JSON report"):
        st.json(report)
        st.download_button(
            "Download technical report (JSON)",
            data=json.dumps(report, indent=2),
            file_name="website_inspection_report.json",
            mime="application/json",
        )
