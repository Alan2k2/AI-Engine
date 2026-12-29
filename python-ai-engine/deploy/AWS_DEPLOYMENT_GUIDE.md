# Hosting the Python Workforce AI Engine on AWS (IP-Only — No Domain Needed)

You do **not** need a domain name. You can host directly on the **default AWS EC2 Public IPv4 address** on port `80` (standard `http://<EC2-IP>`).

---

## Step 1: Launch an AWS EC2 Instance
1. Go to **AWS Console → EC2 → Launch Instance**:
   - **OS / AMI:** Ubuntu Server 24.04 LTS
   - **Instance Type:** **`t3.micro`** (Free Tier — 2 vCPU, 1 GB RAM) works out of the box because `aws-ec2-setup.sh` automatically creates a **4 GB swap file**, caps Redis at **64 MB**, and runs Uvicorn in **1-worker low-RAM mode**. *(Use `t3.medium` later if you handle heavy concurrent traffic.)*
   - **Storage:** `20–30 GB` gp3 (Free Tier includes up to 30 GB EBS)
   - **Auto-assign Public IP:** **Enable**
2. **Security Group Inbound Rules:**
   - **SSH (`22`)** → Your IP
   - **HTTP (`80`)** → `0.0.0.0/0` (or restrict to your Laravel server IP + your admin IP)
   - *(Optional)* **Custom TCP (`8000`)** → Only if you want direct access without Nginx

> **Tip (Free Static IP):** In EC2 → **Elastic IPs → Allocate Elastic IP → Associate** it with your EC2 instance. This is free while attached to a running instance and guarantees your AWS IP never changes if you reboot/stop the server.

---

## Step 2: Clone from GitHub on AWS EC2 & Run the One-Command Setup
SSH into your EC2 instance, clone your GitHub repository, and run the IP-only setup script (installs Docker, Redis, AI Engine, and Nginx on Port 80):
```bash
ssh -i "C:\path\to\your-key.pem" ubuntu@<YOUR-EC2-IP>
sudo apt-get update && sudo apt-get install -y git
git clone https://github.com/Alan2k2/AI-Engine.git
cd AI-Engine/python-ai-engine
chmod +x deploy/aws-ec2-setup.sh
./deploy/aws-ec2-setup.sh
```

### Updating Later from GitHub (1-Line Redeploy)
```bash
cd ~/AI-Engine && git pull && cd python-ai-engine && sudo docker compose -f docker-compose.aws.yml up -d --build
```

Once finished, open directly in your browser using your AWS IP:
- **Admin Dashboard:** `http://<YOUR-EC2-IP>/`
- **Swagger API Docs:** `http://<YOUR-EC2-IP>/docs`
- **Health Endpoint:** `http://<YOUR-EC2-IP>/api/v1/health`

---

## Step 3: Connect Your Laravel + MySQL System Using the AWS IP

1. Open `http://<YOUR-EC2-IP>/` → click the **`Laravel & Secrets`** tab:
   - Set **Laravel System Base URL** (e.g. `http://<YOUR-LARAVEL-IP>` or your Laravel URL)
   - Set **Return AI → Laravel Callback URL** (e.g. `http://<YOUR-LARAVEL-IP>/api/webhooks/ai-report`)
   - Click **Generate** to create strong `LARAVEL_API_KEY` and `LARAVEL_CALLBACK_SECRET`
   - Click **Save & Apply Live (`.env`)**
2. Copy the generated block into your **Laravel `.env`**:
   ```env
   AI_ENGINE_URL=http://<YOUR-EC2-IP>
   AI_ENGINE_API_KEY=<your-generated-api-key>
   AI_ENGINE_CALLBACK_SECRET=<your-generated-hmac-secret>
   ```
3. Copy these files into your Laravel project:
   - `laravel-integration/AIEngineService.php` → `app/Services/AIEngineService.php`
   - `laravel-integration/AIWebhookController.php` → `app/Http/Controllers/AIWebhookController.php`
   - Add the webhook routes from `laravel-integration/routes_api_snippet.php` to `routes/api.php`
4. Click **Test AI → Laravel Return API** in the Admin UI to verify live bidirectional communication!

---

## Useful EC2 Management Commands
```bash
# View live logs
sudo docker compose -f docker-compose.aws.yml logs -f ai-engine

# Restart AI Engine
sudo docker compose -f docker-compose.aws.yml restart ai-engine

# Stop everything
sudo docker compose -f docker-compose.aws.yml down
```
