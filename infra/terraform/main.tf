terraform {
  required_version = ">= 1.5.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.14"
    }
  }
}

provider "azurerm" {
  features {
    resource_group {
      prevent_deletion_if_contains_resources = false
    }
  }
}

resource "azurerm_resource_group" "pulse" {
  name     = var.resource_group_name
  location = var.location
  tags     = var.tags
}

resource "azurerm_virtual_network" "pulse" {
  name                = "${var.prefix}-vnet"
  location            = azurerm_resource_group.pulse.location
  resource_group_name = azurerm_resource_group.pulse.name
  address_space       = ["10.40.0.0/16"]
  tags                = var.tags
}

resource "azurerm_subnet" "aks" {
  name                 = "${var.prefix}-aks-subnet"
  resource_group_name  = azurerm_resource_group.pulse.name
  virtual_network_name = azurerm_virtual_network.pulse.name
  address_prefixes     = ["10.40.0.0/22"]
}

resource "azurerm_container_registry" "pulse" {
  name                = var.acr_name
  resource_group_name = azurerm_resource_group.pulse.name
  location            = azurerm_resource_group.pulse.location
  sku                 = "Basic"
  admin_enabled       = false
  tags                = var.tags
}

resource "azurerm_kubernetes_cluster" "pulse" {
  name                = "${var.prefix}-aks"
  location            = azurerm_resource_group.pulse.location
  resource_group_name = azurerm_resource_group.pulse.name
  dns_prefix          = "${var.prefix}-aks"
  oidc_issuer_enabled = true

  default_node_pool {
    name           = "system"
    node_count     = var.node_count
    vm_size        = var.node_vm_size
    vnet_subnet_id = azurerm_subnet.aks.id
    type           = "VirtualMachineScaleSets"
  }

  identity {
    type = "SystemAssigned"
  }

  network_profile {
    network_plugin    = "azure"
    load_balancer_sku = "standard"
    service_cidr      = "10.41.0.0/16"
    dns_service_ip    = "10.41.0.10"
  }

  tags = var.tags
}

resource "azurerm_role_assignment" "aks_acr_pull" {
  principal_id                     = azurerm_kubernetes_cluster.pulse.kubelet_identity[0].object_id
  role_definition_name             = "AcrPull"
  scope                            = azurerm_container_registry.pulse.id
  skip_service_principal_aad_check = true
}
