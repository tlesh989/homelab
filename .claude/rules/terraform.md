---
paths:
  - "terraform/**"
---

# Terraform Conventions

## Commands

Run from the root `terraform/` directory:

```bash
mise run tf:init   # Initialize with Doppler secrets
mise run tf:plan   # Generate execution plan (requires init)
mise run tf:apply  # Apply plan (requires tf:plan first)
mise run tf:test   # fmt + validate
mise run tf:ci     # CI check (no Doppler)
```

## Standards

- **Resource Labels**: Use `snake_case` (e.g., `proxmox_nfs`).
- **Infrastructure IDs**: Use `kebab-case` (e.g., `storage_id = "proxmox-nfs"`).
- **State**: S3 backend on RustFS (ansalon, `terraform-state` bucket, lockfile locking). Off the cluster on purpose — see `docs/runbooks/terraform-state.md`. Run Terraform through the `tf:*` mise tasks (or `scripts/terraform.sh`), which map Doppler secrets to `TF_VAR_*` and the RustFS keys.
- **Secrets**: Source all secrets from **Doppler**. Never use `.tfvars` or hardcode values.
- **Documentation**: All variables and outputs MUST have `description` fields.
- **Versions**: Terraform CLI version is pinned in `mise.toml` (source of truth) and mirrored in `versions.tf`'s `required_version` (`~> <minor>.0`, e.g. `~> 1.16.0`). CI installs terraform from `mise.toml` (jdx/mise-action), so there is no separate CI pin. Renovate updates both in one "terraform cli" PR (`renovate.json`); never bump one alone. Pin all provider versions in `versions.tf`.

## Verification (Definition of Done)

- `terraform fmt` and `terraform validate` pass (via `mise run tf:test`).
- `mise run tf:plan` reviewed before apply.
- CI passes on GitHub after push.
