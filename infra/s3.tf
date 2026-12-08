data "aws_caller_identity" "current" {}

# Bucket S3 privado (usa o Account ID no nome para garantir nome unico na AWS)
resource "aws_s3_bucket" "obs_bucket" {
  bucket        = "aws-obs-lab-${data.aws_caller_identity.current.account_id}"
  force_destroy = true

  tags = {
    Name = "obs-lab-bucket"
  }
}

# Bloqueia todo acesso publico ao bucket
resource "aws_s3_bucket_public_access_block" "obs_bucket" {
  bucket = aws_s3_bucket.obs_bucket.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Ativa criptografia padrao (AES256) nos arquivos armazenados no S3
resource "aws_s3_bucket_server_side_encryption_configuration" "obs_bucket" {
  bucket = aws_s3_bucket.obs_bucket.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}
