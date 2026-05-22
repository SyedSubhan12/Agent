# WhatsApp CEO AI Agent

Production-ready AI assistant that acts as your CEO proxy on WhatsApp, using **100% free tools** (local LLM via Ollama).

## Architecture

```
┌─────────────────┐     HTTP      ┌──────────────────┐     HTTP      ┌─────────────────┐
│   WhatsApp      │ ◄──────────► │  WhatsApp Bridge │ ◄──────────► │  AI Agent Core  │
│   (Baileys)     │   WebSocket   │  (Node.js/TS)     │   REST API    │  (Python/FastAPI)│
└─────────────────┘               └──────────────────┘               └─────────────────┘
                                                                                │
                                                                                ├──► Ollama (Local LLM)
                                                                                ├──► ChromaDB (Memory)
                                                                                ├──► Redis (Cache/Queue)
                                                                                └──► Tools (Calendar, Tasks)
```

## Free Stack

| Component | Technology | Cost |
|-----------|-----------|------|
| WhatsApp Bridge | Baileys + TypeScript | Free |
| AI Backend | FastAPI + Python | Free |
| LLM | Routeway (OpenAI-compatible API) | Depends on Routeway plan |
| Memory | ChromaDB | Free, Local |
| Cache/Rate Limiting | Redis | Free |
| Job Queue | APScheduler | Free |
| Monitoring | Prometheus + Grafana | Free |

## Quick Start

```bash
# 1. Clone and setup
cd whatsapp-ceo-agent
cp .env.example .env
# Edit .env with your ROUTEWAY_API_KEY and ROUTEWAY_MODEL

# 2. Start with Docker Compose
docker compose up -d

# 3. Scan QR code
docker compose logs -f whatsapp-bridge
# Scan the QR code with your WhatsApp

# 4. Start chatting on WhatsApp!
```

## Project Structure

```
whatsapp-ceo-agent/
├── docker-compose.yml          # Full stack orchestration
├── .env.example                # Environment template
│
├── bridge/                     # WhatsApp Bridge (Node.js/TS)
│   ├── package.json
│   ├── tsconfig.json
│   ├── src/
│   │   ├── index.ts           # Entry point
│   │   ├── whatsapp.ts        # Baileys client
│   │   ├── api.ts             # HTTP client to AI agent
│   │   └── types.ts           # TypeScript types
│   └── Dockerfile
│
├── agent/                      # AI Agent Core (Python)
│   ├── requirements.txt
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py            # FastAPI entry point
│   │   ├── config.py          # Settings
│   │   ├── brain/
│   │   │   ├── __init__.py
│   │   │   ├── persona.py     # CEO persona & prompts
│   │   │   ├── llm.py         # Routeway integration
│   │   │   └── tools.py       # Tool execution
│   │   ├── memory/
│   │   │   ├── __init__.py
│   │   │   ├── vector_store.py # ChromaDB wrapper
│   │   │   └── context.py     # Context management
│   │   ├── tools/
│   │   │   ├── __init__.py
│   │   │   ├── calendar.py    # Google Calendar
│   │   │   ├── tasks.py       # Task management
│   │   │   └── contacts.py    # CRM lookup
│   │   ├── escalation/
│   │   │   ├── __init__.py
│   │   │   ├── detector.py    # Escalation logic
│   │   │   └── notifier.py    # Alert system
│   │   └── scheduler/
│   │       ├── __init__.py
│   │       ├── jobs.py        # Scheduled tasks
│   │       └── briefing.py    # Morning briefing
│   └── Dockerfile
│
├── monitoring/                 # Observability
│   ├── prometheus.yml
│   └── grafana/
│       └── dashboards/
│
└── tests/                      # Test suite
    ├── test_brain.py
    ├── test_memory.py
    └── test_tools.py
```

## Configuration

See `.env.example` for all available settings.

## Shadow Mode

By default, the agent runs in **shadow mode** — it drafts replies but sends them to you for approval first. Toggle to autonomous mode:

```bash
# Enable autonomous mode
curl -X POST http://localhost:8000/admin/autonomous -H "Content-Type: application/json" -d '{"enabled": true}'
```

## VIP Management

Add VIPs who always get escalated:

```bash
curl -X POST http://localhost:8000/admin/vip -H "Content-Type: application/json" -d '{"phone": "+1234567890", "name": "John Investor"}'
```

## License

MIT
