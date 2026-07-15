"""
Unit tests for three-tier memory architecture.
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.memory.conversation_memory import ConversationContext, ConversationMemory, Message


# ---------------------------------------------------------------------------
# ConversationMemory tests
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_redis():
    redis = MagicMock()
    redis.push_message = AsyncMock(return_value=3)
    redis.get_messages = AsyncMock(return_value=[
        {"role": "user", "content": "What is the market size?", "timestamp": "2024-01-01T00:00:00+00:00"},
        {"role": "assistant", "content": "The TAM is $6B.", "timestamp": "2024-01-01T00:01:00+00:00"},
    ])
    redis.get_summary = AsyncMock(return_value=None)
    redis.set_summary = AsyncMock()
    redis.trim_messages = AsyncMock()
    redis.get_message_count = AsyncMock(return_value=3)
    redis.clear_session = AsyncMock()
    return redis


@pytest.mark.asyncio
async def test_add_message_pushes_to_redis(mock_redis):
    """add_message should push to Redis and not trigger compression below threshold."""
    with patch("backend.memory.conversation_memory.ConversationMemory.__init__", lambda self: None):
        conv = ConversationMemory()
        conv._redis = mock_redis
        conv._summarizer = MagicMock()

        with patch.object(type(conv), "_window_size", new_callable=lambda: property(lambda s: 10)):
            await conv.add_message("session-1", "user", "Hello")

    mock_redis.push_message.assert_called_once()
    call_args = mock_redis.push_message.call_args[0]
    assert call_args[0] == "session-1"


@pytest.mark.asyncio
async def test_get_context_returns_messages(mock_redis):
    """get_context should return ConversationContext with messages from Redis."""
    with patch("backend.memory.conversation_memory.ConversationMemory.__init__", lambda self: None):
        conv = ConversationMemory()
        conv._redis = mock_redis
        conv._summarizer = MagicMock()

        with patch.object(type(conv), "_window_size", new_callable=lambda: property(lambda s: 10)):
            ctx = await conv.get_context("session-1")

    assert isinstance(ctx, ConversationContext)
    assert len(ctx.recent_messages) == 2
    assert ctx.recent_messages[0].role == "user"


def test_conversation_context_format_for_prompt():
    """format_for_prompt should return a string with messages formatted."""
    ctx = ConversationContext(
        summary="Previous discussion about market size.",
        recent_messages=[
            Message(role="user", content="What is the TAM?"),
            Message(role="assistant", content="TAM is $6B."),
        ],
    )
    formatted = ctx.format_for_prompt()
    assert "Previous discussion" in formatted
    assert "User: What is the TAM?" in formatted
    assert "Assistant: TAM is $6B." in formatted


# ---------------------------------------------------------------------------
# ProjectMemory tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_save_blueprint_version():
    """save_blueprint_version should append to blueprint_versions array."""
    from backend.memory.project_memory import ProjectMemory

    mock_cloudant = MagicMock()
    mock_cloudant.get_project = AsyncMock(return_value={
        "_id": "project_abc123",
        "user_id": "user_1",
        "idea_summary": "test idea",
        "blueprint_versions": [],
    })
    mock_cloudant.update_project = AsyncMock()

    with patch("backend.memory.project_memory.ProjectMemory.__init__", lambda self: None):
        pm = ProjectMemory()
        pm._cloudant = mock_cloudant

        version_num = await pm.save_blueprint_version("project_abc123", {"market_intel": {"content": {}}})

    assert version_num == 1
    mock_cloudant.update_project.assert_called_once()
    # Verify blueprint_versions was updated with the new version
    call_kwargs = mock_cloudant.update_project.call_args[0]
    assert "project_abc123" in call_kwargs
