"""FastAPI router factory for multilingual sitemaps."""

from __future__ import annotations

import re
import time
from datetime import datetime
from typing import Sequence

from fastapi import APIRouter, HTTPException, Request, Response

from .config import SitemapConfig
from .provider import SitemapProvider
from .xml_builder import build_index, build_paginated, build_static, xml_response


def build_sitemap_router(
    config: SitemapConfig,
    provider: SitemapProvider,
    extra_index_sitemaps: Sequence[str] = (),
) -> APIRouter:
    """Build a FastAPI APIRouter exposing the multilingual sitemap endpoints.

    Args:
        config: Sitemap configuration (base URL, languages, page size, ...).
        provider: User-implemented data source for paginated entries.
        extra_index_sitemaps: Additional sitemap paths to list in the index
            (e.g. "/sitemap-categories.xml" served by a separate route).

    Returns:
        APIRouter ready to be mounted with `app.include_router(...)`.
    """
    router = APIRouter()

    count_cache: dict[str, tuple[float, int]] = {}
    page_lastmod_cache: dict[int, datetime] = {}
    state = {"page_lastmod_ts": 0.0}

    def cached_count() -> int:
        now = time.time()
        c = count_cache.get("n")
        if c and now - c[0] < config.count_cache_ttl_sec:
            return c[1]
        n = provider.total_count()
        count_cache["n"] = (now, n)
        return n

    def cached_page_lastmod() -> dict[int, datetime]:
        now = time.time()
        if page_lastmod_cache and now - state["page_lastmod_ts"] < config.page_lastmod_cache_ttl_sec:
            return page_lastmod_cache
        # Recompute per-page lastmod by asking provider for each known page.
        import math

        n = cached_count()
        pages = max(1, math.ceil(n / config.page_size))
        page_lastmod_cache.clear()
        for p in range(1, pages + 1):
            lm = provider.page_lastmod(p, config.page_size)
            if lm:
                page_lastmod_cache[p] = lm
        state["page_lastmod_ts"] = now
        return page_lastmod_cache

    # Path-pattern → FastAPI route conversion: {lang} and {page} become path params.
    paginated_route = re.sub(
        r"\{(\w+)\}", r"{\1}", config.sitemap_path_pattern
    )

    @router.get(config.index_path)
    @router.head(config.index_path)
    def sitemap_index(request: Request) -> Response:
        n = cached_count()
        lastmod = cached_page_lastmod()
        body = build_index(config, n, lastmod, extra_index_sitemaps)
        return xml_response(
            body, config, max_age=1800,
            accept_encoding=request.headers.get("accept-encoding", ""),
        )

    @router.get(config.static_sitemap_path)
    @router.head(config.static_sitemap_path)
    def sitemap_static(request: Request) -> Response:
        body = build_static(config, list(provider.static_pages()))
        return xml_response(
            body, config, max_age=86400,
            accept_encoding=request.headers.get("accept-encoding", ""),
        )

    @router.get(paginated_route)
    @router.head(paginated_route)
    def sitemap_paginated(lang: str, page: int, request: Request) -> Response:
        if lang not in config.languages:
            raise HTTPException(status_code=404, detail="unknown lang")
        if page < 1:
            raise HTTPException(status_code=404, detail="page out of range")

        entries = list(provider.paginated_urls(lang, page, config.page_size))
        if not entries:
            raise HTTPException(status_code=404, detail="page out of range")

        body, _count = build_paginated(config, entries, lang)
        if _count == 0:
            raise HTTPException(status_code=404, detail="page out of range")
        return xml_response(
            body, config, max_age=3600,
            accept_encoding=request.headers.get("accept-encoding", ""),
        )

    return router
