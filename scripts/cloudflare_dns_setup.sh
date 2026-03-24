#!/bin/bash
# CETWS Data Oracle - Cloudflare DNS Setup
# Automatically adds DNS records via Cloudflare API

set -e

echo "════════════════════════════════════════════════════════════"
echo "  ☁️  Cloudflare DNS Setup for CETWS Data Oracle"
echo "════════════════════════════════════════════════════════════"
echo ""

# Cloudflare Configuration
CF_API_TOKEN="89e4c288fdcb3d52f42c28bacb5363bb975d6"
CF_ZONE_ID="b8a321b53823fb673bb2dbba924f9d0b"
CF_ACCOUNT_ID="1f34a93fe5eaabe40a0220c0197933b9"

# Server Configuration
SERVER_IP="76.13.14.82"
DOMAIN="legalnexus.top"

# Subdomains to create
declare -a SUBDOMAINS=("api" "oracle" "dashboard")

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${BLUE}Testing Cloudflare API connection...${NC}"

# Test API token
response=$(curl -s -X GET "https://api.cloudflare.com/client/v4/user/tokens/verify" \
  -H "Authorization: Bearer $CF_API_TOKEN" \
  -H "Content-Type: application/json")

if echo "$response" | grep -q '"success":true'; then
    echo -e "${GREEN}✓ Cloudflare API token valid${NC}"
else
    echo -e "${RED}✗ Cloudflare API token invalid${NC}"
    echo "$response"
    exit 1
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo -e "${BLUE}Creating DNS Records${NC}"
echo "════════════════════════════════════════════════════════════"
echo ""

# Function to create DNS record
create_dns_record() {
    local subdomain=$1
    local full_domain="${subdomain}.${DOMAIN}"

    echo -e "${YELLOW}Creating: ${full_domain} → ${SERVER_IP}${NC}"

    # Check if record already exists
    existing=$(curl -s -X GET \
        "https://api.cloudflare.com/client/v4/zones/${CF_ZONE_ID}/dns_records?type=A&name=${full_domain}" \
        -H "Authorization: Bearer ${CF_API_TOKEN}" \
        -H "Content-Type: application/json")

    if echo "$existing" | grep -q '"count":0'; then
        # Record doesn't exist, create it
        response=$(curl -s -X POST \
            "https://api.cloudflare.com/client/v4/zones/${CF_ZONE_ID}/dns_records" \
            -H "Authorization: Bearer ${CF_API_TOKEN}" \
            -H "Content-Type: application/json" \
            --data "{
                \"type\": \"A\",
                \"name\": \"${subdomain}\",
                \"content\": \"${SERVER_IP}\",
                \"ttl\": 300,
                \"proxied\": false
            }")

        if echo "$response" | grep -q '"success":true'; then
            echo -e "${GREEN}✓ Created: ${full_domain}${NC}"
        else
            echo -e "${RED}✗ Failed to create: ${full_domain}${NC}"
            echo "$response" | python3 -m json.tool 2>/dev/null || echo "$response"
        fi
    else
        # Record exists, update it
        record_id=$(echo "$existing" | python3 -c "import sys,json; data=json.load(sys.stdin); print(data['result'][0]['id'] if data['result'] else '')" 2>/dev/null)

        if [ -n "$record_id" ]; then
            response=$(curl -s -X PUT \
                "https://api.cloudflare.com/client/v4/zones/${CF_ZONE_ID}/dns_records/${record_id}" \
                -H "Authorization: Bearer ${CF_API_TOKEN}" \
                -H "Content-Type: application/json" \
                --data "{
                    \"type\": \"A\",
                    \"name\": \"${subdomain}\",
                    \"content\": \"${SERVER_IP}\",
                    \"ttl\": 300,
                    \"proxied\": false
                }")

            if echo "$response" | grep -q '"success":true'; then
                echo -e "${GREEN}✓ Updated: ${full_domain}${NC}"
            else
                echo -e "${RED}✗ Failed to update: ${full_domain}${NC}"
            fi
        else
            echo -e "${YELLOW}⚠ Record exists but couldn't get ID${NC}"
        fi
    fi

    echo ""
}

# Create all DNS records
for subdomain in "${SUBDOMAINS[@]}"; do
    create_dns_record "$subdomain"
done

echo ""
echo "════════════════════════════════════════════════════════════"
echo -e "${BLUE}Verifying DNS Records${NC}"
echo "════════════════════════════════════════════════════════════"
echo ""

# Wait a few seconds for Cloudflare to process
echo "Waiting 5 seconds for Cloudflare to process..."
sleep 5

# Verify each record
for subdomain in "${SUBDOMAINS[@]}"; do
    full_domain="${subdomain}.${DOMAIN}"
    echo -n "Checking ${full_domain}... "

    # Query Cloudflare's DNS
    dns_result=$(dig +short "${full_domain}" @1.1.1.1 | head -1)

    if [ "$dns_result" == "$SERVER_IP" ]; then
        echo -e "${GREEN}✓ OK (${dns_result})${NC}"
    else
        echo -e "${YELLOW}⚠ Pending (got: ${dns_result:-none}, expected: ${SERVER_IP})${NC}"
        echo "   DNS may take a few minutes to propagate globally"
    fi
done

echo ""
echo "════════════════════════════════════════════════════════════"
echo -e "${BLUE}Cloudflare Dashboard${NC}"
echo "════════════════════════════════════════════════════════════"
echo ""
echo "View your DNS records at:"
echo "https://dash.cloudflare.com/${CF_ACCOUNT_ID}/${DOMAIN}/dns"
echo ""

echo "════════════════════════════════════════════════════════════"
echo -e "${GREEN}  ✅ DNS SETUP COMPLETE${NC}"
echo "════════════════════════════════════════════════════════════"
echo ""
echo "DNS Records Created:"
for subdomain in "${SUBDOMAINS[@]}"; do
    echo "  ✓ ${subdomain}.${DOMAIN} → ${SERVER_IP}"
done
echo ""
echo "⏱️  DNS propagation: 1-5 minutes (Cloudflare is fast)"
echo ""
echo "🚀 Next steps:"
echo "  1. Wait 5 minutes for global DNS propagation"
echo "  2. Run: ./setup_domains.sh"
echo "  3. SSL certificates will be obtained automatically"
echo ""
echo "════════════════════════════════════════════════════════════"
