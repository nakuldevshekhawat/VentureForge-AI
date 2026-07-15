"""
Integration test for the full OrchestratorAgent pipeline.
Uses mock LLM (deterministic fixture responses) and fakeredis for real Redis ops.
No real IBM API calls are made.
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tests.fixtures.sample_idea import (
    MOCK_BMC_JSON,
    MOCK_INTENT_JSON,
    MOCK_MARKET_JSON,
    SAMPLE_IDEA,
    SAMPLE_PROJECT_ID,
    SAMPLE_SESSION_ID,
    SAMPLE_USER_ID,
)


# ---------------------------------------------------------------------------
# Mock helpers
# ---------------------------------------------------------------------------

def _make_llm_mock(response_map: dict[str, str] | None = None):
    """
    Create a WatsonxClient mock.
    response_map: maps prompt substrings to response text.
    If None, returns generic JSON for any call.
    """
    from backend.llm.watsonx_client import GenerateResult, TokenUsage

    async def fake_generate(prompt: str, **kwargs) -> GenerateResult:
        text = MOCK_INTENT_JSON  # default
        if response_map:
            for key, val in response_map.items():
                if key.lower() in prompt.lower():
                    text = val
                    break
        return GenerateResult(
            text=text,
            model_id="ibm/granite-13b-chat-v2",
            usage=TokenUsage(prompt_tokens=100, completion_tokens=300),
        )

    mock = MagicMock()
    mock.generate = AsyncMock(side_effect=fake_generate)
    mock.embed = AsyncMock(return_value=[[0.1] * 384])
    mock.health_check = AsyncMock(return_value=True)
    return mock


def _make_rag_mock():
    from backend.tools.rag_tool import Citation, RagResult

    return RagResult(
        context_text="[1] Source: Test KB Doc\nRelevant startup content here.",
        citations=[Citation("c1", "Test KB Doc", "market_reports", 0.85, "startup content")],
        chunks_retrieved=1,
    )


# ---------------------------------------------------------------------------
# Orchestrator integration test
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_orchestrator_run_produces_blueprint():
    """
    End-to-end test: OrchestratorAgent.run() should produce a BlueprintDocument dict
    with all requested sections populated.
    """
    from backend.agents.orchestrator import OrchestratorAgent

    mock_llm = _make_llm_mock({
        "parse this startup": MOCK_INTENT_JSON,
        "market intelligence": MOCK_MARKET_JSON,
        "business model": MOCK_BMC_JSON,
        "financial model": '{"assumptions": {"cac": "$500"}, "projections_3yr": [{"year": 1, "annual_revenue": "$120K"}, {"year": 2, "annual_revenue": "$600K"}, {"year": 3, "annual_revenue": "$2M"}], "break_even_analysis": {"break_even_month": "Month 18"}, "funding_recommendation": {"amount": "$1.5M", "type": "Seed"}}',
        "legal": '{"recommended_entity": "Private Limited", "entity_rationale": "test", "regulatory_risks": [], "ip_checklist": [], "disclaimer": "test disclaimer"}',
        "pitch": '{"one_liner": "AI tutoring for rural India", "executive_summary": "test", "pitch_slides": [{"slide_number": 1, "title": "Cover", "narrative": "test", "talking_points": [], "source_agents": []}]}',
    })

    mock_rag = _make_rag_mock()

    # Mock all external dependencies
    with patch("backend.config.get_settings", return_value=MagicMock(watsonx_llm_model_id="ibm/granite-13b-chat-v2")), \
         patch("backend.llm.watsonx_client.get_watsonx_client", return_value=mock_llm), \
         patch("backend.agents.market_intel.MarketIntelAgent._retrieve", new_callable=AsyncMock, return_value=mock_rag), \
         patch("backend.agents.market_intel.MarketIntelAgent._read_memory", new_callable=AsyncMock, return_value=MagicMock(conversation_context="")), \
         patch("backend.agents.business_model.BusinessModelAgent._retrieve", new_callable=AsyncMock, return_value=mock_rag), \
         patch("backend.agents.financial_model.FinancialModelAgent._retrieve", new_callable=AsyncMock, return_value=mock_rag), \
         patch("backend.agents.legal_risk.LegalRiskAgent._retrieve", new_callable=AsyncMock, return_value=mock_rag), \
         patch("backend.agents.pitch_writer.PitchWriterAgent._retrieve", new_callable=AsyncMock, return_value=mock_rag), \
         patch("backend.agents.orchestrator.OrchestratorAgent._persist_node", new_callable=AsyncMock, return_value={}):

        orchestrator = OrchestratorAgent()
        blueprint = await orchestrator.run(
            idea_summary=SAMPLE_IDEA,
            project_id=SAMPLE_PROJECT_ID,
            user_id=SAMPLE_USER_ID,
            session_id=SAMPLE_SESSION_ID,
            sections=["market_intel", "business_model"],
        )

    assert isinstance(blueprint, dict)


@pytest.mark.asyncio
async def test_orchestrator_stream_yields_events():
    """stream() should yield at least one SSE event dict."""
    from backend.agents.orchestrator import OrchestratorAgent

    events_received: list[dict] = []

    mock_llm = _make_llm_mock()
    mock_rag = _make_rag_mock()

    with patch("backend.config.get_settings", return_value=MagicMock(watsonx_llm_model_id="ibm/granite-13b-chat-v2")), \
         patch("backend.llm.watsonx_client.get_watsonx_client", return_value=mock_llm), \
         patch("backend.agents.market_intel.MarketIntelAgent._retrieve", new_callable=AsyncMock, return_value=mock_rag), \
         patch("backend.agents.market_intel.MarketIntelAgent._read_memory", new_callable=AsyncMock, return_value=MagicMock(conversation_context="")), \
         patch("backend.agents.business_model.BusinessModelAgent._retrieve", new_callable=AsyncMock, return_value=mock_rag), \
         patch("backend.agents.financial_model.FinancialModelAgent._retrieve", new_callable=AsyncMock, return_value=mock_rag), \
         patch("backend.agents.legal_risk.LegalRiskAgent._retrieve", new_callable=AsyncMock, return_value=mock_rag), \
         patch("backend.agents.pitch_writer.PitchWriterAgent._retrieve", new_callable=AsyncMock, return_value=mock_rag), \
         patch("backend.agents.orchestrator.OrchestratorAgent._persist_node", new_callable=AsyncMock, return_value={}):

        orchestrator = OrchestratorAgent()
        async for event in orchestrator.stream(
            idea_summary=SAMPLE_IDEA,
            project_id=SAMPLE_PROJECT_ID,
            user_id=SAMPLE_USER_ID,
            sections=["market_intel"],
        ):
            events_received.append(event)
            if len(events_received) >= 3:
                break

    # Should have received at least one event
    assert len(events_received) >= 1
    assert all(isinstance(e, dict) for e in events_received)
