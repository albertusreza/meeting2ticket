# meeting2ticket

Turn raw meeting notes into Linear or Jira tickets automatically — powered by Claude.

```
$ meeting2ticket notes.txt

  Extracting action items via Claude...

  Found 3 action item(s):

  1. Fix login timeout on mobile Safari
     [high]  → Alice
     Users reported session expiring after 2 min on iOS. Investigate Safari cookie handling.

  2. Update onboarding email copy
     [medium]  → Bob

  3. Add rate limiting to /api/upload
     [urgent]
     No limit currently — a single client can saturate the server.

  Creating tickets in Linear...

  ✓ Fix login timeout on mobile Safari
    https://linear.app/myteam/issue/ENG-42

  ✓ Update onboarding email copy
    https://linear.app/myteam/issue/ENG-43

  ✓ Add rate limiting to /api/upload
    https://linear.app/myteam/issue/ENG-44

  3 ticket(s) created.
```

## Install

```bash
pip install meeting2ticket
```

## Setup

Create `~/.meeting2ticket.toml`:

```toml
# "linear" or "jira"
platform = "linear"

[claude]
api_key = "sk-ant-..."

[linear]
api_key = "lin_api_..."
team_id = "your-team-id"   # find at linear.app/settings/api

[jira]
url = "https://yourcompany.atlassian.net"
email = "you@company.com"
api_token = "your-jira-api-token"
project_key = "ENG"
```

Or use environment variables:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
export MEETING2TICKET_PLATFORM=linear
export LINEAR_API_KEY=lin_api_...
export LINEAR_TEAM_ID=your-team-id
```

## Usage

```bash
# From a file
meeting2ticket notes.txt

# From stdin (paste + Ctrl+D)
meeting2ticket

# Pipe from clipboard
pbpaste | meeting2ticket        # macOS
xclip -o | meeting2ticket       # Linux

# Preview without creating tickets
meeting2ticket --dry-run notes.txt
```

## How it works

1. Claude reads your notes and extracts action items as structured JSON
2. Each item gets a **title**, **description**, **assignee** (if named), and **priority**
3. Tickets are created via the Linear or Jira API — assignees are matched by name

## Getting API keys

**Linear:** Settings → API → Personal API keys

**Jira:** Account Settings → Security → API tokens

**Claude:** [console.anthropic.com](https://console.anthropic.com)

## License

MIT
