variable "project" {
  description = "Short name used as a prefix for every resource."
  type        = string
  default     = "tasksdemo"

  validation {
    condition     = can(regex("^[a-z0-9]{3,12}$", var.project))
    error_message = "project must be 3-12 lowercase letters or digits."
  }
}

variable "environment" {
  description = "Environment name, e.g. dev or prod."
  type        = string
  default     = "dev"
}

variable "location" {
  description = "Azure region."
  type        = string
  default     = "westeurope"
}

variable "vm_size" {
  description = "VM size. B1s is free-tier eligible and enough for the demo."
  type        = string
  default     = "Standard_B1s"
}

variable "admin_username" {
  description = "Linux admin user on the VM (used by Ansible)."
  type        = string
  default     = "azureuser"
}

variable "ssh_public_key" {
  description = "SSH public key content allowed to log in to the VM."
  type        = string
}

variable "ssh_allowed_cidr" {
  description = "CIDR allowed to reach SSH (port 22). Set to your own IP/32."
  type        = string
  default     = "0.0.0.0/0"
}

variable "app_ports" {
  description = "Public ports opened for the app: API (8000) and MCP server (8001)."
  type        = list(number)
  default     = [8000, 8001]
}

variable "tags" {
  description = "Extra tags merged onto every resource."
  type        = map(string)
  default     = {}
}
