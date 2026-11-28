#!/usr/bin/env bash
set -euo pipefail
# Heartbeat for the storage VLAN (homelab-fge). Uptime Kuma sits on the Default VLAN and can't
# reach 192.168.220.x, so this node pushes to Kuma only while TrueNAS answers on the storage
# network AND the iSCSI session is logged in; if either breaks, the push stops and the Kuma
# push monitor goes down. Needs PORTAL_IP and PUSH_URL from the systemd EnvironmentFile.
timeout 5 ping -c1 -W2 "$PORTAL_IP" >/dev/null
timeout 10 iscsiadm -m session | grep -q "$PORTAL_IP:3260"
timeout 10 curl -fsS "$PUSH_URL" >/dev/null
