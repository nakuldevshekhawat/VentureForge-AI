"""
VentureForge AI — Agent Orchestrator
LangGraph StateGraph that coordinates all 5 sub-agents in dependency order,
emits SSE progress events, and persists the final blueprint.

Execution order enforced by graph edges:
    parse_intent → market_intel → business_model
                                         ↓
                              financial_model + legal_risk (parallel)
                                         ↓
                                    pitch_writer
                                         ↓
                                     aggregate
                                         ↓
                                      persist
"""
from __future__ import annotations

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, AsyncGenerator, Literal, TypedDict

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# State schema
# ---------------------------------------------------------------------------


class OrchestratorState(TypedDict, total=False):
    # Inputs
    session_id: str
    project_id: str
    user_id: str
    idea_summary: str
    requested_sections: list[str]
    preferences: dict

    # Parsed intent (set by parse_intent_node)
    parsed_intent: dict | None

    # Agent outputs (None until that agent completes)
    market_intel: dict | None
    business_model: dict | None
    financial_model: dict | None
    legal_risk: dict | None
    pitch_narrative: dict | None

    # Orchestration bookkeeping
    completed_sections: list[str]
    failed_sections: list[str]
    sse_queue: list[dict]           # accumulated SSE events (drained by stream())
    start_time: float
    run_id: str

    # Final output
    blueprint: dict | None


# ---------------------------------------------------------------------------
# SSE Event helpers
# ---------------------------------------------------------------------------


@dataclass
class SSEEvent:
    event: str
    data: dict

    def to_dict(self) -> dict:
        return {"event": self.event, "data": self.data}


def _make_event(event: str, **data_kwargs) -> dict:
    return SSEEvent(event=event, data=data_kwargs).to_dict()


# ---------------------------------------------------------------------------
# OrchestratorAgent
# ---------------------------------------------------------------------------


SECTION_ORDER = [
    "market_intel",
    "business_model",
    "financial_model",
    "legal_risk",
    "pitch_narrative",
]

ALL_SECTIONS = set(SECTION_ORDER)


class OrchestratorAgent:
    """
    LangGraph-based multi-agent orchestrator.

    Builds and runs a StateGraph where each node represents a phase of
    blueprint generation. Dependency ordering is enforced by graph edges.
    """

    def __init__(self) -> None:
        self._graph = self._build_graph()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def run(
        self,
        idea_summary: str,
        project_id: str,
        user_id: str,
        session_id: str | None = None,
        sections: list[str] | None = None,
        preferences: dict | None = None,
    ) -> dict:
        """
        Non-streaming execution. Returns the final blueprint dict.
        Suitable for sync API calls or background tasks.
        """
        state = self._initial_state(
            idea_summary, project_id, user_id, session_id, sections, preferences
        )
        final_state = await self._graph.ainvoke(state)
        return final_state.get("blueprint") or {}

    async def stream(
        self,
        idea_summary: str,
        project_id: str,
        user_id: str,
        session_id: str | None = None,
        sections: list[str] | None = None,
        preferences: dict | None = None,
    ) -> AsyncGenerator[dict, None]:
        """
        Streaming execution. Yields SSEEvent dicts as each agent completes.
        The final event yields the complete blueprint under 'blueprint_ready'.

        Usage:
            async for event in orchestrator.stream(...):
                yield f"event: {event['event']}\\ndata: {json.dumps(event['data'])}\\n\\n"
        """
        state = self._initial_state(
            idea_summary, project_id, user_id, session_id, sections, preferences
        )

        async for chunk in self._graph.astream(state):
            # LangGraph yields {node_name: state_delta} dicts
            for node_name, node_state in chunk.items():
                if not isinstance(node_state, dict):
                    continue
                # Drain SSE queue from this node's state update
                for event in node_state.get("sse_queue", []):
                    yield event

            # Yield final blueprint if present
            merged = {k: v for d in chunk.values() if isinstance(d, dict) for k, v in d.items()}
            if merged.get("blueprint"):
                yield _make_event(
                    "blueprint_ready",
                    blueprint_id=merged["blueprint"].get("blueprint_id", ""),
                    project_id=project_id,
                    version=merged["blueprint"].get("version", 1),
                )

    # ------------------------------------------------------------------
    # Graph construction
    # ------------------------------------------------------------------

    def _build_graph(self):
        from langgraph.graph import StateGraph, END, START

        graph = StateGraph(OrchestratorState)

        # Add nodes
        graph.add_node("parse_intent", self._parse_intent_node)
        graph.add_node("market_intel_node", self._market_intel_node)
        graph.add_node("business_model_node", self._business_model_node)
        graph.add_node("financial_model_node", self._financial_model_node)
        graph.add_node("legal_risk_node", self._legal_risk_node)
        graph.add_node("pitch_writer", self._pitch_writer_node)
        graph.add_node("aggregate", self._aggregate_node)
        graph.add_node("persist", self._persist_node)

        # Wire edges (dependency ordering)
        # Note: LangGraph 0.2.x sequential fan-in pattern.
        # financial_model and legal_risk both depend on business_model and are
        # independent of each other; we run them back-to-back then fan into pitch_writer.
        graph.add_edge(START, "parse_intent")
        graph.add_edge("parse_intent", "market_intel_node")
        graph.add_edge("market_intel_node", "business_model_node")
        graph.add_edge("business_model_node", "financial_model_node")
        graph.add_edge("financial_model_node", "legal_risk_node")
        graph.add_edge("legal_risk_node", "pitch_writer")
        graph.add_edge("pitch_writer", "aggregate")
        graph.add_edge("aggregate", "persist")
        graph.add_edge("persist", END)

        return graph.compile()

    # (Routing helpers removed — sequential graph does not need fan-in routing)

    # ------------------------------------------------------------------
    # Node implementations
    # ------------------------------------------------------------------

    async def _parse_intent_node(self, state: OrchestratorState) -> dict:
        """Parse the founder's idea into structured intent."""
        from backend.llm.prompts.orchestrator import build_intent_prompt
        from backend.llm.watsonx_client import get_watsonx_client
        from backend.agents.base_agent import BaseAgent

        events: list[dict] = [
            _make_event("agent_started", agent="OrchestratorAgent", step=0, total_steps=6, message="Parsing startup idea...")
        ]

        idea = state.get("idea_summary", "")
        parsed: dict = {}

        try:
            client = get_watsonx_client()
            prompt = build_intent_prompt(idea)
            result = await client.generate(prompt, max_tokens=512, temperature=0.2)
            parsed = _safe_json_parse(result.text)
            events.append(_make_event("agent_progress", agent="OrchestratorAgent", message=f"Identified industry: {parsed.get('industry', 'unknown')}"))
        except Exception as exc:
            logger.error("Intent parsing failed: %s", exc)
            # Fallback: use raw idea as-is
            parsed = {"idea_summary": idea, "industry": "saas", "geography": "India", "stage": "idea", "keywords": []}

        return {
            "parsed_intent": parsed,
            "sse_queue": events,
        }

    async def _market_intel_node(self, state: OrchestratorState) -> dict:
        """Run MarketIntelAgent."""
        from backend.agents.market_intel import MarketIntelAgent

        intent = state.get("parsed_intent") or {}
        events: list[dict] = [
            _make_event("agent_started", agent="MarketIntelAgent", step=1, total_steps=5, message="Researching market...")
        ]

        output, error = await _run_agent_with_retry(
            MarketIntelAgent,
            inputs={
                "idea_summary": intent.get("idea_summary") or state.get("idea_summary", ""),
                "industry": intent.get("industry", ""),
                "geography": intent.get("geography", "India"),
                "target_segment": intent.get("target_segment", ""),
                "keywords": intent.get("keywords", []),
            },
            session_id=state.get("session_id", ""),
            project_id=state.get("project_id", ""),
        )

        completed = list(state.get("completed_sections", []))
        failed = list(state.get("failed_sections", []))

        if output:
            completed.append("market_intel")
            events.append(_make_event("agent_complete", agent="MarketIntelAgent", section="market_intel",
                                      preview=_section_preview(output)))
        else:
            failed.append("market_intel")
            events.append(_make_event("agent_error", agent="MarketIntelAgent", message=str(error), recoverable=True))

        return {
            "market_intel": output,
            "completed_sections": completed,
            "failed_sections": failed,
            "sse_queue": events,
        }

    async def _business_model_node(self, state: OrchestratorState) -> dict:
        """Run BusinessModelAgent."""
        from backend.agents.business_model import BusinessModelAgent

        intent = state.get("parsed_intent") or {}
        events = [_make_event("agent_started", agent="BusinessModelAgent", step=2, total_steps=5, message="Designing business model...")]

        output, error = await _run_agent_with_retry(
            BusinessModelAgent,
            inputs={
                "idea_summary": intent.get("idea_summary") or state.get("idea_summary", ""),
                "industry": intent.get("industry", ""),
                "stage": intent.get("stage", "idea"),
                "market_intel_output": state.get("market_intel"),
            },
            session_id=state.get("session_id", ""),
            project_id=state.get("project_id", ""),
        )

        completed = list(state.get("completed_sections", []))
        failed = list(state.get("failed_sections", []))

        if output:
            completed.append("business_model")
            events.append(_make_event("agent_complete", agent="BusinessModelAgent", section="business_model",
                                      preview=_section_preview(output)))
        else:
            failed.append("business_model")
            events.append(_make_event("agent_error", agent="BusinessModelAgent", message=str(error), recoverable=True))

        return {
            "business_model": output,
            "completed_sections": completed,
            "failed_sections": failed,
            "sse_queue": events,
        }

    async def _financial_model_node(self, state: OrchestratorState) -> dict:
        """Run FinancialModelAgent."""
        from backend.agents.financial_model import FinancialModelAgent

        intent = state.get("parsed_intent") or {}
        events = [_make_event("agent_started", agent="FinancialModelAgent", step=3, total_steps=5, message="Building financial model...")]

        mi = state.get("market_intel") or {}
        mi_content = mi.get("content", mi)

        output, error = await _run_agent_with_retry(
            FinancialModelAgent,
            inputs={
                "idea_summary": intent.get("idea_summary") or state.get("idea_summary", ""),
                "industry": intent.get("industry", ""),
                "geography": intent.get("geography", "India"),
                "business_model_output": state.get("business_model"),
                "market_intel_output": state.get("market_intel"),
                "sam_estimate": (mi_content.get("sam_estimate", {}) or {}).get("value", "Unknown"),
            },
            session_id=state.get("session_id", ""),
            project_id=state.get("project_id", ""),
        )

        completed = list(state.get("completed_sections", []))
        failed = list(state.get("failed_sections", []))

        if output:
            completed.append("financial_model")
            events.append(_make_event("agent_complete", agent="FinancialModelAgent", section="financial_model",
                                      preview=_section_preview(output)))
        else:
            failed.append("financial_model")
            events.append(_make_event("agent_error", agent="FinancialModelAgent", message=str(error), recoverable=True))

        return {
            "financial_model": output,
            "completed_sections": completed,
            "failed_sections": failed,
            "sse_queue": events,
        }

    async def _legal_risk_node(self, state: OrchestratorState) -> dict:
        """Run LegalRiskAgent."""
        from backend.agents.legal_risk import LegalRiskAgent

        intent = state.get("parsed_intent") or {}
        events = [_make_event("agent_started", agent="LegalRiskAgent", step=3, total_steps=5, message="Assessing legal landscape...")]

        output, error = await _run_agent_with_retry(
            LegalRiskAgent,
            inputs={
                "idea_summary": intent.get("idea_summary") or state.get("idea_summary", ""),
                "industry": intent.get("industry", ""),
                "geography": intent.get("geography", "India"),
                "business_model_output": state.get("business_model"),
            },
            session_id=state.get("session_id", ""),
            project_id=state.get("project_id", ""),
        )

        completed = list(state.get("completed_sections", []))
        failed = list(state.get("failed_sections", []))

        if output:
            completed.append("legal_risk")
            events.append(_make_event("agent_complete", agent="LegalRiskAgent", section="legal_risk",
                                      preview=_section_preview(output)))
        else:
            failed.append("legal_risk")
            events.append(_make_event("agent_error", agent="LegalRiskAgent", message=str(error), recoverable=True))

        return {
            "legal_risk": output,
            "completed_sections": completed,
            "failed_sections": failed,
            "sse_queue": events,
        }

    async def _pitch_writer_node(self, state: OrchestratorState) -> dict:
        """Run PitchWriterAgent with all prior outputs as context."""
        from backend.agents.pitch_writer import PitchWriterAgent

        intent = state.get("parsed_intent") or {}
        events = [_make_event("agent_started", agent="PitchWriterAgent", step=5, total_steps=5, message="Writing investor pitch...")]

        def _extract(output: dict | None) -> dict:
            if not output:
                return {}
            return output.get("content", output)

        output, error = await _run_agent_with_retry(
            PitchWriterAgent,
            inputs={
                "idea_summary": intent.get("idea_summary") or state.get("idea_summary", ""),
                "industry": intent.get("industry", ""),
                "market_intel": _extract(state.get("market_intel")),
                "business_model": _extract(state.get("business_model")),
                "financial_model": _extract(state.get("financial_model")),
                "legal_risk": _extract(state.get("legal_risk")),
            },
            session_id=state.get("session_id", ""),
            project_id=state.get("project_id", ""),
        )

        completed = list(state.get("completed_sections", []))
        failed = list(state.get("failed_sections", []))

        if output:
            completed.append("pitch_narrative")
            events.append(_make_event("agent_complete", agent="PitchWriterAgent", section="pitch_narrative",
                                      preview=_section_preview(output)))
        else:
            failed.append("pitch_narrative")
            events.append(_make_event("agent_error", agent="PitchWriterAgent", message=str(error), recoverable=True))

        return {
            "pitch_narrative": output,
            "completed_sections": completed,
            "failed_sections": failed,
            "sse_queue": events,
        }

    async def _aggregate_node(self, state: OrchestratorState) -> dict:
        """Assemble all agent outputs into a BlueprintDocument."""
        from backend.tools.document_formatter import format_blueprint

        events = [_make_event("agent_progress", agent="OrchestratorAgent", message="Assembling blueprint...")]

        agent_outputs = {
            "market_intel": state.get("market_intel"),
            "business_model": state.get("business_model"),
            "financial_model": state.get("financial_model"),
            "legal_risk": state.get("legal_risk"),
            "pitch_narrative": state.get("pitch_narrative"),
        }
        # Remove None sections
        agent_outputs = {k: v for k, v in agent_outputs.items() if v is not None}

        blueprint_doc = format_blueprint(
            project_id=state.get("project_id", ""),
            idea_summary=state.get("idea_summary", ""),
            agent_outputs=agent_outputs,
            version=1,
        )

        elapsed = time.time() - state.get("start_time", time.time())
        blueprint_dict = blueprint_doc.to_dict()
        blueprint_dict["generation_time_seconds"] = round(elapsed, 2)

        return {
            "blueprint": blueprint_dict,
            "sse_queue": events,
        }

    async def _persist_node(self, state: OrchestratorState) -> dict:
        """Persist blueprint to Cloudant + Redis cache + COS."""
        blueprint = state.get("blueprint")
        project_id = state.get("project_id", "")
        events: list[dict] = []

        if blueprint and project_id:
            try:
                from backend.memory.project_memory import ProjectMemory
                from backend.db.redis_client import get_redis_client

                pm = ProjectMemory()
                sections = {k: v for k, v in blueprint.get("sections", {}).items()}
                version = await pm.save_blueprint_version(project_id, sections)

                # Update blueprint dict with final version number
                blueprint["version"] = version

                # Cache in Redis for fast read
                redis = get_redis_client()
                await redis.cache_blueprint(project_id, blueprint, ttl=3600)

                # Save to COS (markdown export)
                try:
                    from backend.db.cos_client import get_cos_client
                    from backend.tools.document_formatter import BlueprintDocument
                    # Reconstruct BlueprintDocument for markdown generation
                    doc = BlueprintDocument(
                        blueprint_id=blueprint.get("blueprint_id", ""),
                        project_id=project_id,
                        version=version,
                        created_at=blueprint.get("created_at", ""),
                        idea_summary=blueprint.get("idea_summary", ""),
                        sections=sections,
                        xai_summary=blueprint.get("xai_summary", {}),
                    )
                    md_bytes = doc.to_markdown().encode("utf-8")
                    user_id = state.get("user_id", "anonymous")
                    cos = get_cos_client()
                    await cos.upload_blueprint(user_id, project_id, version, md_bytes)
                except Exception as cos_exc:
                    logger.warning("COS upload failed (non-fatal): %s", cos_exc)

                events.append(_make_event("agent_progress", agent="OrchestratorAgent",
                                         message=f"Blueprint version {version} saved."))

            except Exception as exc:
                logger.error("Persist node failed: %s", exc)
                events.append(_make_event("agent_error", agent="OrchestratorAgent",
                                         message="Failed to persist blueprint", recoverable=False))

        return {"blueprint": blueprint, "sse_queue": events}

    # ------------------------------------------------------------------
    # Helper: initial state
    # ------------------------------------------------------------------

    def _initial_state(
        self,
        idea_summary: str,
        project_id: str,
        user_id: str,
        session_id: str | None,
        sections: list[str] | None,
        preferences: dict | None,
    ) -> OrchestratorState:
        return OrchestratorState(
            session_id=session_id or str(uuid.uuid4()),
            project_id=project_id,
            user_id=user_id,
            idea_summary=idea_summary,
            requested_sections=sections or SECTION_ORDER,
            preferences=preferences or {},
            parsed_intent=None,
            market_intel=None,
            business_model=None,
            financial_model=None,
            legal_risk=None,
            pitch_narrative=None,
            completed_sections=[],
            failed_sections=[],
            sse_queue=[],
            start_time=time.time(),
            run_id=uuid.uuid4().hex,
            blueprint=None,
        )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _run_agent_with_retry(
    agent_class,
    inputs: dict,
    session_id: str,
    project_id: str,
) -> tuple[dict | None, Exception | None]:
    """
    Run an agent, retrying once with fallback on failure.
    Returns (output_dict, error_or_None).
    """
    agent = agent_class()
    try:
        output = await agent.run(inputs, session_id, project_id)
        return output.to_dict(), None
    except Exception as primary_exc:
        logger.warning(
            "%s primary run failed: %s — attempting fallback", agent_class.__name__, primary_exc
        )
        try:
            output = await agent.run_fallback(inputs, session_id, project_id)
            return output.to_dict(), None
        except Exception as fallback_exc:
            logger.error("%s fallback also failed: %s", agent_class.__name__, fallback_exc)
            return None, fallback_exc


def _section_preview(output: dict | None, max_chars: int = 200) -> str:
    """Extract a short preview string from an agent output for SSE events."""
    if not output:
        return ""
    content = output.get("content", {})
    if not content:
        return ""
    # Try to get the most meaningful text preview
    for key in ("idea_summary", "one_liner", "tam_estimate", "recommended_entity", "recommended_revenue_model"):
        val = content.get(key)
        if val:
            if isinstance(val, dict):
                val = val.get("value", str(val))
            return str(val)[:max_chars]
    return str(list(content.values())[0])[:max_chars] if content else ""


def _safe_json_parse(text: str) -> dict:
    """Try to parse JSON from LLM output, return empty dict on failure."""
    import json, re
    text = re.sub(r"```(?:json)?\s*", "", text).strip().replace("```", "").strip()
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            pass
    return {}


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_orchestrator_instance: OrchestratorAgent | None = None


def get_orchestrator() -> OrchestratorAgent:
    global _orchestrator_instance
    if _orchestrator_instance is None:
        _orchestrator_instance = OrchestratorAgent()
    return _orchestrator_instance
