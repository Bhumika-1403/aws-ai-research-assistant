from urllib.parse import quote

import httpx

from app.schemas import GlossaryResponse

USER_AGENT = "AWS-AI-Research-Assistant/2.0 (Concept Helper; https://localhost)"

BUILTIN_GLOSSARY: dict[str, dict[str, object]] = {
    "rag": {
        "term": "RAG (Retrieval-Augmented Generation)",
        "definition": (
            "A pattern where an AI system first searches external documents or knowledge bases "
            "for relevant facts, then passes those retrieved excerpts to a language model so the "
            "final answer is grounded in real citations."
        ),
        "example": "Fetching Wikipedia or company S3 PDFs before asking Amazon Bedrock to summarize them.",
        "related_terms": ["Embeddings", "Vector Database", "Citation Grounding"],
    },
    "amazon bedrock": {
        "term": "Amazon Bedrock",
        "definition": (
            "A fully managed AWS service that gives applications API access to foundation models "
            "(such as Claude, Titan, or Llama) without provisioning or managing GPU servers."
        ),
        "example": "Calling boto3.client('bedrock-runtime').converse(...) from a FastAPI backend.",
        "related_terms": ["IAM", "Foundation Model", "Boto3"],
    },
    "bedrock": {
        "term": "Amazon Bedrock",
        "definition": (
            "AWS's managed generative AI service for invoking foundation models securely inside "
            "your AWS account using IAM permissions."
        ),
        "example": "Selecting us-east-1 as your target Bedrock region before enabling live credentials.",
        "related_terms": ["IAM", "Foundation Model", "AWS Region"],
    },
    "iam": {
        "term": "AWS IAM (Identity and Access Management)",
        "definition": (
            "The AWS security service that controls who (users or roles) is authenticated and "
            "what AWS resources or actions they are authorized to access."
        ),
        "example": "Granting a FastAPI server role permission only for bedrock:InvokeModel.",
        "related_terms": ["Least Privilege", "AWS SSO", "STS"],
    },
    "cors": {
        "term": "CORS (Cross-Origin Resource Sharing)",
        "definition": (
            "A browser security mechanism that controls whether a web page at one origin "
            "(like http://127.0.0.1:5173) is allowed to call an API at another origin (port 8000)."
        ),
        "example": "FastAPI's CORSMiddleware whitelists localhost:5173 so React requests succeed.",
        "related_terms": ["Vite Proxy", "HTTP Headers", "FastAPI"],
    },
    "embeddings": {
        "term": "Embeddings (Vector Embeddings)",
        "definition": (
            "Dense numeric arrays representing the semantic meaning of text so computers can "
            "measure how similar two sentences or research papers are mathematically."
        ),
        "example": "Turning a paragraph into a 1024-number vector to search similar papers in OpenSearch.",
        "related_terms": ["RAG", "Cosine Similarity", "Vector Database"],
    },
    "sqlite": {
        "term": "SQLite",
        "definition": (
            "A lightweight, serverless relational database stored in a single local file—ideal for "
            "local development before migrating to a managed cloud database like Amazon RDS."
        ),
        "example": "Saving your research history, bookmarks, and settings in backend/data/research_assistant.db.",
        "related_terms": ["Amazon RDS", "PostgreSQL", "Repository Pattern"],
    },
    "webgl": {
        "term": "WebGL",
        "definition": (
            "A browser JavaScript API that renders interactive 2D and 3D graphics using the user's "
            "GPU without needing plugins—used by libraries like Three.js."
        ),
        "example": "Powering the rotating 3D network globe on the Overview dashboard.",
        "related_terms": ["Three.js", "Canvas", "GPU Rendering"],
    },
    "doi": {
        "term": "DOI (Digital Object Identifier)",
        "definition": (
            "A permanent, standardized identifier and URL link (https://doi.org/...) assigned to "
            "academic research papers so citations never break even if journal websites move."
        ),
        "example": "Clicking a paper's DOI link in the Academic Research Papers section.",
        "related_terms": ["OpenAlex", "arXiv", "Peer Review"],
    },
    "latency": {
        "term": "Latency",
        "definition": (
            "The time elapsed (typically in milliseconds) between sending a request from the client "
            "and receiving the response back from the server or AI model."
        ),
        "example": "Showing '420 ms' in the report header after FastAPI finishes fetching sources.",
        "related_terms": ["Throughput", "Caching", "Async I/O"],
    },
}


class GlossaryExplainerService:
    """Provides beginner-friendly concept explanations via built-in glossary + Wikipedia."""

    async def explain(
        self, term: str, context_question: str | None = None
    ) -> GlossaryResponse:
        cleaned = " ".join(term.strip().split())
        key = cleaned.lower()

        if key in BUILTIN_GLOSSARY:
            entry = BUILTIN_GLOSSARY[key]
            return GlossaryResponse(
                term=str(entry["term"]),
                explanation=str(entry["definition"]),
                example=str(entry["example"]),
                related_terms=list(entry["related_terms"]),  # type: ignore[arg-type]
                source_label="Built-in Learning Glossary",
                source_url=None,
            )

        # Partial keyword match in built-in glossary
        for gloss_key, entry in BUILTIN_GLOSSARY.items():
            if gloss_key in key or key in gloss_key:
                return GlossaryResponse(
                    term=str(entry["term"]),
                    explanation=str(entry["definition"]),
                    example=str(entry["example"]),
                    related_terms=list(entry["related_terms"]),  # type: ignore[arg-type]
                    source_label="Built-in Learning Glossary",
                    source_url=None,
                )

        # Live lookup via Wikipedia REST Summary API
        try:
            async with httpx.AsyncClient(timeout=6.0, follow_redirects=True) as client:
                summary_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(cleaned)}"
                resp = await client.get(summary_url, headers={"User-Agent": USER_AGENT})
                if resp.status_code == 200:
                    data = resp.json()
                    extract = " ".join(str(data.get("extract") or "").split())
                    if extract and data.get("type") != "disambiguation":
                        page_url = (
                            ((data.get("content_urls") or {}).get("desktop") or {}).get("page")
                        )
                        return GlossaryResponse(
                            term=str(data.get("title") or cleaned),
                            explanation=extract[:420],
                            example=(
                                f"Relevant while researching: {context_question}"
                                if context_question
                                else "Open the Wikipedia link below for deeper background."
                            ),
                            related_terms=[],
                            source_label="Wikipedia Summary API",
                            source_url=page_url,
                        )

                # Fallback to Wikipedia search query if direct title lookup missed
                search_resp = await client.get(
                    "https://en.wikipedia.org/w/api.php",
                    params={
                        "action": "query",
                        "list": "search",
                        "srsearch": cleaned,
                        "srlimit": 1,
                        "format": "json",
                    },
                    headers={"User-Agent": USER_AGENT},
                )
                if search_resp.status_code == 200:
                    hits = ((search_resp.json().get("query") or {}).get("search")) or []
                    if hits:
                        top_title = str(hits[0]["title"])
                        top_resp = await client.get(
                            f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(top_title)}",
                            headers={"User-Agent": USER_AGENT},
                        )
                        if top_resp.status_code == 200:
                            top_data = top_resp.json()
                            extract = " ".join(str(top_data.get("extract") or "").split())
                            page_url = (
                                ((top_data.get("content_urls") or {}).get("desktop") or {}).get("page")
                            )
                            if extract:
                                return GlossaryResponse(
                                    term=str(top_data.get("title") or top_title),
                                    explanation=extract[:420],
                                    example=(
                                        f"Matched via search for '{cleaned}'."
                                    ),
                                    related_terms=[],
                                    source_label="Wikipedia Summary API",
                                    source_url=page_url,
                                )
        except httpx.HTTPError:
            pass

        return GlossaryResponse(
            term=cleaned,
            explanation=(
                f"No exact definition for '{cleaned}' was found in the built-in glossary or "
                "live Wikipedia lookup. Try a shorter core term (e.g., 'RAG', 'IAM', 'Latency', "
                "or 'Transformer') or ask a follow-up question directly below the report."
            ),
            example=None,
            related_terms=["RAG", "Amazon Bedrock", "IAM", "Embeddings"],
            source_label="Concept Helper Fallback",
            source_url=None,
        )


glossary_service = GlossaryExplainerService()
