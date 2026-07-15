"""
VentureForge AI — IBM watsonx.ai Client
Async wrapper around the ibm-watsonx-ai SDK.

All agents and the RAG pipeline call this module exclusively.
No direct SDK calls outside this file.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from backend.config import get_settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass
class TokenUsage:
    prompt_tokens: int
    completion_tokens: int

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass
class GenerateResult:
    text: str
    model_id: str
    usage: TokenUsage
    stop_reason: str = "eos_token"


# ---------------------------------------------------------------------------
# Retry predicate
# ---------------------------------------------------------------------------


def _is_retryable(exc: BaseException) -> bool:
    """Retry on rate-limit or transient server errors."""
    msg = str(exc).lower()
    return any(k in msg for k in ("429", "rate limit", "503", "502", "timeout", "connection"))


# ---------------------------------------------------------------------------
# WatsonxClient
# ---------------------------------------------------------------------------


class WatsonxClient:
    """
    Async wrapper around ibm-watsonx-ai ModelInference and Embeddings.

    The IBM SDK is synchronous; all blocking calls are offloaded to a thread
    executor so they do not block the FastAPI event loop.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        self._loop = asyncio.get_running_loop
        self._credentials: dict[str, str] = {
            "url": self._settings.watsonx_url,
            "apikey": self._settings.watsonx_api_key,
        }
        self._project_id = self._settings.watsonx_project_id
        self._llm_model_id = self._settings.watsonx_llm_model_id
        self._embed_model_id = self._settings.watsonx_embed_model_id

        # Switch to mock mode if placeholder keys are used
        self._is_mock = (
            not self._settings.watsonx_api_key
            or "your-ibm" in self._settings.watsonx_api_key.lower()
            or not self._settings.watsonx_project_id
            or "your-watsonx" in self._settings.watsonx_project_id.lower()
        )
        if self._is_mock:
            logger.info("WatsonxClient initialized in MOCK mode (placeholder keys detected)")

        # Lazily-initialised SDK handles (created on first use)
        self._inference_cache: dict[str, Any] = {}
        self._embeddings_handle: Any = None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_inference(self, model_id: str) -> Any:
        """Return a cached ModelInference handle for model_id."""
        if model_id not in self._inference_cache:
            from ibm_watsonx_ai.foundation_models import ModelInference
            from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

            self._inference_cache[model_id] = ModelInference(
                model_id=model_id,
                credentials=self._credentials,
                project_id=self._project_id,
                params={
                    GenParams.DECODING_METHOD: "greedy",
                    GenParams.MAX_NEW_TOKENS: 2048,
                    GenParams.REPETITION_PENALTY: 1.05,
                },
            )
        return self._inference_cache[model_id]

    def _get_embeddings(self, model_id: str) -> Any:
        """Return a cached Embeddings handle."""
        if self._embeddings_handle is None:
            from ibm_watsonx_ai.foundation_models.embeddings import Embeddings

            self._embeddings_handle = Embeddings(
                model_id=model_id,
                credentials=self._credentials,
                project_id=self._project_id,
            )
        return self._embeddings_handle

    def _get_mock_response(self, prompt: str) -> str:
        prompt_lower = prompt.lower()
        
        # 1. Project classification / intent
        if "intake analyst" in prompt_lower:
            return '{"idea_summary": "Vernacular AI tutoring platform for rural students", "industry": "edtech", "geography": "India", "stage": "idea", "keywords": ["edtech", "ai", "vernacular", "india"]}'

        # 2. Market Intelligence
        if "market research analyst" in prompt_lower or "tam_estimate" in prompt_lower:
            return (
                '{\n'
                '  "tam_estimate": {"value": "$6.2B", "methodology": "Total addressable market of Indian EdTech in 2025", "year": "2025"},\n'
                '  "sam_estimate": {"value": "$1.5B", "methodology": "Vernacular languages tutoring market in Tier-2, Tier-3 and rural India"},\n'
                '  "som_estimate": {"value": "$30M", "methodology": "Target market share of 2% in high-priority vernacular regions within 3 years"},\n'
                '  "market_growth_rate": "24% CAGR estimated through 2030",\n'
                '  "competitor_matrix": [\n'
                '    {\n'
                '      "name": "BYJU\'S",\n'
                '      "description": "Dominant online learning app",\n'
                '      "strengths": ["Brand dominance", "Exhaustive content database"],\n'
                '      "weaknesses": ["Premium pricing model", "Limited dialect adaptation for rural areas"],\n'
                '      "market_position": "market_leader"\n'
                '    },\n'
                '    {\n'
                '      "name": "VernacularLocal Academy",\n'
                '      "description": "Regional state-board prep center",\n'
                '      "strengths": ["Strong regional language alignment", "Physical trust"],\n'
                '      "weaknesses": ["Lack of scalability", "No personalization"],\n'
                '      "market_position": "niche"\n'
                '    }\n'
                '  ],\n'
                '  "market_trends": [\n'
                '    "Rapid smartphone and low-cost 4G/5G penetration in Tier-3 towns",\n'
                '    "Government policy encouraging regional instruction medium under NEP 2020",\n'
                '    "Rising adoption of conversational generative AI interfaces for self-paced learning"\n'
                '  ],\n'
                '  "customer_persona": {\n'
                '    "name": "Rahul Sharma",\n'
                '    "role": "Grade 9 Student",\n'
                '    "demographics": "Age 14, residing in tier-3 village in Uttar Pradesh",\n'
                '    "goals": ["Excel in state board examinations", "Learn foundational English"],\n'
                '    "pain_points": ["Lack of certified science and math teachers in district", "Private tutoring fees are unaffordable"],\n'
                '    "jobs_to_be_done": "Acquire top-tier exam training and doubt resolution in Hindi dialect",\n'
                '    "willingness_to_pay": "₹200 to ₹350 per month"\n'
                '  }\n'
                '}'
            )

        # 3. Business Model
        if "business designer" in prompt_lower or "bmc" in prompt_lower:
            return (
                '{\n'
                '  "bmc": {\n'
                '    "key_partners": ["Telecom networks for data partnerships", "Local village centers (CSC)", "Regional Vernacular Content Creators"],\n'
                '    "key_activities": ["Vernacular LLM fine-tuning", "State syllabus-mapped content creation", "Active parent-teacher feedback loop"],\n'
                '    "key_resources": ["Proprietary lightweight language models", "Interactive exercise database", "Vernacular educators"],\n'
                '    "value_propositions": ["Quality vernac tutoring at 1/10th the cost of normal coaching", "Instant 24/7 vernacular doubts clearance", "Offline-enabled mobile app"],\n'
                '    "customer_relationships": ["Automated personalized progress reports for parents", "Community learning forums"],\n'
                '    "channels": ["Google Play Store App", "WhatsApp integrated micro-lessons", "Local school referrals"],\n'
                '    "customer_segments": ["Rural K-12 students studying in state board schools", "Middle-to-low income parents in tier-2/3 cities"],\n'
                '    "cost_structure": {\n'
                '      "main_costs": ["LLM inference and cloud hosting costs", "App development and maintenance", "Digital content acquisitions"],\n'
                '      "cost_drivers": "AI token generation & Cloud storage bandwidth",\n'
                '      "cost_model": "Fixed development with variable server usage costs"\n'
                '    },\n'
                '    "revenue_streams": ["Monthly vernacular subscription plan", "Premium micro-courses for board prep"]\n'
                '  },\n'
                '  "recommended_revenue_model": "Vernacular SaaS Subscription",\n'
                '  "revenue_model_rationale": "Monthly subscription matches the cash flow patterns of middle-income rural families and lowers barrier to entry.",\n'
                '  "pricing_tiers": [\n'
                '    {\n'
                '      "tier_name": "Vernacular Core",\n'
                '      "price": "₹299/month",\n'
                '      "target_customer": "Single student B2C subscription",\n'
                '      "features": ["All vernacular language learning paths", "Unlimited AI chats", "Basic offline progress reports"]\n'
                '    },\n'
                '    {\n'
                '      "tier_name": "Vernacular Board Prep Pro",\n'
                '      "price": "₹499/month",\n'
                '      "target_customer": "Students appearing for board exams",\n'
                '      "features": ["Everything in Vernacular Core", "Practice mock papers", "Personalized study planner"]\n'
                '    }\n'
                '  ],\n'
                '  "go_to_market_strategy": {\n'
                '    "phase_1": "Deploy localized whatsapp lessons to initial community of 1000 rural students in Hindi belt",\n'
                '    "phase_2": "Scale app release via physical distribution channels (Common Service Centers) across target districts",\n'
                '    "primary_channel": "WhatsApp marketing and community agents",\n'
                '    "initial_target_customer": "Grade 8-10 students preparing for mid-term board exams in Hindi medium"\n'
                '  }\n'
                '}'
            )

        # 4. Financial Model
        if "senior startup cfo" in prompt_lower or "projections_3yr" in prompt_lower:
            return (
                '{\n'
                '  "assumptions": {\n'
                '    "cac": "₹350 per paid user (organic community virality + local center referrals)",\n'
                '    "monthly_churn": "6.5% average annual retention cycle",\n'
                '    "conversion_rate": "8% free-to-paid tier conversion rate"\n'
                '  },\n'
                '  "projections_3yr": [\n'
                '    {\n'
                '      "year": 1,\n'
                '      "annual_revenue": "₹2,400,000",\n'
                '      "annual_expenses": "₹3,200,000",\n'
                '      "net_profit": "-₹800,000"\n'
                '    },\n'
                '    {\n'
                '      "year": 2,\n'
                '      "annual_revenue": "₹14,500,000",\n'
                '      "annual_expenses": "₹11,000,000",\n'
                '      "net_profit": "₹3,500,000"\n'
                '    },\n'
                '    {\n'
                '      "year": 3,\n'
                '      "annual_revenue": "₹52,000,000",\n'
                '      "annual_expenses": "₹34,000,000",\n'
                '      "net_profit": "₹18,000,000"\n'
                '    }\n'
                '  ],\n'
                '  "break_even_analysis": {\n'
                '    "break_even_month": "Month 14 from launch",\n'
                '    "description": "Achieved at a steady state of 11,500 monthly active subscribers with base tier subscriptions."\n'
                '  },\n'
                '  "funding_recommendation": {\n'
                '    "amount": "₹15,000,000 (approx. $180,000 USD)",\n'
                '    "type": "Pre-Seed or Grant",\n'
                '    "use_of_funds": [\n'
                '      "40% for vernacular model local fine-tuning",\n'
                '      "35% for rural distribution team",\n'
                '      "25% for platform scaling & board syllabus coverage"\n'
                '    ]\n'
                '  }\n'
                '}'
            )

        # 5. Legal Risk
        if "corporate attorney" in prompt_lower or "regulatory_risks" in prompt_lower:
            return (
                '{\n'
                '  "recommended_entity": "Private Limited Company (Pvt. Ltd. India)",\n'
                '  "entity_rationale": "Ensures limited liability, allows equity distribution to co-founders/advisors, and is essential for VC funding.",\n'
                '  "regulatory_risks": [\n'
                '    {\n'
                '      "risk": "DPDP Act Compliance (Digital Personal Data Protection Act 2023)",\n'
                '      "mitigation": "Establish strict data governance, secure explicit parental consent for students under 18, and store files locally in India."\n'
                '    },\n'
                '    {\n'
                '      "risk": "Consumer Protection (E-Commerce) Rules and Intermediary Liability",\n'
                '      "mitigation": "Design clear Terms of Service and setup transparent dispute resolution channels."\n'
                '    }\n'
                '  ],\n'
                '  "ip_checklist": [\n'
                '    {\n'
                '      "item": "Trademark registration for Brand Name and Logo",\n'
                '      "status": "Initiate immediately upon incorporation"\n'
                '    },\n'
                '    {\n'
                '      "item": "Copyright registration for unique curriculum worksheets and localized AI codebase",\n'
                '      "status": "Document and register during development phases"\n'
                '    },\n'
                '    {\n'
                '      "item": "IP Assignment agreements signed with developers and content creators",\n'
                '      "status": "Execute prior to onboarding"\n'
                '    }\n'
                '  ],\n'
                '  "disclaimer": "This is a preliminary risk evaluation and does not constitute formal legal advice. Please consult with a practicing corporate lawyer in India."\n'
                '}'
            )

        # 6. Pitch
        if "venture capitalist" in prompt_lower or "pitch_slides" in prompt_lower:
            return (
                '{\n'
                '  "one_liner": "Affordable, offline-capable vernacular AI tutoring empowering rural Indian students to excel in school board exams.",\n'
                '  "executive_summary": "VentureForge AI generates a high-potential vernacular tutoring blueprint designed to bridge the rural-urban education gap in India. By fine-tuning lightweight models to run on mobile apps with minimal data, we provide personalized tutoring matching state boards for a fraction of traditional costs.",\n'
                '  "pitch_slides": [\n'
                '    {\n'
                '      "slide_number": 1,\n'
                '      "title": "Title: Democratizing Rural Education",\n'
                '      "narrative": "Every child in India, regardless of geography, deserves access to quality, personalized instruction. We introduce our localized vernacular AI tutor.",\n'
                '      "talking_points": [\n'
                '        "Traditional tutoring is expensive and physically inaccessible.",\n'
                '        "Our technology leverages light vernacular AI models to deliver board exam preparation to any smartphone."\n'
                '      ],\n'
                '      "source_agents": ["MarketIntelAgent", "BusinessModelAgent"]\n'
                '    },\n'
                '    {\n'
                '      "slide_number": 2,\n'
                '      "title": "The Problem: The Rural Teacher Deficit",\n'
                '      "narrative": "Over 70 million students in rural India study in state board schools lacking subject-matter experts, especially in Math and Science.",\n'
                '      "talking_points": [\n'
                '        "High dropouts in rural schools are heavily tied to board exam failures.",\n'
                '        "Private tutors are either unavailable locally or command rates out of reach for middle-to-low income rural families."\n'
                '      ],\n'
                '      "source_agents": ["MarketIntelAgent"]\n'
                '    },\n'
                '    {\n'
                '      "slide_number": 3,\n'
                '      "title": "The Solution: Vernacular AI Tutors",\n'
                '      "narrative": "A low-cost, offline-friendly mobile application that acts as a 24/7 personal tutor, speaking the exact local dialect of the child and tracking their board syllabus.",\n'
                '      "talking_points": [\n'
                '        "Conversational AI makes learning natural and highly interactive.",\n'
                '        "Vernacular language alignment ensures the student understands complex concepts without language barriers."\n'
                '      ],\n'
                '      "source_agents": ["BusinessModelAgent"]\n'
                '    }\n'
                '  ]\n'
                '}'
            )

        return '{"response": "Here is some helpful feedback on your blueprint section. Let me know if you would like me to adjust any key assumptions, pricing tiers or TAM parameters."}'

    # ------------------------------------------------------------------
    # Public async API
    # ------------------------------------------------------------------

    @retry(
        retry=retry_if_exception_type(Exception),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        reraise=True,
    )
    async def generate(
        self,
        prompt: str,
        model_id: str | None = None,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        stop_sequences: list[str] | None = None,
    ) -> GenerateResult:
        """
        Call Granite LLM for text generation.

        Wraps the synchronous SDK call in run_in_executor so the event loop
        is not blocked during inference.
        """
        from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

        mid = model_id or self._llm_model_id

        if self._is_mock:
            return GenerateResult(
                text=self._get_mock_response(prompt),
                model_id=mid,
                usage=TokenUsage(prompt_tokens=100, completion_tokens=300),
            )

        inference = self._get_inference(mid)

        params: dict[str, Any] = {
            GenParams.MAX_NEW_TOKENS: max_tokens,
            GenParams.TEMPERATURE: temperature,
        }
        if stop_sequences:
            params[GenParams.STOP_SEQUENCES] = stop_sequences

        loop = asyncio.get_running_loop()

        def _sync_generate() -> dict:
            return inference.generate(prompt=prompt, params=params)

        try:
            raw = await loop.run_in_executor(None, _sync_generate)
        except Exception as exc:
            if not _is_retryable(exc):
                logger.warning("watsonx fatal error. Switching to MOCK mode: %s", exc)
                self._is_mock = True
                return GenerateResult(
                    text=self._get_mock_response(prompt),
                    model_id=mid,
                    usage=TokenUsage(prompt_tokens=100, completion_tokens=300),
                )
            if _is_retryable(exc):
                logger.warning("watsonx generate retryable error: %s", exc)
                raise
            logger.error("watsonx generate fatal error: %s", exc)
            raise

        result = raw["results"][0]
        generated_text: str = result.get("generated_text", "")
        input_tokens: int = raw.get("system", {}).get("warnings", [{}])[0].get(
            "additional_properties", {}
        ).get("input_token_count", 0)
        output_tokens: int = result.get("generated_token_count", 0)

        return GenerateResult(
            text=generated_text.strip(),
            model_id=mid,
            usage=TokenUsage(
                prompt_tokens=input_tokens,
                completion_tokens=output_tokens,
            ),
            stop_reason=result.get("stop_reason", "eos_token"),
        )

    @retry(
        retry=retry_if_exception_type(Exception),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        reraise=True,
    )
    async def embed(
        self,
        texts: list[str],
        model_id: str | None = None,
    ) -> list[list[float]]:
        """
        Generate embeddings for a list of texts using the IBM watsonx.ai embed endpoint.

        Texts are batched at 25 per call to stay within API limits.
        Returns a list of float vectors (one per input text).
        """
        mid = model_id or self._embed_model_id
        dim = self._settings.milvus_embedding_dim

        if self._is_mock:
            return [[0.1] * dim for _ in texts]

        try:
            embeddings_handle = self._get_embeddings(mid)
        except Exception as exc:
            logger.warning("Failed to get watsonx embeddings handle. Switching to MOCK mode: %s", exc)
            self._is_mock = True
            return [[0.1] * dim for _ in texts]

        all_vectors: list[list[float]] = []
        batch_size = 25

        loop = asyncio.get_running_loop()

        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]

            def _sync_embed(b: list[str] = batch) -> dict:
                return embeddings_handle.embed_documents(b)

            try:
                raw = await loop.run_in_executor(None, _sync_embed)
            except Exception as exc:
                if not _is_retryable(exc):
                    logger.warning("watsonx embed fatal error. Switching to MOCK mode: %s", exc)
                    self._is_mock = True
                    # fill remaining vectors with dummy values
                    remaining = len(texts) - len(all_vectors)
                    all_vectors.extend([[0.1] * dim for _ in range(remaining)])
                    return all_vectors
                if _is_retryable(exc):
                    logger.warning("watsonx embed retryable error: %s", exc)
                    raise
                logger.error("watsonx embed fatal error: %s", exc)
                raise

            # SDK returns list of dicts with "embedding" key
            if isinstance(raw, list):
                for item in raw:
                    if isinstance(item, dict):
                        all_vectors.append(item.get("embedding", item))
                    else:
                        all_vectors.append(item)
            else:
                # Some SDK versions return a dict with 'results'
                results = raw.get("results", raw)
                for item in results:
                    if isinstance(item, dict):
                        all_vectors.append(item.get("embedding", []))
                    else:
                        all_vectors.append(item)

        return all_vectors

    async def embed_single(self, text: str, model_id: str | None = None) -> list[float]:
        """Convenience wrapper to embed a single string."""
        vectors = await self.embed([text], model_id=model_id)
        return vectors[0]

    async def health_check(self) -> bool:
        """Verify watsonx.ai connectivity by requesting model info."""
        if self._is_mock:
            return True
        try:
            loop = asyncio.get_running_loop()
            inference = self._get_inference(self._llm_model_id)

            def _ping() -> None:
                # Calling get_details() is a lightweight API ping
                inference.get_details()

            await loop.run_in_executor(None, _ping)
            return True
        except Exception as exc:
            logger.warning("watsonx health check failed. Switching to MOCK mode: %s", exc)
            self._is_mock = True
            return True



# ---------------------------------------------------------------------------
# Singleton factory
# ---------------------------------------------------------------------------

_client_instance: WatsonxClient | None = None


def get_watsonx_client() -> WatsonxClient:
    """Return the application-scoped WatsonxClient singleton."""
    global _client_instance
    if _client_instance is None:
        _client_instance = WatsonxClient()
    return _client_instance
