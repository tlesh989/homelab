# Terraform State Runbook

Terraform state lives in the `terraform-state` bucket (key `homelab/terraform.tfstate`) on
RustFS, an S3-compatible server running as a TrueNAS custom app on ansalon
(`https://192.168.233.6:9000`). It moved there from HCP Terraform on 2026-12-13, after HashiCorp
suspended HCP Terraform following unauthorized access (HCSEC-2026-64) with our state inside.

## Why it looks like this

- **Off the cluster.** Terraform manages the Proxmox cluster, so its state can't depend on it (no
  Caddy, no LXC). ansalon is a separate box.
- **RustFS, not Garage or SeaweedFS.** `use_lockfile` locks by creating `<key>.tflock` with
  `If-None-Match: *`. RustFS rejects the second writer with 412. Garage ignores the header (no
  real lock), SeaweedFS had open races, and MinIO's community edition is archived.
- **TLS with a pinned cert.** RustFS serves the self-signed cert in `roles/truenas/files/rustfs.crt`
  (10 years, SAN `192.168.233.6`); the backend trusts it via `custom_ca_bundle`. The key is Doppler
  `RUSTFS_TLS_KEY`.
- **No secrets map in state.** Secrets reach Terraform as `TF_VAR_*` from
  `doppler run --name-transformer tf-var`. The old `doppler_secrets` data source stored the whole
  Doppler config in state. Only `root_password` lands in state now (LXC `user_account`).

## Daily use

Always go through the mise tasks: `mise run tf:plan`, `mise run tf:apply`. They map Doppler's
`RUSTFS_ACCESS_KEY`/`RUSTFS_SECRET_KEY` to `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY` for the
backend. A bare `terraform plan` fails on missing variables or S3 credentials.

## Backups and history

- The bucket has versioning on: every apply keeps the previous state as an older object version.
- The dataset `wayreth/data/s3` sits under `wayreth/data`, so the nightly recursive snapshots (kept
  2 weeks) cover it.
- If the bucket is lost entirely, state can be rebuilt with `import` blocks, as was done on
  2026-12-13: guests use `{node}/{vm_id}` (take the node from the live cluster), downloads use
  `node/datastore:content/file`. Imported `proxmox_download_file` resources get re-downloaded
  once, because import can't read their `url`.

## Rebuilding RustFS

1. Deploy: `doppler run -- ansible-playbook main.yml --limit truenas` (dataset, owner 10001, app).
2. Create the bucket with versioning (one-off, no repo dependency):

   ```bash
   doppler run -- uv run -q --no-project --with boto3 python -I - roles/truenas/files/rustfs.crt <<'EOF'
   import os, sys, boto3
   from botocore.config import Config
   s3 = boto3.client("s3", endpoint_url="https://192.168.233.6:9000", region_name="us-east-1",
       aws_access_key_id=os.environ["RUSTFS_ACCESS_KEY"], aws_secret_access_key=os.environ["RUSTFS_SECRET_KEY"],
       verify=sys.argv[1], config=Config(s3={"addressing_style": "path"}))
   s3.create_bucket(Bucket="terraform-state")
   s3.put_bucket_versioning(Bucket="terraform-state", VersioningConfiguration={"Status": "Enabled"})
   EOF
   ```

3. Prove locking before trusting it: put a `homelab/terraform.tfstate.tflock` object, run
   `mise run tf:plan`, and expect `Error acquiring the state lock` (412). Then delete every version of
   the lock object.

## Rotating the TLS certs

RustFS and the TrueNAS web interface/API share one key (Doppler `RUSTFS_TLS_KEY`) but have a cert each,
because TrueNAS refuses a `CA:TRUE` cert for its web interface.

1. Generate a new key and both certs from it, with the same SANs: `roles/truenas/files/rustfs.crt`, and
   `roles/truenas/files/truenas.crt` with `CA:FALSE`. Put the key in Doppler and commit the certs.
2. From a wired machine on the Default network, run `mise run truenas -e truenas_validate_certs=false`.
   The flag is needed for this one run, because TrueNAS still serves the old cert. The run sends the API
   key and the new private key without checking who answers, so never do it from Wi-Fi or away.

The role switches the web interface over and keeps the new cert only if it verifies; otherwise TrueNAS
goes back to the old one within 2 minutes.

The role also updates the RustFS app when its compose (which holds the cert) differs.
