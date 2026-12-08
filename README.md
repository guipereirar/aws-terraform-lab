# AWS Terraform Lab

[![CI](https://github.com/guipereirar/aws-terraform-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/guipereirar/aws-terraform-lab/actions/workflows/ci.yml)
![Terraform](https://img.shields.io/badge/Terraform-%3E%3D1.6-7B42BC?logo=terraform&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-Free%20Tier-FF9900?logo=amazonaws&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Prometheus](https://img.shields.io/badge/Prometheus-v3.0-E6522C?logo=prometheus&logoColor=white)
![Grafana](https://img.shields.io/badge/Grafana-v11.3-F46800?logo=grafana&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)

Laboratorio pratico de Cloud, Infraestrutura como Codigo (Terraform) e Observabilidade na **AWS (Free Tier)**. O projeto provisiona uma rede privada simples (VPC), uma instancia EC2 e um bucket S3 privado usando Terraform, e sobe automaticamente via Docker Compose um servico Python instrumentado, Node Exporter, Prometheus com alertas e Grafana com dashboard ja configurado.

---

## Arquitetura do Laboratorio

```mermaid
flowchart LR
  User["Seu IP (/32)"] -->|"Portas 8000 / 3000 / 9090"| SG["Security Group (Firewall)"]

  subgraph AWS["AWS Cloud (VPC 10.0.0.0/16)"]
    IGW["Internet Gateway"] --> SG
    SG --> EC2["EC2 t3.micro (Amazon Linux 2023)"]

    subgraph Docker["Docker Compose (user_data.sh)"]
      App["App Python (:8000 /health /metrics)"]
      Node["Node Exporter (:9100)"]
      Prom["Prometheus (:9090 + Alertas)"]
      Graf["Grafana (:3000 + Dashboard)"]
      Prom -->|coleta 15s| App
      Prom -->|coleta 15s| Node
      Graf -->|PromQL| Prom
    end

    EC2 --> Docker
    EC2 -->|"IAM Role"| S3["Bucket S3 Privado (AES256)"]
  end
```

---

## Evidencias do Laboratorio (AWS)

Dashboard Grafana provisionado automaticamente na EC2 (`t3.micro`) coletando metricas reais da aplicacao Python e do host Linux:

![Dashboard Grafana rodando na AWS EC2](docs/screenshots/grafana-dashboard.png)

Targets coletados pelo Prometheus (`cloud-observability-app`, `node-exporter` e `prometheus`) todos com status `UP`:

![Targets Prometheus UP na AWS EC2](docs/screenshots/prometheus-targets.png)

---

## O que cada arquivo faz

### Infraestrutura (`infra/`)
| Arquivo | Funcao |
| --- | --- |
| `provider.tf` | Configura o provider da AWS, versao do Terraform e tags padrao |
| `variables.tf` | Define variaveis como regiao, tipo de EC2 (`t3.micro`) e seu IP (`/32`) |
| `network.tf` | Cria VPC, subnet publica, Internet Gateway, rotas e Security Group restrito |
| `s3.tf` | Cria 1 bucket S3 privado com bloqueio de acesso publico e criptografia AES256 |
| `ec2.tf` | Busca a AMI do Amazon Linux 2023, cria IAM Role (SSM + S3) e a instancia EC2 |
| `user_data.sh` | Script executado no boot da EC2 que instala Docker, clona o repo e sobe a stack |
| `outputs.tf` | Exibe no terminal as URLs prontas do App, Prometheus, Grafana e nome do bucket |

### Aplicacao, Observabilidade e CI
- **`app/main.py`:** servico HTTP leve em Python expondo `/health`, `/ready` e `/metrics` no padrao Prometheus (contadores de requisicoes, erros e uptime).
- **`observability/`:** `docker-compose.yml` com App, Node Exporter, Prometheus (`prometheus.yml` + `alerts.yml`) e Grafana com datasource e dashboard provisionados automaticamente (`cloud-observability.json`).
- **`.github/workflows/ci.yml`:** esteira simples de CI no GitHub Actions rodando `ruff`, `pytest`, `terraform fmt -check` e `terraform validate` a cada push ou pull request.
- **`tests/test_app.py`:** testes automatizados validando os endpoints HTTP e os contadores Prometheus.

---

## Pre-requisitos

### Arch Linux
```bash
sudo pacman -Syu terraform aws-cli-v2 docker docker-compose
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"
```

### Ubuntu / Debian
```bash
sudo apt-get update && sudo apt-get install -y docker.io docker-compose-v2 curl unzip
# Instale Terraform e AWS CLI v2 seguindo a documentacao oficial
```

### Windows (winget)
```powershell
winget install Hashicorp.Terraform
winget install Amazon.AWSCLI
winget install Docker.DockerDesktop
```

### macOS (Homebrew)
```bash
brew install terraform awscli
brew install --cask docker
```

---

## Como Subir na AWS (Free Tier) e Apagar ao Final

### 1. Configurar credenciais IAM
No console da AWS, crie um usuario IAM de estudo (evite usar a conta root no terminal), gere uma **Access Key** para CLI e autentique no terminal:
```bash
aws configure
aws sts get-caller-identity
```

### 2. Definir suas variaveis locais
Descubra seu IP publico atual e crie `infra/terraform.tfvars`:
```bash
cd infra
cp terraform.tfvars.example terraform.tfvars
curl -s https://checkip.amazonaws.com
```
Edite `infra/terraform.tfvars` colocando o seu IP com `/32` e uma senha para o Grafana:
```hcl
meu_ip_cidr      = "SEU_IP_AQUI/32"
grafana_password = "sua-senha-forte-aqui"
```

### 3. Provisionar com Terraform
```bash
terraform init
terraform validate
terraform plan
terraform apply
```

Aguarde cerca de 2 minutos apos o `apply` para a EC2 concluir a instalacao do Docker via `user_data.sh`. Depois abra os enderecos exibidos no terminal (`app_health_url`, `app_metrics_url`, `prometheus_url` e `grafana_url`).

### 4. Destruir o ambiente para evitar custos
Ao finalizar os testes, remova todos os recursos com um comando:
```bash
terraform destroy
```

---

## Como Testar Localmente (sem AWS)

```bash
# Testes e lint Python
python3 -m venv .venv
source .venv/bin/activate
pip install -r app/requirements-dev.txt
ruff check .
pytest -v

# Stack Docker local (App + Node Exporter + Prometheus + Grafana)
cd observability
docker compose up -d --build
```

Para encerrar a stack local:
```bash
cd observability && docker compose down -v
```
