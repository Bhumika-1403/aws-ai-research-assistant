import asyncio
from pathlib import Path

import httpx
import pytest

from app.config import Settings, get_settings
from app.main import app
from app.schemas import ImageReference, ResearchPaper, SourceCitation
from app.services.image_service import WikimediaImageProvider, extract_search_terms
from app.services.source_providers import SourceRetrievalResult, source_manager


def request(method: str, path: str, **kwargs) -> httpx.Response:
    """Execute an ASGI request against the FastAPI app."""

    async def _send() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(_send())


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path: Path):
    """Use an isolated temporary SQLite database for every test."""
    db_file = tmp_path / "test_research.db"
    test_settings = Settings(
        sqlite_db_path=str(db_file),
        ai_mode="mock",
        aws_region="us-east-1",
    )
    app.dependency_overrides[get_settings] = lambda: test_settings
    yield test_settings
    app.dependency_overrides.clear()


@pytest.fixture
def mock_external_providers(monkeypatch):
    """Prevent live external HTTP requests during deterministic API unit tests."""

    async def fake_retrieve_sources(question, depth, settings, enable_web_sources=True):
        limit = {"quick": 3, "standard": 4, "deep": 6}[depth.value]
        sources = [
            SourceCitation(
                id=f"wiki-{i}",
                citation_number=i,
                title=f"Reference Article {i} for {question[:20]}",
                url=f"https://en.wikipedia.org/wiki/Sample_{i}",
                publisher="Wikipedia",
                published_date=None,
                source_type="encyclopedia",
                is_simulated=False,
                relevance_score=0.9,
                snippet=f"Verified encyclopedia excerpt {i}.",
            )
            for i in range(1, limit + 1)
        ]
        return SourceRetrievalResult(
            sources=sources,
            provider_label="Wikipedia API",
            used_simulated_fallback=False,
            note="Mocked live Wikipedia response for test.",
        )

    async def fake_fetch_images(question, limit=4, enabled=True):
        if not enabled:
            return [], "disabled", "Disabled"
        images = [
            ImageReference(
                id="wm-101",
                title="Cloud Architecture Diagram",
                thumbnail_url="https://upload.wikimedia.org/wikipedia/commons/thumb/sample.png",
                original_url="https://upload.wikimedia.org/wikipedia/commons/sample.png",
                page_url="https://commons.wikimedia.org/wiki/File:Sample.png",
                source="Wikimedia Commons",
                attribution="Test Author (CC BY-SA 4.0)",
                license="CC BY-SA 4.0",
                width=640,
                height=480,
            )
        ]
        return images, "loaded", "Retrieved 1 test image."

    async def fake_search_papers(topic, limit=8, enabled=True):
        if not enabled:
            return [], "disabled", "Disabled"
        papers = [
            ResearchPaper(
                id="oa-1",
                title=f"Empirical Study on {topic[:30]}",
                authors=["Dr. Ada Lovelace", "Dr. Alan Turing"],
                publication_year=2025,
                venue="Journal of Cloud & AI Systems",
                abstract_excerpt="Investigates retrieval grounded foundation model architectures.",
                url="https://doi.org/10.1000/test-paper",
                pdf_url="https://arxiv.org/pdf/2005.11401",
                cited_by_count=42,
                provider="OpenAlex",
            )
        ]
        return papers, "loaded", "Retrieved 1 test paper."

    monkeypatch.setattr(source_manager, "retrieve_sources", fake_retrieve_sources)
    monkeypatch.setattr(
        "app.services.research_service.image_retrieval_service.fetch_for_question",
        fake_fetch_images,
    )
    monkeypatch.setattr(
        "app.services.research_service.paper_provider.search_papers",
        fake_search_papers,
    )
    monkeypatch.setattr(
        "app.api.research.paper_provider.search_papers",
        fake_search_papers,
    )


def test_health_and_settings_region_persistence():
    health = request("GET", "/api/health")
    assert health.status_code == 200
    data = health.json()
    assert data["status"] == "ok"
    assert data["ai_mode"] == "mock"
    assert data["selected_aws_region"] == "us-east-1"
    assert data["aws_region_verified"] is False
    assert data["bedrock_connected"] is False

    update = request("PUT", "/api/settings", json={"selected_aws_region": "ap-south-1"})
    assert update.status_code == 200
    assert update.json()["selected_aws_region"] == "ap-south-1"
    assert update.json()["aws_region_name"] == "Asia Pacific (Mumbai)"

    bad_region = request("PUT", "/api/settings", json={"selected_aws_region": "mars-east-1"})
    assert bad_region.status_code == 422


@pytest.mark.parametrize(
    ("depth", "expected_findings", "expected_sources"),
    [
        ("quick", 3, 3),
        ("standard", 5, 4),
        ("deep", 7, 6),
    ],
)
def test_create_enterprise_research_by_depth(
    mock_external_providers, depth: str, expected_findings: int, expected_sources: int
):
    response = request(
        "POST",
        "/api/research",
        json={
            "question": "How does Amazon Bedrock integrate with FastAPI?",
            "depth": depth,
            "research_profile": "phd_academic",
        },
    )
    assert response.status_code == 200
    data = response.json()

    assert data["depth"] == depth
    assert data["research_profile"] == "phd_academic"
    assert data["mode"] == "mock"
    assert data["is_simulated_ai"] is True
    assert len(data["key_findings"]) == expected_findings
    assert len(data["sources"]) == expected_sources
    assert len(data["academic_papers"]) == 1
    assert data["paper_status"] == "loaded"
    assert len(data["images"]) == 1


def test_follow_up_conversation_and_exports(mock_external_providers):
    create_resp = request(
        "POST",
        "/api/research",
        json={
            "question": "Retrieval-Augmented Generation architecture",
            "depth": "standard",
            "research_profile": "phd_academic",
        },
    )
    assert create_resp.status_code == 200
    item_id = create_resp.json()["id"]

    # Add two follow-up questions
    f1 = request(
        "POST",
        f"/api/research/{item_id}/follow-up",
        json={"message": "Which academic papers are available for this topic?"},
    )
    assert f1.status_code == 200
    assert len(f1.json()["follow_up_messages"]) == 2
    assert "Empirical Study" in f1.json()["follow_up_messages"][1]["content"]

    f2 = request(
        "POST",
        f"/api/research/{item_id}/follow-up",
        json={"message": "Explain the architecture layers"},
    )
    assert f2.status_code == 200
    assert len(f2.json()["follow_up_messages"]) == 4

    # Verify PDF, Word (.docx), and Excel (.xlsx) exports
    pdf_resp = request("GET", f"/api/research/{item_id}/export?format=pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")

    docx_resp = request("GET", f"/api/research/{item_id}/export?format=docx")
    assert docx_resp.status_code == 200
    assert "wordprocessingml" in docx_resp.headers["content-type"]
    assert docx_resp.content.startswith(b"PK")

    xlsx_resp = request("GET", f"/api/research/{item_id}/export?format=xlsx")
    assert xlsx_resp.status_code == 200
    assert "spreadsheetml" in xlsx_resp.headers["content-type"]
    assert xlsx_resp.content.startswith(b"PK")


def test_glossary_and_paper_search_endpoints(mock_external_providers):
    gloss = request("POST", "/api/glossary/explain", json={"term": "RAG"})
    assert gloss.status_code == 200
    assert "Retrieval-Augmented Generation" in gloss.json()["term"]

    papers_resp = request("GET", "/api/papers/search?topic=Transformers&limit=5")
    assert papers_resp.status_code == 200
    assert papers_resp.json()["status"] == "loaded"
    assert len(papers_resp.json()["papers"]) == 1


def test_research_validation_rejects_short_or_invalid_inputs():
    assert request("POST", "/api/research", json={"question": "   ", "depth": "quick"}).status_code == 422
    assert request("POST", "/api/research", json={"question": "AWS", "depth": "standard"}).status_code == 422
    assert (
        request(
            "POST",
            "/api/research",
            json={"question": "Explain serverless architecture", "depth": "ultra"},
        ).status_code
        == 422
    )


def test_persistent_history_save_search_sources_and_overview(mock_external_providers):
    r1 = request(
        "POST",
        "/api/research",
        json={"question": "Explain Amazon Bedrock architecture", "depth": "quick"},
    )
    r2 = request(
        "POST",
        "/api/research",
        json={"question": "How does FastAPI validation work?", "depth": "standard"},
    )
    assert r1.status_code == 200
    assert r2.status_code == 200
    id1 = r1.json()["id"]
    id2 = r2.json()["id"]

    search_resp = request("GET", "/api/research/history?q=Bedrock")
    assert search_resp.status_code == 200
    assert search_resp.json()["total"] == 1
    assert search_resp.json()["items"][0]["id"] == id1

    save_resp = request("PATCH", f"/api/research/history/{id1}/save", json={"saved": True})
    assert save_resp.status_code == 200
    assert save_resp.json()["is_saved"] is True

    assert request("DELETE", f"/api/research/history/{id2}").status_code == 200
    assert request("DELETE", "/api/research/history/missing-id").status_code == 404


def test_extract_search_terms_filters_stopwords():
    assert extract_search_terms("How does quantum computing work with cryptography?") == (
        "quantum computing cryptography"
    )


def test_wikimedia_provider_handles_http_errors_gracefully(monkeypatch):
    provider = WikimediaImageProvider(timeout_seconds=1.0)

    async def failing_get(*args, **kwargs):
        raise httpx.ConnectError("Network disabled")

    monkeypatch.setattr(httpx.AsyncClient, "get", failing_get)
    images, status_code, message = asyncio.run(provider.search_images("Artificial intelligence"))
    assert images == []
    assert status_code == "error"
    assert "unreachable" in message.lower()
