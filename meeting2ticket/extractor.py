from __future__ import annotations
import json
from dataclasses import dataclass

import anthropic

_SYSTEM = """\
You are an expert at reading meeting notes and extracting actionable tickets.
For each action item you find, produce a JSON object with these fields:
  - title: string (concise, imperative, max 80 chars)
  - description: string (what needs to be done and any relevant context)
  - assignee: string or null (name of the person responsible, if mentioned)
  - priority: "urgent" | "high" | "medium" | "low"

Return ONLY a JSON array of these objects. No prose, no markdown fences, just the array.
If there are no action items, return an empty array [].
"""


@dataclass
class ActionItem:
    title: str
    description: str
    assignee: str | None
    priority: str


def extract(notes: str, api_key: str) -> list[ActionItem]:
    client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        system=_SYSTEM,
        messages=[{"role": "user", "content": f"Meeting notes:\n\n{notes}"}],
    )
    raw = message.content[0].text.strip()
    items = json.loads(raw)
    return [
        ActionItem(
            title=i["title"],
            description=i.get("description", ""),
            assignee=i.get("assignee"),
            priority=i.get("priority", "medium"),
        )
        for i in items
    ]
