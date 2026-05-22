# Setup Guide - WhatsApp CEO AI Agent

## Prerequisites

- **Docker & Docker Compose** - [Install Guide](https://docs.docker.com/get-docker/)
- **Routeway API Key** - Obtain from your Routeway dashboard

---

## Quick Start (Docker)

### 1. Clone and Configure

```bash
cd whatsapp-ceo-agent
cp .env.example .env

# Edit .env with your preferences
nano .env
```

**Minimum required changes in `.env`:**

```env
LLM_PROVIDER=routeway
ROUTEWAY_API_KEY=your-routeway-api-key
ROUTEWAY_MODEL=your-routeway-model
ROUTEWAY_BASE_URL=https://api.routeway.ai/v1
AGENT_API_KEY=your-secure-random-key-here
CEO_NAME="Your Name"
COMPANY_NAME="Your Company"
```

### 2. Start the Stack

```bash
# Build and start all services
docker compose up -d

# View logs
docker compose logs -f whatsapp-bridge

# Check health
docker compose ps
```

### 3. Connect WhatsApp

```bash
# Watch for QR code
docker compose logs -f whatsapp-bridge
```

Scan the QR code with your WhatsApp:
1. Open WhatsApp on your phone
2. Go to Settings > Linked Devices
3. Tap "Link a Device"
4. Scan the QR code in the terminal

### 4. Test It!

Send a message to your WhatsApp number. The AI will respond based on the persona.

---

## Running Locally (Development)

### WhatsApp Bridge (Node.js)

```bash
cd bridge
npm install
npm run build

# Set environment variables
export AGENT_API_URL=http://localhost:8000
export AGENT_API_KEY=your-key

# Start
npm start
```

### AI Agent (Python)

```bash
cd agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export LLM_PROVIDER=routeway
export ROUTEWAY_API_KEY=your-key
export ROUTEWAY_MODEL=your-model
export ROUTEWAY_BASE_URL=https://api.routeway.ai/v1
export AGENT_API_KEY=your-key

# Start
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

---

## Configuration Guide

### Agent Modes

**Shadow Mode (Default):**
- AI drafts responses but doesn't send them
- Logs responses for review
- Safe for testing

**Autonomous Mode:**
- AI sends responses directly
- Enable only after testing
- Toggle via API:

```bash
curl -X POST http://localhost:8000/admin/mode \
  -H "Content-Type: application/json" \
  -d '{"enabled": true}'
```

### Routeway Model Options

Set your selected Routeway model in `.env`:
```env
ROUTEWAY_MODEL=your-routeway-model
```

### VIP Management

Add VIP contacts who always get escalated:

```bash
# Add VIP
curl -X POST http://localhost:8000/admin/vip \
  -H "Content-Type: application/json" \
  -d '{"phone": "+1234567890", "name": "John Investor"}'

# List VIPs
curl http://localhost:8000/admin/vip

# Remove VIP
curl -X DELETE http://localhost:8000/admin/vip/+1234567890
```

### Escalation Notifications

**Telegram Setup:**
1. Create a bot via [@BotFather](https://t.me/botfather)
2. Get your chat ID via [@userinfobot](https://t.me/userinfobot)
3. Update `.env`:

```env
ESCALATION_TELEGRAM_BOT_TOKEN=your-bot-token
ESCALATION_TELEGRAM_CHAT_ID=your-chat-id
```

---

## Google Calendar Integration

1. Create a Google Cloud Project
2. Enable Google Calendar API
3. Create a Service Account
4. Download JSON key
5. Update `.env`:

```env
GOOGLE_CALENDAR_ENABLED=true
GOOGLE_SERVICE_ACCOUNT_JSON_PATH=./credentials/google.json
```

Share your calendar with the service account email.

---

## Monitoring (Optional)

Start with monitoring profile:

```bash
docker compose --profile monitoring up -d
```

Access:
- **Prometheus:** http://localhost:9090
- **Grafana:** http://localhost:3001 (admin/admin)

---

## Troubleshooting

### QR Code Not Showing

```bash
# Delete session and restart
rm -rf session/
docker compose restart whatsapp-bridge
```

### Routeway API Errors

```bash
# Check agent logs
docker compose logs agent
```

### "Unauthorized" from Routeway

- Ensure `ROUTEWAY_API_KEY` is correct and active
- Ensure `ROUTEWAY_MODEL` exists for your account
- Confirm `ROUTEWAY_BASE_URL` is `https://api.routeway.ai/v1`

### Agent Not Responding

```bash
# Check logs
docker compose logs agent
docker compose logs whatsapp-bridge

# Test agent health
curl http://localhost:8000/health

# Test bridge health
curl http://localhost:4000/health
```

---

## Production Deployment

### Environment Variables for Production

```env
AGENT_MODE=autonomous  # Only after testing
AGENT_API_KEY=<strong-random-key>
LLM_PROVIDER=routeway
ROUTEWAY_API_KEY=<your-key>
ROUTEWAY_MODEL=<model-name>
HEALTH_CHECK_SECRET=<secret>
```

### SSL/TLS

Use a reverse proxy (nginx, traefik) for SSL termination.

### Backup

```bash
# Backup data volumes
docker compose run --rm agent tar czf /tmp/agent-backup.tar.gz /data
docker compose cp agent:/tmp/agent-backup.tar.gz ./backups/
```

### Update

```bash
docker compose pull
docker compose up -d
```

---

## API Reference

### Health Check
```bash
GET /health
```

### Agent Mode
```bash
GET /admin/mode
POST /admin/mode {"enabled": true}
```

### VIP Management
```bash
GET /admin/vip
POST /admin/vip {"phone": "...", "name": "..."}
DELETE /admin/vip/{phone}
```

### Statistics
```bash
GET /admin/stats
```

---

## Routeway API Cost

Pricing depends on your Routeway account and selected model.

---

## Next Steps

1. **Customize the persona** - Edit `agent/app/brain/persona.py` with your writing style
2. **Add real tool integrations** - Implement Google Calendar, Notion APIs
3. **Set up monitoring** - Enable Prometheus + Grafana for observability
4. **Test extensively** - Use shadow mode for at least 1-2 weeks before autonomous
