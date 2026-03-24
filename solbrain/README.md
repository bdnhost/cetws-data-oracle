# 🧠 Sol Brain as a Service

**AI Trading Consciousness for Everyone**

Turn your live AI trading system into a subscription SaaS product.

---

## 📋 What's Included

### 1. **Sol Brain API Gateway** (`sol_brain_gateway.py`)

FastAPI application that provides:
- ✅ 4-tier authentication system (Free, Pro, Elite, Enterprise)
- ✅ Rate limiting by tier
- ✅ Data delay enforcement (15min / 5min / 1min / real-time)
- ✅ User management (SQLite database)
- ✅ Usage tracking
- ✅ API key generation
- ✅ Webhook support (coming soon)

**Port:** 8445

### 2. **Public Dashboard** (`index.html`)

Beautiful landing page with:
- ✅ Live Sol Brain metrics (conviction, permission, regime)
- ✅ Neural organs visualization
- ✅ Pricing tiers
- ✅ Feature explanations
- ✅ Auto-refresh every 15 minutes

### 3. **Deployment Tools**

- `deploy.sh` — One-click deployment script
- `cetws-solbrain-api.service` — Systemd service file
- `requirements.txt` — Python dependencies

---

## 🚀 Quick Start

### Step 1: Upload Files to Server

```bash
# On your local machine
scp -r sol-brain-service/* root@mail.legalnexus.top:/tmp/sol-brain-service/
```

### Step 2: Deploy

```bash
# On server
ssh root@mail.legalnexus.top
cd /tmp/sol-brain-service
bash deploy.sh
```

That's it! Sol Brain as a Service is now live.

---

## 🧪 Testing

### Test API Root

```bash
curl http://localhost:8445/
```

**Expected response:**
```json
{
  "service": "Sol Brain API",
  "version": "1.0.0",
  "status": "operational",
  ...
}
```

### Test Free Tier (No API Key)

```bash
curl http://localhost:8445/api/v1/sol/pulse
```

**Expected response:**
```json
{
  "permission": "MODERATE",
  "conviction": 0.51,
  "regime_detail": {
    "regime": "BEAR",
    "confidence": 0.3
  },
  "organs": {
    "awareness": 0.82,
    "somatic": 0.78,
    ...
  },
  "_tier": "free",
  "_delay_seconds": 900
}
```

### Create Test User

```bash
curl -X POST http://localhost:8445/api/v1/auth/signup \
  -H 'Content-Type: application/json' \
  -d '{"email":"test@example.com"}'
```

**Expected response:**
```json
{
  "success": true,
  "user_id": 1,
  "email": "test@example.com",
  "api_key": "sk_abc123...",
  "tier": "free"
}
```

### Test with API Key

```bash
API_KEY="sk_abc123..."  # From signup response

curl http://localhost:8445/api/v1/sol/insights \
  -H "X-Api-Key: $API_KEY"
```

---

## 📊 Product Tiers

| Tier | Price | Rate Limit | Delay | Features |
|------|-------|------------|-------|----------|
| **Free** | $0/mo | 1/min | 15 min | Basic metrics |
| **Pro** | $49/mo | 12/min | 5 min | 10 dimensions, alerts |
| **Elite** | $199/mo | 60/min | 1 min | Historical, webhooks |
| **Enterprise** | Custom | Unlimited | Real-time | White-label, SLA |

---

## 🔧 Configuration

### Update Database Path

Edit `sol_brain_gateway.py`:

```python
DB_PATH = "/opt/neural-trade/sol_users.db"  # Change if needed
```

### Update Internal API URL

```python
SOL_BRAIN_INTERNAL_URL = "http://localhost:8443/api/sol/full"
```

### Adjust Rate Limits

```python
RATE_LIMITS = {
    "free": 1,        # 1 req/min
    "pro": 12,        # 12 req/min
    "elite": 60,      # 60 req/min
    "enterprise": 0   # Unlimited
}
```

---

## 🌐 Public Access (Nginx)

To expose Sol Brain API to the internet:

### Add Nginx Config

```bash
cat > /etc/nginx/sites-available/solbrain << 'EOF'
server {
    listen 80;
    server_name solbrain.legalnexus.top;

    location / {
        proxy_pass http://127.0.0.1:8445;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # CORS
        add_header Access-Control-Allow-Origin "*" always;
        add_header Access-Control-Allow-Methods "GET, POST, OPTIONS" always;
    }
}
EOF

ln -s /etc/nginx/sites-available/solbrain /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx
```

### Add SSL Certificate

```bash
certbot --nginx -d solbrain.legalnexus.top
```

---

## 💳 Payment Integration (Stripe)

### Step 1: Get Stripe API Keys

1. Create Stripe account: https://stripe.com
2. Get API keys from Dashboard
3. Create products:
   - Pro tier: $49/month
   - Elite tier: $199/month

### Step 2: Add to Gateway

Edit `sol_brain_gateway.py`:

```python
import stripe
stripe.api_key = "sk_live_..."

@app.post("/api/v1/stripe/checkout")
async def create_checkout_session(tier: str, user: Dict = Depends(require_api_key)):
    if tier == "pro":
        price_id = "price_..."  # Stripe price ID
    elif tier == "elite":
        price_id = "price_..."
    else:
        raise HTTPException(400, "Invalid tier")

    session = stripe.checkout.Session.create(
        customer_email=user["email"],
        mode="subscription",
        line_items=[{"price": price_id, "quantity": 1}],
        success_url="https://solbrain.legalnexus.top/success",
        cancel_url="https://solbrain.legalnexus.top/pricing"
    )

    return {"checkout_url": session.url}
```

### Step 3: Handle Webhooks

```python
@app.post("/api/v1/stripe/webhook")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    event = stripe.Webhook.construct_event(
        payload, sig_header, "whsec_..."
    )

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        # Update user tier in database
        ...

    return {"status": "success"}
```

---

## 📈 Monitoring

### View Logs

```bash
journalctl -u cetws-solbrain-api -f
```

### Check Service Status

```bash
systemctl status cetws-solbrain-api
```

### Database Stats

```bash
sqlite3 /opt/neural-trade/sol_users.db << 'SQL'
SELECT tier, COUNT(*) as count FROM users GROUP BY tier;
SELECT COUNT(*) as total_requests FROM usage WHERE timestamp > datetime('now', '-24 hours');
SQL
```

### Top Users (by usage)

```bash
sqlite3 /opt/neural-trade/sol_users.db << 'SQL'
SELECT
    u.email,
    u.tier,
    COUNT(ug.id) as requests_24h
FROM users u
LEFT JOIN usage ug ON u.id = ug.user_id
    AND ug.timestamp > datetime('now', '-24 hours')
GROUP BY u.id
ORDER BY requests_24h DESC
LIMIT 10;
SQL
```

---

## 🐛 Troubleshooting

### Problem: API returns 503 "Sol Brain unavailable"

**Cause:** Internal Sol Brain API (neuro-brain container) is not running.

**Fix:**
```bash
docker ps | grep neuro-brain
# If not running:
cd /opt/neural-trade
docker-compose up -d neuro-brain
```

### Problem: Rate limit errors immediately

**Cause:** Redis not running or wrong port.

**Fix:**
```bash
redis-cli -p 6399 ping
# Should return: PONG

# If not:
docker ps | grep redis
# Check which Redis is on port 6399
```

### Problem: Database locked

**Cause:** Multiple processes accessing SQLite simultaneously.

**Fix:** Use PostgreSQL instead (recommended for production):

```python
# Replace sqlite3 with psycopg2
# Update connection strings in sol_brain_gateway.py
```

---

## 📚 API Documentation

Once deployed, visit:

**http://localhost:8445/docs**

Interactive Swagger UI with all endpoints documented.

---

## 🎯 Next Steps

1. ✅ Deploy Sol Brain API
2. ✅ Test all endpoints
3. ⬜ Add Stripe integration
4. ⬜ Create Telegram alert bot
5. ⬜ Add custom webhooks
6. ⬜ Build frontend dashboard (React/Vue)
7. ⬜ Marketing (Twitter, Reddit, YouTube)
8. ⬜ Launch!

---

## 💰 Revenue Projections

**Conservative (Year 1):**
- 100 Pro users × $49 = $4,900/month
- 10 Elite users × $199 = $1,990/month
- 2 Enterprise × $2,000 = $4,000/month
- **Total: $10,890/month = $130,680/year**

**Optimistic (Year 1):**
- 250 Pro × $49 = $12,250/month
- 30 Elite × $199 = $5,970/month
- 5 Enterprise × $2,500 = $12,500/month
- **Total: $30,720/month = $368,640/year**

---

## 📞 Support

Questions? Issues?

- **Email:** solbrain@legalnexus.top
- **GitHub:** https://github.com/bdnhost/cetws-data-oracle
- **Twitter:** @cetws_ai (coming soon)

---

**Built with ❤️ by CETWS Team**

🤖 Powered by Sol Brain v3 | Trading live with real money
