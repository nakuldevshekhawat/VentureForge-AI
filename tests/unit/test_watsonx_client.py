"""
Unit tests for IBM watsonx.ai LLM client.
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.llm.watsonx_client import GenerateResult, TokenUsage, WatsonxClient


@pytest.fixture
def mock_settings(monkeypatch):
    monkeypatch.setenv("WATSONX_API_KEY", "test-key")
    monkeypatch.setenv("WATSONX_PROJECT_ID", "test-project")
    monkeypatch.setenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")


@pytest.fixture
def client():
    """Create a WatsonxClient with mocked SDK."""
    with patch("backend.llm.watsonx_client.get_settings") as mock_get:
        settings = MagicMock()
        settings.watsonx_api_key = "test-key"
        settings.watsonx_project_id = "test-project"
        settings.watsonx_url = "https://us-south.ml.cloud.ibm.com"
        settings.watsonx_llm_model_id = "ibm/granite-13b-chat-v2"
        settings.watsonx_embed_model_id = "ibm/slate-125m-english-rtrvr"
        mock_get.return_value = settings
        c = WatsonxClient()
        return c


@pytest.mark.asyncio
async def test_generate_returns_result(client):
    """generate() should return a GenerateResult with text and token usage."""
    mock_inference = MagicMock()
    mock_inference.generate.return_value = {
        "results": [
            {
                "generated_text": "Test output from Granite",
                "generated_token_count": 50,
                "stop_reason": "eos_token",
            }
        ],
        "system": {},
    }
    client._inference_cache["ibm/granite-13b-chat-v2"] = mock_inference

    result = await client.generate("Hello Granite!")

    assert isinstance(result, GenerateResult)
    assert result.text == "Test output from Granite"
    assert result.usage.completion_tokens == 50


@pytest.mark.asyncio
async def test_embed_returns_vectors(client):
    """embed() should return a list of float vectors."""
    mock_embeddings = MagicMock()
    mock_embeddings.embed_documents.return_value = [
        {"embedding": [0.1, 0.2, 0.3]},
        {"embedding": [0.4, 0.5, 0.6]},
    ]
    client._embeddings_handle = mock_embeddings

    result = await client.embed(["text one", "text two"])

    assert len(result) == 2
    assert len(result[0]) == 3
    assert result[0][0] == pytest.approx(0.1)


@pytest.mark.asyncio
async def test_embed_single(client):
    """embed_single() convenience method should return one vector."""
    mock_embeddings = MagicMock()
    mock_embeddings.embed_documents.return_value = [{"embedding": [0.1, 0.2, 0.3]}]
    client._embeddings_handle = mock_embeddings

    result = await client.embed_single("hello")
    assert isinstance(result, list)
    assert len(result) == 3
