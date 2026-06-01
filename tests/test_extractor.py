from __future__ import annotations
import json
from unittest.mock import MagicMock, patch
from meeting2ticket.extractor import extract, ActionItem


def _mock_response(items: list[dict]) -> MagicMock:
    msg = MagicMock()
    msg.content = [MagicMock(text=json.dumps(items))]
    return msg


def test_extract_basic():
    sample = [
        {"title": "Fix login bug", "description": "Users can't log in on mobile", "assignee": "Alice", "priority": "high"},
        {"title": "Update README", "description": "", "assignee": None, "priority": "low"},
    ]
    with patch("meeting2ticket.extractor.anthropic.Anthropic") as MockClient:
        MockClient.return_value.messages.create.return_value = _mock_response(sample)
        items = extract("some notes", "fake-key")
    assert len(items) == 2
    assert items[0].title == "Fix login bug"
    assert items[0].assignee == "Alice"
    assert items[0].priority == "high"
    assert items[1].assignee is None


def test_extract_empty_notes():
    with patch("meeting2ticket.extractor.anthropic.Anthropic") as MockClient:
        MockClient.return_value.messages.create.return_value = _mock_response([])
        items = extract("no actions here", "fake-key")
    assert items == []


def test_extract_missing_optional_fields():
    sample = [{"title": "Deploy to prod", "priority": "urgent"}]
    with patch("meeting2ticket.extractor.anthropic.Anthropic") as MockClient:
        MockClient.return_value.messages.create.return_value = _mock_response(sample)
        items = extract("deploy notes", "fake-key")
    assert items[0].description == ""
    assert items[0].assignee is None
