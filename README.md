![CodeRabbit Pull Request Reviews](https://img.shields.io/coderabbit/prs/github/tlesh989/homelab?utm_source=oss&utm_medium=github&utm_campaign=tlesh989%2Fhomelab&labelColor=171717&color=FF570A&link=https%3A%2F%2Fcoderabbit.ai&label=CodeRabbit+Reviews)

# homelab

Personal homelab infrastructure managed as code — three Proxmox nodes running LXC containers and VMs, with shared storage from TrueNAS.

## Hardware

| Device | Role | Specs |
|--------|------|-------|
| 2x Mini PCs (Intel N100) | Proxmox nodes: `tika`, `bupu` | 16GB RAM, 256GB SSD for the OS + 512GB SSD for guests |
| Mini PC (AMD Ryzen 7 5800U) | Proxmox node: `sturm` | 32GB RAM, same disks; runs the heavier guests |
| UGREEN DXP4800 Plus | TrueNAS SCALE: `ansalon` | 4x 4TB in RAIDZ1 (pool `wayreth`), NFS + iSCSI |
| Raspberry Pi 3 B+ | `flint` | Runs outside the cluster, so it can alert when the cluster is down |
| UniFi Express 7 | Router + gateway | Built-in controller |
| USW Pro Max 16 PoE | Managed switch | PoE for APs and devices |

## Services

LXCs and VMs can move between the Proxmox nodes, so the table names only the kind of guest.

| Service | Host | Description |
|---------|------|-------------|
| Plex | LXC | Media server with VAAPI hardware transcoding |
| Pi-hole | LXC | DNS for local names, Proxmox HA managed (NextDNS on the gateway does the filtering) |
| Uptime Kuma | `flint` (Raspberry Pi) | Service uptime monitoring and alerting |
| Tailscale | LXC | Subnet router for remote access (`flint` is the standby) |
| Caddy | LXC | Reverse proxy with Cloudflare DNS-01 wildcard TLS |
| Glance | `kaz` (Docker) | Homelab dashboard |
| Beszel | `kaz` (Docker) | Host and container metrics monitoring (hub + agents) |
| Dozzle | `kaz` (Docker) | Docker logs and container alerts from every Docker host at home |
| Watchtower | `kaz`, `arr`, `flint` (Docker) | Automated Docker image updates |
| Arr stack | VM (Docker) | Sonarr, Radarr, Lidarr, Bazarr, Prowlarr, Seerr, qBittorrent behind a VPN, Beets, FileBot |
| Tdarr | `arr` + LXC | Media transcoding: server on `arr`, GPU worker in its own LXC |
| Minecraft | 2x LXC | Bedrock Dedicated Servers with auto-update; the public one sits on the Guest network |
| FreshRSS, Wallos, BookOrbit, RustDesk | `kaz` (Docker) | RSS reader, subscription tracker, book library, remote desktop server |
| Home Assistant | VM | Home automation; Terraform creates the VM, Ansible does not manage it |
| Claude Code | LXC (`dalamar`) | Scheduled maintenance jobs and alert triage |

## Tech Stack

- **Provisioning**: [Terraform](https://www.terraform.io/) with [`bpg/proxmox`](https://github.com/bpg/terraform-provider-proxmox) provider; state in S3 (RustFS on TrueNAS)
- **Configuration**: [Ansible](https://docs.ansible.com/) with custom roles (installed via mise's `pipx:` backend)
- **Tooling**: [mise](https://mise.jdx.dev/) pins tool versions (Terraform, Ansible, linters and more)
- **Secrets**: [Doppler](https://www.doppler.com/) — all secrets injected at runtime, nothing stored locally
- **Automation**: [mise tasks](https://mise.jdx.dev/tasks/) for orchestrating all operations
- **Networking**: Tailscale for remote access; servers on `192.168.233.0/24`, with separate IoT, Guest and storage VLANs ([guide](docs/guides/network-segmentation.md))
- **Storage**: most guests on each node's local SSD (ZFS pool `vm_data` or LVM-thin); a few on TrueNAS over NFS or iSCSI (`truenas-lvm`); media over NFS
- **Monitoring**: Beszel (hub + agents) for host/container metrics; Dozzle for logs; Uptime Kuma for uptime; alerts through Pushover
- **CI/CD**: GitHub Actions (Ansible lint and syntax, Python tests, IP drift check, Terraform validate); CodeRabbit automated PR review; Renovate for dependency updates

## Quick Start

```bash
# Prerequisite on minimal Linux hosts: unzip (needed by mise to extract .zip tool archives such as terraform/tflint; preinstalled on macOS)
sudo apt-get install -y unzip

# Install pinned tool versions (terraform, ansible, ansible-lint, etc.)
mise install

# Install Ansible Galaxy roles/collections
mise run reqs

# Write the Ansible SSH key from Doppler (once per machine)
mise run setup

# Validate everything
mise run syntax    # Check Ansible playbook syntax
mise run lint      # Run ansible-lint
mise run ping      # Test connectivity to all hosts

# Deploy (dry-run gate built in via /deploy skill)
mise run proxmox    # Proxmox hypervisor configuration
mise run truenas    # TrueNAS storage configuration
mise run plex       # Plex media server
mise run kaz        # kaz Docker host (Glance, Watchtower, Dozzle)
mise run beszel     # Beszel monitoring (hub + agents)
mise run arr        # Arr media stack
mise run caddy      # Caddy reverse proxy
mise run minecraft  # Minecraft Bedrock server

# Terraform
mise run tf:plan   # fmt check + validate + plan, saved to tfplan.out
mise run tf:apply  # applies that saved plan without asking again

# Everything else
mise tasks
```

## Repository Layout

```text
.
├── main.yml              # Master Ansible playbook
├── hosts                 # Inventory
├── mise.toml             # Tool versions and all automation commands
├── group_vars/           # Per-group Ansible variables
├── roles/                # Custom Ansible roles
│   ├── proxmox/          # Hypervisor config, storage, networking
│   ├── truenas/          # iSCSI targets, NFS shares (websocket API)
│   ├── plex/             # Plex install + VAAPI passthrough
│   ├── beszel/           # Beszel monitoring (hub + agents)
│   ├── dozzle_hub/       # Dozzle log aggregation hub (kaz)
│   ├── dozzle_agent/     # Dozzle log agent (deployed to remote Docker hosts)
│   ├── glance/           # Glance homelab dashboard
│   ├── caddy/            # Caddy reverse proxy + Cloudflare TLS
│   ├── arr/              # Arr media stack + FileBot + Beets
│   ├── minecraft/        # Minecraft Bedrock server + auto-update
│   ├── freshrss/         # FreshRSS RSS aggregator
│   ├── uptime_kuma/      # Uptime Kuma service monitoring
│   ├── unifi/            # UniFi DHCP reservation management
│   └── ...
├── terraform/            # LXC/VM definitions (one file per service)
├── tailscale/            # Tailscale ACL policy
└── docs/                 # Guides, runbooks and decision records
```

## Secrets

All secrets are managed by [Doppler](https://www.doppler.com/) and injected via `doppler run`. The mise tasks handle this automatically — no `.env` files, no local vaults.
