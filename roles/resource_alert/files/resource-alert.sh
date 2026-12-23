#!/usr/bin/env bash
set -euo pipefail
# Tells an Uptime Kuma push monitor when this host stays short of CPU, memory or disk (TLE-201).
# Run every minute. The wait is counted here, not with Kuma's max_retries: Kuma's own timer also uses
# up retries while a push monitor is pending, so the alert would come early.
# Needs PUSH_URL from the systemd EnvironmentFile. The limits can be overridden to test the alert.
max_load=${MAX_LOAD:-$(nproc)}
min_mem_pct=${MIN_MEM_PCT:-10}
max_disk_pct=${MAX_DISK_PCT:-85}
hold_seconds=${HOLD_SECONDS:-900}
state_file=${STATE_FILE:-/run/resource-alert.since} # uptime when the problem began; gone after a reboot

read -r _ load5 _ </proc/loadavg
mem_pct=$(awk '/^MemTotal:/ { t = $2 } /^MemAvailable:/ { a = $2 } END { print int(a * 100 / t) }' /proc/meminfo)
disk_pct=$(timeout 10 df --output=pcent / | tail -n 1 | tr -dc '0-9')
# An unreadable value must stop the push (silence alerts too), not count as healthy.
[[ $load5 =~ ^[0-9]+\.[0-9][0-9]$ && $mem_pct =~ ^[0-9]+$ && $disk_pct =~ ^[0-9]+$ ]]

status=up
if ((10#${load5/./} > max_load * 100)) || ((mem_pct < min_mem_pct)) || ((disk_pct > max_disk_pct)); then
  read -r now _ </proc/uptime
  now=${now%.*}
  since=$(cat "$state_file" 2>/dev/null || true)
  if ! [[ $since =~ ^[0-9]+$ ]]; then
    since=$now
    echo "$since" >"$state_file"
  fi
  if ((now - since >= hold_seconds)); then status=down; fi
else
  rm -f "$state_file"
fi
msg="load ${load5} (max ${max_load}), memory free ${mem_pct}% (min ${min_mem_pct}%), disk used ${disk_pct}% (max ${max_disk_pct}%)"

# URL via curl's config on stdin, so the push token never shows in ps.
printf 'url = "%s"\n' "$PUSH_URL" |
  curl -fsS -m 20 -o /dev/null -G -d "status=${status}" --data-urlencode "msg=${msg}" -K -
