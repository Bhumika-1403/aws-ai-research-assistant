import xml.etree.ElementTree as ET
from typing import Literal

import httpx

from app.schemas import ResearchPaper
from app.services.image_service import extract_search_terms

OPENALEX_API_URL = "https://api.openalex.org/works"
ARXIV_API_URL = "https://export.arxiv.org/api/query"
USER_AGENT = "AWS-AI-Research-Assistant/2.0 (Academic Learning Project; https://localhost)"


def _reconstruct_openalex_abstract(inverted_index: dict[str, list[int]] | None) -> str:
    if not inverted_index:
        return ""
    word_positions: list[tuple[int, str]] = []
    for word, positions in inverted_index.items():
        for pos in positions:
            word_positions.append((pos, word))
    word_positions.sort(key=lambda pair: pair[0])
    text = " ".join(word for _, word in word_positions)
    return text[:320].strip() + ("..." if len(text) > 320 else "")


class AcademicPaperProvider:
    """Retrieves real published research papers via OpenAlex and arXiv APIs."""

    def __init__(self, timeout_seconds: float = 10.0) -> None:
        self._timeout = timeout_seconds

    async def _search_openalex(self, query: str, limit: int) -> list[ResearchPaper]:
        params = {
            "search": query,
            "per-page": min(max(limit, 3), 15),
            "sort": "relevance_score:desc",
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.get(
                OPENALEX_API_URL,
                params=params,
                headers={"User-Agent": USER_AGENT},
            )
            response.raise_for_status()
            results = response.json().get("results") or []

        papers: list[ResearchPaper] = []
        seen_titles: set[str] = set()
        for idx, item in enumerate(results):
            title = " ".join(str(item.get("title") or "").split())
            if not title or title.lower() in seen_titles:
                continue
            seen_titles.add(title.lower())

            authorships = item.get("authorships") or []
            authors = [
                str((a.get("author") or {}).get("display_name") or "").strip()
                for a in authorships[:4]
                if (a.get("author") or {}).get("display_name")
            ]
            if len(authorships) > 4:
                authors.append("et al.")

            primary_loc = item.get("primary_location") or {}
            source_info = primary_loc.get("source") or {}
            venue = str(source_info.get("display_name") or "OpenAlex Indexed Work")

            doi = item.get("doi")
            landing_url = primary_loc.get("landing_page_url")
            url = str(doi or landing_url or item.get("id") or "").strip()
            if not url:
                continue

            oa_info = item.get("open_access") or {}
            pdf_url = primary_loc.get("pdf_url") or oa_info.get("oa_url")

            abstract = _reconstruct_openalex_abstract(item.get("abstract_inverted_index"))
            papers.append(
                ResearchPaper(
                    id=f"oa-{idx + 1}",
                    title=title,
                    authors=authors or ["Authors listed on publisher page"],
                    publication_year=item.get("publication_year"),
                    venue=venue,
                    abstract_excerpt=abstract or "Abstract not indexed; open paper link for full text.",
                    url=url,
                    pdf_url=str(pdf_url) if pdf_url else None,
                    cited_by_count=int(item.get("cited_by_count") or 0),
                    provider="OpenAlex",
                )
            )
            if len(papers) >= limit:
                break
        return papers

    async def _search_arxiv(self, query: str, limit: int) -> list[ResearchPaper]:
        params = {
            "search_query": f"all:{query}",
            "start": 0,
            "max_results": min(max(limit, 3), 12),
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.get(
                ARXIV_API_URL,
                params=params,
                headers={"User-Agent": USER_AGENT},
            )
            response.raise_for_status()
            xml_text = response.text

        ns = {"atom": "http://www.w3.org/2005/Atom"}
        root = ET.fromstring(xml_text)
        papers: list[ResearchPaper] = []

        for idx, entry in enumerate(root.findall("atom:entry", ns)):
            title = " ".join((entry.findtext("atom:title", "", ns) or "").split())
            abs_url = (entry.findtext("atom:id", "", ns) or "").strip()
            summary = " ".join((entry.findtext("atom:summary", "", ns) or "").split())
            published = (entry.findtext("atom:published", "", ns) or "").strip()
            if not title or not abs_url:
                continue

            authors = [
                " ".join((a.findtext("atom:name", "", ns) or "").split())
                for a in entry.findall("atom:author", ns)[:4]
            ]
            year = int(published[:4]) if len(published) >= 4 and published[:4].isdigit() else None

            pdf_url = None
            for link in entry.findall("atom:link", ns):
                if link.attrib.get("title") == "pdf":
                    pdf_url = link.attrib.get("href")
                    break

            papers.append(
                ResearchPaper(
                    id=f"arxiv-{idx + 1}",
                    title=title,
                    authors=[a for a in authors if a] or ["arXiv Author"],
                    publication_year=year,
                    venue="arXiv Preprint",
                    abstract_excerpt=(summary[:320] + ("..." if len(summary) > 320 else ""))
                    if summary
                    else "See arXiv abstract page.",
                    url=abs_url,
                    pdf_url=pdf_url,
                    cited_by_count=None,
                    provider="arXiv",
                )
            )
            if len(papers) >= limit:
                break
        return papers

    async def search_papers(
        self, topic: str, limit: int = 8, enabled: bool = True
    ) -> tuple[list[ResearchPaper], Literal["loaded", "empty", "error", "disabled"], str]:
        if not enabled:
            return [], "disabled", "Live academic paper lookup is disabled in Settings."

        keywords = extract_search_terms(topic, max_terms=6) or topic.strip()
        if not keywords:
            return [], "empty", "Provide a research topic to search academic papers."

        try:
            papers = await self._search_openalex(keywords, limit=limit)
            if not papers:
                papers = await self._search_arxiv(keywords, limit=limit)
            else:
                # Enrich with up to 2 arXiv results if OpenAlex returned very few
                if len(papers) < min(3, limit):
                    try:
                        arxiv_extra = await self._search_arxiv(keywords, limit=limit - len(papers))
                        seen = {p.title.lower() for p in papers}
                        for p in arxiv_extra:
                            if p.title.lower() not in seen:
                                papers.append(p)
                                seen.add(p.title.lower())
                    except Exception:
                        pass

            if not papers:
                return [], "empty", f"No live research papers matched '{keywords}'."
            return papers, "loaded", f"Retrieved {len(papers)} real research paper(s) for '{keywords}'."
        except Exception as exc:
            return (
                [],
                "error",
                f"Academic paper APIs are currently unreachable ({type(exc).__name__}).",
            )


paper_provider = AcademicPaperProvider()
