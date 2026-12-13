# Proxmox User

---

## Add a role and create a user with the appropriate permissions

<https://registry.terraform.io/providers/Telmate/proxmox/latest/docs#creating-the-proxmox-user-and-role-for-terraform>

```shell
pveum role add TerraformProv -privs "Datastore.AllocateSpace Datastore.Audit Pool.Allocate Sys.Audit VM.Allocate VM.Audit VM.Clone VM.Config.CDROM VM.Config.CPU VM.Config.Cloudinit VM.Config.Disk VM.Config.HWType VM.Config.Memory VM.Config.Network VM.Config.Options VM.Monitor VM.PowerMgmt"
pveum user add terraform-prov@pve --password password
pveum aclmod / -user terraform-prov@pve -role TerraformProv
```

## Changing LXC network interfaces

Adding or changing a `network_interface` hot-plugs it into the running container. Reboot the
container afterwards (`pct reboot <vmid>`): services that start before the change can keep stale
network state (Bedrock stayed non-joinable over NetherNet until its LXC was rebooted).

<!-- BEGIN_TF_DOCS -->
## Requirements

| Name | Version |
| ---- | ------- |
| <a name="requirement_terraform"></a> [terraform](#requirement\_terraform) | ~> 1.17.0 |
| <a name="requirement_proxmox"></a> [proxmox](#requirement\_proxmox) | 0.125.2 |

## Providers

| Name | Version |
| ---- | ------- |
| <a name="provider_proxmox"></a> [proxmox](#provider\_proxmox) | 0.125.2 |

## Modules

No modules.

## Resources

| Name | Type |
| ---- | ---- |
| [proxmox_download_file.haos_image](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/download_file) | resource |
| [proxmox_download_file.ubuntu_24_04_cloud_image](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/download_file) | resource |
| [proxmox_download_file.ubuntu_24_04_lxc_template](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/download_file) | resource |
| [proxmox_download_file.ubuntu_26_04_cloud_image](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/download_file) | resource |
| [proxmox_download_file.ubuntu_26_04_lxc_template](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/download_file) | resource |
| [proxmox_storage_nfs.proxmox_nfs](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/storage_nfs) | resource |
| [proxmox_virtual_environment_container.arr](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/virtual_environment_container) | resource |
| [proxmox_virtual_environment_container.caddy](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/virtual_environment_container) | resource |
| [proxmox_virtual_environment_container.claude_code](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/virtual_environment_container) | resource |
| [proxmox_virtual_environment_container.minecraft](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/virtual_environment_container) | resource |
| [proxmox_virtual_environment_container.minecraft2](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/virtual_environment_container) | resource |
| [proxmox_virtual_environment_container.pi_hole](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/virtual_environment_container) | resource |
| [proxmox_virtual_environment_container.plex](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/virtual_environment_container) | resource |
| [proxmox_virtual_environment_container.tailscale](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/virtual_environment_container) | resource |
| [proxmox_virtual_environment_container.tdarr_node](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/virtual_environment_container) | resource |
| [proxmox_virtual_environment_container.uptime_kuma](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/virtual_environment_container) | resource |
| [proxmox_virtual_environment_vm.home_assistant](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/virtual_environment_vm) | resource |
| [proxmox_virtual_environment_vm.kaz](https://registry.terraform.io/providers/bpg/proxmox/0.125.2/docs/resources/virtual_environment_vm) | resource |

## Inputs

| Name | Description | Type | Default | Required |
| ---- | ----------- | ---- | ------- | :------: |
| <a name="input_ansible_ssh_private_key"></a> [ansible\_ssh\_private\_key](#input\_ansible\_ssh\_private\_key) | Private key of the ansible user, for the provider's SSH-backed operations (Doppler ANSIBLE\_SSH\_PRIVATE\_KEY). | `string` | n/a | yes |
| <a name="input_ansible_ssh_public_key"></a> [ansible\_ssh\_public\_key](#input\_ansible\_ssh\_public\_key) | Public key of the ansible user (Doppler ANSIBLE\_SSH\_PUBLIC\_KEY). | `string` | n/a | yes |
| <a name="input_default_node_name"></a> [default\_node\_name](#input\_default\_node\_name) | The default Proxmox node to deploy resources on. | `string` | `"bupu"` | no |
| <a name="input_pm_api_password"></a> [pm\_api\_password](#input\_pm\_api\_password) | Proxmox API password (Doppler PM\_API\_PASSWORD). | `string` | n/a | yes |
| <a name="input_pm_api_user"></a> [pm\_api\_user](#input\_pm\_api\_user) | Proxmox API user (Doppler PM\_API\_USER). Must be root@pam for raw USB host passthrough. | `string` | n/a | yes |
| <a name="input_root_password"></a> [root\_password](#input\_root\_password) | Root password set on new LXCs (Doppler ROOT\_PASSWORD). | `string` | n/a | yes |
| <a name="input_ssh_public_key"></a> [ssh\_public\_key](#input\_ssh\_public\_key) | Admin SSH public key installed in LXCs (Doppler SSH\_PUBLIC\_KEY). | `string` | n/a | yes |

## Outputs

No outputs.
<!-- END_TF_DOCS -->
