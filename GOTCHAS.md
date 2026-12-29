# Gotchas

Things that bit us once and will again. One entry per gotcha: **symptom → cause → what to do**.
Long stories live in the linked bead or PR. If a lint rule or `.claude/rules/` already enforces it,
it doesn't belong here. Public repo: no `.net` hostnames, no household details.

## Proxmox / LXC

- **Guest eth0 receives frames tagged for other VLANs (60, 40, …)** → on a VLAN-aware `vmbr0`, Proxmox
  trunks every untagged guest NIC to VLANs 2-4094 (hardcoded, `bridge-vids` doesn't limit it) → keep
  `vmbr0` non-VLAN-aware; `tag=N` NICs still work via the auto `vmbr0vN` bridge. (homelab-ngq)
- **`terraform plan` wants to `+ create` an existing LXC** → it migrated to another node; bpg reads the
  node in state and finds nothing (`ignore_changes = [node_name]` doesn't help) → **don't apply**.
  Check the live node (`pvesh get /cluster/resources --type vm`), set `node_name`, then
  `terraform state rm` + `terraform import <resource> <node>/<vmid>`. (#304)
- **`tailscaled` won't start in an LXC** → no `/dev/net/tun` → add `device_passthrough { path = "/dev/net/tun" }`
  to the LXC's Terraform (works unprivileged; apply restarts it). Older LXCs
  use raw lines in `/etc/pve/lxc/<vmid>.conf`, then `pct shutdown` + `pct start`:

  ```text
  lxc.cgroup2.devices.allow: c 10:200 rwm
  lxc.mount.entry: /dev/net/tun dev/net/tun none bind,create=file
  ```

- **A new Ubuntu 26.04 VM comes up on a DHCP address, not its static one** → the initrd brings the first
  NIC up early, so cloud-init can't rename it to `eth0` → let cloud-init finish (`cloud-init status --wait`,
  through another NIC or the console), then reboot once. (TLE-41)
- **Writes to a node's `vm_data` crawl (3 MB/s, 400 ms waits)** → the SSD was never trimmed: Debian's monthly
  ZFS trim only covers NVMe → `zpool status -t vm_data` shows `(untrimmed)`; run `zpool trim vm_data`, and on a
  new pool `zfs set org.debian:periodic-trim=enable vm_data` for the monthly run (set on all three nodes). (TLE-41)
- **`--accept-routes` on a remote-site node can cut it off** → another tailnet node advertises the
  node's own LAN (Mary's Mac mini advertises the bakery's 192.168.101.0/24), and Linux Tailscale routes
  table 52 ahead of `main`, so LAN/gateway traffic goes into Tailscale → don't accept routes on barlo;
  put the home end on the tailnet instead (Kuma on flint). (homelab-yl5e)
- **A health check that can't fail** → `systemctl is-active a b c` exits 0 if *any* unit is active, and
  `! grep ...` never trips `set -e` → loop with `systemctl is-active --quiet "$u" || exit 1` and use
  `if grep ...; then exit 1; fi`. Test the failing case before trusting it. (homelab-o5cc.1)
- **Removing a desktop from Ubuntu Server** → purging `ubuntu-desktop-minimal` with autoremove leaves gdm3/GNOME
  (`update-notifier`, `update-manager`, `nm-connection-editor` keep them), would autoremove NetworkManager, and drops
  `libpam-sss`, whose `pam_sss` sits in `common-account` with `default=bad` → name those packages, `apt-mark manual
  network-manager`, run `pam-auth-update --package --remove sss` first and prove a fresh SSH login before the purge.
  The tasks are in git history. (TLE-193, homelab-o5cc.1)
- **NFS mount missing in an LXC after reboot** → `x-systemd.automount` is unsupported (no autofs in LXC)
  and stops the plain mount being wanted by `remote-fs.target` → LXCs use `_netdev` only; copy
  `roles/plex` mount opts. VMs (kaz) may keep automount. Containers bind-mounting the path need a
  restart once it mounts. (#296)
- **Beszel agent on a Proxmox host rejected as a duplicate (code 1000)** → LXCs inherit the host's
  hardware UUID, so host and guest share a fingerprint → write a unique 48-hex fingerprint to
  `/var/lib/beszel-agent/fingerprint` on the host and restart the agent. Ansible doesn't touch it.
- **HA guests stuck in `error` after an outage** → `ha-manager set <sid> --state disabled`, then
  `--state started`. If rootfs is on `vm_data` (per-node), the `.conf` must sit on the node holding
  the dataset. Guests start only after storage is up (`pve-wait-storage`); HA uses
  `shutdown_policy=freeze`.
- **`terraform apply` fails with `creating custom disk: unable to authenticate user "root" over SSH`**
  → a VM disk built from a downloaded image (`disk.file_id`) is created over SSH, not the API → the
  provider's `ssh` block uses the `ansible` account and `ANSIBLE_SSH_PRIVATE_KEY` from Doppler. Compressed
  images (e.g. HAOS `.qcow2.xz`) can't use the API-only `import_from` path. (homelab-tr6)
- **`ssh` or Ansible to kaz says `REMOTE HOST IDENTIFICATION HAS CHANGED`** → a Terraform
  `initialization` change (DNS, IPs) gives the VM a new cloud-init instance-id, and cloud-init
  regenerates the host keys on next boot →
  `main.yml` writes `ssh_deletekeys: false` to `/etc/cloud/cloud.cfg.d/` on kaz. (homelab-r9gk)

## Ansible

- **`/usr/bin/python3.12: not found` right after a host is rebuilt** → Ansible caches facts for an hour, the
  old Python path included → delete `/tmp/ansible_facts_cache/s1_<host>` and rerun. (TLE-41)
- **`[ERROR]: A worker was found in a dead state` on the Mac** → macOS ObjC fork safety kills Ansible
  forks (first seen in the minecraft role) → `OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES`, set in
  `mise.toml` `[env]`. If it recurs, the shell skipped it (no `mise activate`,
  raw `ansible-playbook`).
  (#356, homelab-lnch)
- **`... is undefined` for a fact** → `ansible.cfg` sets `gathering = explicit` → in-house roles add a
  narrow `setup: gather_subset: [pkg_mgr]` task; Galaxy roles (e.g. `geerlingguy.ntp`) need
  `gather_facts: true` on the play.
- **Ansible to Proxmox hosts gets "Connection refused" while manual SSH works** → OpenSSH 9.8
  `PerSourcePenalties` blocks the controller after wrong-key attempts → wait ~60s. Never drop
  `-o IdentitiesOnly=yes` from `ansible.cfg`; the proxmox role exempts the management subnet.
- **`Permission denied (publickey)` on a freshly bootstrapped LXC** → Doppler `SSH_PUBLIC_KEY` must be
  the public half of `~/.ssh/ansible_ed25519` → compare fingerprints with `ssh-keygen -y -f`.
- **A static IP changed and the name stopped resolving** → Pi-hole is authoritative for `*.tlesh.xyz` →
  update `unifi_dns_records` (group_vars/all/connection.yml) and `docs/guides/ip-address-map.md`, then
  `mise run unifi` and `mise run pi-hole` (both serve the list until Pi-hole is retired).
- **Every `*.tlesh.xyz` name stopped resolving after a Pi-hole auto-update/restart** → FTL v6 re-runs the
  v5 migration whenever `/etc/pihole/setupVars.conf` exists, clobbering `dns.hosts`, webserver port, etc.
  (evidence: `/etc/pihole/migration_backup_v6/`) → never write setupVars.conf post-install; `mise run pi-hole`
  restores the settings. (homelab-q1q)
- **`couldn't resolve module/action 'ansible.posix...'` (or another collection)** → collections load
  only from `galaxy_collections/` (`collections_path` in `ansible.cfg`; the old plural key was silently
  ignored, so `~/.ansible/collections` masked undeclared ones) → declare it in `requirements.yml`,
  then `mise run reqs`.
- **Hosts run older image versions than the role defaults** → merged Renovate bumps are only applied
  when someone runs the playbook, and Docker deploy tasks skip in `--check` (`when: not
  ansible_check_mode`), so `mise run check` hides the drift → deploy the host. (homelab-fiq)
- **Ubuntu hosts pile up security updates; unattended-upgrades logs "No packages found"** → a missing
  `;` in the Origins-Pattern block silently drops that origin (geerlingguy.security < 3.0.2; hosts keep
  the old file until the role is re-applied) → check
  `sudo unattended-upgrade --dry-run -d | grep "Allowed origins"`, then apply the role fleet-wide. (homelab-sst)
- **Plex stuck on an old version, `apt update` says "no longer has a Release file"** → Plex moved its
  repo from `downloads.plex.tv/repo/deb` to `repo.plex.tv/deb/` with a new key (`PlexSign.v2.key`) →
  remove the old `.list` and key files, add the new source with `signed-by`, then `apt-get update`;
  `roles/plex` does this since PR #406. (homelab-yx4)
- **truenas role: `truenas_api_client is required`** → it lives in ansible's mise venv (`with` on
  `pipx:ansible-core`); `mise install` skips a changed `with` when the version is unchanged →
  `mise install -f pipx:ansible-core`.
- **A `when:` block runs in `--check` (drift) but not on a real run** → it's gated on a
  `command`/`shell` probe, which check mode skips; the skipped result passes `rc == 0`-style tests →
  add `check_mode: false` to read-only probes. (homelab-5wjn)
- **Task gated on `'zfs' in ansible_facts.mounts` never runs** → mount facts omit ZFS datasets → test for
  `/sys/module/zfs` (or `zpool list`) instead. (homelab-xywe)
- **Uptime Kuma push returns `404` (e.g. `pve-storage-push.service` failing every minute)** → no
  monitor with that push token: AutoKuma labels live in `group_vars/uptime-kuma.yml`, and merging
  them creates nothing until the role runs → after changing `autokuma_labels`, deploy
  `main.yml --limit uptime-kuma`. (#497)
- **AutoKuma logs `Creating new ...` for monitors that already exist after moving Kuma to a new host**
  → AutoKuma's ID mapping lives in `autokuma_data_dir` (`/opt/autokuma`), not in Kuma's DB → stop Kuma and
  AutoKuma on both hosts, copy both `uptime_kuma_data_path` and `/opt/autokuma`, then deploy the new host
  from those copies. Copying a live SQLite database can restore it torn. (homelab-xytz)

## Networking / UniFi

- **Guest (ginseng) devices on the Express 7's built-in Wi-Fi can't be reached from wired guest
  hosts** (their outbound traffic still works) → loss is inside the Express 7, not the trunk → ginseng
  is not broadcast from the Express 7. (homelab-qey)
- **`unifly` session commands fail with "Two-factor authentication token required"** → use the
  integration API, or raw HTTP to `/proxy/network/api/s/default/rest/...` with `X-API-KEY`.
- **Firewall policy CREATE rejected** → payloads are flat while GET responses are nested
  (`source_zone_id`, not `source.zone_id`); `ip_version` is `IPV4`/`IPV6`/`IPV4_AND_IPV6`;
  `connection_states` must be non-empty.
- **SSID update via API throws `MLO setting requires all of [...]`** (Express 7) → rebind SSIDs in the UI.
- **A server gets TLS errors for one external site, and the cert issuer is "UniFi SSL Certificate Authority"**
  (DNS answers `203.0.113.250` / `2001:db8:1000::fa`) → a UniFi content filter is sinkholing it. A filter
  with `network_ids` set covers the whole network, not just its listed MACs → add the domain to the
  filter's allow list in the UI. NextDNS logs still show these queries as allowed. (sonarr → thexem.info)
- **A host's NextDNS MAC mapping does nothing, or internal `tlesh.xyz` names stop resolving when a UniFi
  content filter is disabled** → the host (or its Docker `daemon.json`) uses `1.1.1.1` directly; only a
  filter's port-53 hijack was routing it into NextDNS, and from `127.0.0.1`, so always the default profile
  → point Terraform `dns.servers` and Docker DNS at the gateway first (`1.1.1.1` as fallback).
- **A device's NextDNS MAC mapping does nothing while the device is on Guest** → the NextDNS CLI uses the
  first matching rule, and the Guest subnet rule sat above the MAC rules → in `NEXTDNS_PROFILE_MAP`
  (Doppler), put MAC rules above subnet rules, then run `mise run nextdns`.
- **Recabling a Proxmox node to another sw-24 port brings back VLAN flooding into guests** → port
  settings stay with the port, not the device; a controller-default port trunks every VLAN → copy the
  node's custom setting (native Default, tagged Guest only) to the new port and reset the old one.
  Layout lives in `docs/guides/ip-address-map.md` → Switch Port Layout. (homelab-jkl5, homelab-znh)
- **`unifly devices port-set --mode trunk --tagged-vlans Guest` still trunks every VLAN** → it writes
  `tagged_vlan_mgmt: custom` with no `excluded_networkconf_ids` (= allow all) → PUT the switch's full
  `port_overrides` to `api/s/default/rest/device/<_id>` via `unifly api -m put`, with the excluded IDs
  set, and verify with `stat/device/<mac>`. `firewall policies create` likewise needs zone IDs, not names.
- **A client's UniFi name says "iPhone" but it's wired to a TV-cabinet port** → names come from stale
  DHCP hostnames → check the MAC vendor (OUI); this one was a PS5.
- **`unifly firewall policies create --dst-port 30000-30009` fails with `unknown-property ...
  portFilter.items[N].endPort`** → the Integration API rejects port ranges in a policy's port list → list
  each port (`--dst-port "22,$(seq -s, 30000 30009)"`). There is no protocol flag; a port filter covers
  TCP and UDP. `--allow-return-traffic true` creates and keeps in sync the "(Return)" policy. (homelab-cki.24)

- **Every `*.tlesh.xyz` lookup via the gateway returns `REFUSED`, but `dig @192.168.233.3` answers** →
  Pi-hole is rate-limiting the gateway (`Rate-limiting 192.168.233.1` in `/var/log/pihole/FTL.log`,
  1000 queries/60s). AutoKuma retrying an unreachable Kuma floods lookups, and the REFUSED answers keep
  it failing → stop the `autokuma` containers until FTL logs `Ending rate-limitation`, then start
  them only once Kuma answers; restarting while Kuma is down resumes the retries and the limit
  returns. (homelab-xytz)

## Minecraft (Bedrock)

- **World shows in LAN Games but joining fails with codeword "Boat"** → the discovery reply has
  `AcceptsOnlineAuth=00`, so the client gives up without connecting. Every fresh BDS start reports
  `00` until a join from outside the LAN succeeds; restarts and reboots don't fix it, and restarting
  (including the 03:00 auto-update) resets it → join once by public hostname from off-LAN (e.g.
  cell data). Only the host receiving the public forwards can be fixed this way. (homelab-6z2)
- **`transport=raknet`** → BDS 1.26.52 logs "NetherNet is the only supported transport"; clients can't
  connect. Stay on NetherNet.
- **Join by IP fails** → NetherNet signaling goes through Caddy TLS on 19132, which needs the public
  hostname (SNI). Use the hostname.

## TrueNAS

- **`/api/v2.0/smart/*` returns 404** → SCALE 25.10 removed SMART from REST → use the UI or `midclt`.
  iSCSI target groups are set with `PUT /iscsi/target/id/{id}` (`groups` array); there is no
  `/iscsi/targetgroup`.
- **`truenas_api` fails mid-role with `[EBUSY] Rate Limit Exceeded`** → every task opens a new
  session and logs in, and a full truenas role run exceeds TrueNAS's per-client limit → the module
  now waits 30 s and retries (3 times); the limit rejects calls before they run, so creates are safe
  to retry. If runs keep growing, reuse one session per play. (homelab-kuzy)
- **The weekly drift report lists a TrueNAS change** → the role runs in `--check` too: the module sends
  only read-only calls (`is_read_only` in `truenas_api.py`) and skips the rest → `mise run truenas --check`
  shows the tasks that differ, `mise run truenas` applies them. Portal, target, extent, dataset and
  alert-service edits still aren't detected: those are only created when missing. (TLE-217)

## Synology (DSM)

- **Package Center never updates Tailscale** → Synology's catalog copy is abandoned (stuck at 1.58.2)
  and Tailscale auto-update doesn't support Synology → install the DSM 7 SPK from pkgs.tailscale.com
  via Package Center → Manual Install (installing an uploaded SPK through the Web API fails with
  `4521`; the trust-level setting is ignored). Keep it current with a weekly root Task Scheduler job:
  `/var/packages/Tailscale/target/bin/tailscale update --yes`.

## Tooling

- **`terraform init -backend=false` still calls `app.terraform.io` (and hangs while HCP is down)** →
  the old `cloud` backend is recorded in `terraform/.terraform/terraform.tfstate` → move `.terraform/`
  aside and re-init. Needed once per clone after the move to the S3 backend. (homelab-kuzy)

- **Claude Code hook doesn't block** → PreToolUse must `exit 2` (not 1); input arrives as JSON on
  stdin (no `$CLAUDE_TOOL_INPUT_*`); matchers match tool names, not paths. Never allow `Bash(bash:*)`,
  because `bash -c` bypasses every deny rule.
- **`unifly: GLIBC_2.43 not found`** → unifly 0.12.0+ release binaries need glibc 2.43; Ubuntu 24.04
  has 2.39 → pinned to 0.11.0, capped in `renovate.json`. Lift once upstream ships a compatible
  build. (homelab-lhs)
- **Ansible `truenas_api` (or any Python) fails with `[Errno 65] No route to host` on the Mac, but
  `ping`/`curl` work** → macOS Local Network privacy is blocking the terminal app (Warp); LAN hosts fail
  but the gateway and the internet still work, and Apple's own binaries are exempt → toggle the app in
  Privacy & Security → Local Network, ⌘Q and relaunch, reboot if it sticks. Terminal.app works meanwhile.
- **Shell loop over filenames skips files** → media names contain spaces and quotes → `find ... -print0 |
  while IFS= read -r -d "" f; do ...; done`.
- **`agy` job says "agy returned nothing"; its log (`~/.gemini/antigravity-cli/log/cli-*.log`) shows
  `You are not logged into Antigravity` and ends in `context canceled`** → the login lines are normal
  startup noise (print mode signs in silently a moment later, even in good runs). The real failure is
  silence after `Print mode: starting` until the job's `timeout` kills it: agy hangs intermittently
  and recovers on the next run. `homelab-drift` falls back to the raw image drift. (homelab-x70m)
- **`agy -p` prints `jetski: no output produced ...` and exits 0** → a tool it wanted was denied. Workspace
  reads are auto-allowed; shell commands and reads outside the workspace need `permissions.allow` rules
  (`--settings '{"permissions":{"allow":["command(ls*)"]}}'`; bare `command` is invalid). Wrap calls in
  `agy-print`. Put all input in the prompt and say not to run commands; never grant `read_file(*)` to jobs
  that read untrusted PR text.
- **TrueNAS `wayreth` drive fails** → the RAIDZ1 mixes 2× WD40EFAX (WD Red, SMR) with 2× ST4000VN008
  (IronWolf, CMR). Replace with a CMR drive (IronWolf or WD Red Plus), never SMR: SMR resilvers take
  days under ZFS and stress the remaining disks. (homelab-6pn)
- **SSH `Permission denied (publickey)` to a host that has your key** → the 1Password agent offers every
  key in the vault and sshd stops after `MaxAuthTries` (6) before reaching the right one → limit keys in
  `~/.config/1Password/ssh/agent.toml`, or `IdentityFile <pubkey>` + `IdentitiesOnly yes` per host.
- **Postgres logs `database has a collation version mismatch` on every connection** → a floating image
  tag moved to a new Debian release with a newer glibc, so text indexes may sort differently → in each
  database run `REINDEX DATABASE <db>`, then `ALTER DATABASE <db> REFRESH COLLATION VERSION`; pin the
  Debian suffix in the tag (`pg18-trixie`). (TLE-182)
