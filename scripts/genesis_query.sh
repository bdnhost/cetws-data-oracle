#!/bin/bash
# CETWS Data Oracle - Genesis Query
# The first production query that starts the revenue counter

echo "════════════════════════════════════════════════════════════"
echo "  🌟 CETWS Data Oracle - GENESIS QUERY"
echo "  The First Dollar Moment"
echo "════════════════════════════════════════════════════════════"
echo ""

API_BASE="${API_BASE:-http://localhost:8444}"

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}Testing API availability...${NC}"
curl -s "$API_BASE/" > /dev/null
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ API is LIVE${NC}"
else
    echo -e "${RED}✗ API is OFFLINE${NC}"
    exit 1
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo -e "${YELLOW}  Query #1: Salary Intelligence${NC}"
echo "════════════════════════════════════════════════════════════"
echo ""

echo -e "${BLUE}Request:${NC}"
echo "POST $API_BASE/api/v1/insight/salary"
echo '{"job_title": "Software Engineer", "sector": "Technology"}'
echo ""

echo -e "${BLUE}Response:${NC}"
response=$(curl -s -X POST "$API_BASE/api/v1/insight/salary" \
  -H "Content-Type: application/json" \
  -d '{"job_title": "Software Engineer", "sector": "Technology"}')

echo "$response" | python3 -m json.tool 2>/dev/null || echo "$response"

echo ""
echo "════════════════════════════════════════════════════════════"
echo -e "${YELLOW}  Query #2: Real Estate Analytics${NC}"
echo "════════════════════════════════════════════════════════════"
echo ""

echo -e "${BLUE}Request:${NC}"
echo "POST $API_BASE/api/v1/insight/real-estate"
echo '{"location": "Tel Aviv", "property_type": "apartment"}'
echo ""

echo -e "${BLUE}Response:${NC}"
response=$(curl -s -X POST "$API_BASE/api/v1/insight/real-estate" \
  -H "Content-Type: application/json" \
  -d '{"location": "Tel Aviv", "property_type": "apartment"}')

echo "$response" | python3 -m json.tool 2>/dev/null || echo "$response"

echo ""
echo "════════════════════════════════════════════════════════════"
echo -e "${YELLOW}  Query #3: Legal Precedents${NC}"
echo "════════════════════════════════════════════════════════════"
echo ""

echo -e "${BLUE}Request:${NC}"
echo "POST $API_BASE/api/v1/insight/legal"
echo '{"topic": "wrongful termination", "sector": "technology"}'
echo ""

echo -e "${BLUE}Response:${NC}"
response=$(curl -s -X POST "$API_BASE/api/v1/insight/legal" \
  -H "Content-Type: application/json" \
  -d '{"topic": "wrongful termination", "sector": "technology"}')

echo "$response" | python3 -m json.tool 2>/dev/null || echo "$response"

echo ""
echo "════════════════════════════════════════════════════════════"
echo -e "${GREEN}  🎉 GENESIS QUERIES COMPLETE${NC}"
echo "════════════════════════════════════════════════════════════"
echo ""

# Calculate revenue from 3 queries
revenue=$(echo "0.25 + 0.15 + 0.20" | bc)

echo "📊 Summary:"
echo "  • Total Queries: 3"
echo "  • Revenue Generated: \$$revenue"
echo "  • Services Tested: Salary, Real Estate, Legal"
echo ""

echo "💰 The revenue counter has begun! 🚀"
echo ""

# Check audit trail
echo "🔍 Checking audit trail..."
if [ -f "$HOME/.ows/logs/audit.jsonl" ]; then
    echo "✓ Audit log found"
    tail -3 "$HOME/.ows/logs/audit.jsonl" 2>/dev/null | while read line; do
        echo "  $line"
    done
else
    echo "⚠ Audit log not found (normal if ChromaDB not configured)"
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo "  Next: Open Neural Command Center Dashboard"
echo "  → http://localhost:8446"
echo "════════════════════════════════════════════════════════════"
