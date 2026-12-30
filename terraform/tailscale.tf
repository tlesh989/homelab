resource "proxmox_virtual_environment_container" "tailscale" {
  node_name    = "tika"
  vm_id        = 101
  unprivileged = true

  features {
    nesting = true
  }

  device_passthrough {
    path = "/dev/net/tun"
  }

  disk {
    datastore_id = "vm_data"
    size         = 10
  }

  initialization {
    hostname = "tailscale"

    # Without this, Proxmox copies tika's resolver, which only works once Tailscale is installed.
    dns {
      domain  = "tlesh.xyz"
      servers = ["192.168.233.1", "1.1.1.1"]
    }

    ip_config {
      ipv4 {
        address = "dhcp"
      }
    }

    user_account {
      keys     = [var.ssh_public_key]
      password = var.root_password
    }
  }

  cpu {
    architecture = "amd64"
    cores        = 1
    units        = 1024
  }

  memory {
    dedicated = 2048
    swap      = 0
  }

  network_interface {
    bridge      = "vmbr0"
    enabled     = true
    firewall    = false
    mac_address = "EA:31:E7:19:05:63"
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
    ]
  }

  tags = [
    "terraform",
  ]
}
