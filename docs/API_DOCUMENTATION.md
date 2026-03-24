# CETWS Data Oracle - API Documentation

## Base URL
```
https://api.legalnexus.top
```

## Authentication
Currently open API. x402 payment protocol for commercial use.

## Endpoints

### GET /
Returns API information and version.

### GET /api/v1/catalog
List all available services and pricing.

### POST /api/v1/insight/salary
Get salary intelligence data.

**Request:**
```json
{
  "job_title": "Software Engineer",
  "sector": "Technology",
  "region": "Tel Aviv"
}
```

**Response:**
```json
{
  "insight": "Average salary data...",
  "price_usd": 0.25,
  "payment": {
    "protocol": "x402",
    "address": "...",
    "amount_sol": 0.00125
  }
}
```

### POST /api/v1/insight/real-estate
Get real estate analytics.

### POST /api/v1/query
RAG query for any Israeli govt dataset.

See full API docs at: https://oracle.legalnexus.top
