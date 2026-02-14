# ============================================================================
# Terraform Variables - Santander Data Pipeline
# ============================================================================

# ============================================================================
# General Configuration
# ============================================================================

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be dev, staging, or prod."
  }
}

variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

# ============================================================================
# Networking
# ============================================================================

variable "vpc_cidr" {
  description = "CIDR block for VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "enable_nat_gateway" {
  description = "Enable NAT Gateway for private subnets"
  type        = bool
  default     = true
}

# ============================================================================
# MSK Kafka Configuration
# ============================================================================

variable "kafka_version" {
  description = "Kafka version"
  type        = string
  default     = "3.5.1"
}

variable "kafka_brokers" {
  description = "Number of Kafka brokers"
  type        = number
  default     = 3
  validation {
    condition     = var.kafka_brokers >= 2 && var.kafka_brokers <= 10
    error_message = "Number of brokers must be between 2 and 10."
  }
}

variable "kafka_instance_type" {
  description = "Kafka broker instance type"
  type        = string
  default     = "kafka.m5.large"
}

variable "kafka_ebs_volume_size" {
  description = "EBS volume size per broker (GB)"
  type        = number
  default     = 100
}

# ============================================================================
# RDS PostgreSQL Configuration
# ============================================================================

variable "postgres_version" {
  description = "PostgreSQL engine version"
  type        = string
  default     = "15.4"
}

variable "postgres_instance_class" {
  description = "RDS instance class"
  type        = string
  default     = "db.t3.medium"
}

variable "postgres_allocated_storage" {
  description = "Allocated storage in GB"
  type        = number
  default     = 100
}

variable "postgres_multi_az" {
  description = "Enable Multi-AZ deployment"
  type        = bool
  default     = true
}

variable "postgres_database_name" {
  description = "Database name"
  type        = string
  default     = "santander_data"
}

variable "postgres_master_username" {
  description = "Master username"
  type        = string
  default     = "admin"
  sensitive   = true
}

variable "postgres_master_password" {
  description = "Master password"
  type        = string
  sensitive   = true
}

variable "postgres_backup_retention" {
  description = "Backup retention period in days"
  type        = number
  default     = 7
}

# ============================================================================
# Monitoring
# ============================================================================

variable "alarm_email" {
  description = "Email for CloudWatch alarms"
  type        = string
  default     = "eng-data@santander.com.br"
}

# ============================================================================
# Cost Optimization
# ============================================================================

variable "enable_auto_shutdown" {
  description = "Enable automatic shutdown for non-prod environments"
  type        = bool
  default     = false
}

variable "auto_shutdown_time" {
  description = "Time to auto-shutdown (HH:MM format)"
  type        = string
  default     = "19:00"
}
