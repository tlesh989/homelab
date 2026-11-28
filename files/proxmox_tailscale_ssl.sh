#!/usr/bin/env bash
set -euo pipefail
# ansible managed

NAME="$(timeout 30 tailscale status --json | jq -r '(.Self.DNSName // "") | rtrimstr(".")')"
if [[ -z "${NAME}" ]]; then
  echo "Failed to determine Tailscale DNSName" >&2
  exit 1
fi

timeout 120 tailscale cert "${NAME}"
pvenode cert set "${NAME}.crt" "${NAME}.key" --force --restart
