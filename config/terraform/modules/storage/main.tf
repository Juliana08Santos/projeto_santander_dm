# ============================================================================
# S3 Storage Module - Data Lake (Bronze/Silver/Gold)
# ============================================================================

# Bronze Bucket (Raw Data)
resource "aws_s3_bucket" "bronze" {
  bucket = "${var.name_prefix}-bronze-${var.environment}"
  
  tags = merge(
    var.tags,
    {
      Name  = "${var.name_prefix}-bronze"
      Layer = "Bronze"
      DataType = "Raw"
    }
  )
}

resource "aws_s3_bucket_versioning" "bronze" {
  bucket = aws_s3_bucket.bronze.id
  
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "bronze" {
  bucket = aws_s3_bucket.bronze.id
  
  rule {
    id     = "bronze-lifecycle"
    status = "Enabled"
    
    transition {
      days          = var.bronze_lifecycle_days
      storage_class = "GLACIER"
    }
    
    expiration {
      days = var.bronze_lifecycle_days + 365
    }
  }
}

# Silver Bucket (Cleaned Data)
resource "aws_s3_bucket" "silver" {
  bucket = "${var.name_prefix}-silver-${var.environment}"
  
  tags = merge(
    var.tags,
    {
      Name  = "${var.name_prefix}-silver"
      Layer = "Silver"
      DataType = "Cleaned"
    }
  )
}

resource "aws_s3_bucket_versioning" "silver" {
  bucket = aws_s3_bucket.silver.id
  
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "silver" {
  bucket = aws_s3_bucket.silver.id
  
  rule {
    id     = "silver-lifecycle"
    status = "Enabled"
    
    transition {
      days          = var.silver_lifecycle_days
      storage_class = "INTELLIGENT_TIERING"
    }
  }
}

# Gold Bucket (Aggregated Data)
resource "aws_s3_bucket" "gold" {
  bucket = "${var.name_prefix}-gold-${var.environment}"
  
  tags = merge(
    var.tags,
    {
      Name  = "${var.name_prefix}-gold"
      Layer = "Gold"
      DataType = "Aggregated"
    }
  )
}

resource "aws_s3_bucket_versioning" "gold" {
  bucket = aws_s3_bucket.gold.id
  
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "gold" {
  bucket = aws_s3_bucket.gold.id
  
  rule {
    id     = "gold-lifecycle"
    status = "Enabled"
    
    transition {
      days          = var.gold_lifecycle_days
      storage_class = "STANDARD_IA"
    }
  }
}

# Outputs
output "bronze_bucket" {
  value = aws_s3_bucket.bronze.id
}

output "silver_bucket" {
  value = aws_s3_bucket.silver.id
}

output "gold_bucket" {
  value = aws_s3_bucket.gold.id
}
