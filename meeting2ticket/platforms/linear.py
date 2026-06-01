from __future__ import annotations
import sys
from dataclasses import dataclass

import urllib.request
import urllib.error
import json

from ..extractor import ActionItem
from ..config import LinearConfig

_API = "https://api.linear.app/graphql"

_PRIORITY_MAP = {"urgent": 1, "high": 2, "medium": 3, "low": 4}


@dataclass
class CreatedTicket:
    id: str
    url: str
    title: str


def _gql(query: str, variables: dict, api_key: str) -> dict:
    payload = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request(
        _API,
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": api_key},
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"Linear API error {e.code}: {body}", file=sys.stderr)
        sys.exit(1)


def _find_member_id(name: str, team_id: str, api_key: str) -> str | None:
    query = """
    query TeamMembers($teamId: String!) {
      team(id: $teamId) {
        members { nodes { id name } }
      }
    }
    """
    data = _gql(query, {"teamId": team_id}, api_key)
    members = data["data"]["team"]["members"]["nodes"]
    name_lower = name.lower()
    for m in members:
        if name_lower in m["name"].lower():
            return m["id"]
    return None


def create_tickets(items: list[ActionItem], cfg: LinearConfig) -> list[CreatedTicket]:
    mutation = """
    mutation CreateIssue($title: String!, $description: String, $teamId: String!,
                         $priority: Int, $assigneeId: String) {
      issueCreate(input: {
        title: $title
        description: $description
        teamId: $teamId
        priority: $priority
        assigneeId: $assigneeId
      }) {
        issue { id url title }
      }
    }
    """
    created = []
    for item in items:
        assignee_id = None
        if item.assignee:
            assignee_id = _find_member_id(item.assignee, cfg.team_id, cfg.api_key)

        variables = {
            "title": item.title,
            "description": item.description or None,
            "teamId": cfg.team_id,
            "priority": _PRIORITY_MAP.get(item.priority, 3),
            "assigneeId": assignee_id,
        }
        data = _gql(mutation, variables, cfg.api_key)
        issue = data["data"]["issueCreate"]["issue"]
        created.append(CreatedTicket(id=issue["id"], url=issue["url"], title=issue["title"]))
    return created
