# Connect Linear (about 10 minutes, no code)

Pick **one** way for each tool you use. Both are free.

## A. Linear MCP (Claude Code, Codex, Cursor, Claude desktop)

| Tool | Do this |
|---|---|
| Claude (web or desktop) | Settings → Connectors → Linear → Connect |
| Claude Code | `claude mcp add --transport http linear-server https://mcp.linear.app/mcp`, then `/mcp` in a session and log in |
| Codex | `codex mcp add linear --url https://mcp.linear.app/mcp`, then `codex mcp login linear` |
| Cursor | Settings → MCP → search "Linear" → Install, then log in |
| Others | command `npx`, arguments `-y mcp-remote https://mcp.linear.app/mcp` |

Read-only, for people who only want agents to look: use `https://mcp.linear.app/mcp/readonly` instead.

## B. API key (any agent, scheduled jobs, CI)

1. In Linear: **Settings → Account → Security & access → API keys → New key**.
2. Give it **Read** and **Write** (only Read if agents should never change anything). Limit it to the teams
   the agents work in.
3. Put it where only your user can read it, then point the variable at it:

   ```bash
   mkdir -p ~/.config/linear && chmod 700 ~/.config/linear
   pbpaste > ~/.config/linear/api-key && chmod 600 ~/.config/linear/api-key   # macOS: key copied to clipboard
   echo 'export LINEAR_API_KEY_FILE=~/.config/linear/api-key' >> ~/.zshrc
   ```
4. Check: `python3 skills/linear/scripts/linear.py whoami`.

Never paste the key into a chat, an issue, a commit or a repo file. Requests count against your user's
limit (2,500 per hour); the pack stays far below it.

## C. GitHub integration (so statuses move by themselves)

In Linear: **Settings → Integrations → GitHub → Connect**, then:

- **Branch format**: keep the issue key in it. The software factory names branches
  `<agent>/<key>-<slug>`, which Linear links automatically.
- **Workflow automations**: draft PR or PR open → *In Progress*; review requested → *In Review*;
  merged → *Done*. Leave "ready for merge" off unless your repo has branch protection.
- **Magic words**: PR bodies from the factory say `Fixes ENG-123`, which closes the issue on merge.

## D. Agent guidance (optional)

**Settings → Agents → Additional guidance**: write which repository each team uses (`Repo: acme/app`),
how to reference issues in commits, and that agents never merge. Linear passes it to agents it runs.
