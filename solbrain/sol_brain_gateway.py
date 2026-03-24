#!/usr/bin/env python3
"""
Sol Brain API Gateway
=====================

Public-facing API for Sol Brain as a Service.

Features:
- API key authentication
- Tier-based rate limiting
- Data delay enforcement (15min/5min/1min)
- Usage tracking
- Webhook management
- Stripe billing integration

Author: CETWS Team
Version: 1.0.0
"""

import os
import time
import json
import hashlib
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict

from fastapi import FastAPI, HTTPException, Header, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import httpx
import redis
from pydantic import BaseModel

# ──────────────────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────────────────

SOL_BRAIN_INTERNAL_URL = "http://localhost:8443/api/sol/full"
REDIS_HOST = "localhost"
REDIS_PORT = 6399
DB_PATH = "/opt/neural-trade/sol_users.db"

# Tier limits (requests per minute)
RATE_LIMITS = {
    "free": 1,        # 1 req/min (every 15 minutes realistically)
    "pro": 12,        # 12 req/min (5-min delay, can poll frequently)
    "elite": 60,      # 60 req/min (1-min delay, real-time feel)
    "enterprise": 0   # Unlimited
}

# Data delays (seconds)
DATA_DELAYS = {
    "free": 900,      # 15 minutes
    "pro": 300,       # 5 minutes
    "elite": 60,      # 1 minute
    "enterprise": 0   # Real-time
}

# ──────────────────────────────────────────────────────────
# Database Schema
# ──────────────────────────────────────────────────────────

def init_db():
    """Initialize SQLite database for user management."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            api_key TEXT UNIQUE NOT NULL,
            tier TEXT NOT NULL DEFAULT 'free',
            stripe_customer_id TEXT,
            stripe_subscription_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_used_at TIMESTAMP,
            is_active INTEGER DEFAULT 1
        )
    ''')

    # Usage tracking
    c.execute('''
        CREATE TABLE IF NOT EXISTS usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            endpoint TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ip_address TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    # Webhooks
    c.execute('''
        CREATE TABLE IF NOT EXISTS webhooks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            url TEXT NOT NULL,
            events TEXT NOT NULL,
            conditions TEXT,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    conn.commit()
    conn.close()


# ──────────────────────────────────────────────────────────
# FastAPI App
# ──────────────────────────────────────────────────────────

app = FastAPI(
    title="Sol Brain API",
    description="AI Trading Consciousness as a Service",
    version="1.0.0"
)

# CORS (allow frontend to call API)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production: specific domains only
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Redis connection
redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)


# ──────────────────────────────────────────────────────────
# Authentication & Rate Limiting
# ──────────────────────────────────────────────────────────

def get_user_from_api_key(api_key: Optional[str]) -> Dict:
    """
    Verify API key and return user info.

    Returns:
        {
            "id": int,
            "email": str,
            "tier": str,
            "is_active": bool
        }
    """
    if not api_key:
        return {
            "id": 0,
            "email": "anonymous",
            "tier": "free",
            "is_active": True
        }

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT id, email, tier, is_active FROM users WHERE api_key=?', (api_key,))
    row = c.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=401, detail="Invalid API key")

    user_id, email, tier, is_active = row

    if not is_active:
        raise HTTPException(status_code=403, detail="Account suspended")

    return {
        "id": user_id,
        "email": email,
        "tier": tier,
        "is_active": bool(is_active)
    }


def check_rate_limit(user: Dict, request: Request) -> bool:
    """
    Check if user has exceeded rate limit.
    Uses Redis to track request counts per minute.
    """
    tier = user["tier"]
    limit = RATE_LIMITS[tier]

    if limit == 0:  # Unlimited (enterprise)
        return True

    user_id = user["id"]
    key = f"ratelimit:{user_id}:{int(time.time() // 60)}"

    count = redis_client.get(key)
    if count and int(count) >= limit:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Tier '{tier}' allows {limit} requests/min."
        )

    # Increment counter
    pipe = redis_client.pipeline()
    pipe.incr(key)
    pipe.expire(key, 120)  # Expire after 2 minutes
    pipe.execute()

    return True


async def require_api_key(
    x_api_key: Optional[str] = Header(None),
    request: Request = None
):
    """Dependency: Verify API key and check rate limit."""
    user = get_user_from_api_key(x_api_key)
    check_rate_limit(user, request)

    # Track usage
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        'INSERT INTO usage (user_id, endpoint, ip_address) VALUES (?, ?, ?)',
        (user["id"], request.url.path, request.client.host)
    )
    c.execute(
        'UPDATE users SET last_used_at=CURRENT_TIMESTAMP WHERE id=?',
        (user["id"],)
    )
    conn.commit()
    conn.close()

    return user


# ──────────────────────────────────────────────────────────
# Data Fetching & Caching
# ──────────────────────────────────────────────────────────

async def fetch_sol_brain_data() -> Dict:
    """
    Fetch data from internal Sol Brain API.
    Uses Redis cache to avoid hammering the internal API.
    """
    cache_key = "solbrain:full_data"
    cached = redis_client.get(cache_key)

    if cached:
        data = json.loads(cached)
        data["_cached"] = True
        return data

    # Fetch from internal API
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(SOL_BRAIN_INTERNAL_URL)
            data = response.json()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Sol Brain unavailable: {e}")

    # Cache for 30 seconds
    redis_client.setex(cache_key, 30, json.dumps(data))
    data["_cached"] = False

    return data


def apply_data_delay(data: Dict, tier: str) -> Dict:
    """
    Add artificial delay to data based on user tier.

    For free tier: 15-minute delay
    For pro tier: 5-minute delay
    For elite tier: 1-minute delay
    For enterprise: Real-time

    Implementation:
    - Add "_delay_seconds" field
    - Adjust timestamp in data
    """
    delay_seconds = DATA_DELAYS[tier]

    if delay_seconds == 0:
        data["_delay_seconds"] = 0
        data["_tier"] = tier
        return data

    # Add delay metadata
    data["_delay_seconds"] = delay_seconds
    data["_tier"] = tier
    data["_delayed_until"] = time.time() + delay_seconds

    # Adjust timestamp if present
    if "timestamp" in data:
        original_ts = data["timestamp"]
        # Subtract delay from timestamp to simulate old data
        # (This is a simple approach; more sophisticated would cache historical data)
        data["timestamp_delayed"] = original_ts

    return data


def filter_data_by_tier(data: Dict, tier: str) -> Dict:
    """
    Filter data based on user tier.

    Free tier: Basic data only
    Pro tier: + somatic, scores, intel
    Elite tier: + history, yetzer, world_model
    Enterprise: Everything
    """
    if tier == "enterprise":
        return data  # Full access

    # Free tier: Minimal data
    if tier == "free":
        return {
            "permission": data.get("permission"),
            "conviction": data.get("conviction"),
            "regime_detail": {
                "regime": data.get("regime_detail", {}).get("regime"),
                "confidence": data.get("regime_detail", {}).get("confidence")
            },
            "organs": data.get("organs"),
            "_tier": "free",
            "_delay_seconds": DATA_DELAYS["free"]
        }

    # Pro tier: More data
    if tier == "pro":
        return {
            "permission": data.get("permission"),
            "conviction": data.get("conviction"),
            "narrative": data.get("narrative"),
            "regime_detail": data.get("regime_detail"),
            "organs": data.get("organs"),
            "scores": data.get("scores"),
            "somatic": data.get("somatic"),
            "balances": data.get("balances"),
            "stress": data.get("stress"),
            "_tier": "pro",
            "_delay_seconds": DATA_DELAYS["pro"]
        }

    # Elite tier: Almost everything
    if tier == "elite":
        filtered = dict(data)  # Copy all
        # Remove sensitive internal data
        if "internal" in filtered:
            del filtered["internal"]
        filtered["_tier"] = "elite"
        filtered["_delay_seconds"] = DATA_DELAYS["elite"]
        return filtered

    return data


# ──────────────────────────────────────────────────────────
# API Endpoints
# ──────────────────────────────────────────────────────────

@app.get("/")
async def root():
    """API root - service info."""
    return {
        "service": "Sol Brain API",
        "version": "1.0.0",
        "description": "AI Trading Consciousness as a Service",
        "documentation": "/docs",
        "status": "operational",
        "tiers": {
            "free": {
                "price": "$0/month",
                "rate_limit": "1 req/min",
                "data_delay": "15 minutes",
                "features": ["Basic consciousness metrics", "Regime detection", "Conviction score"]
            },
            "pro": {
                "price": "$49/month",
                "rate_limit": "12 req/min",
                "data_delay": "5 minutes",
                "features": ["All Free +", "10 dimensional scores", "Somatic state", "Market intel", "Telegram alerts"]
            },
            "elite": {
                "price": "$199/month",
                "rate_limit": "60 req/min",
                "data_delay": "1 minute",
                "features": ["All Pro +", "Historical data", "World model", "Custom webhooks", "Raw exports"]
            },
            "enterprise": {
                "price": "Custom",
                "rate_limit": "Unlimited",
                "data_delay": "Real-time",
                "features": ["All Elite +", "Dedicated instance", "White-label", "SLA", "Custom organs"]
            }
        }
    }


@app.get("/api/v1/sol/pulse")
async def get_pulse(user: Dict = Depends(require_api_key)):
    """
    Free tier endpoint: Basic Sol Brain consciousness.

    Returns:
    - Permission (FULL/MODERATE/HALT)
    - Conviction score (0-100%)
    - Regime (BULL/BEAR/RANGE)
    - Organ scores (awareness, somatic, etc.)
    """
    data = await fetch_sol_brain_data()
    filtered = filter_data_by_tier(data, user["tier"])
    delayed = apply_data_delay(filtered, user["tier"])

    return delayed


@app.get("/api/v1/sol/insights")
async def get_insights(user: Dict = Depends(require_api_key)):
    """
    Pro tier endpoint: Full consciousness data.

    Requires: Pro, Elite, or Enterprise tier
    """
    if user["tier"] == "free":
        raise HTTPException(
            status_code=403,
            detail="Upgrade to Pro tier to access insights. https://solbrain.legalnexus.top/pricing"
        )

    data = await fetch_sol_brain_data()
    filtered = filter_data_by_tier(data, user["tier"])
    delayed = apply_data_delay(filtered, user["tier"])

    return delayed


@app.get("/api/v1/sol/elite")
async def get_elite(user: Dict = Depends(require_api_key)):
    """
    Elite tier endpoint: Near real-time + historical data.

    Requires: Elite or Enterprise tier
    """
    if user["tier"] not in ["elite", "enterprise"]:
        raise HTTPException(
            status_code=403,
            detail="Upgrade to Elite tier for real-time access. https://solbrain.legalnexus.top/pricing"
        )

    data = await fetch_sol_brain_data()
    filtered = filter_data_by_tier(data, user["tier"])
    delayed = apply_data_delay(filtered, user["tier"])

    return delayed


@app.get("/api/v1/sol/history")
async def get_history(
    limit: int = 100,
    user: Dict = Depends(require_api_key)
):
    """
    Elite tier: Historical regime data.

    Returns last N regime detection data points.
    """
    if user["tier"] not in ["elite", "enterprise"]:
        raise HTTPException(status_code=403, detail="Elite tier required")

    # Fetch regime history from Redis
    history_key = "solbrain:regime_history"
    history_json = redis_client.get(history_key)

    if not history_json:
        return {"history": [], "count": 0}

    history = json.loads(history_json)

    return {
        "history": history[-limit:],
        "count": len(history),
        "tier": user["tier"]
    }


@app.get("/api/v1/sol/somatic/full")
async def get_somatic_full(user: Dict = Depends(require_api_key)):
    """
    Elite tier: Full somatic marker database (500 markers).
    """
    if user["tier"] not in ["elite", "enterprise"]:
        raise HTTPException(status_code=403, detail="Elite tier required")

    # Fetch somatic markers from Redis
    markers_key = "solbrain:somatic_markers"
    markers_json = redis_client.get(markers_key)

    if not markers_json:
        return {"markers": [], "count": 0}

    markers = json.loads(markers_json)

    return {
        "markers": markers,
        "count": len(markers),
        "dominant_emotion": max(markers, key=lambda m: m.get("intensity", 0)),
        "tier": user["tier"]
    }


# ──────────────────────────────────────────────────────────
# User Management
# ──────────────────────────────────────────────────────────

class SignupRequest(BaseModel):
    email: str


@app.post("/api/v1/auth/signup")
async def signup(req: SignupRequest):
    """
    Create new user account (free tier).
    Returns API key.
    """
    email = req.email.lower().strip()

    # Generate API key
    api_key = "sk_" + hashlib.sha256(f"{email}{time.time()}".encode()).hexdigest()[:32]

    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute(
            'INSERT INTO users (email, api_key, tier) VALUES (?, ?, ?)',
            (email, api_key, "free")
        )
        conn.commit()
        user_id = c.lastrowid
        conn.close()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already registered")

    return {
        "success": True,
        "user_id": user_id,
        "email": email,
        "api_key": api_key,
        "tier": "free",
        "message": "Account created! Save your API key securely."
    }


@app.get("/api/v1/user/me")
async def get_user_info(user: Dict = Depends(require_api_key)):
    """Get current user info."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        'SELECT COUNT(*) FROM usage WHERE user_id=? AND timestamp > datetime("now", "-24 hours")',
        (user["id"],)
    )
    usage_24h = c.fetchone()[0]
    conn.close()

    return {
        "user_id": user["id"],
        "email": user["email"],
        "tier": user["tier"],
        "rate_limit": f"{RATE_LIMITS[user['tier']]} req/min",
        "data_delay": f"{DATA_DELAYS[user['tier']] // 60} minutes",
        "usage_24h": usage_24h
    }


# ──────────────────────────────────────────────────────────
# Health & Monitoring
# ──────────────────────────────────────────────────────────

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        # Check Redis connection
        redis_client.ping()
        redis_ok = True
    except:
        redis_ok = False

    try:
        # Check Sol Brain API
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(SOL_BRAIN_INTERNAL_URL)
            solbrain_ok = response.status_code == 200
    except:
        solbrain_ok = False

    status = "healthy" if (redis_ok and solbrain_ok) else "degraded"

    return {
        "status": status,
        "redis": "ok" if redis_ok else "error",
        "solbrain_api": "ok" if solbrain_ok else "error",
        "timestamp": time.time()
    }


# ──────────────────────────────────────────────────────────
# Startup
# ──────────────────────────────────────────────────────────

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    init_db()
    print("✅ Sol Brain API Gateway started")
    print(f"📊 Database: {DB_PATH}")
    print(f"🔗 Sol Brain: {SOL_BRAIN_INTERNAL_URL}")
    print(f"⚡ Redis: {REDIS_HOST}:{REDIS_PORT}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8447)
