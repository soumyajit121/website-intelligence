# Website Intelligence — Version 1

A Streamlit-based analyzer for inspecting public websites you are authorized to inspect.

## Features
- URL validation, public-address checks, and redirect inspection
- HTTP status and content-type inspection
- robots.txt parsing
- HTML structure and text inspection
- Heuristic JavaScript framework/rendering detection
- Sitemap discovery
- Pagination clues (next links, numbered pages, load-more labels)
- Downloadable JSON report
- Shared-password gate (configure `APP_PASSWORD` in Streamlit Secrets)

## Local setup

Python 3.10+ recommended.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml` with:

```toml
APP_PASSWORD = "choose-a-long-unique-password"
```

Then run:

```bash
streamlit run app.py
```

Never commit `.streamlit/secrets.toml`.

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for GitHub and Streamlit Community Cloud instructions.

## Limitations

This is a diagnostic analyzer, not a full crawler. JavaScript detection and pagination detection are heuristic. Version 2 will add Playwright rendering and controlled multi-page crawling. robots.txt is a useful signal, not a complete legal or contractual permission check. The app has basic URL safety checks, but it is not a hardened production scraping service. Do not bypass access controls or ignore website rules.
