terraform {
  required_version = "~> 1.17.0"
  # State on RustFS (S3) on ansalon, off the cluster Terraform manages. Credentials come from
  # AWS_ACCESS_KEY_ID/AWS_SECRET_ACCESS_KEY (scripts/terraform.sh maps them from Doppler's RUSTFS_* keys).
  # use_lockfile needs If-None-Match conditional writes, which RustFS honours (Garage doesn't).
  backend "s3" {
    bucket           = "terraform-state"
    key              = "homelab/terraform.tfstate"
    region           = "us-east-1"
    endpoints        = { s3 = "https://192.168.233.6:9000" }
    custom_ca_bundle = "../roles/truenas/files/rustfs.crt"
    use_path_style   = true
    use_lockfile     = true

    skip_credentials_validation = true
    skip_requesting_account_id  = true
    skip_region_validation      = true
    skip_metadata_api_check     = true
  }

  required_providers {
    proxmox = {
      source  = "bpg/proxmox"
      version = "0.127.0"
    }
  }
}

provider "proxmox" {
  endpoint = "https://192.168.233.9:8006/"
  username = var.pm_api_user
  password = var.pm_api_password
  insecure = true

  # Needed for SSH-backed operations (e.g. creating a VM disk from a downloaded image).
  # Reuses the Ansible service account, which has NOPASSWD sudo on every node.
  ssh {
    username    = "ansible"
    private_key = var.ansible_ssh_private_key
  }
}


