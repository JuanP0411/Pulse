output "resource_group_name" {
  value = azurerm_resource_group.pulse.name
}

output "aks_cluster_name" {
  value = azurerm_kubernetes_cluster.pulse.name
}

output "acr_login_server" {
  value = azurerm_container_registry.pulse.login_server
}

output "acr_name" {
  value = azurerm_container_registry.pulse.name
}

output "get_credentials_command" {
  value = "az aks get-credentials --resource-group ${azurerm_resource_group.pulse.name} --name ${azurerm_kubernetes_cluster.pulse.name} --overwrite-existing"
}

output "kube_config_raw" {
  value     = azurerm_kubernetes_cluster.pulse.kube_config_raw
  sensitive = true
}
