"""XML builders for sitemap-index, static sitemap, and paginated sitemaps."""

from __future__ import annotations

import gzip as _gzip
from datetime import datetime, timezone
from typing import Iterable, Mapping, Sequence

from fastapi import Response

from .config import SitemapConfig
from .provider import StaticPage, UrlEntry


def iso_utc(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def xml_response(
    body: str,
    cfg: SitemapConfig,
    max_age: int,
    accept_encoding: str = "",
) -> Response:
    headers = {
        "Cache-Control": f"public, max-age={max_age}",
        "X-Robots-Tag": "noindex",
        "Vary": "Accept-Encoding",
    }
    raw = body.encode("utf-8")
    if "gzip" in accept_encoding.lower() and len(raw) > cfg.gzip_threshold_bytes:
        raw = _gzip.compress(raw, compresslevel=6)
        headers["Content-Encoding"] = "gzip"
    return Response(
        content=raw,
        media_type="application/xml; charset=utf-8",
        headers=headers,
    )


def build_index(
    cfg: SitemapConfig,
    n_entries: int,
    page_lastmod: Mapping[int, datetime],
    extra_sitemaps: Sequence[str] = (),
) -> str:
    import math

    pages = max(1, math.ceil(n_entries / cfg.page_size))
    daily_anchor = iso_utc(datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0))
    newest = page_lastmod.get(1)
    newest_str = iso_utc(newest) if newest else daily_anchor

    parts: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    parts.append(
        f"  <sitemap><loc>{cfg.base_url}{cfg.static_sitemap_path}</loc>"
        f"<lastmod>{daily_anchor}</lastmod></sitemap>"
    )
    for extra_path in extra_sitemaps:
        parts.append(
            f"  <sitemap><loc>{cfg.base_url}{extra_path}</loc>"
            f"<lastmod>{newest_str}</lastmod></sitemap>"
        )
    for lang in cfg.languages:
        for i in range(1, pages + 1):
            lm_dt = page_lastmod.get(i)
            lm = iso_utc(lm_dt) if lm_dt else newest_str
            path = cfg.sitemap_path_pattern.format(lang=lang, page=i)
            parts.append(
                f"  <sitemap><loc>{cfg.base_url}{path}</loc>"
                f"<lastmod>{lm}</lastmod></sitemap>"
            )
    parts.append("</sitemapindex>")
    return "\n".join(parts)


def _alternates(cfg: SitemapConfig, per_lang: Mapping[str, str]) -> list[str]:
    out: list[str] = []
    for alt in cfg.languages:
        if alt in per_lang:
            out.append(
                f'    <xhtml:link rel="alternate" hreflang="{alt}" href="{per_lang[alt]}"/>'
            )
    if cfg.default_language in per_lang:
        out.append(
            f'    <xhtml:link rel="alternate" hreflang="x-default" '
            f'href="{per_lang[cfg.default_language]}"/>'
        )
    return out


def build_static(cfg: SitemapConfig, pages: Sequence[StaticPage]) -> str:
    parts: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    ]
    seen: set[str] = set()
    for entry in pages:
        for lang in cfg.languages:
            if lang not in entry.per_language_urls:
                continue
            loc = entry.per_language_urls[lang]
            if loc in seen:
                continue
            seen.add(loc)
            parts.append("  <url>")
            parts.append(f"    <loc>{loc}</loc>")
            parts.extend(_alternates(cfg, entry.per_language_urls))
            if entry.priority is not None:
                parts.append(f"    <priority>{entry.priority}</priority>")
            if entry.changefreq:
                parts.append(f"    <changefreq>{entry.changefreq}</changefreq>")
            parts.append("  </url>")
    parts.append("</urlset>")
    return "\n".join(parts)


def build_paginated(cfg: SitemapConfig, entries: Iterable[UrlEntry], lang: str) -> str:
    parts: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    ]
    count = 0
    for entry in entries:
        if lang not in entry.per_language_urls:
            continue
        count += 1
        loc = entry.per_language_urls[lang]
        parts.append("  <url>")
        parts.append(f"    <loc>{loc}</loc>")
        parts.append(f"    <lastmod>{iso_utc(entry.lastmod)}</lastmod>")
        parts.extend(_alternates(cfg, entry.per_language_urls))
        if entry.changefreq:
            parts.append(f"    <changefreq>{entry.changefreq}</changefreq>")
        if entry.priority is not None:
            parts.append(f"    <priority>{entry.priority}</priority>")
        parts.append("  </url>")
    parts.append("</urlset>")
    return "\n".join(parts), count
