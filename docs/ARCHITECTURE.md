# CETWS Data Oracle - Architecture

## System Overview

The CETWS Data Oracle is built on a microservices architecture with three main components:

1. **Data Oracle API** (Flask)
2. **Neural Command Center** (Streamlit)
3. **DataGov Insight Engine** (Core)

## Technology Stack

- **Backend:** Python 3.12, Flask
- **Frontend:** Streamlit
- **Database:** Redis (caching), PostgreSQL (optional)
- **Vector Store:** ChromaDB (optional)
- **LLM:** Claude 3.5 Sonnet (via OpenRouter)
- **Blockchain:** Solana
- **Payment:** x402 protocol
- **Deployment:** Systemd services, Nginx reverse proxy

## Security Layers

See SECURITY.md for details on 15-layer policy engine.

## Scalability

The system is designed to handle:
- 1M+ queries/month
- 10K+ concurrent users
- Sub-500ms response time
- 99.9% uptime

