variable "prefix" {
  description = "Name prefix for Azure resources"
  type        = string
  default     = "pulse"
}

variable "resource_group_name" {
  description = "Azure resource group name"
  type        = string
  default     = "pulse-rg"
}

variable "location" {
  description = "Azure region"
  type        = string
  default     = "eastus"
}

variable "acr_name" {
  description = "Globally unique ACR name (alphanumeric only)"
  type        = string
}

variable "node_count" {
  description = "AKS system node count"
  type        = number
  default     = 2
}

variable "node_vm_size" {
  description = "AKS node VM size"
  type        = string
  default     = "Standard_D2s_v7"
}

variable "tags" {
  description = "Tags applied to resources"
  type        = map(string)
  default = {
    project = "pulse"
    managed = "terraform"
  }
}
