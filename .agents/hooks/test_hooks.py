#!/usr/bin/env python3
"""Self-check for Antigravity hooks: python3 .agents/hooks/test_hooks.py"""
import json
import os
import subprocess
import sys
import tempfile

HOOKS_DIR = os.path.dirname(os.path.abspath(__file__))
AGENTS_DIR = os.path.dirname(HOOKS_DIR)


def run_hook(script, payload):
    res = subprocess.run(
        [sys.executable, os.path.join(HOOKS_DIR, script)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=AGENTS_DIR,
        check=True,
    )
    return json.loads(res.stdout), res.stderr


# 1. Validate hooks.json structure and timeouts (seconds, not ms)
with open(os.path.join(AGENTS_DIR, "hooks.json")) as f:
    cfg = json.load(f)
assert "hooks" not in cfg, "hooks.json must use named top-level hook keys"
for name, spec in cfg.items():
    for event in ("PreToolUse", "PostToolUse"):
        for group in spec.get(event, []):
            assert "*" not in group["matcher"] or group["matcher"] == "*"
            for h in group["hooks"]:
                assert h.get("timeout", 30) <= 60, f"timeout too large in {name}"

# 2. guard-git-commit.py
with tempfile.TemporaryDirectory() as tmp:
    main_repo = os.path.join(tmp, "on-main")
    feat_repo = os.path.join(tmp, "on-feat")
    for repo, branch in ((main_repo, "main"), (feat_repo, "feature/x")):
        subprocess.run(["git", "init", "-q", "-b", branch, repo], check=True)

    git_cases = [
        (feat_repo, "git commit -m x", "allow"),
        (main_repo, "git commit -m x", "deny"),
        (feat_repo, f"cd {main_repo} && git commit -m x", "deny"),
        (feat_repo, "git push --no-verify", "deny"),
        (main_repo, "mise run lint", "allow"),
    ]
    for cwd, cmd, expected in git_cases:
        out, _ = run_hook(
            "guard-git-commit.py",
            {
                "hookEventName": "PreToolUse",
                "cwd": cwd,
                "toolCall": {"id": "1", "name": "run_command", "args": {"CommandLine": cmd}},
            },
        )
        assert out["decision"] == expected, (cwd, cmd, out)
        if expected == "deny":
            assert out.get("reason"), (cwd, cmd, out)

# 3. guard-sensitive-files.py
file_cases = [
    ("/repo/.envrc", "deny"),
    ("/repo/terraform/prod.tfvars", "deny"),
    ("/repo/vars/vault.yml", "deny"),
    ("/repo/.vault_pass", "deny"),
    ("/repo/roles/caddy/tasks/main.yml", "allow"),
]
for path, expected in file_cases:
    out, _ = run_hook(
        "guard-sensitive-files.py",
        {
            "hookEventName": "PreToolUse",
            "cwd": "/repo",
            "toolCall": {"id": "2", "name": "edit_file", "args": {"Path": path}},
        },
    )
    assert out["decision"] == expected, (path, out)

# 4. post-edit-lint.py always emits {} on stdout
out, _ = run_hook(
    "post-edit-lint.py",
    {
        "hookEventName": "PostToolUse",
        "cwd": "/repo",
        "toolCall": {"id": "3", "name": "edit_file", "args": {"Path": "/nonexistent/file.yml"}},
    },
)
assert out == {}, out

print("ok: hooks.json + git, sensitive-file, and post-edit-lint hook contracts verified")
