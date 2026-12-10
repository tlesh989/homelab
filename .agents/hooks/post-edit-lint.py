#!/usr/bin/env python3
"""Antigravity PostToolUse lint hook for Ansible YAML and Terraform files.

Always emits `{}` on stdout per the Antigravity PostToolUse contract; lint
diagnostics are written to stderr.
"""
import json
import os
import shutil
import subprocess
import sys

ANSIBLE_DIRS = (
    "/roles/",
    "/group_vars/",
    "/host_vars/",
    "/playbooks/",
    "/tasks/",
    "/handlers/",
    "/defaults/",
)


def _is_ansible_yaml(path):
    if not path.endswith((".yml", ".yaml")):
        return False
    norm = "/" + path.replace("\\", "/").lstrip("/")
    return any(segment in norm for segment in ANSIBLE_DIRS)


def _run_linter(cmd, max_lines):
    if not shutil.which(cmd[0]):
        return
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        combined = (res.stdout + "\n" + res.stderr).strip()
        if combined:
            lines = combined.splitlines()[:max_lines]
            print("\n".join(lines), file=sys.stderr)


def main():
    params = json.load(sys.stdin)
    if not params.get("error"):
        args = params.get("toolCall", {}).get("args", {})
        path = (
            args.get("Path")
            or args.get("TargetFile")
            or args.get("AbsolutePath")
            or args.get("file_path")
            or ""
        )
        if path and not os.path.isabs(path) and params.get("cwd"):
            path = os.path.join(params["cwd"], path)

        if path and os.path.isfile(path):
            if _is_ansible_yaml(path):
                _run_linter(["ansible-lint", path], max_lines=30)
            elif path.endswith(".tf"):
                _run_linter(["terraform", "fmt", "-check", "-diff", path], max_lines=20)

    print("{}")


if __name__ == "__main__":
    main()
