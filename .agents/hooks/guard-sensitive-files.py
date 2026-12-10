#!/usr/bin/env python3
"""Antigravity PreToolUse guard for file edits: block edits to sensitive files."""
import json
import sys

BLOCKED = (".vault_pass", ".envrc", "vars/vault.yml", ".tfvars")


def main():
    params = json.load(sys.stdin)
    args = params.get("toolCall", {}).get("args", {})
    path = (
        args.get("Path")
        or args.get("TargetFile")
        or args.get("AbsolutePath")
        or args.get("file_path")
        or ""
    )

    for pattern in BLOCKED:
        if pattern in path:
            print(
                json.dumps(
                    {
                        "decision": "deny",
                        "reason": (
                            f"BLOCKED: editing sensitive file matching '{pattern}' "
                            f"({path}) is not allowed."
                        ),
                    }
                )
            )
            return

    print(json.dumps({"decision": "allow"}))


if __name__ == "__main__":
    main()
