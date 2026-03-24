#!/bin/bash
# CETWS Data Oracle - Domain Setup Script
# Configures api.legalnexus.top, oracle.legalnexus.top, dashboard.legalnexus.top

set -e  # Exit on error

echo "════════════════════════════════════════════════════════════"
echo "  🌐 CETWS Data Oracle - Domain Setup"
echo "════════════════════════════════════════════════════════════"
echo ""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Configuration
SERVER_IP="76.13.14.82"
DOMAINS=("api.legalnexus.top" "oracle.legalnexus.top" "dashboard.legalnexus.top")
EMAIL="admin@legalnexus.top"  # For Let's Encrypt

echo -e "${BLUE}Step 1: Checking prerequisites...${NC}"

# Check if nginx is installed
if ! command -v nginx &> /dev/null; then
    echo -e "${YELLOW}Installing Nginx...${NC}"
    apt-get update
    apt-get install -y nginx
else
    echo -e "${GREEN}✓ Nginx installed${NC}"
fi

# Check if certbot is installed
if ! command -v certbot &> /dev/null; then
    echo -e "${YELLOW}Installing Certbot...${NC}"
    apt-get update
    apt-get install -y certbot python3-certbot-nginx
else
    echo -e "${GREEN}✓ Certbot installed${NC}"
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo -e "${BLUE}Step 2: DNS Configuration Check${NC}"
echo "════════════════════════════════════════════════════════════"
echo ""

echo "⚠️  MANUAL ACTION REQUIRED:"
echo ""
echo "Please add these DNS records to legalnexus.top:"
echo ""
for domain in "${DOMAINS[@]}"; do
    echo "  Type: A"
    echo "  Name: ${domain%%.*}"
    echo "  Value: $SERVER_IP"
    echo "  TTL: 300"
    echo ""
done

echo "Once DNS is configured, press Enter to continue..."
read -r

echo ""
echo "Checking DNS propagation..."
for domain in "${DOMAINS[@]}"; do
    echo -n "  Checking $domain... "
    dns_ip=$(dig +short "$domain" @8.8.8.8 | head -1)
    if [ "$dns_ip" == "$SERVER_IP" ]; then
        echo -e "${GREEN}✓ DNS OK${NC}"
    else
        echo -e "${RED}✗ DNS not propagated yet (got: $dns_ip, expected: $SERVER_IP)${NC}"
        echo -e "${YELLOW}  Wait 5 minutes and try again${NC}"
        exit 1
    fi
done

echo ""
echo "════════════════════════════════════════════════════════════"
echo -e "${BLUE}Step 3: Installing Nginx Configuration${NC}"
echo "════════════════════════════════════════════════════════════"
echo ""

# Backup existing config if exists
if [ -f /etc/nginx/sites-available/cetws-oracle ]; then
    cp /etc/nginx/sites-available/cetws-oracle /etc/nginx/sites-available/cetws-oracle.backup.$(date +%s)
    echo -e "${YELLOW}✓ Backed up existing config${NC}"
fi

# Copy new config (without SSL first)
cat > /etc/nginx/sites-available/cetws-oracle << 'EOF'
# CETWS Data Oracle - Nginx Configuration (HTTP only - before SSL)

# API Server - api.legalnexus.top
server {
    listen 80;
    listen [::]:80;
    server_name api.legalnexus.top;

    location / {
        proxy_pass http://127.0.0.1:8444;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # For Let's Encrypt verification
    location /.well-known/acme-challenge/ {
        root /var/www/html;
    }
}

# Landing Page - oracle.legalnexus.top
server {
    listen 80;
    listen [::]:80;
    server_name oracle.legalnexus.top;

    location / {
        proxy_pass http://127.0.0.1:8445;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /.well-known/acme-challenge/ {
        root /var/www/html;
    }
}

# Dashboard - dashboard.legalnexus.top
server {
    listen 80;
    listen [::]:80;
    server_name dashboard.legalnexus.top;

    location / {
        proxy_pass http://127.0.0.1:8446;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_buffering off;
    }

    location /.well-known/acme-challenge/ {
        root /var/www/html;
    }
}
EOF

# Enable site
ln -sf /etc/nginx/sites-available/cetws-oracle /etc/nginx/sites-enabled/

# Test nginx config
echo -n "Testing Nginx configuration... "
if nginx -t 2>&1 | grep -q "successful"; then
    echo -e "${GREEN}✓ OK${NC}"
else
    echo -e "${RED}✗ FAILED${NC}"
    nginx -t
    exit 1
fi

# Reload nginx
systemctl reload nginx
echo -e "${GREEN}✓ Nginx reloaded${NC}"

echo ""
echo "════════════════════════════════════════════════════════════"
echo -e "${BLUE}Step 4: Obtaining SSL Certificates${NC}"
echo "════════════════════════════════════════════════════════════"
echo ""

# Get SSL certs for all domains
for domain in "${DOMAINS[@]}"; do
    echo -e "${YELLOW}Obtaining certificate for $domain...${NC}"

    certbot --nginx \
        -d "$domain" \
        --non-interactive \
        --agree-tos \
        --email "$EMAIL" \
        --redirect \
        --hsts \
        --staple-ocsp

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ SSL certificate obtained for $domain${NC}"
    else
        echo -e "${RED}✗ Failed to get SSL for $domain${NC}"
        exit 1
    fi

    echo ""
done

echo ""
echo "════════════════════════════════════════════════════════════"
echo -e "${BLUE}Step 5: Final Configuration${NC}"
echo "════════════════════════════════════════════════════════════"
echo ""

# Update API_BASE in dashboard service
sed -i 's|API_BASE=http://localhost:8444|API_BASE=https://api.legalnexus.top|g' /etc/systemd/system/cetws-dashboard.service

# Reload systemd
systemctl daemon-reload
systemctl restart cetws-dashboard

echo -e "${GREEN}✓ Services updated${NC}"

# Test all domains
echo ""
echo "Testing all domains..."
for domain in "${DOMAINS[@]}"; do
    echo -n "  $domain... "
    status=$(curl -s -o /dev/null -w "%{http_code}" "https://$domain" || echo "000")
    if [ "$status" == "200" ] || [ "$status" == "301" ] || [ "$status" == "302" ]; then
        echo -e "${GREEN}✓ HTTP $status${NC}"
    else
        echo -e "${YELLOW}⚠ HTTP $status${NC}"
    fi
done

echo ""
echo "════════════════════════════════════════════════════════════"
echo -e "${GREEN}  ✅ DOMAIN SETUP COMPLETE!${NC}"
echo "════════════════════════════════════════════════════════════"
echo ""
echo "🌐 Your CETWS Data Oracle is now available at:"
echo ""
echo "  API Server:       https://api.legalnexus.top"
echo "  Landing Page:     https://oracle.legalnexus.top"
echo "  Command Center:   https://dashboard.legalnexus.top"
echo ""
echo "🔐 SSL certificates will auto-renew via certbot."
echo ""
echo "🧪 Test the API:"
echo "  curl https://api.legalnexus.top/api/v1/catalog"
echo ""
echo "════════════════════════════════════════════════════════════"
