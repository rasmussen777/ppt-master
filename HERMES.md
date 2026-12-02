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

## Role → model map (fleet default — 2026-12-02)

**Default lane is the CLAUDE SUBSCRIPTION** (Greg's call: no portal tokens for
strategist; fable via portal is too expensive). The anthropic provider pool is
ordered: `CLAUDE_CODE_OAUTH_TOKEN` (OAuth, priority 0 → bills to the Claude
sub plan) → `claude_code` (OAuth backup) → `ANTHROPIC_API_KEY` (API tokens,
last resort only).

| Role (skill doc) | Workload | Default pin | Lane |
|---|---|---|---|
| Strategist / spec | planning, chapter logic, design decisions | `claude-sonnet-4.6` | Claude sub (OAuth) |
| Image_Generator | image-prompt authoring | `claude-haiku-5.5` | Claude sub (OAuth) |
| Executor (svg authoring loops) | page authoring, shape loops | `claude-haiku-5.5` | Claude sub (OAuth) |
| Chart / table executors | chart config, table layout | `claude-haiku-5.5` | Claude sub (OAuth) |
| Topic research / web sources | Rung-2 extraction, fact scouting | `claude-haiku-5.5` | Claude sub (OAuth), prefer `freeweb.py` (free) |
| Final QC & export | verification, `svg_quality_checker` | Ziggy herself (deepseek v4.1-flash) | nous |

Local lane (llamacpp, :8085) is **opt-in and capability-checked**: the spawner
refuses to route to it unless the server's loaded alias is a real conversation
model. Since 2026-12-01 the port has been squatted by the OCR studio's
olmOCR-2-7B (alias `ocr`) — a healthy `:8085` proves nothing. To use local:
switch the model (`C:\llama\switch-model.cmd INKLING` or `QWEN`) first, then
`--model local --provider llamacpp`. Local = $0, private, but a weaker
strategist than sonnet; use for drafts, hot loops, sensitive material.

Pricing basis (Nous Portal, verified 2026-12-01): haiku-5.5 $0.08/M in
$0.40/M out; fable-5.2 $6.40/M in $32/M out; sonnet-5 $1.60/M in $8/M out.
**Claude sub OAuth = draws on the existing Claude subscription, not usage
tokens.** (Fable, in particular, is NOT the default strategist — sub sonnet is
cheaper in practice since the sub is already paid.)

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
