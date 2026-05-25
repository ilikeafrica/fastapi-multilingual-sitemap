"""Example: PostgreSQL-backed SitemapProvider.

This is an illustration — adapt the SQL and table names to your schema.
Run via `uvicorn examples.postgres_provider:app --reload`.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Iterable

import psycopg2
import psycopg2.extras
from fastapi import FastAPI

from fastapi_multilingual_sitemap import (
    SitemapConfig,
    SitemapProvider,
    StaticPage,
    UrlEntry,
    build_sitemap_router,
)


class PostgresProvider(SitemapProvider):
    def __init__(self, dsn: str, base_url: str, languages: tuple[str, ...]):
        self.dsn = dsn
        self.base_url = base_url
        self.languages = languages

    def _conn(self):
        return psycopg2.connect(self.dsn)

    def total_count(self) -> int:
        with self._conn() as c, c.cursor() as cur:
            cur.execute("SELECT count(*) FROM posts WHERE published_at IS NOT NULL")
            return cur.fetchone()[0]

    def paginated_urls(self, lang: str, page: int, page_size: int) -> Iterable[UrlEntry]:
        offset = (page - 1) * page_size
        with self._conn() as c, c.cursor() as cur:
            cur.execute(
                "SELECT slug, published_at, updated_at "
                "FROM posts WHERE published_at IS NOT NULL "
                "ORDER BY published_at DESC, slug ASC OFFSET %s LIMIT %s",
                (offset, page_size),
            )
            for slug, pub, upd in cur.fetchall():
                yield UrlEntry(
                    per_language_urls={
                        lg: f"{self.base_url}/{lg}/posts/{slug}/" for lg in self.languages
                    },
                    lastmod=upd or pub,
                    changefreq="monthly",
                    priority=0.6,
                )

    def page_lastmod(self, page: int, page_size: int) -> datetime | None:
        offset = (page - 1) * page_size
        with self._conn() as c, c.cursor() as cur:
            cur.execute(
                "SELECT MAX(updated_at) FROM ("
                "  SELECT updated_at FROM posts WHERE published_at IS NOT NULL "
                "  ORDER BY published_at DESC, slug ASC OFFSET %s LIMIT %s"
                ") t",
                (offset, page_size),
            )
            (m,) = cur.fetchone()
            return m

    def static_pages(self):
        return [
            StaticPage(
                per_language_urls={lg: f"{self.base_url}/{lg}/" for lg in self.languages},
                priority=1.0,
                changefreq="daily",
            ),
            StaticPage(
                per_language_urls={lg: f"{self.base_url}/{lg}/about/" for lg in self.languages},
                priority=0.7,
                changefreq="weekly",
            ),
        ]


def build_app() -> FastAPI:
    cfg = SitemapConfig(
        base_url=os.environ.get("BASE_URL", "https://example.com"),
        languages=("en", "kr"),
        default_language="en",
        sitemap_path_pattern="/sitemap-posts-{lang}-{page}.xml",
    )
    provider = PostgresProvider(
        dsn=os.environ["POSTGRES_DSN"],
        base_url=cfg.base_url,
        languages=tuple(cfg.languages),
    )
    app = FastAPI()
    app.include_router(build_sitemap_router(cfg, provider))
    return app


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(build_app(), host="0.0.0.0", port=8000)
