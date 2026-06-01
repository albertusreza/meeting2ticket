from __future__ import annotations
import base64
import json
import sys
import urllib.request
import urllib.error
from dataclasses import dataclass

from ..extractor import ActionItem
from ..config import JiraConfig

_PRIORITY_MAP = {"urgent": "Highest", "high": "High", "medium": "Medium", "low": "Low"}


@dataclass
class CreatedTicket:
    id: str
    url: str
    title: str


def _request(method: str, url: str, body: dict | None, cfg: JiraConfig) -> dict:
    token = base64.b64encode(f"{cfg.email}:{cfg.api_token}".encode()).decode()
    headers = {
        "Authorization": f"Basic {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body_text = e.read().decode()
        print(f"Jira API error {e.code}: {body_text}", file=sys.stderr)
        sys.exit(1)


def _find_account_id(name: str, cfg: JiraConfig) -> str | None:
    url = f"{cfg.url}/rest/api/3/user/search?query={urllib.parse.quote(name)}&maxResults=5"
    import urllib.parse
    results = _request("GET", url, None, cfg)
    if results:
        return results[0]["accountId"]
    return None


def create_tickets(items: list[ActionItem], cfg: JiraConfig) -> list[CreatedTicket]:
    import urllib.parse
    created = []
    for item in items:
        fields: dict = {
            "project": {"key": cfg.project_key},
            "summary": item.title,
            "issuetype": {"name": "Task"},
            "priority": {"name": _PRIORITY_MAP.get(item.priority, "Medium")},
        }
        if item.description:
            fields["description"] = {
                "type": "doc",
                "version": 1,
                "content": [{"type": "paragraph", "content": [{"type": "text", "text": item.description}]}],
            }
        if item.assignee:
            account_id = _find_account_id(item.assignee, cfg)
            if account_id:
                fields["assignee"] = {"accountId": account_id}

        data = _request("POST", f"{cfg.url}/rest/api/3/issue", {"fields": fields}, cfg)
        ticket_id = data["id"]
        key = data["key"]
        url = f"{cfg.url}/browse/{key}"
        created.append(CreatedTicket(id=ticket_id, url=url, title=item.title))
    return created
