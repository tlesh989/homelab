#!/usr/bin/env python3
"""Antigravity PreToolUse guard for run_command: block --no-verify and commits to main/dev.

Delegates command inspection to .claude/hooks/guard-git-commit.py so Claude Code
and Antigravity share a single source of truth.
"""
import importlib.util
import json
import os
import sys


def _load_claude_guard():
    here = os.path.dirname(os.path.abspath(__file__))
    guard_path = os.path.normpath(
        os.path.join(here, "..", "..", ".claude", "hooks", "guard-git-commit.py")
    )
    spec = importlib.util.spec_from_file_location("claude_guard_git_commit", guard_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    params = json.load(sys.stdin)
    args = params.get("toolCall", {}).get("args", {})
    cmd = args.get("CommandLine") or args.get("command") or ""
    cwd = params.get("cwd") or os.getcwd()

    msg = _load_claude_guard().check(cmd, cwd)
    if msg:
        print(json.dumps({"decision": "deny", "reason": msg}))
    else:
        print(json.dumps({"decision": "allow"}))


if __name__ == "__main__":
    main()
