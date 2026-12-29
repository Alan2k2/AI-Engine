#!/usr/bin/env bash
# One-command AWS EC2 (Ubuntu 22.04 / 24.04) IP-Only Setup (NO DOMAIN REQUIRED)
# Serves the AI Engine directly on http://<EC2-PUBLIC-IP>/ (port 80) and :8000
set -euo pipefail

echo "=== [1/5] Installing Docker, Docker Compose & Nginx ==="
sudo apt-get update
sudo apt-get install -y docker.io docker-compose-v2 nginx curl
sudo systemctl enable --now docker nginx

echo "=== [2/5] Preparing .env ==="
if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env from .env.example"
fi

echo "=== [3/5] Building & Starting AI Engine + Redis ==="
sudo docker compose -f docker-compose.aws.yml up -d --build

echo "=== [4/5] Configuring Nginx for IP-Only Access (Port 80 -> 8000) ==="
sudo tee /etc/nginx/sites-available/ai-engine >/dev/null <<'EOF'
server {
    listen 80 default_server;
    listen [::]:80 default_server;
    server_name _;

    client_max_body_size 25M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 180s;
        proxy_connect_timeout 30s;
    }
}
EOF

sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -sf /etc/nginx/sites-available/ai-engine /etc/nginx/sites-enabled/ai-engine
sudo nginx -t
sudo systemctl reload nginx

echo "=== [5/5] Verifying Live Health ==="
sleep 6
curl -fsS http://127.0.0.1:8000/api/v1/health && echo ""

PUBLIC_IP=$(curl -s --max-time 3 http://169.254.169.254/latest/meta-data/public-ipv4 || echo "<YOUR-EC2-PUBLIC-IP>")
echo ""
echo "=============================================================="
echo "  AI Engine is LIVE on AWS EC2 (IP-Only, No Domain Needed)!"
echo "  Admin Dashboard : http://${PUBLIC_IP}/"
echo "  Swagger API Docs: http://${PUBLIC_IP}/docs"
echo "  Health Check    : http://${PUBLIC_IP}/api/v1/health"
echo "=============================================================="
