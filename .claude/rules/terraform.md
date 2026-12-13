---
paths:
  - "terraform/**"
---

# Terraform Conventions

## Commands

Run from the root `terraform/` directory:

```bash
task init   # Initialize with Doppler secrets
task plan   # Generate execution plan (requires init)
task apply  # Apply plan (requires task plan first)
task test   # fmt + validate (same as task check)
task ci     # CI check (no Doppler)
```

## Standards

- **Resource Labels**: Use `snake_case` (e.g., `proxmox_nfs`).
- **Infrastructure IDs**: Use `kebab-case` (e.g., `storage_id = "proxmox-nfs"`).
- **Naming Prefixes**: Use standard abbreviations:
  - `sa-` (Service Account)
  - `sneg-` (Serverless NEG)
  - `lb-` (Load Balancer)
  - `vpc-` (VPC)
  - `db-` (Database)
- **State**: S3 backend on RustFS (ansalon, `terraform-state` bucket, lockfile locking). Off the cluster on purpose — see `docs/runbooks/terraform-state.md`. Run Terraform through `task`, which maps Doppler secrets to `TF_VAR_*` and the RustFS keys.
- **Secrets**: Source all secrets from **Doppler**. Never use `.tfvars` or hardcode values.
- **Documentation**: All variables and outputs MUST have `description` fields.
- **Versions**: Terraform CLI version is pinned in `mise.toml` (source of truth) and mirrored in `versions.tf`'s `required_version` (`~> <minor>.0`, e.g. `~> 1.16.0`). CI installs terraform from `mise.toml` (jdx/mise-action), so there is no separate CI pin. Renovate updates both in one "terraform cli" PR (`renovate.json`); never bump one alone. Pin all provider versions in `versions.tf`.

## Verification (Definition of Done)

- `terraform fmt` and `terraform validate` pass (via `task test`).
- `task plan` reviewed before apply.
- CI passes on GitHub after push.
