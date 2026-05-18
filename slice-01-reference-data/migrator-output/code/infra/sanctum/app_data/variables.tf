variable "project_name" {
  type        = string
  description = "Project name prefix for resource naming."
}

variable "environment" {
  type        = string
  description = "Environment suffix (e.g., dev, staging, prod)."
}
