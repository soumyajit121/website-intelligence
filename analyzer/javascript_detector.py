import re
from bs4 import BeautifulSoup

FRAMEWORK_PATTERNS = {
    "React": [r"react", r"__NEXT_DATA__", r"data-reactroot"],
    "Next.js": [r"__NEXT_DATA__", r"/_next/"],
    "Vue": [r"vue", r"data-v-[a-f0-9]+"],
    "Angular": [r"ng-version", r"angular"],
    "Nuxt": [r"__NUXT__", r"/_nuxt/"],
}

def inspect_javascript(html: str):
    soup = BeautifulSoup(html, "html.parser")
    scripts = soup.find_all("script")
    external_scripts = [s.get("src") for s in scripts if s.get("src")]
    inline_script_chars = sum(len(s.get_text()) for s in scripts)
    visible_text = soup.get_text(" ", strip=True)
    frameworks = []
    for name, patterns in FRAMEWORK_PATTERNS.items():
        if any(re.search(pattern, html, re.I) for pattern in patterns):
            frameworks.append(name)
    app_root = bool(soup.find(id=re.compile(r"root|app|__next", re.I)))
    sparse_shell = len(visible_text) < 500 and (len(external_scripts) >= 2 or app_root)
    likely_dynamic = bool(frameworks) or sparse_shell or len(external_scripts) >= 8
    return {
        "script_count": len(scripts),
        "external_script_count": len(external_scripts),
        "inline_script_characters": inline_script_chars,
        "framework_hints": frameworks,
        "app_root_detected": app_root,
        "sparse_html_shell": sparse_shell,
        "likely_javascript_rendering": likely_dynamic,
        "recommendation": "Test with a browser renderer such as Playwright." if likely_dynamic else "Raw HTML may be sufficient; verify that target records are present.",
    }
