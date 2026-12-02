#!/usr/bin/env python3
"""Hermes subagent spawner for the ppt-master fork.

Spawns a model-pinned, one-shot Hermes agent (hermes -z) for a PPT Master
role worker. Keeps heavy authoring loops out of the orchestrator's context.

Usage:
    python3 hermes_subagent.py --role <role> --task "<task>" [--model M] [--provider P]

Roles: strategist | image-gen | executor | chart | topic-research | qc
Default model: anthropic/claude-haiku-5.5 via nous (cheap + good).
Local lane:    --model local --provider llamacpp   (requires llama-server :8085)
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import urllib.request


DEFAULT_MODEL = "anthropic/claude-haiku-5.5"
DEFAULT_PROVIDER = "nous"
LOCAL_HEALTH = "http://127.0.0.1:8085/health"


def local_healthy() -> bool:
    try:
        with urllib.request.urlopen(LOCAL_HEALTH, timeout=3) as r:
            return r.status == 200
    except Exception:
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--role", required=True,
                    choices=["strategist", "image-gen", "executor",
                             "chart", "topic-research", "qc"])
    ap.add_argument("--task", required=True, help="Task description for the worker")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--provider", default=DEFAULT_PROVIDER)
    args = ap.parse_args()

    model = args.model
    provider = args.provider

    if provider == "llamacpp" and not local_healthy():
        print("LOCAL SERVER DOWN: llama-server :8085 not healthy — falling back to nous/haiku", file=sys.stderr)
        model, provider = DEFAULT_MODEL, DEFAULT_PROVIDER

    cmd = ["hermes", "-z", args.task, "-m", model, "--provider", provider, "--cli"]
    print(f"[{args.role}] spawning: hermes -z <task> -m {model} --provider {provider}", file=sys.stderr)
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())
