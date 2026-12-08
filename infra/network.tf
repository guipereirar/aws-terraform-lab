# 1. Rede virtual (VPC) para isolar o laboratorio
resource "aws_vpc" "lab" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = {
    Name = "obs-lab-vpc"
  }
}

# 2. Sub-rede publica onde a instancia EC2 vai ficar
resource "aws_subnet" "public" {
  vpc_id                  = aws_vpc.lab.id
  cidr_block              = "10.0.1.0/24"
  map_public_ip_on_launch = true

  tags = {
    Name = "obs-lab-public-subnet"
  }
}

# 3. Gateway de internet para a subnet publica ter acesso externo
resource "aws_internet_gateway" "lab" {
  vpc_id = aws_vpc.lab.id

  tags = {
    Name = "obs-lab-igw"
  }
}

# 4. Tabela de rotas enviando trafego da internet (0.0.0.0/0) para o IGW
resource "aws_route_table" "public" {
  vpc_id = aws_vpc.lab.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.lab.id
  }

  tags = {
    Name = "obs-lab-public-rt"
  }
}

resource "aws_route_table_association" "public" {
  subnet_id      = aws_subnet.public.id
  route_table_id = aws_route_table.public.id
}

# 5. Firewall (Security Group): libera App, Grafana e Prometheus apenas para o seu IP
resource "aws_security_group" "app_sg" {
  name        = "obs-lab-app-sg"
  description = "Libera portas da stack apenas para o IP autorizado"
  vpc_id      = aws_vpc.lab.id

  ingress {
    description = "API Python (/health e /metrics)"
    from_port   = 8000
    to_port     = 8000
    protocol    = "tcp"
    cidr_blocks = [var.meu_ip_cidr]
  }

  ingress {
    description = "Grafana"
    from_port   = 3000
    to_port     = 3000
    protocol    = "tcp"
    cidr_blocks = [var.meu_ip_cidr]
  }

  ingress {
    description = "Prometheus"
    from_port   = 9090
    to_port     = 9090
    protocol    = "tcp"
    cidr_blocks = [var.meu_ip_cidr]
  }

  # Saida liberada para a EC2 baixar Docker e clonar o repositorio do GitHub
  egress {
    description = "Trafego de saida"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "obs-lab-app-sg"
  }
}
