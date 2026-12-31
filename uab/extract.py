"""Minimal HTML extraction for HSE-SPB University news pages.

No third-party HTML parser is required. The benchmark does not redistribute
article texts; these helpers are used locally after the user runs ``fetch``.
"""

from __future__ import annotations

import html as html_lib
import re

SPACE_RE = re.compile(r"[ \t\r\f\v]+")
BLANK_RE = re.compile(r"\n{3,}")
BOILERPLATE_RE = re.compile(
    r"(?i)(файл[ыа]?\s+cookies|правила обработки персональных данных|"
    r"нашли опечатку|выделите её|ctrl\+enter|"
    r"отправки сообщений об орфографических|"
    r"справочная служба|карта зданий|контакты для журналистов|"
    r"при поддержке|шрифты hse|^\s*\+?[\d\s()\-]{7,}$|"
    r"^[^@\s]{1,40}@[^@\s]{2,40}(\.\w{2,})?$)"
)
ADDRESS_RE = re.compile(r"(?i)(^\s*\d{5,6}\b|\bул\.|\bкорп\.|\bлит\.|\bком\.\s*\d|\bд\.\s*\d)")


def clean_text(text: str) -> str:
    text = html_lib.unescape(text or "")
    text = text.replace("\xa0", " ").replace("\u2009", " ").replace("\u202f", " ")
    text = SPACE_RE.sub(" ", text)
    text = "\n".join(line.strip() for line in text.splitlines())
    return BLANK_RE.sub("\n\n", text).strip()


def strip_tags(html: str) -> str:
    html = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", html)
    html = re.sub(r"(?s)<!--.*?-->", " ", html)
    html = re.sub(r"(?i)<br\s*/?>", "\n", html)
    html = re.sub(r"(?i)</(p|div|li|h[1-6]|tr|article|section)>", "\n", html)
    html = re.sub(r"<[^>]+>", " ", html)
    return clean_text(html)


def _is_boilerplate(text: str) -> bool:
    text = (text or "").strip()
    if not text:
        return True
    if BOILERPLATE_RE.search(text):
        return True
    if len(text) < 120 and ADDRESS_RE.search(text):
        return True
    letters = sum(1 for char in text if char.isalpha())
    return letters < 12


def extract_article_title(html: str) -> str:
    """Title from h1, og:title, or <title>."""
    for pattern in (
        r"<h1[^>]*>(.*?)</h1>",
        r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)',
        r"<title[^>]*>(.*?)</title>",
    ):
        match = re.search(pattern, html or "", flags=re.S | re.I)
        if match:
            text = re.sub(r"<[^>]+>", " ", match.group(1))
            text = " ".join(html_lib.unescape(text).split())
            if len(text) >= 12:
                return text[:500]
    return ""


def extract_article_text(html: str, limit: int = 20000) -> str:
    """Extract the article body from an HTML page."""
    html = re.sub(
        r"(?is)<(script|style|noscript|svg|nav|header|footer|aside)[^>]*>.*?</\1>",
        " ",
        html,
    )
    for tag in ("article", "main"):
        match = re.search(rf"(?is)<{tag}[^>]*>(.*?)</{tag}>", html)
        if match:
            text = strip_tags(match.group(1))
            if len(text) >= 200:
                return text[:limit]
    paragraphs = re.findall(r"(?is)<p[^>]*>(.*?)</p>", html)
    if paragraphs:
        cleaned = []
        for paragraph in paragraphs:
            lines = [line.strip() for line in strip_tags(paragraph).split("\n")]
            kept = [line for line in lines if line and not _is_boilerplate(line)]
            if kept:
                cleaned.append("\n".join(kept))
        text = clean_text("\n\n".join(cleaned))
        if len(text) >= 200:
            return text[:limit]
    return strip_tags(html)[:limit]
