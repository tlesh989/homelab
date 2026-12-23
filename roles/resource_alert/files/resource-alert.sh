#!/usr/bin/env bash
set -euo pipefail
# Tells an Uptime Kuma push monitor whether this host is short of CPU, memory or disk (TLE-201).
# Run every minute; the monitor's max_retries decides how long a problem must last before it alerts.
# Needs PUSH_URL from the systemd EnvironmentFile. The limits can be overridden to test the alert.
max_load=${MAX_LOAD:-$(nproc)}
min_mem_pct=${MIN_MEM_PCT:-10}
max_disk_pct=${MAX_DISK_PCT:-85}

read -r _ load5 _ </proc/loadavg
mem_pct=$(awk '/^MemTotal:/ { t = $2 } /^MemAvailable:/ { a = $2 } END { print int(a * 100 / t) }' /proc/meminfo)
disk_pct=$(timeout 10 df --output=pcent / | tail -n 1 | tr -dc '0-9')
# An unreadable value must stop the push (silence alerts too), not count as healthy.
[[ $load5 =~ ^[0-9]+\.[0-9][0-9]$ && $mem_pct =~ ^[0-9]+$ && $disk_pct =~ ^[0-9]+$ ]]

status=up
if ((10#${load5/./} > max_load * 100)) || ((mem_pct < min_mem_pct)) || ((disk_pct > max_disk_pct)); then
  status=down
fi
msg="load ${load5} (max ${max_load}), memory free ${mem_pct}% (min ${min_mem_pct}%), disk used ${disk_pct}% (max ${max_disk_pct}%)"

# URL via curl's config on stdin, so the push token never shows in ps.
printf 'url = "%s"\n' "$PUSH_URL" |
  curl -fsS -m 20 -o /dev/null -G -d "status=${status}" --data-urlencode "msg=${msg}" -K -
