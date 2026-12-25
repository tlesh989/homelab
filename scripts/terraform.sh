#!/usr/bin/env bash
# Run terraform with Doppler secrets as TF_VAR_<lower_snake>. The S3 backend reads AWS_* for RustFS's keys.
# Usage: scripts/terraform.sh <terraform args>, from terraform/ (the tf:* tasks in mise.toml do this).
set -euo pipefail

# Single-quoted so the TF_VAR_* expand inside doppler run, not in this shell.
# shellcheck disable=SC2016
exec doppler run --name-transformer tf-var -- sh -c \
  'AWS_ACCESS_KEY_ID="$TF_VAR_rustfs_access_key" AWS_SECRET_ACCESS_KEY="$TF_VAR_rustfs_secret_key" exec terraform "$@"' \
  terraform "$@"
