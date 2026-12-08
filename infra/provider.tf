terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.70"
    }
  }
}

provider "aws" {
  region = var.aws_region

  # Tags padrao aplicadas automaticamente em todos os recursos criados
  default_tags {
    tags = {
      Project   = "aws-terraform-observability-stack"
      ManagedBy = "Terraform"
    }
  }
}
