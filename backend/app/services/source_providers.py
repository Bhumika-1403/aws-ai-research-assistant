from dataclasses import dataclass
from urllib.parse import urlparse

import httpx

from app.config import Settings
from app.schemas import ResearchDepth, SourceCitation
from app.services.image_service import extract_search_terms

TAVILY_SEARCH_URL = "https://api.tavily.com/search"
WIKIPEDIA_API_URL = "https://en.wikipedia.org/w/api.php"
USER_AGENT = "AWS-AI-Research-Assistant/2.0 (Learning Project; https://localhost)"


@dataclass
class SourceRetrievalResult:
    """Result from modular source providers including provenance metadata."""

    sources: list[SourceCitation]
    provider_label: str
    used_simulated_fallback: bool
    note: str


def _domain_publisher(url: str) -> str:
    host = urlparse(url).netloc.lower().removeprefix("www.")
    return host or "Web Source"


class TavilySourceProvider:
    """Web research provider backed by Tavily Search API when TAVILY_API_KEY is configured."""

    def __init__(self, api_key: str, timeout_seconds: float = 10.0) -> None:
        self._api_key = api_key.strip()
        self._timeout = timeout_seconds

    @property
    def is_configured(self) -> bool:
        return bool(self._api_key)

    async def search(self, question: str, limit: int) -> list[SourceCitation]:
        if not self._api_key:
            return []

        payload = {
            "api_key": self._api_key,
            "query": question,
            "search_depth": "advanced" if limit >= 5 else "basic",
            "max_results": limit,
            "include_answer": False,
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(TAVILY_SEARCH_URL, json=payload)
            response.raise_for_status()
            data = response.json()

        raw_results = data.get("results") or []
        citations: list[SourceCitation] = []
        for idx, item in enumerate(raw_results[:limit], start=1):
            url = str(item.get("url") or "").strip()
            title = str(item.get("title") or "").strip()
            snippet = str(item.get("content") or "").strip()
            if not url or not title:
                continue
            score = float(item.get("score") or max(0.65, 0.96 - (idx - 1) * 0.05))
            citations.append(
                SourceCitation(
                    id=f"tavily-{idx}",
                    citation_number=idx,
                    title=title,
                    url=url,
                    publisher=_domain_publisher(url),
                    published_date=item.get("published_date") or None,
                    source_type="web",
                    is_simulated=False,
                    relevance_score=min(max(score, 0.0), 1.0),
                    snippet=snippet[:320] or "Excerpt retrieved via Tavily Search.",
                )
            )
        return citations


class WikipediaSourceProvider:
    """Reference fallback using the live Wikipedia REST/Action API."""

    def __init__(self, timeout_seconds: float = 8.0) -> None:
        self._timeout = timeout_seconds

    async def _search_titles(
        self, client: httpx.AsyncClient, query: str, limit: int
    ) -> list[str]:
        resp = await client.get(
            WIKIPEDIA_API_URL,
            params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srlimit": limit,
                "format": "json",
            },
            headers={"User-Agent": USER_AGENT},
        )
        resp.raise_for_status()
        items = ((resp.json().get("query") or {}).get("search")) or []
        return [str(item["title"]) for item in items if item.get("title")]

    async def search(self, question: str, limit: int) -> list[SourceCitation]:
        keywords = extract_search_terms(question, max_terms=5)
        if not keywords:
            return []

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            titles = await self._search_titles(client, keywords, limit=limit)
            if not titles:
                short_query = extract_search_terms(question, max_terms=2)
                if short_query and short_query != keywords:
                    titles = await self._search_titles(client, short_query, limit=limit)

            if not titles:
                return []

            detail_resp = await client.get(
                WIKIPEDIA_API_URL,
                params={
                    "action": "query",
                    "prop": "extracts|info",
                    "exintro": 1,
                    "explaintext": 1,
                    "exsentences": 3,
                    "inprop": "url",
                    "titles": "|".join(titles[:limit]),
                    "format": "json",
                },
                headers={"User-Agent": USER_AGENT},
            )
            detail_resp.raise_for_status()
            pages = ((detail_resp.json().get("query") or {}).get("pages")) or {}

        page_map = {str(p.get("title")): p for p in pages.values() if p.get("title")}
        citations: list[SourceCitation] = []
        for idx, title in enumerate(titles[:limit], start=1):
            page = page_map.get(title)
            if not page:
                continue
            url = str(page.get("fullurl") or "").strip()
            extract = " ".join(str(page.get("extract") or "").split())
            if not url or not extract:
                continue
            citations.append(
                SourceCitation(
                    id=f"wiki-{page.get('pageid', idx)}",
                    citation_number=idx,
                    title=title,
                    url=url,
                    publisher="Wikipedia",
                    published_date=None,
                    source_type="encyclopedia",
                    is_simulated=False,
                    relevance_score=round(max(0.70, 0.94 - (idx - 1) * 0.05), 2),
                    snippet=extract[:320],
                )
            )
        return citations

    async def check_reachable(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(
                    WIKIPEDIA_API_URL,
                    params={"action": "query", "meta": "siteinfo", "format": "json"},
                    headers={"User-Agent": USER_AGENT},
                )
                return resp.status_code == 200
        except httpx.HTTPError:
            return False


MOCK_SOURCE_CATALOG: list[tuple[tuple[str, ...], list[tuple[str, str, str, str, float, str]]]] = [
    (
        ("bedrock", "aws", "cloud", "lambda", "s3", "iam", "rds", "serverless"),
        [
            (
                "Amazon Bedrock User Guide — Model Invocation & Converse API",
                "https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html",
                "AWS Documentation (Simulated Reference)",
                "2026-08-14",
                0.95,
                "Explains how backend services invoke foundation models securely through a unified Converse API.",
            ),
            (
                "AWS Well-Architected Framework — Generative AI Lens",
                "https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html",
                "AWS Architecture Center (Simulated Reference)",
                "2026-09-02",
                0.92,
                "Covers operational excellence, IAM least-privilege boundaries, cost guardrails, and prompt validation.",
            ),
            (
                "Boto3 Documentation — BedrockRuntime Client",
                "https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-runtime.html",
                "AWS SDK for Python (Simulated Reference)",
                "2026-10-11",
                0.89,
                "Reference for calling invoke_model and converse from Python backends such as FastAPI.",
            ),
            (
                "IAM Best Practices for Local & Cloud Workloads",
                "https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html",
                "AWS Security Docs (Simulated Reference)",
                "2026-07-19",
                0.86,
                "Recommends temporary credentials, AWS CLI SSO profiles, and keeping static keys out of source control.",
            ),
            (
                "Amazon RDS & S3 Architecture Patterns",
                "https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Welcome.html",
                "AWS Database Docs (Simulated Reference)",
                "2026-06-25",
                0.83,
                "Describes separating structured relational metadata in RDS from large document artifacts in S3.",
            ),
            (
                "Securing FastAPI Microservices Behind API Gateway",
                "https://docs.aws.amazon.com/apigateway/latest/developerguide/welcome.html",
                "AWS API Gateway Docs (Simulated Reference)",
                "2026-05-30",
                0.80,
                "Shows how throttling, CORS policies, and TLS termination protect backend AI endpoints.",
            ),
        ],
    ),
    (
        ("react", "vite", "fastapi", "python", "api", "three", "3d", "sqlite"),
        [
            (
                "FastAPI Official Documentation — Request Body & Validation",
                "https://fastapi.tiangolo.com/tutorial/body/",
                "FastAPI Docs (Simulated Reference)",
                "2026-09-18",
                0.94,
                "Demonstrates how Pydantic models enforce input constraints and generate OpenAPI schemas.",
            ),
            (
                "Vite Guide — Server Options & Backend Proxy",
                "https://vite.dev/config/server-options.html",
                "Vite Documentation (Simulated Reference)",
                "2026-08-22",
                0.91,
                "Details how server.proxy routes local frontend API calls to a separate backend server.",
            ),
            (
                "React Documentation — Managing State & Effects",
                "https://react.dev/learn/managing-state",
                "React Docs (Simulated Reference)",
                "2026-09-05",
                0.88,
                "Best practices for lifting shared state, handling async submissions, and building reusable components.",
            ),
            (
                "Three.js Manual — WebGL Fundamentals",
                "https://threejs.org/manual/",
                "Three.js Docs (Simulated Reference)",
                "2026-07-12",
                0.85,
                "Covers lightweight WebGL scene setup, camera framing, geometry optimization, and clean disposal.",
            ),
            (
                "Pydantic Settings Management",
                "https://docs.pydantic.dev/latest/concepts/pydantic_settings/",
                "Pydantic Docs (Simulated Reference)",
                "2026-06-14",
                0.82,
                "Explains typed environment variable loading with .env files and safe default values.",
            ),
            (
                "SQLite in Python — Persistent Local Storage",
                "https://docs.python.org/3/library/sqlite3.html",
                "Python Docs (Simulated Reference)",
                "2026-05-09",
                0.79,
                "Shows how Python's built-in sqlite3 module persists structured data locally before migrating to RDS.",
            ),
        ],
    ),
]

DEFAULT_MOCK_SOURCES: list[tuple[str, str, str, str, float, str]] = [
    (
        "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
        "https://arxiv.org/abs/2005.11401",
        "arXiv (Simulated Reference)",
        "2025-11-10",
        0.92,
        "Foundational paper showing how grounding language model outputs in retrieved documents improves accuracy.",
    ),
    (
        "NIST AI Risk Management Framework",
        "https://www.nist.gov/itl/ai-risk-management-framework",
        "NIST (Simulated Reference)",
        "2026-04-03",
        0.89,
        "Outlines transparency, source traceability, and human verification practices for AI workflows.",
    ),
    (
        "Amazon Bedrock — Foundation Model Evaluation Guide",
        "https://docs.aws.amazon.com/bedrock/latest/userguide/model-evaluation.html",
        "AWS Documentation (Simulated Reference)",
        "2026-08-29",
        0.86,
        "Explains how teams benchmark accuracy, latency, and citation faithfulness before deploying models.",
    ),
    (
        "OWASP Top 10 for Large Language Model Applications",
        "https://owasp.org/www-project-top-10-for-large-language-model-applications/",
        "OWASP (Simulated Reference)",
        "2026-09-14",
        0.82,
        "Highlights prompt validation, output handling, and credential isolation best practices.",
    ),
    (
        "Building Observable AI Applications",
        "https://opentelemetry.io/docs/",
        "OpenTelemetry (Simulated Reference)",
        "2026-07-08",
        0.79,
        "Covers tracking request latency, mode metadata, and error paths across web services.",
    ),
    (
        "Evaluating Citation Faithfulness in AI Assistants",
        "https://aclanthology.org/",
        "ACL Anthology (Simulated Reference)",
        "2026-03-17",
        0.76,
        "Discusses metrics for verifying that generated summaries accurately reflect cited snippets.",
    ),
]


class MockSourceProvider:
    """Offline fallback returning explicitly labeled simulated references."""

    def search(self, question: str, limit: int) -> list[SourceCitation]:
        lowered = question.lower()
        selected = DEFAULT_MOCK_SOURCES
        for keywords, entries in MOCK_SOURCE_CATALOG:
            if any(kw in lowered for kw in keywords):
                selected = entries
                break

        return [
            SourceCitation(
                id=f"sim-{idx}",
                citation_number=idx,
                title=title,
                url=url,
                publisher=publisher,
                published_date=published_date,
                source_type="simulated_mock",
                is_simulated=True,
                relevance_score=score,
                snippet=snippet,
            )
            for idx, (title, url, publisher, published_date, score, snippet) in enumerate(
                selected[:limit], start=1
            )
        ]


class ResearchSourceManager:
    """Selects real Tavily / Wikipedia sources first, falling back to clearly labeled mock sources."""

    def __init__(self) -> None:
        self.wikipedia = WikipediaSourceProvider()
        self.mock = MockSourceProvider()

    async def retrieve_sources(
        self,
        question: str,
        depth: ResearchDepth,
        settings: Settings,
        enable_web_sources: bool = True,
    ) -> SourceRetrievalResult:
        limit = {ResearchDepth.quick: 3, ResearchDepth.standard: 4, ResearchDepth.deep: 6}[depth]

        if enable_web_sources:
            tavily = TavilySourceProvider(settings.tavily_api_key)
            if tavily.is_configured:
                try:
                    tavily_results = await tavily.search(question, limit=limit)
                    if tavily_results:
                        return SourceRetrievalResult(
                            sources=tavily_results,
                            provider_label="Tavily Web Search",
                            used_simulated_fallback=False,
                            note=f"Retrieved {len(tavily_results)} live web source(s) via Tavily Search API.",
                        )
                except httpx.HTTPError:
                    pass

            try:
                wiki_results = await self.wikipedia.search(question, limit=limit)
                if wiki_results:
                    return SourceRetrievalResult(
                        sources=wiki_results,
                        provider_label="Wikipedia API",
                        used_simulated_fallback=False,
                        note=f"Retrieved {len(wiki_results)} live reference article(s) from Wikipedia.",
                    )
            except httpx.HTTPError:
                pass

        mock_results = self.mock.search(question, limit=limit)
        reason = (
            "Live web sources disabled in Settings"
            if not enable_web_sources
            else "Live web providers unavailable or returned no results"
        )
        return SourceRetrievalResult(
            sources=mock_results,
            provider_label="Simulated Mock Fallback",
            used_simulated_fallback=True,
            note=f"{reason}; showing explicitly labeled simulated fallback references.",
        )


source_manager = ResearchSourceManager()
