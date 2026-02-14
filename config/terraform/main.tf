# ============================================================================
# Terraform Main Configuration - Santander Data Pipeline (AWS)
# ============================================================================
#
# Purpose: Infrastructure as Code for complete data platform deployment
# Cloud Provider: AWS
# Services: MSK (Kafka), RDS (PostgreSQL), S3, EKS, CloudWatch
#
# Features:
# - VPC with public/private subnets
# - MSK cluster (3 brokers)
# - RDS PostgreSQL (Multi-AZ)
# - S3 buckets (data lake: bronze/silver/gold)
# - EKS cluster (pipeline workers)
# - CloudWatch logging/monitoring
# - Security groups and IAM roles
#
# Usage:
#   terraform init
#   terraform plan -var-file=environments/dev.tfvars
#   terraform apply -var-file=environments/dev.tfvars
#
# ============================================================================

terraform {
  required_version = ">= 1.0"
  
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  
  # Remote state configuration (recommended for team collaboration)
  backend "s3" {
    bucket         = "santander-terraform-state"
    key            = "data-pipeline/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "terraform-state-lock"
  }
}

provider "aws" {
  region = var.aws_region
  
  default_tags {
    tags = {
      Project     = "Santander Data Pipeline"
      Environment = var.environment
      ManagedBy   = "Terraform"
      Owner       = "Data Engineering Team"
      CostCenter  = "Analytics"
    }
  }
}

# ============================================================================
# Data Sources
# ============================================================================

data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_caller_identity" "current" {}

# ============================================================================
# Local Variables
# ============================================================================

locals {
  name_prefix = "santander-${var.environment}"
  
  azs = slice(data.aws_availability_zones.available.names, 0, 3)
  
  common_tags = {
    Project     = "Santander Data Pipeline"
    Environment = var.environment
    Terraform   = "true"
  }
}

# ============================================================================
# VPC and Networking
# ============================================================================

resource "aws_vpc" "main" {
  cidr_block           = var.vpc_cidr
  enable_dns_hostnames = true
  enable_dns_support   = true
  
  tags = merge(
    local.common_tags,
    {
      Name = "${local.name_prefix}-vpc"
    }
  )
}

# Internet Gateway
resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id
  
  tags = merge(
    local.common_tags,
    {
      Name = "${local.name_prefix}-igw"
    }
  )
}

# Public Subnets
resource "aws_subnet" "public" {
  count                   = 3
  vpc_id                  = aws_vpc.main.id
  cidr_block              = cidrsubnet(var.vpc_cidr, 8, count.index)
  availability_zone       = local.azs[count.index]
  map_public_ip_on_launch = true
  
  tags = merge(
    local.common_tags,
    {
      Name = "${local.name_prefix}-public-subnet-${count.index + 1}"
      Type = "Public"
    }
  )
}

# Private Subnets
resource "aws_subnet" "private" {
  count             = 3
  vpc_id            = aws_vpc.main.id
  cidr_block        = cidrsubnet(var.vpc_cidr, 8, count.index + 10)
  availability_zone = local.azs[count.index]
  
  tags = merge(
    local.common_tags,
    {
      Name = "${local.name_prefix}-private-subnet-${count.index + 1}"
      Type = "Private"
    }
  )
}

# NAT Gateways (for private subnets)
resource "aws_eip" "nat" {
  count  = var.enable_nat_gateway ? 1 : 0
  domain = "vpc"
  
  tags = merge(
    local.common_tags,
    {
      Name = "${local.name_prefix}-nat-eip"
    }
  )
}

resource "aws_nat_gateway" "main" {
  count         = var.enable_nat_gateway ? 1 : 0
  allocation_id = aws_eip.nat[0].id
  subnet_id     = aws_subnet.public[0].id
  
  tags = merge(
    local.common_tags,
    {
      Name = "${local.name_prefix}-nat-gw"
    }
  )
  
  depends_on = [aws_internet_gateway.main]
}

# Route Tables
resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id
  
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }
  
  tags = merge(
    local.common_tags,
    {
      Name = "${local.name_prefix}-public-rt"
    }
  )
}

resource "aws_route_table" "private" {
  vpc_id = aws_vpc.main.id
  
  dynamic "route" {
    for_each = var.enable_nat_gateway ? [1] : []
    content {
      cidr_block     = "0.0.0.0/0"
      nat_gateway_id = aws_nat_gateway.main[0].id
    }
  }
  
  tags = merge(
    local.common_tags,
    {
      Name = "${local.name_prefix}-private-rt"
    }
  )
}

# Route Table Associations
resource "aws_route_table_association" "public" {
  count          = 3
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}

resource "aws_route_table_association" "private" {
  count          = 3
  subnet_id      = aws_subnet.private[count.index].id
  route_table_id = aws_route_table.private.id
}

# ============================================================================
# Security Groups
# ============================================================================

# Kafka Security Group
resource "aws_security_group" "kafka" {
  name_ = "${local.name_prefix}-kafka-sg"
  description = "Security group for MSK Kafka cluster"
  vpc_id      = aws_vpc.main.id
  
  ingress {
    description = "Kafka plaintext"
    from_port   = 9092
    to_port     = 9092
    protocol    = "tcp"
    cidr_blocks = [var.vpc_cidr]
  }
  
  ingress {
    description = "Kafka TLS"
    from_port   = 9094
    to_port     = 9094
    protocol    = "tcp"
    cidr_blocks = [var.vpc_cidr]
  }
  
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  
  tags = merge(
    local.common_tags,
    {
      Name = "${local.name_prefix}-kafka-sg"
    }
  )
}

# RDS Security Group
resource "aws_security_group" "rds" {
  name        = "${local.name_prefix}-rds-sg"
  description = "Security group for RDS PostgreSQL"
  vpc_id      = aws_vpc.main.id
  
  ingress {
    description = "PostgreSQL"
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = [var.vpc_cidr]
  }
  
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  
  tags = merge(
    local.common_tags,
    {
      Name = "${local.name_prefix}-rds-sg"
    }
  )
}

# ============================================================================
# Modules
# ============================================================================

# MSK Kafka Cluster
module "kafka" {
  source = "./modules/kafka"
  
  name_prefix        = local.name_prefix
  vpc_id             = aws_vpc.main.id
  subnet_ids         = aws_subnet.private[*].id
  security_group_ids = [aws_security_group.kafka.id]
  
  kafka_version      = var.kafka_version
  number_of_brokers  = var.kafka_brokers
  instance_type      = var.kafka_instance_type
  ebs_volume_size    = var.kafka_ebs_volume_size
  
  tags = local.common_tags
}

# RDS PostgreSQL
module "database" {
  source = "./modules/database"
  
  name_prefix        = local.name_prefix
  vpc_id             = aws_vpc.main.id
  subnet_ids         = aws_subnet.private[*].id
  security_group_ids = [aws_security_group.rds.id]
  
  engine_version     = var.postgres_version
  instance_class     = var.postgres_instance_class
  allocated_storage  = var.postgres_allocated_storage
  multi_az           = var.postgres_multi_az
  
  database_name      = var.postgres_database_name
  master_username    = var.postgres_master_username
  master_password    = var.postgres_master_password
  
  backup_retention_period = var.postgres_backup_retention
  
  tags = local.common_tags
}

# S3 Data Lake
module "storage" {
  source = "./modules/storage"
  
  name_prefix = local.name_prefix
  environment = var.environment
  
  # Lifecycle policies
  bronze_lifecycle_days  = 90
  silver_lifecycle_days  = 180
  gold_lifecycle_days    = 365
  
  tags = local.common_tags
}

# CloudWatch Monitoring
module "monitoring" {
  source = "./modules/monitoring"
  
  name_prefix = local.name_prefix
  environment = var.environment
  
  # Alarms configuration
  kafka_cluster_id = module.kafka.cluster_id
  rds_instance_id  = module.database.instance_id
  
  alarm_email = var.alarm_email
  
  tags = local.common_tags
}

# ============================================================================
# Outputs
# ============================================================================

output "vpc_id" {
  description = "VPC ID"
  value       = aws_vpc.main.id
}

output "kafka_bootstrap_servers" {
  description = "MSK Kafka bootstrap servers"
  value       = module.kafka.bootstrap_servers
}

output "rds_endpoint" {
  description = "RDS PostgreSQL endpoint"
  value       = module.database.endpoint
  sensitive   = true
}

output "s3_bronze_bucket" {
  description = "S3 Bronze bucket name"
  value       = module.storage.bronze_bucket
}

output "s3_silver_bucket" {
  description = "S3 Silver bucket name"
  value       = module.storage.silver_bucket
}

output "s3_gold_bucket" {
  description = "S3 Gold bucket name"
  value       = module.storage.gold_bucket
}
