resource "proxmox_virtual_environment_vm" "arr" {
  name        = "arr"
  description = "arr media stack — managed by Terraform"
  tags        = ["terraform", "ubuntu", "docker"]

  node_name = "bupu"
  vm_id     = 127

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

  lifecycle {
    ignore_changes = [
      node_name,
      disk[0].file_id,
      initialization[0].user_account,
    ]
  }
}
