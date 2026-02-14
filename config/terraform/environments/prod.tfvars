# ============================================================================
# Production Environment Variables
# ============================================================================

environment = "prod"
aws_region  = "us-east-1"

# VPC Configuration
vpc_cidr           = "10.1.0.0/16"
enable_nat_gateway = true  # Required for private subnets

# MSK Kafka Configuration
kafka_version          = "3.5.1"
kafka_brokers          = 3  # HA configuration
kafka_instance_type    = "kafka.m5.large"  # Production-grade
kafka_ebs_volume_size  = 500  # Large storage for prod

# RDS PostgreSQL Configuration
postgres_version           = "15.4"
postgres_instance_class    = "db.r6g.xlarge"  # High performance
postgres_allocated_storage = 500  # Large storage
postgres_multi_az          = true  # High availability
postgres_database_name     = "santander_prod"
postgres_master_username   = "admin"
# Note: Set postgres_master_password via secret manager
postgres_backup_retention  = 30  # 30 days retention

# Monitoring
alarm_email = "platform-oncall@santander.com.br"

# Cost Optimization
enable_auto_shutdown = false  # Never auto-shutdown prod
