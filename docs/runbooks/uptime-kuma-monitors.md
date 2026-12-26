# Uptime Kuma Monitors Runbook

Uptime Kuma runs on flint (http://192.168.233.25:3001). Every monitor is defined in the repo and
created by AutoKuma; only the two notifications below are made by hand.

## Rebuilding after Kuma's data is lost

Each AutoKuma host keeps its own map of AutoKuma ID → Kuma monitor ID in `/opt/autokuma/autokuma.db`,
which survives losing Kuma's volume. A fresh Kuma reuses monitor IDs from 1, so a stale map makes
AutoKuma instances adopt and overwrite each other's new monitors. Restore Kuma's data and every
`/opt/autokuma` from the same backup, or reset the maps:

1. Stop AutoKuma and delete its map on every host that reports to this Kuma (every AutoKuma play in
   `main.yml` except barlo, which has its own Kuma). A host that is down now must get the same reset
   before its next deploy:

   ```bash
   doppler run -- ansible 'kaz:arr:tdarr_node:uptime-kuma' -b -m shell \
     -a 'docker stop autokuma && rm -rf /opt/autokuma/autokuma.db'
   ```

   Leave `static-monitors/` alone; the role rewrites it anyway.
2. Recreate the admin user and the notifications (in this order, so they get IDs 1 and 2).
3. Deploy both commands below. A stopped AutoKuma stays stopped (`unless-stopped`) until its host is
   deployed:

```bash
doppler run -- ansible-playbook main.yml --limit uptime-kuma   # static monitors + flint labels
doppler run -- ansible-playbook main.yml                       # every AutoKuma host's container labels
```

Never edit an AutoKuma monitor in the UI — AutoKuma overwrites it on its next sync. Change the repo.

## Notifications (hand-made, UI)

Monitors reference them by ID in `notification_id_list` (`{"1": true, "2": true}`).

1. **Pushover** ("Uptime Kuma"): Pushover API Token `PUSHOVER_API_TOKEN`, User Key `PUSHOVER_USER_KEY`
   (both from Doppler).
2. **"Why is it down?" (Antigravity)**: a Webhook to `homelab-alert-listener` on dalamar, which asks
   the Antigravity CLI for the likely cause of each outage and pushes it to Pushover (one run per
   15 minutes). When agy names a stopped/unhealthy container or a failed systemd unit, the script checks
   it is really down and restarts it (at most once an hour per target; never on Proxmox nodes, TrueNAS,
   UniFi or dalamar). Otherwise, or if the restart doesn't help, it files a Linear issue labelled
   `agy-alert` with agy's proposed fix.
   - Post URL: `http://192.168.233.22:8765/`, Request Body: "Preset - application/json"
   - Additional Headers: `{"Authorization": "Bearer <KUMA_WEBHOOK_TOKEN from Doppler>"}`

AutoKuma monitors get no notification unless they list one, so a monitor without
`notification_id_list` goes red silently (homelab-0f6z).

## Where each monitor is defined

| Group | Monitors | Defined in |
|---|---|---|
| Core Services | Pi-hole (port 53), Plex, Home Assistant | `autokuma_static_monitors` in `group_vars/uptime-kuma.yml` |
| Infrastructure | Tika, Bupu, Sturm, TrueNAS, Mail relay (port 8025) | `autokuma_static_monitors` |
| DNS & Proxy | DNS: Pi-hole, DNS: Gateway, DNS: Pi-hole upstream, Glance (Caddy) | `autokuma_static_monitors` |
| Cakery | barlo / bakery WAN (push), barlo resources (push: CPU, memory, disk), SmokePing (barlo), Bakery status page (barlo) | `autokuma_labels` in `group_vars/uptime-kuma.yml` (group in `autokuma_static_monitors`) |
| Arr Stack | Sonarr, Radarr, Prowlarr, Bazarr, Lidarr, Beets, Seerr, qBittorrent, Tdarr | Docker labels in `roles/arr/templates/docker-compose.yml.j2`; group in `group_vars/arr.yml` |
| Apps | FreshRSS, Wallos, BookOrbit | Docker labels in the `freshrss`, `wallos`, `bookorbit` roles; group in `group_vars/kaz.yml` |
| Monitoring | Dozzle, Beszel | Docker labels in the `dozzle_hub`, `beszel` roles; group in `group_vars/kaz.yml` |
| (none) | Uptime Kuma, Wildcard cert (caddy) | Docker labels in `roles/uptime_kuma/templates/docker-compose.yml.j2` |
| (none) | tika storage network (push) | `autokuma_labels` in `group_vars/uptime-kuma.yml` |

**Static monitors** (`autokuma_static_monitors`) cover things with no container to label: Proxmox
nodes, TrueNAS, HAOS, DNS. The `autokuma` role writes each entry to
`/opt/autokuma/static-monitors/<id>.json` and deletes files with no entry, so removing an entry
removes the monitor. Set it on flint only — two AutoKuma instances with the same IDs would fight.

`parent_name` resolves only against the same AutoKuma instance, so a group must be defined on the
same host as the monitors that reference it.

## Conventions

- Heartbeat interval 60 s, accepted status 200-299 (Kuma defaults).
- HTTP monitors retry twice, so they alert on the third failed check in a row, about 2 minutes after the first.
  Set in the `autokuma` role; other monitor types alert on the first.
- HTTP monitors target IPs, not `*.tlesh.xyz` names, so a DNS outage doesn't mask service health.
  DNS and the Caddy proxy path are covered by **DNS & Proxy** (homelab-q1q, homelab-dt8).
- Proxmox node monitors set `ignore_tls: true` (self-signed certs).

After adding a monitor, prove it can fail: point it at a dead target (for a DNS monitor, the
hostname `nonexistent.tlesh.xyz`), deploy, confirm it goes red, then revert and redeploy.
