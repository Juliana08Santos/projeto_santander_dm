# ============================================================================
# Terraform Outputs - Santander Data Pipeline
# ============================================================================

# ============================================================================
# VPC Outputs
# ============================================================================

output "vpc_id" {
  description = "VPC ID"
  value       = aws_vpc.main.id
}

output "public_subnet_ids" {
  description = "List of public subnet IDs"
  value       = aws_subnet.public[*].id
}

output "private_subnet_ids" {
  description = "List of private subnet IDs"
  value       = aws_subnet.private[*].id
}

# ============================================================================
# Kafka Outputs
# ============================================================================

output "kafka_cluster_arn" {
  description = "MSK Kafka cluster ARN"
  value       = module.kafka.cluster_arn
}

output "kafka_bootstrap_servers" {
  description = "Kafka bootstrap servers (comma-separated)"
  value       = module.kafka.bootstrap_servers
}

output "kafka_zookeeper_connect_string" {
  description = "Zookeeper connection string"
  value       = module.kafka.zookeeper_connect_string
}

# ============================================================================
# Database Outputs
# ============================================================================

output "rds_endpoint" {
  description = "RDS PostgreSQL endpoint"
  value       = module.database.endpoint
  sensitive   = true
}

output "rds_instance_id" {
  description = "RDS instance ID"
  value       = module.database.instance_id
}

output "rds_database_name" {
  description = "RDS database name"
  value       = module.database.database_name
}

# ============================================================================
# S3 Storage Outputs
# ============================================================================

output "s3_bronze_bucket" {
  description = "S3 Bronze bucket name (raw data)"
  value       = module.storage.bronze_bucket
}

output "s3_silver_bucket" {
  description = "S3 Silver bucket name (cleaned data)"
  value       = module.storage.silver_bucket
}

output "s3_gold_bucket" {
  description = "S3 Gold bucket name (aggregated data)"
  value       = module.storage.gold_bucket
}

# ============================================================================
# Monitoring Outputs
# ============================================================================

output "cloudwatch_log_group" {
  description = "CloudWatch log group name"
  value       = module.monitoring.log_group_name
}

output "sns_alarm_topic_arn" {
  description = "SNS topic ARN for alarms"
  value       = module.monitoring.alarm_topic_arn
}

# ============================================================================
# Cost Estimation
# ============================================================================

output "estimated_monthly_cost" {
  description = "Estimated monthly cost (USD)"
  value       = <<-EOT
    MSK Kafka (3 x kafka.m5.large): ~$600/month
    RDS PostgreSQL (db.t3.medium, Multi-AZ): ~$120/month
    S3 Storage (assuming 500GB): ~$12/month
    Data Transfer: ~$50/month
    ---
    TOTAL: ~$782/month
  EOT
}

# ============================================================================
# Connection Strings (for application configuration)
# ============================================================================

output "connection_string_kafka" {
  description = "Kafka connection string for application"
  value       = module.kafka.bootstrap_servers
}

output "connection_string_postgres" {
  description = "PostgreSQL connection string (without password)"
  value       = "postgresql://${var.postgres_master_username}@${module.database.endpoint}/${var.postgres_database_name}"
  sensitive   = true
}

output "s3_paths" {
  description = "S3 paths for data lake layers"
  value = {
    bronze = "s3://${module.storage.bronze_bucket}/"
    silver = "s3://${module.storage.silver_bucket}/"
    gold   = "s3://${module.storage.gold_bucket}/"
  }
}
