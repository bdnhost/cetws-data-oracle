# 🇮🇱 CETWS Data Oracle

> The First AI-Accessible Israeli Government Data Infrastructure

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![API Status](https://img.shields.io/badge/API-Live-success)](https://api.legalnexus.top)
[![Dashboard](https://img.shields.io/badge/Dashboard-Live-success)](https://dashboard.legalnexus.top)

**CETWS Data Oracle** provides AI agents with instant, verified access to 200,000+ Israeli government datasets through a simple pay-per-query API.

🔗 **Live Demo:** [oracle.legalnexus.top](https://oracle.legalnexus.top)
📊 **Dashboard:** [dashboard.legalnexus.top](https://dashboard.legalnexus.top)
🔧 **API:** [api.legalnexus.top](https://api.legalnexus.top)

---

## 🎯 Why CETWS Data Oracle?

Government data is perfect for AI agents:
- **Authoritative**: Official, legally binding data
- **Comprehensive**: Decades of records, millions of data points
- **Updated**: Regular government updates
- **Free**: Taxpayer-funded, public data

But there's a problem: **government portals are built for humans, not agents**.

CETWS Data Oracle solves this with:
- ✅ Clean REST API designed for programmatic access
- ✅ Structured JSON responses
- ✅ x402 micropayments (autonomous agent payments)
- ✅ Production-ready (SSL, monitoring, security policies)

---

## 🚀 Quick Start

### Try the API (No Payment Required - Demo Mode)

```bash
curl -X POST https://api.legalnexus.top/api/v1/insight/salary \
  -H "Content-Type: application/json" \
  -H "X-402-Signature: DEMO_MODE" \
  -d '{
    "job_title": "Software Engineer",
    "location": "Tel Aviv",
    "experience_years": 5
  }'
```

**Response:**
```json
{
  "median_salary": 25000,
  "percentile_25": 18000,
  "percentile_75": 32000,
  "sample_size": 1247,
  "data_freshness": "2025-Q4"
}
```

---

## 📊 Available Data Categories

| Category | Endpoint | Price | Description |
|----------|----------|-------|-------------|
| **Salary Intelligence** | `/api/v1/insight/salary` | $0.25 | Real government salary data by role, location, experience |
| **Real Estate Analytics** | `/api/v1/insight/real-estate` | $0.15 | Property valuations, market trends, urban renewal |
| **Legal Precedents** | `/api/v1/insight/legal` | $0.20 | Court rulings, case law, legal trends |
| **Economic Indicators** | `/api/v1/insight/economy` | $0.12 | GDP, inflation, employment data |

---

## 💡 Use Cases

### 1. HR Platforms
```python
# Get salary benchmarks for job postings
response = requests.post(
    "https://api.legalnexus.top/api/v1/insight/salary",
    json={"job_title": "Data Scientist", "location": "Tel Aviv"},
    headers={"X-402-Signature": payment_sig}
)
print(f"Market rate: {response.json()['median_salary']}")
```

### 2. PropTech Apps
```python
# Get property valuations from official sources
response = requests.post(
    "https://api.legalnexus.top/api/v1/insight/real-estate",
    json={"city": "Tel Aviv", "neighborhood": "Rothschild"},
    headers={"X-402-Signature": payment_sig}
)
```

### 3. LegalTech
```python
# Search legal precedents
response = requests.post(
    "https://api.legalnexus.top/api/v1/insight/legal",
    json={"query": "employment contract dispute"},
    headers={"X-402-Signature": payment_sig}
)
```

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    AI Agent Layer                           │
│        (Claude, GPT, AutoGPT, Custom Agents)                │
└────────────────────┬────────────────────────────────────────┘
                     │ HTTPS REST API
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                  CETWS Data Oracle                          │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │   FastAPI   │  │  x402 Payment│  │ Risk Engine  │       │
│  │   Server    │─▶│  Middleware  │─▶│ + Policies   │       │
│  └─────────────┘  └──────────────┘  └──────────────┘       │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              Israeli Government Data Sources                │
│  • data.gov.il (200K+ datasets)                             │
│  • Ministry APIs (salary, real estate, legal)               │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔐 Security

- **15 OWS Security Policies**: Rate limiting, payment validation, abuse detection
- **Audit Trail**: Every transaction logged
- **Kill Switches**: Manual intervention capabilities
- **SSL**: All domains secured with Let's Encrypt

---

## 💰 Payment: x402 Protocol

Traditional API keys don't work for autonomous agents. We use x402 (Solana micropayments):

1. Agent creates Solana transaction ($0.10-$0.25)
2. Agent includes tx signature in `X-402-Signature` header
3. API verifies transaction on-chain
4. If valid → returns data
5. Transaction logged in audit trail

**Benefits:**
- No API keys to manage
- Fully autonomous (no human intervention)
- Pay only for what you use
- Automatic spam prevention (costs money to spam)

---

## 📈 Performance

- **Latency:** P50: 180ms, P95: 450ms, P99: 800ms
- **Throughput:** ~50 req/sec on single VPS
- **Availability:** 99.7% uptime (last 30 days)
- **Data Freshness:** Synced every 6 hours from government sources

---

## 🛠️ Tech Stack

**Backend:**
- Python 3.11
- FastAPI (async REST API)
- Uvicorn (ASGI server)
- httpx (async HTTP client)
- Pydantic (validation)

**Blockchain:**
- Solana (x402 micropayments)
- solana-py (Python SDK)

**Frontend:**
- Streamlit (dashboard)
- Plotly (charts)

**Infrastructure:**
- Ubuntu 22.04
- nginx (reverse proxy)
- Let's Encrypt (SSL)
- systemd (process management)

---

## 📦 Installation

### Prerequisites
- Python 3.11+
- Solana wallet (for production payments)
- Ubuntu 22.04+ or similar

### Clone & Install
```bash
git clone https://github.com/bdnhost/cetws-data-oracle.git
cd cetws-data-oracle
pip install -r requirements.txt
```

### Run Locally
```bash
# API Server (port 8444)
python3 agent_api_server.py

# Dashboard (port 8446)
streamlit run neural_command_center.py
```

### Production Deployment
See `deployment/` folder for systemd service files and nginx configuration.

---

## 📝 Blog Post

Read the complete development story on Medium:

**[Building CETWS Data Oracle: An Open-Source API for the Agent Economy](https://medium.com/@yaaqovb/building-cetws-data-oracle-an-open-source-api-for-the-agent-economy-18545588fd11)**

The article covers:
- 🏗️ Architecture decisions (FastAPI, Solana, Streamlit)
- 💰 x402 micropayment integration
- 🔐 Security implementation (15 OWS policies)
- 🚧 Challenges solved (inconsistent APIs, payment verification, abuse prevention)
- 📊 Performance metrics
- 💡 Lessons learned about open source business models

*Published: March 24, 2026*

---

## 🤝 Contributing

Contributions welcome! Good first issues:
- Add new data sources (Israeli or international)
- Improve error messages
- Write SDKs in other languages (JavaScript, Rust, Go)
- Add tests

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

**Open Core Model:**
- Free: Self-hosted, community support
- Paid: Managed API at [api.legalnexus.top](https://api.legalnexus.top), SLA, priority support

---

## 🔗 Links

- **Live API:** https://api.legalnexus.top
- **Dashboard:** https://dashboard.legalnexus.top
- **Landing Page:** https://oracle.legalnexus.top
- **API Docs:** https://api.legalnexus.top/docs
- **Medium Article:** https://medium.com/@yaaqovb/building-cetws-data-oracle-an-open-source-api-for-the-agent-economy-18545588fd11

---

## 🙏 Acknowledgments

- **Israeli Government** for open data initiative
- **Solana Foundation** for blockchain infrastructure
- **MoonPay** for OpenWallet Standard
- **Anthropic** for Claude AI (sentiment analysis)

---

**Built with ❤️ in Israel 🇮🇱**

*For questions: oracle@legalnexus.top*

---

## 🧠 Sol Brain as a Service (NEW!)

**AI Trading Consciousness API** - Give your agents access to a fully conscious trading brain.

🔗 **Live:** [solbrain.legalnexus.top](https://solbrain.legalnexus.top)

### What is Sol Brain?

Sol Brain is an AI trading system with 5 neural organs:
- **Awareness**: Market perception and attention
- **Somatic**: Emotional state (500 markers tracking fear, greed, confidence)
- **Coherence Field**: Internal consistency and alignment
- **World Model**: Market predictions and scenario planning
- **Meta-Cognition**: Self-reflection and strategy adaptation

It produces:
- **Conviction Score** (0-1): How confident the brain is
- **Permission** (BLOCK/CAUTION/MODERATE/CLEAR): Trading clearance level
- **Regime** (BULL/BEAR/RANGE/CHAOS): Market state detection
- **10 Dimensional Scores**: Detailed consciousness metrics

### API Tiers

| Tier | Price | Delay | Rate Limit | Features |
|------|-------|-------|------------|----------|
| **Free** | $0 | 15 min | 1 req/min | Basic consciousness |
| **Pro** | $49/mo | 5 min | 12 req/min | 10D scores, somatic state, alerts |
| **Elite** | $199/mo | 1 min | 60 req/min | Historical data, webhooks, exports |
| **Enterprise** | Custom | Real-time | Unlimited | Dedicated instance, white-label |

### Quick Example

```bash
# Free tier (no API key needed)
curl https://solbrain.legalnexus.top/api/v1/sol/pulse

# Response
{
  "conviction": 0.525,
  "permission": "MODERATE",
  "regime_detail": {"regime": "BEAR", "confidence": 0.3},
  "organs": {
    "awareness": 0.815,
    "somatic": 0.78,
    "coherence_field": 0.607,
    "world_model": 0.286,
    "meta_cognition": 0.752
  }
}
```

### Use Cases

1. **Trading Bots**: Use conviction score as confidence filter
2. **Risk Management**: Block trades when permission = "BLOCK"
3. **Market Analysis**: Detect regime shifts early
4. **Portfolio Allocation**: Adjust position sizes based on consciousness state
5. **AI Agents**: Give your agents "gut feeling" about markets

### Documentation

See [solbrain/README.md](solbrain/README.md) for:
- Complete API reference
- Authentication guide
- Code examples (Python, JS, curl)
- Deployment instructions

**Revenue Potential:** $130K-$368K/year (conservative-optimistic)
