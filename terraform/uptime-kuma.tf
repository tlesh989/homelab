resource "proxmox_virtual_environment_container" "uptime_kuma" {
  node_name    = "bupu"
  vm_id        = 116
  unprivileged = true

  # Replaced by Uptime Kuma on flint (TLE-150). Kept off: two Kumas send every alert twice.
  started       = false
  start_on_boot = false

  features {
    nesting = true
  }

  # Tailscale (reaches barlo at the bakery and receives its WAN heartbeat; homelab-yl5e).
  device_passthrough {
    path = "/dev/net/tun"
  }

  disk {
    datastore_id = "truenas-lvm"
    size         = 8
  }

  initialization {
    hostname = "uptime-kuma"

    dns {
      domain  = "tlesh.xyz"
      servers = ["192.168.233.1", "1.1.1.1"]
    }

    ip_config {
      ipv4 {
        address = "192.168.233.16/24"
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
    cores        = 1
    units        = 1024
  }

  memory {
    dedicated = 1536
    swap      = 256
  }

  network_interface {
    bridge      = "vmbr0"
    enabled     = true
    firewall    = true
    mac_address = "BC:24:11:A2:3F:11"
    name        = "eth0"
  }

  operating_system {
    template_file_id = proxmox_download_file.ubuntu_24_04_lxc_template.id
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
