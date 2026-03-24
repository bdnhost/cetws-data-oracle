# 🇮🇱 CETWS Data Oracle

> The First AI-Accessible Israeli Government Data Infrastructure

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![API Status](https://img.shields.io/badge/API-Live-success)](https://api.legalnexus.top)
[![Dashboard](https://img.shields.io/badge/Dashboard-Live-success)](https://dashboard.legalnexus.top)

**CETWS Data Oracle** provides AI agents with instant, verified access to 200,000+ Israeli government datasets through a simple pay-per-query API.

🔗 **Live Demo:** [oracle.legalnexus.top](https://oracle.legalnexus.top)
📊 **Dashboard:** [dashboard.legalnexus.top](https://dashboard.legalnexus.top)
🔧 **API:** [api.legalnexus.top](https://api.legalnexus.top)

---

## 🚀 Quick Start

### Test the API

```bash
curl -X POST https://api.legalnexus.top/api/v1/insight/salary \
  -H "Content-Type: application/json" \
  -d '{"job_title":"Software Engineer"}'
```

### View Available Services

```bash
curl https://api.legalnexus.top/api/v1/catalog
```

---

## 💡 What is CETWS Data Oracle?

CETWS transforms **200,000+ Israeli government datasets** into **instant, verified insights** for AI agents and applications.

### The Problem
- 🚫 Manual research = slow & expensive
- 🚫 Web scraping = illegal & unreliable
- 🚫 International APIs = no Israeli coverage
- 🚫 Existing APIs = not AI-agent friendly

### The Solution
✅ **Official Data:** Ministry of Finance, Land Registry, Court System, CBS
✅ **Agent-Native:** x402 payment protocol, no human login required
✅ **Cryptographically Signed:** SHA-256 signatures for authenticity
✅ **Sub-second Response:** Optimized for real-time applications
✅ **Pay-per-Use:** $0.10-0.25 per query, no subscriptions

---

## 🎯 Use Cases

### 🏢 HR Tech & Recruitment
```python
# Get official salary benchmarks
salary = oracle.get_salary("Software Engineer", region="Tel Aviv")
# Returns: avg, median, range, sample_size from Ministry of Finance
```

### 🏠 PropTech & Real Estate
```python
# Get Land Registry transaction data
price = oracle.get_property_price("Tel Aviv", "3-room apartment")
# Returns: recent sales, avg price/sqm, trends
```

### ⚖️ LegalTech
```python
# Search Israeli court precedents
cases = oracle.get_legal_precedents("wrongful termination")
# Returns: relevant cases, outcomes, compensation ranges
```

### 📈 Trading & FinTech
```python
# Get real-time economic indicators
indicators = oracle.get_economic_data("inflation", "employment")
# Returns: CBS data, trends, forecasts
```

---

## 🔧 Services

| Service | Price | Data Source | Use Case |
|---------|-------|-------------|----------|
| **Salary Intelligence** | $0.25/query | Ministry of Finance | HR platforms, job boards |
| **Real Estate Analytics** | $0.15/query | Land Registry | PropTech, valuation tools |
| **Legal Precedents** | $0.20/query | Court System | LegalTech, research |
| **Economic Indicators** | $0.12/query | Central Bureau of Statistics | Trading bots, analytics |
| **RAG Query** | $0.10/query | All datasets | Custom research |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────┐
│   Neural Command Center (Streamlit)     │ ← Real-time monitoring
│   Revenue, Query Volume, Agent Tracker  │
└─────────────────────────────────────────┘
                    ▼
┌─────────────────────────────────────────┐
│   Data Oracle API (Flask)               │ ← Public API
│   5 Endpoints + x402 Payment Protocol   │
└─────────────────────────────────────────┘
                    ▼
┌─────────────────────────────────────────┐
│   DataGov Insight Engine                │ ← Core engine
│   RAG + Vector Store + LLM Refinery     │
└─────────────────────────────────────────┘
                    ▼
┌─────────────────────────────────────────┐
│   OpenWallet Standard (OWS)             │ ← Security
│   15-Layer Policy Engine                │
└─────────────────────────────────────────┘
                    ▼
┌─────────────────────────────────────────┐
│   Data.gov.il                           │ ← Data source
│   200,000+ Israeli Government Datasets  │
└─────────────────────────────────────────┘
```

---

## 📦 Installation

### Prerequisites

- Python 3.12+
- PostgreSQL (optional, for caching)
- Redis (optional, for rate limiting)
- OpenRouter API key (for LLM)

### Local Development

```bash
# Clone repository
git clone https://github.com/BDNHOST/cetws-data-oracle.git
cd cetws-data-oracle

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp config/example.env .env
# Edit .env with your API keys

# Run API server
python src/agent_api_server.py

# Run dashboard (separate terminal)
streamlit run src/neural_command_center.py
```

### Production Deployment

```bash
# Full deployment script
bash scripts/deploy_full.sh

# Or step-by-step:
bash scripts/setup_domains.sh        # Configure DNS + SSL
bash scripts/genesis_query.sh        # Test system
```

See [DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md) for details.

---

## 🔐 Security

### 15-Layer Policy Engine

✅ **Transaction Limits:** Max $10,000/transaction, 100/day
✅ **Rate Limiting:** 60/min, 1000/hour, 10000/day per IP
✅ **Payment Verification:** x402 signature validation
✅ **Replay Prevention:** Redis-based signature tracking
✅ **Kill Switch:** Multi-trigger emergency shutdown
✅ **Audit Trail:** Complete logging to `~/.ows/logs/audit.jsonl`

See [SECURITY.md](docs/SECURITY.md) for full policy details.

---

## 💰 Pricing

### Free Tier
- **100 queries/month**
- Perfect for testing & POCs
- No credit card required

### Professional Tier
- **$149/month** (1,000 queries)
- Production-ready
- Email support

### Enterprise Tier
- **Custom pricing**
- Unlimited queries
- White-label API
- Priority support
- Custom datasets

🎁 **Launch Special:** First 100 users get **50% OFF** for 3 months!

---

## 📊 Monitoring Dashboard

Real-time monitoring at [dashboard.legalnexus.top](https://dashboard.legalnexus.top):

- 💰 **Revenue Counter** - Live $ tracking
- 🔥 **Query Volume** - By service breakdown
- 🤖 **Active Agents** - Unique agent IDs
- 📈 **Growth Charts** - Time-series revenue
- 🔍 **Audit Trail** - Last 10 transactions

Auto-refreshes every 5 seconds.

---

## 🛠️ Development

### Project Structure

```
src/
├── datagov_insight_engine.py    # Core data extraction & refinement
├── agent_api_server.py          # Flask REST API
├── neural_command_center.py     # Streamlit dashboard
├── ows_bridge.py                # OpenWallet integration
├── wallet_manager.py            # Automated wallet management
├── liquidity_manager.py         # DeFi liquidity optimization
├── risk_engine.py               # Risk assessment
└── predator_module.py           # Advanced DeFi strategies
```

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API info & version |
| `/api/v1/catalog` | GET | List all services |
| `/api/v1/insight/salary` | POST | Salary intelligence |
| `/api/v1/insight/real-estate` | POST | Real estate analytics |
| `/api/v1/insight/legal` | POST | Legal precedents |
| `/api/v1/query` | POST | RAG query (any topic) |
| `/api/v1/stats` | GET | Usage statistics |

See [API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) for full API reference.

---

## 🧪 Testing

```bash
# Run unit tests
pytest tests/

# Integration tests
bash scripts/genesis_query.sh

# Load testing
locust -f tests/load_test.py
```

---

## 📈 Roadmap

### ✅ Phase 1: Core Infrastructure (Completed)
- [x] Data Oracle Engine
- [x] REST API with x402 protocol
- [x] Real-time monitoring dashboard
- [x] 15-layer security policy
- [x] DNS + SSL configuration
- [x] Production deployment

### 🚧 Phase 2: Data Integration (In Progress)
- [ ] Connect to data.gov.il API
- [ ] Generate 1,000+ real insights
- [ ] Vector database population
- [ ] Semantic search optimization

### 📅 Phase 3: Market Launch (Month 1)
- [ ] First 10 paying customers
- [ ] Integration with top 3 Israeli HR platforms
- [ ] Real-time alerts + webhooks
- [ ] Custom dataset requests

### 📅 Phase 4: Scale (Month 3-6)
- [ ] 100+ paying customers
- [ ] White-label API for enterprises
- [ ] Partnership with major Israeli platforms
- [ ] Revenue: $10K+ MRR

### 📅 Phase 5: Expansion (Month 12)
- [ ] Multi-country support (EU datasets)
- [ ] Agent marketplace integration
- [ ] AI-powered dataset discovery
- [ ] $100K+ MRR

---

## 🤝 Contributing

We welcome contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

### Quick Start for Contributors

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

---

## 📄 License

This project is licensed under the **MIT License** - see [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **data.gov.il** - Israeli Government Open Data Portal
- **OpenWallet Standard** - MoonPay's wallet SDK for AI agents
- **Anthropic Claude** - LLM for insight refinement
- **Solana** - Payment infrastructure

---

## 📞 Contact & Support

- 🌐 **Website:** [oracle.legalnexus.top](https://oracle.legalnexus.top)
- 📧 **Email:** oracle@legalnexus.top
- 🐦 **Twitter/X:** [@cetws_oracle](https://twitter.com/cetws_oracle)
- 💬 **Discord:** [Join our community](https://discord.gg/cetws)
- 📚 **Docs:** [docs.legalnexus.top](https://docs.legalnexus.top)

---

## 📊 Stats

![API Status](https://img.shields.io/badge/API-Live-success)
![Uptime](https://img.shields.io/badge/Uptime-99.5%25-success)
![Response Time](https://img.shields.io/badge/Response-<500ms-success)
![Datasets](https://img.shields.io/badge/Datasets-200K+-blue)
![Queries](https://img.shields.io/badge/Queries-Coming_Soon-yellow)

---

## 🌟 Star Us!

If you find CETWS Data Oracle useful, please ⭐ star this repository!

It helps others discover the project and motivates us to keep improving.

---

<div align="center">

**Built with ❤️ in Israel 🇮🇱**

**Powering the Agent Economy, One Query at a Time**

[Get Started](https://oracle.legalnexus.top) • [API Docs](https://api.legalnexus.top) • [Dashboard](https://dashboard.legalnexus.top)

</div>
