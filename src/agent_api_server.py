#!/usr/bin/env python3
"""
CETWS Agent API Server
======================

RESTful API for selling DataGov insights in the Agent Economy.

Endpoints:
- POST /api/v1/insight/salary - Salary intelligence
- POST /api/v1/insight/real-estate - Real estate analytics
- POST /api/v1/insight/legal - Legal precedents
- POST /api/v1/query - RAG-based query (any topic)
- GET /api/v1/catalog - List available insights
- POST /api/v1/payment/verify - Verify x402 payment

Payment Methods:
- x402 Protocol (Coinbase) - Pay-per-request
- Direct SOL transfer - Pre-paid credits
- Subscription - Monthly unlimited (future)

Author: CETWS Team
Version: 1.0.0
"""

import os
import sys
import json
import logging
from typing import Dict, Optional
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
import redis

# Local imports
from datagov_insight_engine import DataGovInsightEngine, DataGovInsight
from ows_bridge import OWSBridge

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for agent-to-agent calls

# Initialize components
ows = OWSBridge()
engine = DataGovInsightEngine(ows_bridge=ows)
r = redis.Redis(host='localhost', port=6399, decode_responses=True)

# API Configuration
API_VERSION = "1.0.0"
DEFAULT_PRICE_PER_INSIGHT = 0.10  # USD
WALLET_ADDRESS = None  # Will be set on startup


# ============================================================================
# Helper Functions
# ============================================================================

def verify_payment(payment_signature: str, expected_amount: float) -> bool:
    """
    Verify x402 payment signature.

    Args:
        payment_signature: Transaction signature on Solana
        expected_amount: Expected payment in USD

    Returns:
        True if payment is valid
    """
    # Check if already used (prevent replay attacks)
    if r.get(f"x402:used:{payment_signature}"):
        logger.warning(f"Payment replay detected: {payment_signature[:16]}...")
        return False

    # TODO: Implement actual on-chain verification
    # For now, accept any non-empty signature (development mode)
    if not payment_signature or len(payment_signature) < 16:
        return False

    # Mark as used (24h TTL)
    r.setex(f"x402:used:{payment_signature}", 86400, "1")

    logger.info(f"Payment verified: {payment_signature[:16]}... (${expected_amount})")
    return True


def log_api_call(endpoint: str, paid: bool, insight_id: Optional[str] = None):
    """Log API usage to Redis for analytics."""
    timestamp = datetime.now().isoformat()
    key = f"api:calls:{endpoint}:{timestamp[:10]}"  # Daily counter

    r.incr(key)
    r.expire(key, 2592000)  # 30 days retention

    # Log to audit trail
    audit_entry = {
        'timestamp': timestamp,
        'endpoint': endpoint,
        'paid': paid,
        'insight_id': insight_id
    }

    r.lpush("api:audit_trail", json.dumps(audit_entry))
    r.ltrim("api:audit_trail", 0, 999)  # Keep last 1000 entries


def generate_payment_request(amount_usd: float, service: str) -> Dict:
    """
    Generate x402 payment request for client.

    Args:
        amount_usd: Payment amount in USD
        service: Service identifier

    Returns:
        Payment request details
    """
    # Convert USD to SOL (mock rate: $200/SOL)
    SOL_PRICE_USD = 200.0
    amount_sol = amount_usd / SOL_PRICE_USD

    return {
        'protocol': 'x402',
        'network': 'solana',
        'address': WALLET_ADDRESS,
        'amount_usd': amount_usd,
        'amount_sol': round(amount_sol, 6),
        'currency': 'SOL',
        'service': service,
        'memo': f"cetws-api:{service}",
        'expires_at': int(datetime.now().timestamp()) + 600,  # 10 minutes
        'instructions': 'Send exact amount to address with memo in transaction'
    }


# ============================================================================
# API Endpoints
# ============================================================================

@app.route('/')
def index():
    """API index and documentation."""
    return jsonify({
        'name': 'CETWS Data Oracle API',
        'version': API_VERSION,
        'description': 'Israeli Government Data Insights for the Agent Economy',
        'wallet': WALLET_ADDRESS,
        'endpoints': {
            'POST /api/v1/insight/salary': 'Salary intelligence ($0.25)',
            'POST /api/v1/insight/real-estate': 'Real estate analytics ($0.15)',
            'POST /api/v1/insight/legal': 'Legal precedents ($0.20)',
            'POST /api/v1/query': 'RAG query (any topic) ($0.10)',
            'GET /api/v1/catalog': 'List available insights (free)',
            'GET /api/v1/stats': 'API usage statistics (free)'
        },
        'payment_methods': ['x402', 'direct-sol'],
        'documentation': 'https://github.com/cetws/data-oracle-api'
    })


@app.route('/api/v1/insight/salary', methods=['POST'])
def salary_insight():
    """
    Salary intelligence endpoint.

    Request body:
    {
        "job_title": "Software Engineer",
        "payment_signature": "5Qx..." (optional)
    }

    Response (with payment):
    {
        "insight_id": "abc123",
        "category": "salary",
        "insight": "...",
        "metadata": {...},
        "signature": "...",
        "timestamp": "..."
    }

    Response (without payment):
    {
        "error": "Payment required",
        "payment": {...}
    }
    """
    data = request.json or {}
    job_title = data.get('job_title')
    payment_sig = data.get('payment_signature') or request.headers.get('X-Payment-Signature')

    # Check payment
    PRICE = 0.25
    if payment_sig:
        if not verify_payment(payment_sig, PRICE):
            log_api_call('salary', paid=False)
            return jsonify({
                'error': 'Payment verification failed',
                'reason': 'Invalid or already used signature'
            }), 402
    else:
        # Return payment request
        log_api_call('salary', paid=False)
        return jsonify({
            'error': 'Payment required',
            'payment': generate_payment_request(PRICE, 'salary')
        }), 402

    # Payment verified - generate insight
    try:
        insight = engine.extract_salary_insights(job_title=job_title)

        log_api_call('salary', paid=True, insight_id=insight.insight_id)

        return jsonify({
            'insight_id': insight.insight_id,
            'category': insight.category,
            'insight': insight.refined_insight,
            'metadata': insight.metadata,
            'signature': insight.signature,
            'timestamp': insight.timestamp,
            'source': 'data.gov.il',
            'verified': True
        })

    except Exception as e:
        logger.error(f"Error generating salary insight: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/insight/real-estate', methods=['POST'])
def real_estate_insight():
    """
    Real estate market intelligence endpoint.

    Request body:
    {
        "city": "Tel Aviv",
        "payment_signature": "..."
    }
    """
    data = request.json or {}
    city = data.get('city')
    payment_sig = data.get('payment_signature') or request.headers.get('X-Payment-Signature')

    PRICE = 0.15

    if not payment_sig or not verify_payment(payment_sig, PRICE):
        log_api_call('real_estate', paid=False)
        return jsonify({
            'error': 'Payment required',
            'payment': generate_payment_request(PRICE, 'real_estate')
        }), 402

    try:
        insight = engine.extract_real_estate_insights(city=city)

        log_api_call('real_estate', paid=True, insight_id=insight.insight_id)

        return jsonify({
            'insight_id': insight.insight_id,
            'category': insight.category,
            'insight': insight.refined_insight,
            'metadata': insight.metadata,
            'signature': insight.signature,
            'timestamp': insight.timestamp,
            'source': 'data.gov.il',
            'verified': True
        })

    except Exception as e:
        logger.error(f"Error generating real estate insight: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/query', methods=['POST'])
def rag_query():
    """
    RAG-based query endpoint (any topic).

    Request body:
    {
        "query": "What is the average salary for teachers?",
        "payment_signature": "..."
    }
    """
    data = request.json or {}
    query = data.get('query')
    payment_sig = data.get('payment_signature') or request.headers.get('X-Payment-Signature')

    if not query:
        return jsonify({'error': 'Missing query parameter'}), 400

    PRICE = 0.10

    # Verify payment
    if not payment_sig or not verify_payment(payment_sig, PRICE):
        log_api_call('query', paid=False)
        return jsonify({
            'error': 'Payment required',
            'payment': generate_payment_request(PRICE, 'query')
        }), 402

    try:
        result = engine.query_insights(query, payment_signature=payment_sig)

        log_api_call('query', paid=True)

        return jsonify(result)

    except Exception as e:
        logger.error(f"Error processing query: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/catalog', methods=['GET'])
def catalog():
    """
    List available insight categories (free endpoint).

    Response:
    {
        "categories": [
            {
                "name": "salary",
                "description": "...",
                "price_usd": 0.25,
                "sample_queries": [...]
            },
            ...
        ]
    }
    """
    log_api_call('catalog', paid=False)

    return jsonify({
        'categories': [
            {
                'name': 'salary',
                'description': 'Israeli salary intelligence by job title, sector, and region',
                'price_usd': 0.25,
                'sample_queries': [
                    'Software Engineer salary',
                    'Teacher average compensation',
                    'Healthcare worker wages'
                ],
                'data_sources': ['Government salary databases', 'Public sector reports']
            },
            {
                'name': 'real_estate',
                'description': 'Real estate market analytics and pricing trends',
                'price_usd': 0.15,
                'sample_queries': [
                    'Tel Aviv apartment prices',
                    'Jerusalem housing market',
                    'Haifa real estate trends'
                ],
                'data_sources': ['Real Estate Registry', 'Transaction records']
            },
            {
                'name': 'legal',
                'description': 'Legal precedents and court decision analysis',
                'price_usd': 0.20,
                'sample_queries': [
                    'Labor law precedents',
                    'Contract disputes',
                    'Regulatory violations'
                ],
                'data_sources': ['Court system', 'Legal databases']
            },
            {
                'name': 'economic',
                'description': 'Economic indicators and CBS statistics',
                'price_usd': 0.12,
                'sample_queries': [
                    'Inflation trends',
                    'Employment statistics',
                    'GDP growth'
                ],
                'data_sources': ['Central Bureau of Statistics', 'Economic reports']
            }
        ],
        'payment_methods': ['x402', 'direct-sol'],
        'wallet_address': WALLET_ADDRESS
    })


@app.route('/api/v1/stats', methods=['GET'])
def stats():
    """
    API usage statistics (free endpoint).

    Response:
    {
        "total_calls_today": 147,
        "paid_calls_today": 89,
        "revenue_today_usd": 12.35,
        "top_endpoints": [...]
    }
    """
    log_api_call('stats', paid=False)

    today = datetime.now().strftime('%Y-%m-%d')

    # Get daily stats from Redis
    endpoints = ['salary', 'real_estate', 'legal', 'query', 'catalog', 'stats']
    total_calls = 0
    endpoint_stats = {}

    for endpoint in endpoints:
        key = f"api:calls:{endpoint}:{today}"
        calls = int(r.get(key) or 0)
        total_calls += calls
        endpoint_stats[endpoint] = calls

    # Calculate revenue (mock - need actual payment tracking)
    # Salary: $0.25, Real Estate: $0.15, Legal: $0.20, Query: $0.10
    revenue = (
        endpoint_stats['salary'] * 0.25 +
        endpoint_stats['real_estate'] * 0.15 +
        endpoint_stats.get('legal', 0) * 0.20 +
        endpoint_stats['query'] * 0.10
    )

    return jsonify({
        'date': today,
        'total_calls': total_calls,
        'endpoint_breakdown': endpoint_stats,
        'estimated_revenue_usd': round(revenue, 2),
        'wallet_address': WALLET_ADDRESS,
        'uptime': 'healthy'
    })


@app.route('/api/v1/payment/verify', methods=['POST'])
def verify_payment_endpoint():
    """
    Verify payment signature (utility endpoint).

    Request body:
    {
        "signature": "5Qx...",
        "amount_usd": 0.25
    }

    Response:
    {
        "valid": true/false,
        "already_used": true/false
    }
    """
    data = request.json or {}
    signature = data.get('signature')
    amount = data.get('amount_usd', 0.10)

    if not signature:
        return jsonify({'error': 'Missing signature'}), 400

    # Check if already used
    already_used = bool(r.get(f"x402:used:{signature}"))

    if already_used:
        return jsonify({
            'valid': False,
            'already_used': True,
            'message': 'Signature already used (replay attack prevented)'
        })

    # For demo, accept any signature format
    valid = len(signature) >= 16

    return jsonify({
        'valid': valid,
        'already_used': False,
        'amount_usd': amount,
        'wallet_address': WALLET_ADDRESS
    })


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({
        'error': 'Endpoint not found',
        'available_endpoints': [
            'POST /api/v1/insight/salary',
            'POST /api/v1/insight/real-estate',
            'POST /api/v1/query',
            'GET /api/v1/catalog',
            'GET /api/v1/stats'
        ]
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    logger.error(f"Internal error: {error}")
    return jsonify({'error': 'Internal server error'}), 500


# ============================================================================
# Startup
# ============================================================================

def initialize_server():
    """Initialize server on startup."""
    global WALLET_ADDRESS

    logger.info("="*60)
    logger.info("🚀 CETWS Agent API Server Starting...")
    logger.info("="*60)

    # Get wallet address
    try:
        WALLET_ADDRESS = ows.get_address()
        logger.info(f"✅ Wallet: {WALLET_ADDRESS}")
    except Exception as e:
        logger.error(f"❌ Failed to get wallet address: {e}")
        WALLET_ADDRESS = "WALLET_NOT_CONFIGURED"

    # Test DataGov connection
    try:
        packages = engine.connector.search_packages("משכורות", limit=1)
        logger.info(f"✅ DataGov connected ({len(packages)} test results)")
    except Exception as e:
        logger.warning(f"⚠️  DataGov connection issue: {e}")

    # Test Redis
    try:
        r.ping()
        logger.info("✅ Redis connected")
    except Exception as e:
        logger.error(f"❌ Redis connection failed: {e}")

    logger.info("="*60)
    logger.info("📡 API Server Ready")
    logger.info("="*60)
    logger.info(f"Version: {API_VERSION}")
    logger.info(f"Wallet: {WALLET_ADDRESS}")
    logger.info("Documentation: GET /")
    logger.info("="*60)


if __name__ == '__main__':
    initialize_server()

    # Run server
    app.run(
        host='0.0.0.0',
        port=8444,  # Different from trading bot (8443)
        debug=False,
        threaded=True
    )
