from __future__ import annotations
import os
import sys
from dataclasses import dataclass
from pathlib import Path

try:
    import tomllib
except ImportError:
    try:
        import tomli as tomllib  # type: ignore
    except ImportError:
        tomllib = None  # type: ignore


CONFIG_PATH = Path.home() / ".meeting2ticket.toml"

_PLATFORM_ENV = "MEETING2TICKET_PLATFORM"


@dataclass
class LinearConfig:
    api_key: str
    team_id: str


@dataclass
class JiraConfig:
    url: str
    email: str
    api_token: str
    project_key: str


@dataclass
class Config:
    platform: str          # "linear" | "jira"
    anthropic_api_key: str
    linear: LinearConfig | None = None
    jira: JiraConfig | None = None


def _die(msg: str) -> None:
    print(f"config error: {msg}", file=sys.stderr)
    sys.exit(1)


def load() -> Config:
    raw: dict = {}
    if CONFIG_PATH.exists():
        if tomllib is None:
            _die(
                f"Found {CONFIG_PATH} but no TOML parser available. "
                "Run: pip install tomli"
            )
        with open(CONFIG_PATH, "rb") as f:
            raw = tomllib.load(f)

    platform = (
        os.environ.get(_PLATFORM_ENV)
        or raw.get("platform")
        or _die(
            f"Set 'platform = \"linear\"' (or \"jira\") in {CONFIG_PATH} "
            f"or export {_PLATFORM_ENV}=linear"
        )
    )
    platform = platform.lower()
    if platform not in ("linear", "jira"):
        _die(f"platform must be 'linear' or 'jira', got '{platform}'")

    anthropic_key = (
        os.environ.get("ANTHROPIC_API_KEY")
        or raw.get("claude", {}).get("api_key")
        or _die("Set ANTHROPIC_API_KEY env var or [claude] api_key in config")
    )

    linear_cfg = None
    jira_cfg = None

    if platform == "linear":
        sec = raw.get("linear", {})
        api_key = os.environ.get("LINEAR_API_KEY") or sec.get("api_key") or _die(
            "Set LINEAR_API_KEY env var or [linear] api_key in config"
        )
        team_id = os.environ.get("LINEAR_TEAM_ID") or sec.get("team_id") or _die(
            "Set LINEAR_TEAM_ID env var or [linear] team_id in config"
        )
        linear_cfg = LinearConfig(api_key=api_key, team_id=team_id)
    else:
        sec = raw.get("jira", {})
        url = os.environ.get("JIRA_URL") or sec.get("url") or _die(
            "Set JIRA_URL env var or [jira] url in config"
        )
        email = os.environ.get("JIRA_EMAIL") or sec.get("email") or _die(
            "Set JIRA_EMAIL env var or [jira] email in config"
        )
        token = os.environ.get("JIRA_API_TOKEN") or sec.get("api_token") or _die(
            "Set JIRA_API_TOKEN env var or [jira] api_token in config"
        )
        project = os.environ.get("JIRA_PROJECT_KEY") or sec.get("project_key") or _die(
            "Set JIRA_PROJECT_KEY env var or [jira] project_key in config"
        )
        jira_cfg = JiraConfig(url=url, email=email, api_token=token, project_key=project)

    return Config(
        platform=platform,
        anthropic_api_key=anthropic_key,
        linear=linear_cfg,
        jira=jira_cfg,
    )
