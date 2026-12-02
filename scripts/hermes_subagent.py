#!/usr/bin/env python3
"""Hermes subagent spawner for the ppt-master fork.

Spawns a model-pinned, one-shot Hermes agent (hermes -z) for a PPT Master
role worker. Keeps heavy authoring loops out of the orchestrator's context.

Usage:
    python3 hermes_subagent.py --role <role> --task "<task>" [--model M] [--provider P]

Roles: strategist | image-gen | executor | chart | topic-research | qc

Default (2026-12-02, Greg's call): CLAUDE SUBSCRIPTION first.
  PROVIDERs:
    anthropic     -> Claude OAuth token (bills to the Claude sub, priority 0)
                      sonnet-4.6 (strategist) / haiku-5.5 (grunt)
    nous          -> Nous Portal (portal credits/tokens; haiku-5.5 = $0.08/M in)
    llamacpp      -> local llama-server :8085 ONLY if a real conversation model
                      is loaded (alias != 'ocr'); otherwise falls back to
                      anthropic/sub.

Local lane check: port 8085 has been squatted by the OCR studio's
olmOCR-2-7B (alias 'ocr'). A 'healthy' :8085 is NOT evidence of a
strategist-grade model — verify the loaded alias before routing work there.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.request


ROLE_DEFAULTS = {
    "strategist":      ("claude-sonnet-4.6", "anthropic"),
    "image-gen":       ("claude-haiku-5.5", "anthropic"),
    "executor":        ("claude-haiku-5.5", "anthropic"),
    "chart":           ("claude-haiku-5.5", "anthropic"),
    "topic-research":  ("claude-haiku-5.5", "anthropic"),
    "qc":              ("deepseek-v4.1-flash", "nous"),  # Ziggy class
}
LOCAL_HEALTH = "http://127.0.0.1:8085/health"
LOCAL_MODELS = "http://127.0.0.1:8085/v1/models"


def local_alias() -> str:
    """Return the alias of whatever llama-server reports on :8085, or ''."""
    try:
        with urllib.request.urlopen(LOCAL_MODELS, timeout=4) as r:
            data = json.load(r)
        models = data.get("models", [])
        if models:
            return str(models[0].get("alias", models[0].get("name", "")))
    except Exception:
        pass
    return ""


def local_healthy_conversation() -> bool:
    """True only if :8085 is up AND its alias is not 'ocr'/'olmocr'."""
    try:
        with urllib.request.urlopen(LOCAL_HEALTH, timeout=3) as r:
            if r.status != 200:
                return False
    except Exception:
        return False
    alias = local_alias().lower()
    ok = alias not in ("", "ocr", "olmocr", "olmocr-2-7b")
    if not ok:
        print(f"LOCAL LANE SKIPPED: :8085 serves '{alias}' (OCR studio squat, not a "
              "conversation model). Routing to default instead.", file=sys.stderr)
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--role", required=True,
                    choices=list(ROLE_DEFAULTS))
    ap.add_argument("--task", required=True, help="Task description for the worker")
    ap.add_argument("--model", default=None, help="Override role-default model")
    ap.add_argument("--provider", default=None, help="Override role-default provider")
    args = ap.parse_args()

    default_model, default_provider = ROLE_DEFAULTS[args.role]
    model = args.model or default_model
    provider = args.provider or default_provider

    if provider == "llamacpp" and not local_healthy_conversation():
        model, provider = default_model, default_provider
        print(f"[{args.role}] fell back to {provider}/{model}", file=sys.stderr)

    cmd = ["hermes", "-z", args.task, "-m", model, "--provider", provider, "--cli"]
    print(f"[{args.role}] spawning: hermes -z <task> -m {model} --provider {provider}", file=sys.stderr)
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())
