from __future__ import annotations
import json
from unittest.mock import MagicMock, patch
from meeting2ticket.extractor import extract, ActionItem
from meeting2ticket.config import LLMConfig


def _claude_cfg(model="claude-sonnet-4-6"):
    return LLMConfig(provider="claude", api_key="fake-key", model=model)

def _openai_cfg(model="gpt-4o"):
    return LLMConfig(provider="openai", api_key="fake-key", model=model)

def _openrouter_cfg(model="openai/gpt-4o"):
    return LLMConfig(provider="openrouter", api_key="fake-key", model=model)


def _mock_claude_response(items: list[dict]) -> MagicMock:
    msg = MagicMock()
    msg.content = [MagicMock(text=json.dumps(items))]
    return msg


def _mock_openai_response(items: list[dict]) -> MagicMock:
    choice = MagicMock()
    choice.message.content = json.dumps(items)
    resp = MagicMock()
    resp.choices = [choice]
    return resp


# --- Claude ---

def test_extract_claude_basic():
    sample = [
        {"title": "Fix login bug", "description": "Users can't log in on mobile", "assignee": "Alice", "priority": "high"},
        {"title": "Update README", "description": "", "assignee": None, "priority": "low"},
    ]
    with patch("meeting2ticket.extractor.anthropic_sdk.Anthropic") as MockClient:
        MockClient.return_value.messages.create.return_value = _mock_claude_response(sample)
        items = extract("some notes", _claude_cfg())
    assert len(items) == 2
    assert items[0].title == "Fix login bug"
    assert items[0].assignee == "Alice"
    assert items[1].assignee is None


def test_extract_claude_empty():
    with patch("meeting2ticket.extractor.anthropic_sdk.Anthropic") as MockClient:
        MockClient.return_value.messages.create.return_value = _mock_claude_response([])
        items = extract("no actions here", _claude_cfg())
    assert items == []


# --- OpenAI ---

def test_extract_openai_basic():
    sample = [{"title": "Deploy to staging", "description": "Run deploy script", "assignee": "Bob", "priority": "urgent"}]
    with patch("meeting2ticket.extractor.OpenAI") as MockClient:
        MockClient.return_value.chat.completions.create.return_value = _mock_openai_response(sample)
        items = extract("deploy notes", _openai_cfg())
    assert items[0].title == "Deploy to staging"
    assert items[0].priority == "urgent"
    # Must NOT pass base_url for OpenAI
    _, kwargs = MockClient.call_args
    assert "base_url" not in kwargs


def test_extract_openai_strips_markdown_fence():
    sample = [{"title": "Write tests", "priority": "medium"}]
    raw = f"```json\n{json.dumps(sample)}\n```"
    with patch("meeting2ticket.extractor.OpenAI") as MockClient:
        resp = MagicMock()
        resp.choices[0].message.content = raw
        MockClient.return_value.chat.completions.create.return_value = resp
        items = extract("test notes", _openai_cfg())
    assert items[0].title == "Write tests"


# --- OpenRouter ---

def test_extract_openrouter_uses_base_url():
    sample = [{"title": "Review PR", "priority": "low"}]
    with patch("meeting2ticket.extractor.OpenAI") as MockClient:
        MockClient.return_value.chat.completions.create.return_value = _mock_openai_response(sample)
        items = extract("review notes", _openrouter_cfg())
    assert items[0].title == "Review PR"
    # Must pass OpenRouter base_url
    _, kwargs = MockClient.call_args
    assert kwargs.get("base_url") == "https://openrouter.ai/api/v1"


# --- Shared ---

def test_extract_missing_optional_fields():
    sample = [{"title": "Deploy to prod", "priority": "urgent"}]
    with patch("meeting2ticket.extractor.anthropic_sdk.Anthropic") as MockClient:
        MockClient.return_value.messages.create.return_value = _mock_claude_response(sample)
        items = extract("deploy notes", _claude_cfg())
    assert items[0].description == ""
    assert items[0].assignee is None
