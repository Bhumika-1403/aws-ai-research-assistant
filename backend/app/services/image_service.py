import html
import re
from typing import Literal, Protocol

import httpx

from app.schemas import ImageReference

WIKIMEDIA_API_URL = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "AWS-AI-Research-Assistant/2.0 (Learning Project; https://localhost)"

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does",
    "explain", "for", "from", "how", "in", "into", "is", "it", "of", "on",
    "or", "should", "that", "the", "their", "this", "to", "using", "what",
    "when", "where", "which", "who", "why", "with", "work", "works",
}

ALLOWED_IMAGE_MIMES = {"image/jpeg", "image/png", "image/webp"}


def extract_search_terms(question: str, max_terms: int = 5) -> str:
    """Extract clean, high-signal search keywords from a natural-language question."""
    words = re.findall(r"[A-Za-z0-9\-]+", question)
    filtered = [w for w in words if w.lower() not in STOPWORDS and len(w) > 1]
    if not filtered:
        filtered = words
    return " ".join(filtered[:max_terms])


def _strip_html(raw: str | None) -> str:
    if not raw:
        return ""
    cleaned = re.sub(r"<[^>]+>", " ", raw)
    return " ".join(html.unescape(cleaned).split())


class ImageProvider(Protocol):
    """Modular image retrieval interface for plugging in multiple visual sources."""

    async def search_images(
        self, query: str, limit: int = 4
    ) -> tuple[list[ImageReference], Literal["loaded", "empty", "error", "disabled"], str]: ...


class WikimediaImageProvider:
    """Fetches real visual references and attributions from the Wikimedia Commons API."""

    def __init__(self, timeout_seconds: float = 8.0) -> None:
        self._timeout = timeout_seconds

    async def _query_commons(
        self, client: httpx.AsyncClient, search_query: str, limit: int
    ) -> list[ImageReference]:
        params = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrsearch": search_query,
            "gsrnamespace": 6,  # File: namespace
            "gsrlimit": min(max(limit * 3, 8), 20),
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": 640,
        }
        response = await client.get(
            WIKIMEDIA_API_URL,
            params=params,
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
        payload = response.json()
        pages = (payload.get("query") or {}).get("pages") or {}

        results: list[ImageReference] = []
        seen_urls: set[str] = set()
        seen_titles: set[str] = set()

        for page_id, page in sorted(pages.items(), key=lambda item: item[1].get("index", 999)):
            raw_title = str(page.get("title") or "")
            clean_title = raw_title.removeprefix("File:")
            clean_title = re.sub(r"\.[A-Za-z0-9]+$", "", clean_title).replace("_", " ").strip()
            if not clean_title or clean_title.lower() in seen_titles:
                continue

            info_list = page.get("imageinfo") or []
            if not info_list:
                continue
            info = info_list[0]

            mime = str(info.get("mime") or "").lower()
            if mime not in ALLOWED_IMAGE_MIMES:
                continue

            width = info.get("width") or 0
            height = info.get("height") or 0
            if width < 160 or height < 120:
                continue

            thumb_url = info.get("thumburl") or info.get("url")
            original_url = info.get("url")
            page_url = info.get("descriptionurl")
            if not thumb_url or not original_url or not page_url:
                continue
            if original_url in seen_urls:
                continue

            extmeta = info.get("extmetadata") or {}
            artist = _strip_html((extmeta.get("Artist") or {}).get("value")) or "Wikimedia Commons Contributor"
            license_name = _strip_html((extmeta.get("LicenseShortName") or {}).get("value")) or "Open License (see page)"
            attribution = f"{artist} ({license_name})"

            seen_urls.add(original_url)
            seen_titles.add(clean_title.lower())
            results.append(
                ImageReference(
                    id=f"wm-{page_id}",
                    title=clean_title,
                    thumbnail_url=str(thumb_url),
                    original_url=str(original_url),
                    page_url=str(page_url),
                    source="Wikimedia Commons",
                    attribution=attribution,
                    license=license_name,
                    width=int(width) if width else None,
                    height=int(height) if height else None,
                )
            )
            if len(results) >= limit:
                break

        return results

    async def search_images(
        self, query: str, limit: int = 4
    ) -> tuple[list[ImageReference], Literal["loaded", "empty", "error", "disabled"], str]:
        keywords = extract_search_terms(query, max_terms=4)
        if not keywords:
            return [], "empty", "No searchable keywords found for visual reference lookup."

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                images = await self._query_commons(client, keywords, limit=limit)
                if not images:
                    broad_query = extract_search_terms(query, max_terms=2)
                    if broad_query and broad_query != keywords:
                        images = await self._query_commons(client, broad_query, limit=limit)

            if not images:
                return (
                    [],
                    "empty",
                    f"No verified Wikimedia Commons images matched '{keywords}'.",
                )
            return images, "loaded", f"Retrieved {len(images)} visual reference(s) from Wikimedia Commons."
        except httpx.HTTPError as exc:
            return (
                [],
                "error",
                f"Wikimedia Commons image service is currently unreachable ({type(exc).__name__}).",
            )


class ImageRetrievalService:
    """Facade coordinating modular image providers."""

    def __init__(self, provider: ImageProvider | None = None) -> None:
        self._provider = provider or WikimediaImageProvider()

    async def fetch_for_question(
        self, question: str, limit: int = 4, enabled: bool = True
    ) -> tuple[list[ImageReference], Literal["loaded", "empty", "error", "disabled"], str]:
        if not enabled:
            return [], "disabled", "Wikimedia Commons image fetching is turned off in Settings."
        return await self._provider.search_images(question, limit=limit)

    async def check_reachable(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(
                    WIKIMEDIA_API_URL,
                    params={"action": "query", "meta": "siteinfo", "format": "json"},
                    headers={"User-Agent": USER_AGENT},
                )
                return resp.status_code == 200
        except httpx.HTTPError:
            return False


image_retrieval_service = ImageRetrievalService()
