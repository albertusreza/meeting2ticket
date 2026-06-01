from __future__ import annotations
import json
from dataclasses import dataclass

import anthropic as anthropic_sdk

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None  # type: ignore

from .config import LLMConfig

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

_USER_TMPL = "Meeting notes:\n\n{notes}"

_OPENROUTER_BASE = "https://openrouter.ai/api/v1"


@dataclass
class ActionItem:
    title: str
    description: str
    assignee: str | None
    priority: str


def _parse(raw: str) -> list[ActionItem]:
    # Strip accidental markdown fences if the model ignores instructions
    text = raw.strip()
    if text.startswith("```"):
        text = "\n".join(text.splitlines()[1:])
    if text.endswith("```"):
        text = "\n".join(text.splitlines()[:-1])
    items = json.loads(text.strip())
    return [
        ActionItem(
            title=i["title"],
            description=i.get("description", ""),
            assignee=i.get("assignee"),
            priority=i.get("priority", "medium"),
        )
        for i in items
    ]


def _extract_claude(notes: str, cfg: LLMConfig) -> list[ActionItem]:
    client = anthropic_sdk.Anthropic(api_key=cfg.api_key)
    message = client.messages.create(
        model=cfg.model,
        max_tokens=2048,
        system=_SYSTEM,
        messages=[{"role": "user", "content": _USER_TMPL.format(notes=notes)}],
    )
    return _parse(message.content[0].text)


def _extract_openai_compat(notes: str, cfg: LLMConfig, base_url: str | None = None) -> list[ActionItem]:
    if OpenAI is None:
        raise ImportError(
            "openai package is required for OpenAI/OpenRouter. "
            "Run: pip install 'meeting2ticket[openai]'"
        )
    kwargs: dict = {"api_key": cfg.api_key}
    if base_url:
        kwargs["base_url"] = base_url
    client = OpenAI(**kwargs)
    response = client.chat.completions.create(
        model=cfg.model,
        max_tokens=2048,
        messages=[
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": _USER_TMPL.format(notes=notes)},
        ],
    )
    return _parse(response.choices[0].message.content or "[]")


def extract(notes: str, cfg: LLMConfig) -> list[ActionItem]:
    if cfg.provider == "claude":
        return _extract_claude(notes, cfg)
    elif cfg.provider == "openai":
        return _extract_openai_compat(notes, cfg)
    elif cfg.provider == "openrouter":
        return _extract_openai_compat(notes, cfg, base_url=_OPENROUTER_BASE)
    else:
        raise ValueError(f"Unknown LLM provider: {cfg.provider}")
