# HERMES.md — Hermes Agent entry point (rasmussen777 fork)

This fork makes PPT Master a **Hermes-native skill**, not a Claude Code plugin.
The upstream repo is Claude-Code-first (`.claude-plugin/`, `CLAUDE.md`); this
document is the Hermes entry point and lives alongside it. Hermes agents read
**this file**, then `skills/ppt-master/SKILL.md` — never `CLAUDE.md`.

## Who orchestrates

`Ziggy` (Hermes on cyberspace) orchestrates. Ziggy reads the skill, routes,
and delegates the heavy authoring roles to **pinned subagents** instead of
running every role in its own context. This is the whole point of the fork:
PPT Master's role-based workflow was designed for a single agent playing every
role; Hermes plays it with a farm of cheap, disposable workers.

## Role → model map (fleet default)

| Role (skill doc) | Workload | Default pin (Nous Portal) | Alternative |
|---|---|---|---|
| Strategist / spec | planning, chapter logic, design decisions | `anthropic/claude-fable-5.2` (fast, 1M ctx) | local `inkling` |
| Image_Generator | image-prompt authoring | `anthropic/claude-haiku-5.5` ($0.08/M in) | local `qwen` |
| Executor (svg authoring loops) | page authoring, shape loops | `anthropic/claude-haiku-5.5` | local `inkling` |
| Chart / table executors | chart config, table layout | `anthropic/claude-haiku-5.5` | local `qwen` |
| Topic research / web sources | Rung-2 extraction, fact scouting | `anthropic/claude-haiku-5.5` | `freeweb.py` (free, prefer) |
| Final QC & export | verification, `svg_quality_checker` | **Ziggy herself** (deepseek v4.1-flash) | — |

Pricing basis (Nous Portal, verified 2026-12-01): haiku-5.5 $0.08/M in
$0.40/M out; fable-5.2 $6.40/M in $32/M out; sonnet-5 $1.60/M in $8/M out.
Local = $0 and private, but slower and weaker — use for drafts, hot loops,
and anything sensitive.

## How to spawn a role worker

Standard tool is the repo script (uses `hermes -z` one-shot, verified working):

```bash
python3 C:/llama/work/ppt-master/scripts/hermes_subagent.py --role executor \
  --task "Author pages 5-8 per ${SKILL_DIR}/references/executor-base.md" \
  --model anthropic/claude-haiku-5.5 --provider nous
```

Or directly, with the exact model pin (probe first — `-z "Reply with: OK"`):

```bash
hermes -z "<task>" -m anthropic/claude-haiku-5.5 --provider nous --cli
# local lane:
hermes -z "<task>" -m local --provider llamacpp --cli
```

Rules:
- **Always probe a model before trusting it on the job** (`-z "Reply OK"`).
- Haiku-5.5 is the default grunt; escalate to fable/sonnet only when a probe
  shows the cheap lane failing or QC demands it.
- Local lane: `--provider llamacpp` with `-m local` (llama-server :8085).
  Verify server health first (`curl 127.0.0.1:8085/health`), else skip to Nous.
- Workbook state, `svg_output/`, and `design_spec.md` are written by the
  spawned workers to disk; the parent never holds the whole deck in context.

## What was changed in the fork (vs upstream v6.10.1)

- Added `HERMES.md` (this file) and `scripts/hermes_subagent.py`.
- `CLAUDE.md` / `.claude-plugin/` left intact for upstream sync; Hermes ignores them.
- Everything under `skills/ppt-master/` is upstream v6.10.1 as shipped, so the
  upstream tag can be merged forward cleanly (`git merge --no-edit upstream/main`).

## Upstream sync

```bash
cd C:/llama/work/ppt-master
git fetch upstream
git merge --no-edit upstream/main
python skills/ppt-master/scripts/attribution_guard.py   # must exit 0
```
