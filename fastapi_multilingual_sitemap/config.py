"""Configuration objects for the sitemap router."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence


@dataclass(frozen=True)
class SitemapConfig:
    """User-supplied configuration for the sitemap router.

    Attributes:
        base_url: Absolute base URL (no trailing slash), e.g. "https://example.com".
        languages: Tuple of language codes to emit (e.g. ("en", "kr")).
        default_language: hreflang="x-default" target language.
        page_size: Max URLs per paginated sitemap (Google limit is 50,000).
        count_cache_ttl_sec: How long to cache the total URL count.
        page_lastmod_cache_ttl_sec: How long to cache per-page lastmod values.
        gzip_threshold_bytes: Payloads smaller than this skip gzip.
        sitemap_path_pattern: URL pattern of the per-language paginated sitemap.
            Must contain {lang} and {page} placeholders.
        static_sitemap_path: Path for the static sitemap.
        index_path: Path for the sitemap index.
    """

    base_url: str
    languages: Sequence[str] = ("en",)
    default_language: str = "en"
    page_size: int = 50_000
    count_cache_ttl_sec: int = 600
    page_lastmod_cache_ttl_sec: int = 3600
    gzip_threshold_bytes: int = 4096
    sitemap_path_pattern: str = "/sitemap-pages-{lang}-{page}.xml"
    static_sitemap_path: str = "/sitemap-static.xml"
    index_path: str = "/sitemap.xml"

    def __post_init__(self) -> None:
        if self.default_language not in self.languages:
            raise ValueError(
                f"default_language={self.default_language!r} must be in languages={self.languages!r}"
            )
        if self.page_size < 1:
            raise ValueError("page_size must be >= 1")
        if "{lang}" not in self.sitemap_path_pattern or "{page}" not in self.sitemap_path_pattern:
            raise ValueError("sitemap_path_pattern must contain both {lang} and {page}")
