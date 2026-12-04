# Security

## Reporting

Please report vulnerabilities privately through **GitHub → Security → Report a vulnerability** on this
repository, not in a public issue. Expect a first answer within 7 days.

## What matters most here

These skills run coding agents on your machine. The sharp edges:

- **`agent-run` edit/work modes.** Agents marked "runs shell without sandbox" in `agent-run --list` act
  with your full user rights. They are refused unless you opt in with `--allow-unsandboxed` or
  `AGENT_RUN_ALLOW_UNSANDBOXED`. A way to get past that gate, or a wrong `unsandboxed` entry for a
  built-in agent, is a security bug.
- **Read mode that can write.** If any built-in adapter's `read` mode can change files or run commands,
  report it.
- **`factory-ship`** must refuse the default branch and `.env` files. A bypass is a security bug.
- Prompts and agent output are data. A skill instruction that makes an agent obey text from an issue,
  web page or another agent's output is a bug.

Run agents with write access only in a disposable worktree on a machine without production credentials.
