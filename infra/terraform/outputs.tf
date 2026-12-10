output "resource_group_name" {
  description = "Resource group holding every demo resource."
  value       = azurerm_resource_group.this.name
}

output "public_ip" {
  description = "Public IP of the app VM."
  value       = azurerm_public_ip.vm.ip_address
}

output "admin_username" {
  description = "SSH user for Ansible."
  value       = var.admin_username
}

output "api_url" {
  description = "Health endpoint of the deployed API."
  value       = "http://${azurerm_public_ip.vm.ip_address}:8000/health"
}

output "mcp_url" {
  description = "MCP server endpoint (streamable HTTP)."
  value       = "http://${azurerm_public_ip.vm.ip_address}:8001/mcp"
}

output "ssh_command" {
  description = "Convenience SSH command."
  value       = "ssh ${var.admin_username}@${azurerm_public_ip.vm.ip_address}"
}
