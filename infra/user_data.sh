#!/bin/bash
set -euo pipefail
exec > >(tee /var/log/user-data.log) 2>&1

echo "[INFO] Instalando Docker e Git no Amazon Linux 2023..."
dnf install -y docker git

systemctl enable --now docker
usermod -aG docker ec2-user || true

if ! docker compose version >/dev/null 2>&1; then
  mkdir -p /usr/local/lib/docker/cli-plugins
  curl -fsSL "https://github.com/docker/compose/releases/download/v2.30.3/docker-compose-linux-x86_64" \
    -o /usr/local/lib/docker/cli-plugins/docker-compose
  chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
fi

rm -rf /opt/app
git clone --depth 1 "${repo_url}" /opt/app

cd /opt/app/observability

cat <<ENVEOF > .env
APP_ENV=aws-free-tier
APP_VERSION=1.0.0
LOG_LEVEL=INFO
GF_SECURITY_ADMIN_USER=admin
GF_SECURITY_ADMIN_PASSWORD=${grafana_password}
ENVEOF

chmod 600 .env
docker compose up -d --build

echo "[INFO] Stack de observabilidade iniciada com sucesso."
