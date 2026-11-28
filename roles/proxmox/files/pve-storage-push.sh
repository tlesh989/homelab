#!/usr/bin/env bash
set -euo pipefail
# Heartbeat for the storage VLAN (homelab-fge). Uptime Kuma sits on the Default VLAN and can't
# reach 192.168.220.x, so this node pushes to Kuma only while TrueNAS answers on the storage
# network AND the iSCSI session to it is LOGGED_IN; if either breaks, the push stops and the Kuma
# push monitor goes down. Needs PORTAL_IP and PUSH_URL from the systemd EnvironmentFile.
timeout 5 ping -c1 -W2 "$PORTAL_IP" >/dev/null
# A listed session can be FAILED or reconnecting, so check its state, not just that it exists.
sessions=$(timeout 10 iscsiadm -m session -P 1)
awk -v portal="$PORTAL_IP:3260," '
  /Current Portal:/ { mine = index($0, portal) > 0 }
  mine && /iSCSI Session State: LOGGED_IN/ { found = 1 }
  END { exit !found }' <<<"$sessions"
# URL via curl's config on stdin, so the push token never shows in ps.
printf 'url = "%s"\n' "$PUSH_URL" | timeout 10 curl -fsS -K - >/dev/null
