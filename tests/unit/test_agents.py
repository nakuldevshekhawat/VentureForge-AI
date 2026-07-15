"""
Unit tests for all five sub-agents.
Tests use mocked LLM and RAG — no real API calls.
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tests.fixtures.sample_idea import (
    MOCK_BMC_JSON,
    MOCK_MARKET_JSON,
    SAMPLE_IDEA,
    SAMPLE_PROJECT_ID,
    SAMPLE_SESSION_ID,
)


def _make_mock_rag():
    """Create a mock RAG result with one citation."""
    from backend.tools.rag_tool import Citation, RagResult

    return RagResult(
        context_text="[1] Source: Test Document (market_reports)\nTest content here.",
        citations=[
            Citation(
                chunk_id="test_chunk",
                document="Test Document",
                corpus_type="market_reports",
                relevance_score=0.85,
                excerpt="Test content here.",
            )
        ],
        chunks_retrieved=1,
        query="test query",
    )


def _make_agent_call_llm_mock(response_text: str):
    """Return an AsyncMock for _call_llm that returns (text, TokenUsage)."""
    from backend.agents.base_agent import TokenUsage
    return AsyncMock(return_value=(response_text, TokenUsage(prompt_tokens=100, completion_tokens=200)))


# ---------------------------------------------------------------------------
# MarketIntelAgent tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_market_intel_agent_run():
    """MarketIntelAgent.run() should return an AgentOutput with market_intel section."""
    from backend.agents.market_intel import MarketIntelAgent

    mock_rag = _make_mock_rag()
    agent = MarketIntelAgent.__new__(MarketIntelAgent)
    # Directly inject mocked dependencies — avoids patching deeply-nested imports
    agent._llm = MagicMock()
    agent._settings = MagicMock(watsonx_llm_model_id="ibm/granite-13b-chat-v2")
    agent._model_id = "ibm/granite-13b-chat-v2"
    agent._call_llm = _make_agent_call_llm_mock(MOCK_MARKET_JSON)
    agent._retrieve = AsyncMock(return_value=mock_rag)
    agent._read_memory = AsyncMock(return_value=MagicMock(conversation_context=""))

    output = await agent.run(
        inputs={"idea_summary": SAMPLE_IDEA, "industry": "edtech", "geography": "India", "target_segment": "students", "keywords": []},
        session_id=SAMPLE_SESSION_ID,
        project_id=SAMPLE_PROJECT_ID,
    )

    assert output.section == "market_intel"
    assert output.agent_name == "MarketIntelAgent"
    assert isinstance(output.content, dict)
    assert output.xai_metadata is not None
    assert len(output.xai_metadata.reasoning_steps) > 0


# ---------------------------------------------------------------------------
# BusinessModelAgent tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_business_model_agent_run():
    """BusinessModelAgent.run() should return a structured BMC output."""
    from backend.agents.business_model import BusinessModelAgent

    mock_rag = _make_mock_rag()
    agent = BusinessModelAgent.__new__(BusinessModelAgent)
    agent._llm = MagicMock()
    agent._settings = MagicMock(watsonx_llm_model_id="ibm/granite-13b-chat-v2")
    agent._model_id = "ibm/granite-13b-chat-v2"
    agent._call_llm = _make_agent_call_llm_mock(MOCK_BMC_JSON)
    agent._retrieve = AsyncMock(return_value=mock_rag)

    output = await agent.run(
        inputs={"idea_summary": SAMPLE_IDEA, "industry": "edtech", "stage": "idea"},
        session_id=SAMPLE_SESSION_ID,
        project_id=SAMPLE_PROJECT_ID,
    )

    assert output.section == "business_model"
    assert isinstance(output.content, dict)


# ---------------------------------------------------------------------------
# BaseAgent JSON parsing tests
# ---------------------------------------------------------------------------


def test_parse_json_response_handles_markdown_fences():
    """_parse_json_response should strip markdown code fences."""
    from backend.agents.market_intel import MarketIntelAgent

    agent = MarketIntelAgent.__new__(MarketIntelAgent)
    text = '```json\n{"key": "value"}\n```'
    result = agent._parse_json_response(text)
    assert result == {"key": "value"}


def test_parse_json_response_handles_trailing_text():
    """_parse_json_response should extract JSON even with text before/after."""
    from backend.agents.market_intel import MarketIntelAgent

    agent = MarketIntelAgent.__new__(MarketIntelAgent)
    text = 'Here is the JSON output:\n{"key": "value"}\nEnd of response.'
    result = agent._parse_json_response(text)
    assert result == {"key": "value"}


def test_parse_json_response_falls_back_on_invalid():
    """_parse_json_response should return dict with raw_output on failure."""
    from backend.agents.market_intel import MarketIntelAgent

    agent = MarketIntelAgent.__new__(MarketIntelAgent)
    result = agent._parse_json_response("not valid json at all")
    assert isinstance(result, dict)
