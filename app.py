import json
import hmac
from datetime import datetime, timezone
import streamlit as st
from analyzer.url_validator import normalize_url, safe_get, UnsafeTarget
from analyzer.robots_analyzer import inspect_robots
from analyzer.html_analyzer import inspect_html
from analyzer.javascript_detector import inspect_javascript
from analyzer.sitemap_detector import inspect_sitemaps
from analyzer.pagination_detector import inspect_pagination
from analyzer.assessment import make_assessment

st.set_page_config(page_title="Website Intelligence", page_icon="🔎", layout="wide")

# Require a password so a public demo URL cannot be freely used as a URL-fetching proxy.
try:
    app_password = st.secrets.get("APP_PASSWORD", "")
except Exception:
    app_password = ""

if not app_password:
    st.error("App access is not configured. The owner must add APP_PASSWORD in Streamlit Secrets before using this app.")
    st.code('APP_PASSWORD = "choose-a-long-unique-password"', language="toml")
    st.stop()

if not st.session_state.get("authenticated", False):
    st.title("Website Intelligence")
    st.caption("Private access")
    with st.form("login_form"):
        entered_password = st.text_input("App password", type="password")
        submitted = st.form_submit_button("Unlock application", type="primary")
    if submitted:
        if hmac.compare_digest(entered_password, str(app_password)):
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("Incorrect password.")
    st.stop()

st.title("🔎 Website Intelligence")
st.caption("Website scrapeability analyzer · Version 1")
st.info("Use only on websites you are authorized to inspect. This tool performs a limited, single-page inspection; it does not crawl or extract a site's records.")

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
        with st.spinner("Inspecting website, robots.txt, sitemap and page structure..."):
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
    st.divider()
    st.subheader("Inspection result")
    st.markdown(f"### {assessment['status']}")
    st.write(" ".join(assessment["reasons"]))
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("HTTP status", report["http_status"])
    c2.metric("HTML text characters", f"{report['html']['text_characters']:,}")
    c3.metric("Links detected", report["html"]["link_count"])
    c4.metric("Pagination detected", "Yes" if report["pagination"]["detected"] else "No")

    tabs = st.tabs(["Overview", "JavaScript", "Robots & Sitemap", "Pagination", "Raw report"])
    with tabs[0]:
        st.write("**Final URL:**", report["final_url"])
        st.write("**Page title:**", report["html"]["title"] or "Not found")
        st.write("**Meta description:**", report["html"]["meta_description"] or "Not found")
        st.write("**Content type:**", report["html"]["content_type"])
        st.write("**Redirect history:**")
        st.json(report["redirect_history"])
        st.write("**Headings found:**")
        st.write(report["html"]["headings"] or "No headings found")
    with tabs[1]:
        st.metric("External scripts", report["javascript"]["external_script_count"])
        st.write("**Framework hints:**", report["javascript"]["framework_hints"] or "None detected")
        st.write("**Likely JavaScript rendering:**", report["javascript"]["likely_javascript_rendering"])
        st.info(report["javascript"]["recommendation"])
    with tabs[2]:
        st.write("**robots.txt:**", report["robots"]["note"])
        st.write("**Can this URL be fetched by this bot?**", report["robots"]["can_fetch"])
        st.write("**Sitemaps found:**")
        st.json(report["sitemap"]["found"])
    with tabs[3]:
        st.write("**Pagination detected:**", report["pagination"]["detected"])
        st.write("**Next-page candidates:**")
        st.json(report["pagination"]["next_candidates"])
        st.write("**Numbered pages:**")
        st.json(report["pagination"]["numbered_pages"])
        st.write("**Query parameter clue:**", report["pagination"]["page_query_parameter"])
    with tabs[4]:
        st.json(report)
    st.download_button("Download inspection report (JSON)", json.dumps(report, indent=2), file_name="website_inspection_report.json", mime="application/json")
