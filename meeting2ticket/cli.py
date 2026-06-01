from __future__ import annotations
import argparse
import sys
from pathlib import Path

from .config import load
from .extractor import extract, ActionItem

_RESET = "\033[0m"
_BOLD = "\033[1m"
_GREEN = "\033[32m"
_YELLOW = "\033[33m"
_RED = "\033[31m"
_CYAN = "\033[36m"
_DIM = "\033[2m"

_PRIORITY_COLOR = {
    "urgent": _RED,
    "high": _YELLOW,
    "medium": _CYAN,
    "low": _DIM,
}


def _read_notes(path_arg: str | None) -> str:
    if path_arg:
        p = Path(path_arg)
        if not p.exists():
            print(f"meeting2ticket: file not found: {path_arg}", file=sys.stderr)
            sys.exit(2)
        return p.read_text()
    if sys.stdin.isatty():
        print("Paste your meeting notes below. Press Ctrl+D when done.\n")
    return sys.stdin.read()


def _print_item(i: int, item: ActionItem) -> None:
    pc = _PRIORITY_COLOR.get(item.priority, _CYAN)
    print(f"  {_BOLD}{i}.{_RESET} {item.title}")
    print(f"     {pc}[{item.priority}]{_RESET}", end="")
    if item.assignee:
        print(f"  → {item.assignee}", end="")
    print()
    if item.description and item.description != item.title:
        for line in item.description.splitlines()[:3]:
            print(f"     {_DIM}{line}{_RESET}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="meeting2ticket",
        description="Turn meeting notes into Linear or Jira tickets via Claude.",
    )
    parser.add_argument("file", nargs="?", help="Path to meeting notes file (default: stdin)")
    parser.add_argument("--dry-run", action="store_true", help="Extract tickets but don't create them")
    parser.add_argument("--no-color", action="store_true", help="Disable colored output")
    args = parser.parse_args()

    cfg = load()
    notes = _read_notes(args.file)

    if not notes.strip():
        print("meeting2ticket: no notes provided", file=sys.stderr)
        sys.exit(2)

    provider_label = cfg.llm.provider.capitalize()
    print(f"\n  Extracting action items via {provider_label} ({cfg.llm.model})...\n")
    items = extract(notes, cfg.llm)

    if not items:
        print("  No action items found in these notes.")
        return

    print(f"  Found {_BOLD}{len(items)}{_RESET} action item(s):\n")
    for i, item in enumerate(items, 1):
        _print_item(i, item)

    if args.dry_run:
        print("  --dry-run: skipping ticket creation.")
        return

    print(f"  Creating tickets in {_BOLD}{cfg.platform.capitalize()}{_RESET}...\n")

    if cfg.platform == "linear":
        from .platforms.linear import create_tickets, CreatedTicket
        created = create_tickets(items, cfg.linear)
    else:
        from .platforms.jira import create_tickets, CreatedTicket
        created = create_tickets(items, cfg.jira)

    for ticket in created:
        print(f"  {_GREEN}✓{_RESET} {ticket.title}")
        print(f"    {_DIM}{ticket.url}{_RESET}")
    print(f"\n  {len(created)} ticket(s) created.\n")


if __name__ == "__main__":
    main()
