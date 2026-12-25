variable "default_node_name" {
  description = "The default Proxmox node to deploy resources on."
  type        = string
  default     = "bupu"
}

# Secrets arrive as TF_VAR_* from `doppler run --name-transformer tf-var` (see scripts/terraform.sh).
# Variables keep them out of state, unlike the old doppler_secrets data source, which stored
# the whole Doppler config there. Only root_password lands in state (LXC user_account).
variable "pm_api_user" {
  description = "Proxmox API user (Doppler PM_API_USER). Must be root@pam for raw USB host passthrough."
  type        = string
}

variable "pm_api_password" {
  description = "Proxmox API password (Doppler PM_API_PASSWORD)."
  type        = string
  sensitive   = true
}

variable "ansible_ssh_private_key" {
  description = "Private key of the ansible user, for the provider's SSH-backed operations (Doppler ANSIBLE_SSH_PRIVATE_KEY)."
  type        = string
  sensitive   = true
}

variable "ansible_ssh_public_key" {
  description = "Public key of the ansible user (Doppler ANSIBLE_SSH_PUBLIC_KEY)."
  type        = string
}

variable "ssh_public_key" {
  description = "Admin SSH public key installed in LXCs (Doppler SSH_PUBLIC_KEY)."
  type        = string
}

variable "root_password" {
  description = "Root password set on new LXCs (Doppler ROOT_PASSWORD)."
  type        = string
  sensitive   = true
}
