# fastapi-multilingual-sitemap

> Dynamic, paginated, hreflang-aware sitemap routes for FastAPI applications.

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![License](https://img.shields.io/badge/license-MIT-green)

## What it does

Generates Google-compliant XML sitemaps for multilingual sites with hundreds of thousands of URLs. Handles the sitemap-index, per-language paginated children (50,000 URLs each), correct per-page `<lastmod>` caching, `xhtml:link rel="alternate"` hreflang entries, and gzip compression — all behind a swappable `SitemapProvider` so the library never touches your database directly.

## Why this exists

Originally built for an arxiv paper aggregator project with ~388k dynamic pages in 2 languages. The original implementation lived in `backend/server/sitemap_router.py` and was hard-coded to one schema and one base URL. This package generalizes it: define a `SitemapProvider`, plug in any data source, and the router handles the rest.

The single most important detail that took weeks to get right: **per-page `MAX(lastmod)` caching**. A moving "now" lastmod causes Google to re-crawl children indefinitely without discovering new URLs. This library bakes that lesson in.

## Installation

```bash
pip install git+https://github.com/ilikeafrica/fastapi-multilingual-sitemap.git
```

(Not on PyPI yet. Install from GitHub directly.)

## Quick start

```python
from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi_multilingual_sitemap import (
    SitemapConfig, SitemapProvider, UrlEntry, build_sitemap_router,
)

class MyProvider(SitemapProvider):
    def total_count(self):
        return 1234

    def paginated_urls(self, lang, page, page_size):
        # Yield UrlEntry objects ordered deterministically.
        for slug in fetch_slugs(page, page_size):
            yield UrlEntry(
                per_language_urls={
                    "en": f"https://example.com/en/posts/{slug}/",
                    "kr": f"https://example.com/kr/posts/{slug}/",
                },
                lastmod=datetime.now(timezone.utc),
            )

    def page_lastmod(self, page, page_size):
        return fetch_max_lastmod_for_page(page, page_size)

cfg = SitemapConfig(
    base_url="https://example.com",
    languages=("en", "kr"),
    default_language="en",
)
app = FastAPI()
app.include_router(build_sitemap_router(cfg, MyProvider()))
```

This mounts:

- `GET /sitemap.xml` — sitemap-index
- `GET /sitemap-static.xml` — static pages
- `GET /sitemap-pages-{lang}-{page}.xml` — paginated children

## API

| Symbol | Purpose |
|---|---|
| `SitemapConfig` | Frozen dataclass with `base_url`, `languages`, `page_size`, etc. |
| `SitemapProvider` | Abstract class to implement: `total_count`, `paginated_urls`, `page_lastmod`, `static_pages`. |
| `UrlEntry` | One paginated URL with per-language URLs and `lastmod`. |
| `StaticPage` | One static page with per-language URLs. |
| `build_sitemap_router(config, provider, extra_index_sitemaps=())` | Returns a FastAPI `APIRouter`. |

## Configuration

| Option | Default | Notes |
|---|---|---|
| `base_url` | required | No trailing slash. |
| `languages` | `("en",)` | Order is preserved in output. |
| `default_language` | `"en"` | Must be in `languages`. Used for `hreflang="x-default"`. |
| `page_size` | `50000` | Google's per-sitemap URL limit. |
| `count_cache_ttl_sec` | `600` | How long to cache `total_count()`. |
| `page_lastmod_cache_ttl_sec` | `3600` | How long to cache per-page `MAX(lastmod)`. |
| `gzip_threshold_bytes` | `4096` | Skip gzip below this size. |
| `sitemap_path_pattern` | `"/sitemap-pages-{lang}-{page}.xml"` | Must contain both placeholders. |
| `static_sitemap_path` | `"/sitemap-static.xml"` | |
| `index_path` | `"/sitemap.xml"` | |

## Limitations / Non-goals

- Does NOT generate Atom or RSS feeds.
- Does NOT include `<image:image>` or `<news:news>` extensions (out of scope for v0.1).
- Does NOT manage robots.txt — link to `/sitemap.xml` yourself.
- Does NOT validate that returned `per_language_urls` are absolute URLs — provider responsibility.
- Caching is process-local (in-memory). For multi-worker deployments behind a reverse proxy, rely on the `Cache-Control` header sent to the proxy.

## License

MIT — see LICENSE.
