# Docker Conventions

## Image Tags

- Prefer pinning to a major version tag (e.g., `:2`, `:1`) when the registry publishes them.
- **`:latest` is acceptable** for homelab services where no versioned tags exist or images are rarely updated.
- Pin Watchtower itself to a specific version (e.g., `1.14.4`), not a major tag. GHCR tags have no `v` prefix (PR #99).

## Watchtower

- Use the active fork: `ghcr.io/nicholas-fedor/watchtower` (not `containrrr/watchtower`).
- Deploy one Watchtower per Docker host — do not add it to every stack.
- Watchtower image tag must be a full version (e.g., `1.14.4`), stored in role defaults.

## Environment Variables

- Always pipe values through `| string` in Jinja2 to avoid type coercion errors:
  ```yaml
  env:
    PORT: "{{ service_port | string }}"  # replace with your role variable (e.g., glance_port, wallos_port)
  ```

## New Service Checklist

Every new service with a web UI requires all three:

1. **Watchtower** — container auto-update coverage (verify it's on same Docker host)
2. **Uptime Kuma** — never hand-make it in the UI. Add AutoKuma `kuma.<id>.<type>.*` labels to the container
   (`name`, `url`, `parent_name`, `notification_id_list: '{"1": true, "2": true}'` — without it the monitor
   goes red silently). No container (node, NAS, VM, DNS)? Add an `autokuma_static_monitors` entry in
   `group_vars/uptime-kuma.yml`. Prove it can go red. See `docs/runbooks/uptime-kuma-monitors.md`.
3. **Glance** — add an entry to the dashboard

## Privilege Escalation

- Tasks using `community.docker.*` modules require `become: true`.
- Install the Docker Python SDK (`python3-docker`) before any `community.docker` task.
- Use `ansible.builtin.package` (not `apt`) for cross-distribution compatibility.
