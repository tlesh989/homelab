# Agent Instructions

Personal homelab IaC: Terraform (Proxmox LXC/VM provisioning) + Ansible (configuration). Secrets via Doppler. Issue tracking via **Linear**.

## Core Principles

- **Stability & Uptime**: Prioritize absolute reliability.
- **KISS**: Minimum change that solves the problem. No speculative features or abstractions.
- **Doppler First**: All secrets come from Doppler. No local vaults.
- **Efficiency**: Do not re-read files already read in this session unless the file may have changed. Prefer targeted edits over full rewrites.
- **Think First**: State assumptions before touching infra. Ask when unclear — wrong assumptions break live services.

## Rules & Standards

Source of truth is `.claude/rules/` (Claude Code auto-loads it); `.agents/rules/` symlinks to the same files.

- **[Code Quality](.claude/rules/code-quality.md)**: Think first, surgical changes, goal-driven execution.
- **[Ansible](.claude/rules/ansible.md)**: Role patterns, chown rules, linting, symmetric package removal.
- **[Terraform](.claude/rules/terraform.md)**: Resource naming (`snake_case`/`kebab-case`), providers, Task commands.
- **[Shell](.claude/rules/shell.md)**: Bash strict mode, timeouts, exit-code gating.
- **[Docker](.claude/rules/docker.md)**: Image tags, Watchtower, service checklist.
- **[Gitflow](.claude/rules/gitflow.md)**: Branching strategy, PR reviews, CI.
- **[Tooling](.claude/rules/tools.md)**: Doppler, Context7, RTK, CLI flags.
- **[Public Hostnames](.claude/rules/public-hostnames.md)**: Never post public-domain (`.net`) hostnames in PRs, comments, commits, or code.
- **[RTK](.claude/rules/rtk.md)**: Token-optimized command instructions.
- **[Memory](MEMORY.md)**: Architectural decisions and tech debt history.
- **[Gotchas](GOTCHAS.md)**: Symptom → cause → fix for things that bit us. Check it when debugging; add an entry when you learn one.

## Dev Commands

```bash
mise install              # Install pinned tool versions (terraform, direnv, gh, uv, ansible-core, ansible-lint)
mise run check            # Dry-run verify all hosts
mise run syntax && mise run lint  # Fast linting/syntax checks
mise run ping             # Verify host connectivity
doppler run -- <cmd>      # Run any command with secrets
```

Tool versions are pinned in `mise.toml` and shared across dev machines and the dalamar LXC — run `mise install`
after cloning. mise is also the task runner: `mise tasks` lists the tasks defined in `mise.toml`.
Ansible itself is installed via mise's `pipx:` backend (needs `uv`, also mise-managed) —
there is no separate apt/pip install step for ansible.

## Sources of Truth

Each fact lives in one place. Check it before stating a fact — never answer from memory alone.

- **Current state** (IPs, VLANs, SSIDs, devices, host roles): `docs/guides/ip-address-map.md`, `hosts`,
  `terraform/*.tf`, `group_vars/`. If it's not there, check live (`doppler run -- unifly ...`,
  `pvesh get /cluster/resources --type vm`) and add it to the doc. VM/LXC node placement migrates — always check live.
- **History and open work**: Linear (team `TLE`). Before starting a task, search Linear for prior issues and how they
  were solved. Close issues with a comment that says what changed and which PR. Pre-2026-11-17 history is in the
  retired beads archive (`~/beads-archive.jsonl` on the main dev machine).
- **Conventions**: `.claude/rules/`. Agent memory holds only preferences and lessons not written elsewhere —
  when a memory and the repo disagree, the repo wins; fix or delete the memory.
- **Memory stores**: project facts → the repo (`GOTCHAS.md` or the doc they belong to);
  Claude auto-memory (`MEMORY.md`) → personal preferences and machine-specific notes only.

## Issue Tracking

Linear, team `TLE`, through the Linear MCP server. Labels: `Bug`, `Feature`, `task`, `chore`, plus `agy-alert`
and `vulnscan`, which the dalamar LXC files automatically (`homelab-linear`). The free plan caps the workspace
at 250 issues: as it nears that, archive old closed issues, and delete the oldest only if archived ones still count.

- Search before starting; move the issue to In Progress when you take it.
- Reference the issue (`TLE-123`) in the PR body; Linear links the PR.

## Skills Available

- `/deploy` — Run playbook with dry-run verification first (Recommended)
- `/diagnose` — Host/service connectivity, health, container status
- `/homelab-health` — Read-only health audit (memory/swap, Proxmox nodes, TrueNAS, logs, network, uptime)
- `/implement` — Full workflow: branch → design → implement → validate → PR
- `/new-host` — Bootstrap LXC: Terraform → Ansible → role deployment
- `/new-service` — Scaffold new service: Terraform LXC + Ansible role
- `/ship` — Commit, push, and open PR (agy/Codex: `.agents/skills/ship`; Claude: the `ship-local` plugin, which also reviews and watches the PR — use `/open-pr` for just the PR)

## Non-Interactive Flags

```bash
cp -f source dest      # NOT: cp source dest
rm -rf directory       # NOT: rm -r directory
ssh -o BatchMode=yes   # Fail instead of prompt
apt-get -y             # Auto-confirm
```

## Definition of Done

1. **Verify**: Run `mise run syntax`, `mise run lint`, and `mise run tf:test` (TF).
2. **Review**: CodeRabbit reviews the PR automatically on GitHub — no local run. Address its comments with `/fix-pr`.
3. **README**: Update `README.md` in the same PR when a change makes it wrong (hosts, services, hardware, storage, common tasks).
4. **Commit**: Use `feat:`, `fix:`, or `chore:` prefixes.
5. **Land the plane**:
   1. File remaining work as Linear issues.
   2. Close completed work: mark the Linear issue Done with a comment naming the PR.
   3. Push: `git pull --rebase && git push`
   4. Verify push succeeded — resolve conflicts if any. Work is NOT complete until `git push` succeeds.
