"""Abstract provider that the user implements to plug in their data source."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable, Mapping, Sequence


@dataclass(frozen=True)
class UrlEntry:
    """A single URL to include in a paginated sitemap.

    Attributes:
        per_language_urls: Mapping of language code -> absolute URL for this entry.
            Keys must cover every language declared in SitemapConfig.languages
            (extra keys are ignored).
        lastmod: Last-modified timestamp. Used both in <lastmod> and in the
            per-page MAX(lastmod) cache.
        changefreq: Optional <changefreq> hint (e.g. "monthly").
        priority: Optional <priority> hint (e.g. 0.6).
    """

    per_language_urls: Mapping[str, str]
    lastmod: datetime
    changefreq: str | None = "monthly"
    priority: float | None = 0.6


@dataclass(frozen=True)
class StaticPage:
    """A static (non-paginated) page entry.

    per_language_urls maps language code -> URL. Languages may be omitted if
    the page is language-agnostic (e.g. site-wide "/robots.txt").
    """

    per_language_urls: Mapping[str, str]
    changefreq: str | None = "weekly"
    priority: float | None = 0.7


class SitemapProvider(ABC):
    """Implement this to feed your sitemap from any data source.

    See examples/postgres_provider.py for a concrete PostgreSQL implementation.
    """

    @abstractmethod
    def total_count(self) -> int:
        """Total number of paginated URL entries across all pages."""

    @abstractmethod
    def paginated_urls(self, lang: str, page: int, page_size: int) -> Iterable[UrlEntry]:
        """Yield UrlEntry items for (lang, page).

        Implementations should return entries deterministically ordered so that
        page numbers stay stable between calls.
        """

    @abstractmethod
    def page_lastmod(self, page: int, page_size: int) -> datetime | None:
        """Return MAX(lastmod) for the given page, or None if empty.

        Critical for SEO: a moving "now" lastmod causes Google to re-crawl
        children indefinitely without discovering URLs.
        """

    def static_pages(self) -> Sequence[StaticPage]:
        """Optional: return additional static pages for sitemap-static.xml."""
        return ()
