# Architecture Deep Dive

## System Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         WHATSAPP USERS                             │
└────────────────────────┬────────────────────────────────────────────┘
                         │ WebSocket (Baileys)
                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                   WHATSAPP BRIDGE (Node.js)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐  │
│  │ Baileys      │  │ Message      │  │ Express HTTP             │  │
│  │ Client       │  │ Processor    │  │ Server                   │  │
│  │              │  │              │  │ - Health check           │  │
│  │ - QR Auth    │  │ - Typing     │  │ - Admin endpoints        │  │
│  │ - Send/Recv  │  │   indicators │  │ - Approval queue         │  │
│  │ - Groups     │  │ - Split      │  │                          │  │
│  │ - Presence   │  │   long msgs  │  │                          │  │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘  │
└────────────────────────┬────────────────────────────────────────────┘
                         │ HTTP REST API
                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                   AI AGENT CORE (Python/FastAPI)                     │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    Message Pipeline                          │   │
│  │                                                              │   │
│  │  1. Receive message → Validate API key                      │   │
│  │  2. Load context from memory (ChromaDB)                     │   │
│  │  3. Build prompt with persona + context                     │   │
│  │  4. Call Ollama (local LLM) with tools                      │   │
│  │  5. Execute tool calls if needed                            │   │
│  │  6. Check for escalation triggers                           │   │
│  │  7. Determine approval requirement                          │   │
│  │  8. Save to memory                                          │   │
│  │  9. Return response                                         │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐  │
│  │ Brain        │  │ Memory       │  │ Tools                    │  │
│  │              │  │              │  │                          │  │
│  │ - Persona    │  │ - ChromaDB   │  │ - Google Calendar        │  │
│  │ - Prompts    │  │ - Vector     │  │ - Task Manager (Notion)  │  │
│  │ - LLM client│  │   search     │  │ - CRM/Contacts           │  │
│  │ - Tool use   │  │ - Context    │  │                          │  │
│  │              │  │   window     │  │                          │  │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘  │
│                                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐  │
│  │ Escalation   │  │ Scheduler    │  │ Admin                    │  │
│  │              │  │              │  │                          │  │
│  │ - VIP detect │  │ - Morning    │  │ - Mode toggle            │  │
│  │ - Urgency    │  │   briefing   │  │ - VIP management         │  │
│  │ - Telegram   │  │ - Follow-ups │  │ - Statistics             │  │
│  │ - Email      │  │ - Cleanups   │  │ - Health checks          │  │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                         │                    │
                         ▼                    ▼
┌──────────────────┐              ┌──────────────────┐
│   Ollama (LLM)   │              │   ChromaDB       │
│   Local LLM      │              │   (Vector DB)    │
│   LLaMA 3.1 8B   │              │   Conversations  │
└──────────────────┘              └──────────────────┘

┌──────────────────┐              ┌──────────────────┐
│   Redis          │              │   External APIs  │
│   - Rate limit   │              │   - Google Cal   │
│   - Cache        │              │   - Notion       │
│   - Sessions     │              │   - Telegram     │
└──────────────────┘              └──────────────────┘
```

## Data Flow

### Incoming Message Flow

```
1. WhatsApp Message
   ↓
2. Baileys receives → Extract text
   ↓
3. Bridge validates → Check group/mention
   ↓
4. HTTP POST to Agent API
   ↓
5. Agent validates API key
   ↓
6. Load conversation context from ChromaDB
   ↓
7. Build prompt: System + Context + User message
   ↓
8. Send to Ollama with tool definitions
   ↓
9. Ollama responds (may request tool use)
   ↓
10. Execute tools if needed → Get results
    ↓
11. Final response generation
    ↓
12. Check escalation rules
    ↓
13. Save conversation to ChromaDB
    ↓
14. Return to bridge
    ↓
15. Bridge sends WhatsApp reply
```

### Escalation Flow

```
Message → Check VIP status
          Check urgency patterns
          Check financial keywords
          Check [ESCALATE] flag from LLM
          ↓
     If any match → Send Telegram/Email notification
                    Mark requiresApproval=true
                    Bridge logs for CEO review
```

## Security Model

```
┌──────────────────────────────────────────────┐
│              Security Layers                  │
├──────────────────────────────────────────────┤
│ 1. API Key Authentication                    │
│    - Bridge → Agent communication            │
│    - Admin endpoints                          │
├──────────────────────────────────────────────┤
│ 2. Rate Limiting (Redis)                     │
│    - Per-sender limits                       │
│    - Global limits                           │
├──────────────────────────────────────────────┤
│ 3. Input Validation                          │
│    - Message length limits                   │
│    - Type checking                           │
├──────────────────────────────────────────────┤
│ 4. Session Management                        │
│    - Baileys local auth                      │
│    - Redis session storage                   │
├──────────────────────────────────────────────┤
│ 5. Data Privacy                              │
│    - Local LLM (no data leaves machine)      │
│    - Local vector DB                         │
│    - Encrypted volumes                       │
└──────────────────────────────────────────────┘
```

## Scaling Considerations

### Current Limitations (v1.0)
- Single WhatsApp number
- Local LLM (hardware bound)
- No message queue

### Future Enhancements
- Multiple WhatsApp numbers (multi-tenant)
- GPU acceleration for LLM
- BullMQ for message queuing
- Distributed memory (Qdrant cloud)
- Admin dashboard web UI
