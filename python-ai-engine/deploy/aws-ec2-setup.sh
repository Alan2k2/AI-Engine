#!/usr/bin/env bash
# One-command AWS EC2 (Ubuntu 22.04 / 24.04) IP-Only Setup — Optimized for t3.micro (1GB RAM Free Tier)
set -euo pipefail

echo "=== [1/6] Checking RAM & Creating 4GB Swap File (for t3.micro stability) ==="
if ! swapon --show | grep -q "/swapfile"; then
  sudo fallocate -l 4G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
  echo "4GB swap enabled successfully."
else
  echo "Swap already active."
fi

echo "=== [2/6] Installing Docker, Docker Compose & Nginx ==="
sudo apt-get update
sudo apt-get install -y docker.io docker-compose-v2 nginx curl
sudo systemctl enable --now docker nginx

echo "=== [3/6] Preparing .env ==="
if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env from .env.example"
fi

echo "=== [4/6] Building & Starting AI Engine + Redis (Low-RAM Mode) ==="
sudo docker compose -f docker-compose.aws.yml up -d --build

echo "=== [5/6] Configuring Nginx for IP-Only Access (Port 80 -> 8000) ==="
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

echo "=== [6/6] Verifying Live Health ==="
sleep 10
curl -fsS http://127.0.0.1:8000/api/v1/health && echo ""

PUBLIC_IP=$(curl -s --max-time 3 http://169.254.169.254/latest/meta-data/public-ipv4 || echo "<YOUR-EC2-PUBLIC-IP>")
echo ""
echo "=============================================================="
echo "  AI Engine is LIVE on AWS EC2 t3.micro (IP-Only)!"
echo "  Admin Dashboard : http://${PUBLIC_IP}/"
echo "  Swagger API Docs: http://${PUBLIC_IP}/docs"
echo "  Health Check    : http://${PUBLIC_IP}/api/v1/health"
echo "=============================================================="
