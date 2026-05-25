"""fastapi-multilingual-sitemap — dynamic, paginated, hreflang-aware sitemaps for FastAPI."""

from .config import SitemapConfig
from .provider import SitemapProvider, UrlEntry, StaticPage
from .router import build_sitemap_router

__all__ = [
    "SitemapConfig",
    "SitemapProvider",
    "UrlEntry",
    "StaticPage",
    "build_sitemap_router",
]

__version__ = "0.1.0"
