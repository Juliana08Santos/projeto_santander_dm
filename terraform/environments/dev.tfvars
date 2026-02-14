# ============================================================================
# Development Environment Variables
# ============================================================================

environment = "dev"
aws_region  = "us-east-1"

# VPC Configuration
vpc_cidr           = "10.0.0.0/16"
enable_nat_gateway = false  # Cost optimization for dev

# MSK Kafka Configuration
kafka_version          = "3.5.1"
kafka_brokers          = 2  # Minimum for dev
kafka_instance_type    = "kafka.t3.small"  # Cost-optimized
kafka_ebs_volume_size  = 50  # Smaller for dev

# RDS PostgreSQL Configuration
postgres_version           = "15.4"
postgres_instance_class    = "db.t3.micro"  # Free tier eligible
postgres_allocated_storage = 20  # Minimum
postgres_multi_az          = false  # Single AZ for dev
postgres_database_name     = "santander_dev"
postgres_master_username   = "admin"
# Note: Set postgres_master_password via environment variable or secret
postgres_backup_retention  = 1  # Minimum backup retention

# Monitoring
alarm_email = "dev-team@santander.com.br"

# Cost Optimization
enable_auto_shutdown = true  # Auto-shutdown after business hours
auto_shutdown_time   = "19:00"
