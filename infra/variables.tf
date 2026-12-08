variable "aws_region" {
  description = "Regiao AWS onde o laboratorio sera criado."
  type        = string
  default     = "us-east-1"
}

variable "instance_type" {
  description = "Tamanho da EC2 (t3.micro ou t2.micro entram no AWS Free Tier)."
  type        = string
  default     = "t3.micro"
}

variable "meu_ip_cidr" {
  description = "Seu IP publico no formato SEU_IP/32 para liberar acesso apenas para voce."
  type        = string
}

variable "grafana_password" {
  description = "Senha do usuario admin no Grafana (definir no terraform.tfvars)."
  type        = string
  sensitive   = true
}

variable "repo_url" {
  description = "URL do repositorio Git que a EC2 vai clonar ao iniciar."
  type        = string
  default     = "https://github.com/guipereirar/aws-terraform-observability-stack.git"
}
