"""Smoke tests — import, route registration, XML generation."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

from fastapi import FastAPI
from fastapi.testclient import TestClient

from fastapi_multilingual_sitemap import (
    SitemapConfig,
    SitemapProvider,
    StaticPage,
    UrlEntry,
    build_sitemap_router,
)


class _FakeProvider(SitemapProvider):
    def total_count(self) -> int:
        return 3

    def paginated_urls(self, lang: str, page: int, page_size: int) -> Iterable[UrlEntry]:
        if page != 1:
            return []
        for i, slug in enumerate(["a", "b", "c"]):
            yield UrlEntry(
                per_language_urls={
                    "en": f"https://x.test/en/{slug}/",
                    "kr": f"https://x.test/kr/{slug}/",
                },
                lastmod=datetime(2026, 5, 1, 12, 0, tzinfo=timezone.utc),
            )

    def page_lastmod(self, page: int, page_size: int):
        return datetime(2026, 5, 1, 12, 0, tzinfo=timezone.utc)

    def static_pages(self):
        return [
            StaticPage(
                per_language_urls={"en": "https://x.test/en/", "kr": "https://x.test/kr/"},
                priority=1.0,
            )
        ]


def _app() -> FastAPI:
    cfg = SitemapConfig(
        base_url="https://x.test",
        languages=("en", "kr"),
        default_language="en",
        sitemap_path_pattern="/sitemap-pages-{lang}-{page}.xml",
    )
    app = FastAPI()
    app.include_router(build_sitemap_router(cfg, _FakeProvider()))
    return app


def test_index_returns_xml():
    client = TestClient(_app())
    r = client.get("/sitemap.xml")
    assert r.status_code == 200
    assert "<sitemapindex" in r.text
    assert "sitemap-pages-en-1.xml" in r.text
    assert "sitemap-pages-kr-1.xml" in r.text


def test_static_emits_alternates():
    client = TestClient(_app())
    r = client.get("/sitemap-static.xml")
    assert r.status_code == 200
    assert 'hreflang="en"' in r.text
    assert 'hreflang="x-default"' in r.text


def test_paginated_lists_urls():
    client = TestClient(_app())
    r = client.get("/sitemap-pages-en-1.xml")
    assert r.status_code == 200
    assert "https://x.test/en/a/" in r.text
    assert 'hreflang="kr"' in r.text


def test_paginated_404_on_unknown_lang():
    client = TestClient(_app())
    r = client.get("/sitemap-pages-zz-1.xml")
    assert r.status_code == 404
