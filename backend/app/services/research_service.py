import asyncio
import time
from datetime import datetime, timezone
from uuid import uuid4

from app.config import Settings, get_settings
from app.schemas import (
    AdvantagesLimitations,
    ArchitectureOverview,
    CitedFinding,
    ConceptItem,
    FollowUpMessage,
    FurtherReadingItem,
    RESEARCH_PROFILE_LABELS,
    ResearchDepth,
    ResearchProfile,
    ResearchRequest,
    ResearchResponse,
    SourceCitation,
)
from app.services.aws.bedrock_service import bedrock_service
from app.services.image_service import image_retrieval_service
from app.services.paper_provider import paper_provider
from app.services.source_providers import source_manager
from app.services.storage import get_repository

DEPTH_FINDING_COUNTS: dict[ResearchDepth, int] = {
    ResearchDepth.quick: 3,
    ResearchDepth.standard: 5,
    ResearchDepth.deep: 7,
}

PROFILE_LENS_NOTES: dict[str, str] = {
    "general": "Balanced practical overview combining conceptual clarity and real-world engineering takeaways.",
    "phd_academic": (
        "Academic & PhD lens emphasizing empirical methodology, citation lineage, open research questions, "
        "and peer-reviewed literature from OpenAlex/arXiv."
    ),
    "cloud_architect": (
        "Cloud Architect lens focusing on AWS service boundaries, scalability, IAM isolation, and deployment trade-offs."
    ),
    "ml_engineer": (
        "AI/ML Engineer lens highlighting model invocation contracts, retrieval quality, latency, and evaluation metrics."
    ),
    "security_analyst": (
        "Security & Governance lens examining least-privilege IAM, credential hygiene, CORS, and citation provenance."
    ),
    "student_beginner": (
        "Beginner-friendly learning lens breaking complex terms into clear mental models and concrete examples."
    ),
}


class ResearchService:
    """Coordinates source retrieval, academic papers, images, synthesis, follow-ups, and SQLite storage."""

    def _citation_nums(self, sources: list[SourceCitation], indices: list[int]) -> list[int]:
        valid = [
            sources[idx].citation_number
            for idx in indices
            if 0 <= idx < len(sources)
        ]
        if not valid and sources:
            return [sources[0].citation_number]
        return valid

    def _build_findings(
        self,
        question: str,
        depth: ResearchDepth,
        profile: ResearchProfile,
        sources: list[SourceCitation],
        used_simulated: bool,
    ) -> list[CitedFinding]:
        target_count = DEPTH_FINDING_COUNTS[depth]
        findings: list[CitedFinding] = []

        for src in sources:
            prefix = "[Simulated Context] " if src.is_simulated else ""
            findings.append(
                CitedFinding(
                    text=f"{prefix}{src.title} highlights: {src.snippet}",
                    citation_numbers=[src.citation_number],
                )
            )
            if len(findings) >= target_count:
                return findings

        profile_label = RESEARCH_PROFILE_LABELS.get(profile.value, profile.value)
        supplemental_templates = [
            (
                f"[{profile_label}] {PROFILE_LENS_NOTES.get(profile.value, '')}",
                self._citation_nums(sources, [0]),
            ),
            (
                f"For '{question}', separating the React UI from a FastAPI orchestration layer keeps retrieval, validation, and model calls clean.",
                self._citation_nums(sources, [0, 1]),
            ),
            (
                "Persisting research briefs in SQLite enables instant history search, continuous follow-ups, and export to PDF/Word/Excel.",
                self._citation_nums(sources, [1, 2]),
            ),
            (
                f"Depth mode '{depth.value}' scales evidence breadth ({len(sources)} sources) and academic literature coverage.",
                self._citation_nums(sources, [0]),
            ),
            (
                "Keeping AWS Bedrock, S3, RDS, and IAM in isolated service modules allows switching from Mock Mode to cloud inference without UI rewrites.",
                self._citation_nums(sources, [0, min(len(sources) - 1, 2)]),
            ),
        ]

        if used_simulated:
            supplemental_templates.insert(
                0,
                (
                    "Mock-mode fallback references are explicitly flagged as simulated so they are never mistaken for live verified citations.",
                    self._citation_nums(sources, [0]),
                ),
            )

        for text, cites in supplemental_templates:
            if len(findings) >= target_count:
                break
            findings.append(CitedFinding(text=text, citation_numbers=cites))

        return findings[:target_count]

    def _build_concepts(
        self, question: str, sources: list[SourceCitation]
    ) -> list[ConceptItem]:
        c1 = self._citation_nums(sources, [0])
        c2 = self._citation_nums(sources, [1])
        c3 = self._citation_nums(sources, [2 if len(sources) > 2 else 0])
        return [
            ConceptItem(
                term="Grounded Synthesis & Citations",
                definition=(
                    f"Associating claims about '{question}' with numbered references such as "
                    f"[{c1[0]}] makes every takeaway inspectable."
                ),
                citation_numbers=c1,
            ),
            ConceptItem(
                term="Academic Literature & Preprints",
                definition=(
                    "OpenAlex and arXiv APIs supply verifiable DOIs, author lists, citation counts, "
                    "and open-access PDF links for PhD-level research."
                ),
                citation_numbers=c2,
            ),
            ConceptItem(
                term="AWS Bedrock Target Boundary",
                definition=(
                    "Target AWS region and model metadata are persisted in backend configuration, "
                    "while Mock Mode prevents accidental cloud charges."
                ),
                citation_numbers=c3,
            ),
        ]

    async def generate_research(
        self,
        request: ResearchRequest,
        settings: Settings | None = None,
    ) -> ResearchResponse:
        """Retrieve real sources, papers, and images, build the full report, and persist to SQLite."""
        start_time = time.perf_counter()
        active_settings = settings or get_settings()
        repo = get_repository(active_settings)
        prefs = repo.get_preferences(active_settings)

        selected_region = request.aws_region or str(
            prefs.get("selected_aws_region") or active_settings.aws_region
        )
        ai_mode = str(prefs.get("ai_provider") or active_settings.ai_mode)
        enable_web_sources = bool(prefs.get("enable_web_sources", active_settings.enable_web_sources))
        enable_images = bool(
            prefs.get("enable_wikimedia_images", active_settings.enable_wikimedia_images)
        )

        if ai_mode != "mock":
            bedrock_service.invoke_research_synthesis(
                prompt=request.question,
                region=selected_region,
                model_id=active_settings.bedrock_model_id,
            )

        paper_limit = {
            ResearchDepth.quick: 4,
            ResearchDepth.standard: 6,
            ResearchDepth.deep: 10,
        }[request.depth]
        if request.research_profile == ResearchProfile.phd_academic:
            paper_limit = max(paper_limit, 8)

        source_bundle, (images, image_status, image_message), (papers, paper_status, paper_message) = (
            await asyncio.gather(
                source_manager.retrieve_sources(
                    question=request.question,
                    depth=request.depth,
                    settings=active_settings,
                    enable_web_sources=enable_web_sources,
                ),
                image_retrieval_service.fetch_for_question(
                    question=request.question,
                    limit=4 if request.depth != ResearchDepth.quick else 2,
                    enabled=enable_images,
                ),
                paper_provider.search_papers(
                    topic=request.question,
                    limit=paper_limit,
                    enabled=enable_web_sources,
                ),
            )
        )

        sources = source_bundle.sources
        citation_tags = ", ".join(f"[{s.citation_number}]" for s in sources[:3])
        lead_source = sources[0] if sources else None
        profile_label = RESEARCH_PROFILE_LABELS.get(
            request.research_profile.value, request.research_profile.value
        )
        profile_note = PROFILE_LENS_NOTES.get(request.research_profile.value, "")

        simulated_notice = (
            "Web/encyclopedia sources fell back to simulated entries."
            if source_bundle.used_simulated_fallback
            else f"Reference sources were retrieved live via {source_bundle.provider_label}."
        )

        executive_summary = (
            f"Simulated Mock AI Synthesis ({request.depth.value.title()} · {profile_label}) for "
            f"\"{request.question}\": {simulated_notice} "
            + (
                f"Primary reference [{lead_source.citation_number}] ({lead_source.title}) notes: "
                f"{lead_source.snippet} "
                if lead_source
                else ""
            )
            + (
                f"Additionally, {len(papers)} real academic paper(s) were indexed from OpenAlex/arXiv. "
                if papers
                else ""
            )
            + f"Target AWS region is '{selected_region}' (Target Only; Mock Mode active)."
        )

        findings = self._build_findings(
            question=request.question,
            depth=request.depth,
            profile=request.research_profile,
            sources=sources,
            used_simulated=source_bundle.used_simulated_fallback,
        )

        detailed_explanation = (
            f"This {request.depth.value} investigation explores \"{request.question}\" through the "
            f"{profile_label} lens ({profile_note}) using parallel live retrieval followed by "
            f"structured Mock AI synthesis ({citation_tags}).\n\n"
            + (
                f"From {source_bundle.provider_label}, {len(sources)} source(s) were indexed and "
                f"mapped to numbered citations. Reference [{sources[0].citation_number}] provides "
                f"foundational context"
                + (
                    f", while [{sources[1].citation_number}] adds supporting perspective."
                    if len(sources) > 1
                    else "."
                )
                if sources
                else ""
            )
            + (
                f" For deeper academic rigor, {len(papers)} published research paper(s) were fetched "
                f"from OpenAlex/arXiv with direct DOI or preprint links."
                if papers
                else ""
            )
            + "\n\nYou can continue exploring by sending follow-up questions in the Continuous "
            "Research Thread below, or ask the corner Concept Helper Bot to explain any unfamiliar term."
        )

        technical_architecture = ArchitectureOverview(
            overview=(
                f"Client-server architecture pairing React + Three.js with Python FastAPI, SQLite persistence, "
                f"OpenAlex/arXiv literature search, and Wikimedia Commons visual retrieval (region: {selected_region})."
            ),
            layers=[
                "Presentation Layer: React workspace with dynamic 3D tech globe, researcher profiles, and corner Concept Helper Bot.",
                "API & Export Layer: FastAPI + Pydantic validation with PDF (fpdf2), Word (python-docx), and Excel (openpyxl) export.",
                f"Retrieval Layer: {source_bundle.provider_label}, OpenAlex/arXiv academic papers, and Wikimedia Commons API.",
                "AI & AWS Boundary: Mock AI engine active today; isolated Bedrock, S3, RDS, and IAM modules ready for boto3.",
                "Persistence Layer: SQLite repository storing reports, continuous follow-up threads, bookmarks, and preferences.",
            ],
            data_flow=(
                "React Query & Profile -> Vite /api Proxy -> FastAPI Validation -> Parallel Sources, Papers & Images Fetch "
                "-> Mock Synthesis & Citation Binding -> SQLite Persistence -> 11-Section Report + Follow-ups + Exports"
            ),
        )

        important_concepts = self._build_concepts(request.question, sources)

        advantages_and_limitations = AdvantagesLimitations(
            advantages=[
                "Zero AWS cost and no secret keys required while running in Mock AI Mode.",
                "Retrieves real OpenAlex/arXiv research papers, Wikimedia Commons images, and Wikipedia/Tavily sources.",
                "Supports continuous follow-up conversations and one-click PDF, Word, and Excel downloads.",
                "Clean separation of AWS Bedrock, S3, RDS, and IAM modules simplifies future cloud deployment.",
            ],
            limitations=[
                "Narrative summaries and follow-up answers are synthesized in Mock Mode rather than by an LLM.",
                "Tavily web search requires configuring a backend TAVILY_API_KEY environment variable.",
                "Amazon Bedrock connectivity remains unverified until AWS IAM credentials and model access are configured.",
            ],
        )

        practical_applications = [
            f"Conducting {profile_label} literature scoping and concept mapping for '{request.question}'.",
            "Exporting structured briefs and paper bibliographies into PDF, Word, or Excel deliverables.",
            "Using follow-up threading to drill into methodology, architecture, or limitations step by step.",
            "Building a persistent Saved Research and Sources Library backed by SQLite.",
        ]

        further_reading = [
            FurtherReadingItem(
                title=src.title,
                reason=f"Cited as [{src.citation_number}] ({src.publisher}) — explore full source context.",
                url=src.url,
                is_simulated=src.is_simulated,
            )
            for src in sources[:3]
        ]

        recommended_next_steps = [
            "Ask a follow-up question below the report to continue the research conversation.",
            "Browse the Academic Research Papers section or download the brief as PDF, Word, or Excel.",
            "Use the Concept Helper Bot in the bottom-right corner if any technical term needs clarification.",
        ]

        elapsed_ms = max(1, int((time.perf_counter() - start_time) * 1000))

        entry = ResearchResponse(
            id=str(uuid4()),
            question=request.question,
            depth=request.depth,
            research_profile=request.research_profile.value,
            mode="mock",
            ai_provider="Mock AI Engine",
            source_provider=source_bundle.provider_label,
            aws_region=selected_region,
            aws_region_verified=False,
            model_id=f"mock::{active_settings.bedrock_model_id}",
            is_simulated_ai=True,
            is_saved=False,
            executive_summary=executive_summary,
            summary=executive_summary,
            key_findings=findings,
            detailed_explanation=detailed_explanation,
            technical_architecture=technical_architecture,
            important_concepts=important_concepts,
            advantages_and_limitations=advantages_and_limitations,
            practical_applications=practical_applications,
            images=images,
            image_status=image_status,
            image_message=image_message,
            academic_papers=papers,
            paper_status=paper_status,
            paper_message=paper_message,
            sources=sources,
            further_reading=further_reading,
            recommended_next_steps=recommended_next_steps,
            follow_up_messages=[],
            generated_at=datetime.now(timezone.utc),
            latency_ms=elapsed_ms,
        )

        return repo.save_entry(entry)

    def add_follow_up(
        self,
        item_id: str,
        user_message: str,
        settings: Settings | None = None,
    ) -> ResearchResponse | None:
        """Append a user follow-up question and grounded mock reply to a persisted brief."""
        active_settings = settings or get_settings()
        repo = get_repository(active_settings)
        entry = repo.get_entry(item_id)
        if not entry:
            return None

        now = datetime.now(timezone.utc)
        user_turn = FollowUpMessage(
            id=str(uuid4()),
            role="user",
            content=user_message,
            citation_numbers=[],
            created_at=now,
        )

        lowered = user_message.lower()
        cited_nums = [s.citation_number for s in entry.sources[:2]]

        if any(kw in lowered for kw in ("paper", "phd", "study", "literature", "journal", "arxiv")):
            if entry.academic_papers:
                top_papers = "; ".join(
                    f"\"{p.title}\" ({p.publication_year or 'n.d.'}, {p.venue})"
                    for p in entry.academic_papers[:3]
                )
                reply_text = (
                    f"[Mock Follow-Up · Academic Literature] For \"{entry.question}\", "
                    f"{len(entry.academic_papers)} real research paper(s) were retrieved, including: "
                    f"{top_papers}. You can open each paper's DOI/arXiv link or PDF directly in Section 11."
                )
            else:
                reply_text = (
                    f"[Mock Follow-Up · Academic Literature] No live papers were attached to this brief yet. "
                    "Try searching a broader technical keyword in the PhD & Academic Hub tab."
                )
        elif any(kw in lowered for kw in ("arch", "aws", "bedrock", "scale", "deploy", "backend")):
            layers = "; ".join(entry.technical_architecture.layers[:3])
            reply_text = (
                f"[Mock Follow-Up · Architecture] Building on \"{entry.question}\", the system is "
                f"targeted for AWS region '{entry.aws_region}' (Target Only): {layers}. "
                f"Data flow: {entry.technical_architecture.data_flow}."
            )
        elif any(kw in lowered for kw in ("limit", "risk", "drawback", "advantage", "pro", "con")):
            adv = "; ".join(entry.advantages_and_limitations.advantages[:2])
            lim = "; ".join(entry.advantages_and_limitations.limitations[:2])
            reply_text = (
                f"[Mock Follow-Up · Trade-offs] Key advantages include: {adv}. "
                f"Primary limitations to keep in mind: {lim}."
            )
        elif any(kw in lowered for kw in ("source", "cite", "reference", "evidence")):
            src_list = "; ".join(
                f"[{s.citation_number}] {s.title} ({s.publisher})"
                for s in entry.sources[:3]
            )
            reply_text = (
                f"[Mock Follow-Up · Source Evidence] This report grounds its takeaways in "
                f"{len(entry.sources)} source(s): {src_list}."
            )
        else:
            lead = entry.sources[0] if entry.sources else None
            finding_hint = entry.key_findings[0].text if entry.key_findings else entry.executive_summary
            reply_text = (
                f"[Mock Follow-Up] Regarding \"{user_message}\" in the context of \"{entry.question}\": "
                f"{finding_hint} "
                + (
                    f"Supporting reference [{lead.citation_number}] ({lead.title}) provides additional context. "
                    if lead
                    else ""
                )
                + "When AWS Bedrock is connected in the future, this continuous thread will pass your "
                "prior messages and retrieved citations directly to the foundation model."
            )

        assistant_turn = FollowUpMessage(
            id=str(uuid4()),
            role="assistant",
            content=reply_text,
            citation_numbers=cited_nums,
            created_at=datetime.now(timezone.utc),
        )

        entry.follow_up_messages.extend([user_turn, assistant_turn])
        return repo.save_entry(entry)


research_service = ResearchService()
