"""
Official changelogs, best-effort (both may drift):
  - Codex: developers.openai.com/codex/changelog/rss.xml (RSS, newest first)
  - Claude Code: github.com/anthropics/claude-code/releases.atom (Atom, newest first)

Raw text excerpts only — synthesis pass extracts what's new.
"""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET

from common import http_get, strip_html, write_result

SOURCES = [
    ("codex-changelog", "https://developers.openai.com/codex/changelog/rss.xml"),
    ("claude-code-releases", "https://github.com/anthropics/claude-code/releases.atom"),
]
EXCERPT = 6000
ENTRY_EXCERPT = 1200
CONTENT = "{http://purl.org/rss/1.0/modules/content/}encoded"
ATOM = "{http://www.w3.org/2005/Atom}"


def feed_text(raw: bytes) -> str:
    """Newest entries as 'date | title: body' lines, up to EXCERPT chars."""
    lines, size = [], 0
    root = ET.fromstring(raw)
    for it in list(root.iter("item")) or list(root.iter(f"{ATOM}entry")):
        date = it.findtext("pubDate") or it.findtext(f"{ATOM}updated") or ""
        title = it.findtext("title") or it.findtext(f"{ATOM}title") or ""
        body = it.findtext(CONTENT) or it.findtext("description") or it.findtext(f"{ATOM}content") or ""
        line = f"{date} | {title.strip()}: {strip_html(body, ENTRY_EXCERPT)}"
        lines.append(line)
        size += len(line)
        if size >= EXCERPT:
            break
    if not lines:
        raise ValueError("feed had no entries")
    return "\n".join(lines)[:EXCERPT]


def main() -> None:
    items, errors = [], []
    for name, url in SOURCES:
        try:
            items.append({"name": name, "url": url, "text": feed_text(http_get(url))})
        except Exception as e:
            errors.append(f"{name}:{str(e)[:80]}")
    status = "ok" if len(items) == len(SOURCES) else ("stale" if items else "error")
    write_result("changelogs", status, items, "; ".join(errors))
    sys.exit(0)


if __name__ == "__main__":
    main()
