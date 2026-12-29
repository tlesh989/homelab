# arr is moving from the container (106) to a VM (127), TLE-41. They share arr's addresses,
# so only one may run: true starts the VM and stops the container.
#
# Going back (false) restores only the old container, as it was on 2026-12-27:
# - Shut the VM down first and keep its disk. Newer downloads, torrents and app settings are only there;
#   copy back what you need.
# - Don't deploy arr while the container runs: Ansible now treats arr as a VM. That includes dalamar's weekly
#   homelab-deploy cron job, so pause it.
locals {
  arr_on_vm = true
}

resource "proxmox_virtual_environment_container" "arr" {
  node_name    = "bupu"
  vm_id        = 106
  unprivileged = false

  started       = !local.arr_on_vm
  start_on_boot = !local.arr_on_vm

  features {
    nesting = true
  }

  cpu {
    architecture = "amd64"
    cores        = 2
    units        = 1024
  }

  disk {
    datastore_id = "vm_data"
    size         = 200
  }

  initialization {
    hostname = "arr"

    dns {
      domain = "tlesh.xyz"
      servers = [
        "192.168.233.1",
        "1.1.1.1",
      ]
    }

    ip_config {
      ipv4 {
        address = "192.168.233.24/24"
        gateway = "192.168.233.1"
      }
    }

    ip_config {
      ipv4 {
        address = "192.168.220.24/24"
      }
    }

    user_account {
      keys     = [var.ssh_public_key]
      password = var.root_password
    }
  }

  memory {
    dedicated = 6144
    swap      = 0
  }

  network_interface {
    bridge      = "vmbr0"
    enabled     = true
    firewall    = true
    mac_address = "BC:24:11:C3:7D:55"
    name        = "eth0"
  }

  network_interface {
    bridge      = "vmbr1"
    enabled     = true
    firewall    = false
    mac_address = "BC:24:11:C3:7D:56"
    name        = "eth1"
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
    ]
  }

  tags = [
    "terraform",
  ]
}

resource "proxmox_virtual_environment_vm" "arr" {
  name        = "arr"
  description = "arr media stack — managed by Terraform"
  tags        = ["terraform", "ubuntu", "docker"]

  node_name = "bupu"
  vm_id     = 127

  started = local.arr_on_vm
  on_boot = local.arr_on_vm

  agent {
    enabled = true
    timeout = "2m" # the first boot has no agent until Ansible installs it
  }

  stop_on_destroy = true

  cpu {
    cores = 2
    type  = "x86-64-v2-AES"
  }

  memory {
    dedicated = 6144
    floating  = 4096
  }

  disk {
    datastore_id = "vm_data"
    file_id      = proxmox_download_file.ubuntu_26_04_cloud_image.id
    interface    = "virtio0"
    iothread     = true
    discard      = "on"
    size         = 200
  }

  initialization {
    datastore_id = "vm_data"

    dns {
      domain  = "tlesh.xyz"
      servers = ["192.168.233.1", "1.1.1.1"]
    }

    ip_config {
      ipv4 {
        address = "192.168.233.24/24"
        gateway = "192.168.233.1"
      }
    }

    ip_config {
      ipv4 {
        address = "192.168.220.24/24"
      }
    }

    user_account {
      keys     = [var.ansible_ssh_public_key]
      password = var.root_password
      username = "root"
    }
  }

  # The container's MAC addresses, so the network still knows it as arr.
  network_device {
    bridge      = "vmbr0"
    firewall    = true
    mac_address = "BC:24:11:C3:7D:55"
  }

  network_device {
    bridge      = "vmbr1"
    firewall    = false
    mac_address = "BC:24:11:C3:7D:56"
  }

  operating_system {
    type = "l26"
  }

  serial_device {}

  # Stop the container before the VM starts: they share an address.
  depends_on = [proxmox_virtual_environment_container.arr]

  lifecycle {
    ignore_changes = [
      node_name,
      disk[0].file_id,
      initialization[0].user_account,
    ]
  }
}
