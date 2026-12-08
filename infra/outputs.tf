output "ec2_public_ip" {
  description = "IP publico da instancia EC2."
  value       = aws_instance.obs_server.public_ip
}

output "app_health_url" {
  description = "URL de healthcheck da aplicacao Python."
  value       = "http://${aws_instance.obs_server.public_ip}:8000/health"
}

output "app_metrics_url" {
  description = "URL das metricas Prometheus da aplicacao."
  value       = "http://${aws_instance.obs_server.public_ip}:8000/metrics"
}

output "prometheus_url" {
  description = "URL do Prometheus."
  value       = "http://${aws_instance.obs_server.public_ip}:9090"
}

output "grafana_url" {
  description = "URL do Grafana."
  value       = "http://${aws_instance.obs_server.public_ip}:3000"
}

output "s3_bucket_name" {
  description = "Nome do bucket S3 criado."
  value       = aws_s3_bucket.obs_bucket.id
}
