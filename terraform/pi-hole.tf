resource "proxmox_virtual_environment_container" "pi_hole" {
  node_name    = "tika"
  vm_id        = 102
  started      = false # off for a trial since 2026-12-29, before removal (TLE-7)
  unprivileged = true

  features {
    nesting = true
  }

  disk {
    datastore_id = "vm_data"
    size         = 8
  }

  initialization {
    hostname = "pi-hole"

    dns {
      domain  = "tlesh.xyz"
      servers = ["1.1.1.1"]
    }

    ip_config {
      ipv4 {
        address = "192.168.233.3/24"
        gateway = "192.168.233.1"
      }
    }

    user_account {
      keys = [var.ssh_public_key]
      # initialization[0].user_account is in ignore_changes — only applied at initial creation.
      password = var.root_password
    }
  }

  cpu {
    architecture = "amd64"
    cores        = 2
    units        = 1024
  }

  memory {
    dedicated = 2048
    swap      = 512
  }

  network_interface {
    bridge      = "vmbr0"
    enabled     = true
    firewall    = true
    mac_address = "BC:24:11:F4:5D:EC"
    name        = "eth0"
  }

  operating_system {
    template_file_id = proxmox_download_file.ubuntu_26_04_lxc_template.id
    type             = "ubuntu"
  }

  lifecycle {
    ignore_changes = [
      node_name,
      operating_system[0].template_file_id,
      initialization[0].user_account,
      disk,
    ]
  }

  tags = ["terraform"]
}

# HA group and resource removed — proxmox_virtual_environment_hagroup is not supported
# in Proxmox VE versions where HA groups have been migrated to rules.
# Ansible enrolls it instead: proxmox_ha_guests in group_vars/proxmox.yml, roles/proxmox/tasks/ha.yml.
