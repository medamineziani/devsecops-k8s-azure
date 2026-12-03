variable "subscription_id" {
  description = "Azure subscription ID (passed at plan/apply time, never committed)."
  type        = string
}

variable "location" {
  description = "Azure region."
  type        = string
  default     = "francecentral"
}

variable "environment" {
  description = "Environment name, used in resource names and cost tags."
  type        = string
  default     = "dev"
}

variable "authorized_ip_ranges" {
  description = "CIDR ranges allowed to reach the AKS API server and the Key Vault (e.g. your public IP /32)."
  type        = list(string)

  validation {
    condition     = length(var.authorized_ip_ranges) > 0
    error_message = "Set at least one authorized CIDR: the API server must not be open to the Internet."
  }
}

variable "node_vm_size" {
  description = "VM size of the system node pool (small burstable size to keep costs low)."
  type        = string
  default     = "Standard_B2s"
}

variable "node_min_count" {
  description = "Minimum number of nodes (cluster autoscaler)."
  type        = number
  default     = 1
}

variable "node_max_count" {
  description = "Maximum number of nodes (cluster autoscaler), caps the cost."
  type        = number
  default     = 3
}

variable "cost_center" {
  description = "Cost center tag, used to follow Azure costs per project (FinOps)."
  type        = string
  default     = "devsecops-lab"
}
