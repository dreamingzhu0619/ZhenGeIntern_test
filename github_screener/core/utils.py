from __future__ import annotations

import datetime as dt
import re
import urllib.parse
from typing import Optional


def parse_next_link(link_header: str) -> Optional[str]:
    return parse_link_rel(link_header, "next")


def parse_link_rel(link_header: str, rel: str) -> Optional[str]:
    for part in link_header.split(","):
        pieces = part.split(";")
        if len(pieces) != 2:
            continue
        url_part, rel_part = pieces
        if f'rel="{rel}"' in rel_part:
            return url_part.strip()[1:-1]
    return None


def page_number_from_url(url: Optional[str]) -> Optional[int]:
    if not url:
        return None
    parsed = urllib.parse.urlparse(url)
    query = urllib.parse.parse_qs(parsed.query)
    page_values = query.get("page")
    if not page_values:
        return None
    return int(page_values[0])


def parse_github_datetime(value: str) -> dt.datetime:
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def first_meaningful_sentence(readme_text: str) -> str:
    text = re.sub(r"```.*?```", " ", readme_text, flags=re.S)
    lines = []
    for line in text.splitlines():
        stripped = line.strip(" #>*-\t")
        if not stripped:
            continue
        if stripped.startswith(("!", "[!", "<")):
            continue
        if len(stripped) < 20:
            continue
        lines.append(stripped)
        if len(lines) >= 5:
            break
    merged = clean_text(" ".join(lines))
    if not merged:
        return ""
    pieces = re.split(r"(?<=[。.!?])\s+", merged)
    return clean_text(pieces[0])[:300]


def extract_external_links(readme_text: str, repo: dict) -> set[str]:
    links = set(re.findall(r"https?://[^\s\)\]\"'<>]+", readme_text))
    for value in [repo.get("homepage"), repo.get("html_url")]:
        if value:
            links.add(value)
    return {link.rstrip(".,;") for link in links}
