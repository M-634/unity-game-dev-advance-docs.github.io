import os
import posixpath
import re

TEMPLATE = os.path.join(os.path.dirname(__file__), "..", "..", "docs", "templates", "coming-soon.md")


def on_page_markdown(markdown, page, config, files):
    if not page.meta.get("draft") or os.environ.get("SHOW_DRAFTS"):
        return markdown
    match = re.search(r"^# .*$", markdown, re.MULTILINE)
    title = match.group(0) if match else f"# {page.title}"
    home = posixpath.relpath("index.md", posixpath.dirname(page.file.src_uri) or ".")
    with open(TEMPLATE, encoding="utf-8") as f:
        body = f.read().replace("{home}", home)
    return f"{title}\n\n{body}"
