# AGENTS.md — roxabi-sense

Let:
  P := this file (product + agent SSOT)

Content for agents lives **here** (same pattern as roxabi-factory, metalyde, spark).

## Project

**roxabi-sense** — local workstation **attention sensor**: collectors → SQLite → CLI / MCP / optional NATS.

| | |
|--|--|
| **Repo** | `Roxabi/roxabi-sense` (public AGPL) |
| **Not** | factory-hub · silex-boilerplate · hosted web · screenpipe / OCR / keylogging |
| **Policy** | stays in factory Sentinelle when wired; sensor emits **facts only** |
| **Purpose** | `docs/PURPOSE.md` |
| **Architecture** | `docs/ARCHITECTURE.md` |
| **Axial ADR** | `docs/architecture/adr/001-axis-of-decomposition.md` (`axial: true`) |
| **Stack** | Python ≥3.13 · uv · ruff · pytest · pyright · systemd `--user` |
| **Human entry** | `README.md` |

## TL;DR

- **Primary axis first** (before non-trivial edit): signal **source / collector** — not surface, not host.
- Entry: issue → tier (S / M / L / XL) → [lifecycle](#dev-process-harness) → PR → independent review / fixes → green checks → explicitly authorized merge. Actions remain within explicit authorization.
- All code → **worktree** off freshly fetched `origin/main` (`git fetch origin main && git worktree add <path> -b <type>/<N>-<slug> origin/main`) · rules → `docs/processes/dev-process.md` § Branch Strategy
- ¬`--force` | ¬`--hard` | ¬`--amend` | never push without request
- Release: **`main` only** (no staging train) · tags `roxabi-sense/vX.Y.Z` via Release Please

## Core (non-negotiable)

**PRIMARY AXIS:** signal source / collector  
→ `docs/architecture/adr/001-axis-of-decomposition.md`

| Extend by… | Do |
|------------|-----|
| New **collector** | one module under `collectors/` → typed facts into store |
| New **surface** | thin adapter over **store / report** only — ¬ reimplement collection or day logic |
| New **host** | config + machine id — same binary, no host-named package fork |

**Anti-patterns (wrong axis):**
- Query / timeline / `status` / `active_now` / `care_brief` logic living under `surfaces/` or copied into MCP/NATS formatters
- Collectors importing `surfaces` or CLI
- Per-host forks (`laptop/` vs `m2/` packages)

Canonical greps:
- `from roxabi_sense.surfaces` inside `collectors/`
- `def (status|day|active_now|what_was_i_doing|care_brief)` under `surfaces/` with business logic (not just format)

## Hard rules

1. **Facts only** in collectors — no Discord dispatch, no jobs, no Sentinelle policy.
2. **No OCR / screenshots / keylogging** as product direction.
3. Read `~/.claude`, `~/.grok`, `~/.omp`, and opt-in Cursor paths **read-only** — never rewrite agent histories or open chat DBs.
4. **NATS payloads stay coarse** (`activity` / `stale`) — no title firehose by default.
5. **Surfaces query store/report** — do not reimplement collection or timeline per surface.
6. **Focus / Wayland behind an interface** — failure must not block agent-session collection.
7. Do **not** import factory monorepo sources for collectors; cross-link via events + contracts later.

## Status (honest)

| Area | State |
|------|--------|
| Store (SQLite WAL) + CLI `status` / `day` / `recap` | **done** |
| Collectors: agent sessions (+ opt-in Cursor), idle, focus probes, process, mpris, tmux + herdr mux | **done** |
| Daemon + systemd `--user` install | **done** |
| Report layer (presence, day recap, meeting sessions ADR-004) | **done** |
| MCP surface | **done** stdio (`sense mcp`) — heartbeat **`care_brief`** (¬`day_recap`) |
| Query API | **done** (`query.SenseQuery` — JSON for MCP / future HTTP / CF) |
| NATS opt-in | **not wired** (optional dep empty) |
| Shared status / event summary | **done** (`report/status.py`, `report/event_summary.py`) |
| CLI surface | **done** (`surfaces/cli.py`; root `cli.py` re-exports) |

**Next product slices:** wlr multi-window `get_desktop` (if fleet needs it); NATS coarse publish; optional HTTP over `SenseQuery`; Cloudflare port of query contracts when data plane moves.

## Stack & commands

```bash
# Operator install (PATH-stable — preferred for MCP host configs)
uv tool install --force '.[mcp]'     # durable clone on main, ¬-e · update = pull + this + restart unit
sense install-service
systemctl --user enable --now roxabi-sense.service
sense doctor                         # DoD: db + last_tick + mcp SDK
sense status
sense mcp                            # stdio MCP (agents spawn this)

# Host MCP (happy path — PATH only; full snippets in README)
#   grok mcp add roxabi-sense -- sense mcp
#   claude mcp add -s user roxabi-sense -- sense mcp
# Thin plugin (optional DX): plugins/roxabi-sense/  (.mcp.json → same PATH command)

# Contributor / in-tree
uv sync                              # base contributor install
uv sync --extra mcp
uv run sense --help
uv run sense once
uv run pytest && uv run ruff check && uv run pyright
uv build                             # build the package
uv run ruff format && uv run ruff check --fix

# Optional worktree helpers (shared .venv symlink)
# tools/worktree-setup.sh            # link the principal checkout's .venv
# After linking, setup unsets repository-local core.hooksPath in a linked worktree.
# tools/worktree-teardown.sh         # remove only the symlink
```

DB default: `~/.local/share/roxabi-sense/sense.db` (override `SENSE_DB`)  
Config: `~/.config/roxabi-sense/config.toml`  
Install matrix: README § Install matrix · Host MCP: README § MCP host registration · ARCHITECTURE MCP section  
Heartbeat MCP: **`care_brief`** (¬`day_recap` / ¬`what_was_i_doing`)
Schema / sync: `docs/architecture/adr/003-schema-version-and-sync.md` (`meta.schema_version`)

## Layout (query — do not invent)

```
src/roxabi_sense/
  collectors/      # primary axis — one signal source per module
    mux/           # herdr snapshot (tmux stays tmux_sessions.py)
  store/        # append + query (SSOT facts)
  report/       # status_snapshot, summarize_event, care_brief, day recap, presence
  atspi/        # focus probe worker (system Python + gi)
  util/         # pure helpers (time, titles, proc, mux, session registry)
  query.py      # transport-agnostic JSON (`care_brief` + recap for MCP/HTTP/CF)
  surfaces/     # CLI · MCP stdio · (NATS later) — adapters only
  cli.py        # re-export surfaces.cli:main (script entry)
  daemon*.py    # orchestration
deploy/         # systemd user unit
```

## Dev process (harness)

| Tier | κ | Path |
|------|---|------|
| **S** | 1–3 | implement → pr → review → ship |
| **M** | 4–6 | frame → spec → plan → implement → verify → ship |
| **L** | 7 | M + targeted risk reviewers |
| **XL** | 8–10 | split into children at most L before any branch or worktree; never deliver the parent |

Review budget and rules: `docs/agents/issue-tracker.md`.

- Orchestrator: only minor one-liners; else delegate BE → `backend-dev` · tests → `tester` · docs → `doc-writer` · infra → `devops` · fixes → `fixer`
- **No product frontend** — never spawn `frontend-dev` for this repo
- Before code: read `docs/standards/backend-patterns.md` and/or `testing.md` when non-empty; arch → `docs/architecture/` + axial ADR
- Artifacts: `artifacts/{frames,analyses,specs,plans,visuals}/`
- Git: Conventional Commits `<type>(<scope>): <desc>` · never force/hard/amend
- Machine global `core.hooksPath` → **never** `lefthook install` (kills shared ccc reindex)

## Key files (tools, not preload)

| Path | Role |
|------|------|
| `docs/PURPOSE.md` | Why / non-goals |
| `docs/ARCHITECTURE.md` | Target shape + ecosystem |
| `docs/architecture/adr/001-…` | Axis SSOT |
| `docs/architecture/adr/002-presence-and-idle.md` | Idle authority |
| `docs/architecture/adr/004-meeting-sessions-parallel-track.md` | Call sessions ∥ focus (`in_call` / `tab_open`) |
| `docs/standards/backend-patterns.md` | Collectors / store / surfaces rules |
| `docs/standards/frontend-patterns.md` | Explicit “no product FE” |
| `.dev/stack.yml` | Worktree setup registration for agent tooling |
| `artifacts/analyses/quality-audit/` | Last multi-agent quality audit (local) |

## Anti-patterns (short)

- MCP/CLI each owning private SQL or collector ticks
- Second time/format helper after `util/time.py`
- Host-coupled tests without `tmp_path` / monkeypatch
- Expanding AT-SPI worker into the uv package (keep process isolation)
- README/docs claiming “scaffold / not started” after collectors ship

## Agent workflow

1. Read this file; for arch touch ADR-001 + `ARCHITECTURE.md`
2. Worktree + branch; implement on primary axis when adding capability
3. Verify: `uv run pytest` · `uv run ruff check` · `uv run pyright`
4. Commit / push / PR **on request only**
