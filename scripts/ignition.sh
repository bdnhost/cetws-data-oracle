#!/usr/bin/env bash
#
# CETWS - IGNITION SEQUENCE
# =========================
#
# The complete production activation script.
# Transforms trading bot → autonomous data oracle.
#
# Author: CETWS Team
# Version: 1.0.0
# Date: 2026-03-24
#
# WARNING: This is a one-way operation. Seed backup is CRITICAL.

set -e  # Exit on error

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
SERVER="root@mail.legalnexus.top"
DEPLOY_PATH="/opt/neural-trade"
WALLET_NAME="cetws-bot"
OWS_BIN="/root/.ows/bin/ows"
TARGET_BALANCE=0.2  # SOL

# Banner
echo -e "${MAGENTA}"
cat << "EOF"
╔═══════════════════════════════════════════════════════════╗
║                                                           ║
║            🚀 CETWS IGNITION SEQUENCE 🚀                 ║
║                                                           ║
║        "From Trading Bot to Data Oracle"                 ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝
EOF
echo -e "${NC}"

echo -e "${CYAN}Version: 1.0.0${NC}"
echo -e "${CYAN}Date: $(date)${NC}"
echo -e "${CYAN}Target: Production Mainnet${NC}"
echo ""

# Safety check
echo -e "${YELLOW}⚠️  WARNING: This is a production deployment.${NC}"
echo -e "${YELLOW}    Ensure you have backed up all critical data.${NC}"
echo ""
read -p "Continue? (yes/no): " CONFIRM

if [ "$CONFIRM" != "yes" ]; then
    echo -e "${RED}Aborted by user.${NC}"
    exit 1
fi

# ============================================================================
# PHASE 1: PRE-FLIGHT CHECKS
# ============================================================================

echo ""
echo -e "${BLUE}╔═══════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  PHASE 1: Pre-Flight Checks                               ║${NC}"
echo -e "${BLUE}╚═══════════════════════════════════════════════════════════╝${NC}"
echo ""

# Check SSH connection
echo -n "Checking SSH connection... "
if ssh -q $SERVER exit; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗${NC}"
    echo -e "${RED}Cannot connect to $SERVER${NC}"
    exit 1
fi

# Check Python
echo -n "Checking Python 3... "
PYTHON_VERSION=$(ssh $SERVER "python3 --version 2>&1 | awk '{print \$2}'")
echo -e "${GREEN}✓ ($PYTHON_VERSION)${NC}"

# Check Redis
echo -n "Checking Redis... "
if ssh $SERVER "redis-cli -p 6399 ping 2>/dev/null | grep -q PONG"; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${YELLOW}⚠️  (not responding)${NC}"
fi

# Check OWS installation
echo -n "Checking OpenWallet Standard... "
if ssh $SERVER "test -f $OWS_BIN"; then
    OWS_VERSION=$(ssh $SERVER "$OWS_BIN --version 2>&1 || echo 'installed'")
    echo -e "${GREEN}✓ ($OWS_VERSION)${NC}"
else
    echo -e "${RED}✗${NC}"
    echo -e "${RED}OWS not found at $OWS_BIN${NC}"
    exit 1
fi

# Check wallet exists
echo -n "Checking wallet '$WALLET_NAME'... "
if ssh $SERVER "$OWS_BIN wallet list 2>&1 | grep -q $WALLET_NAME"; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗${NC}"
    echo -e "${RED}Wallet '$WALLET_NAME' not found${NC}"
    exit 1
fi

# Check existing services
echo ""
echo "Existing CETWS services:"
SERVICES=(
    "cetws-trailing-stop"
    "cetws-action-engine"
    "cetws-news-intel"
    "cetws-market-intel"
    "cetws-trader-brain"
    "cetws-telegram"
    "cetws-wallet-manager"
)

ACTIVE_COUNT=0
for service in "${SERVICES[@]}"; do
    if ssh $SERVER "systemctl is-active --quiet $service 2>/dev/null"; then
        echo -e "  ${GREEN}✓${NC} $service"
        ((ACTIVE_COUNT++))
    else
        echo -e "  ${YELLOW}○${NC} $service (not running)"
    fi
done

echo ""
echo -e "Active services: ${GREEN}$ACTIVE_COUNT/${#SERVICES[@]}${NC}"

# ============================================================================
# PHASE 2: WALLET FUNDING CHECK
# ============================================================================

echo ""
echo -e "${BLUE}╔═══════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  PHASE 2: Wallet Funding Check                            ║${NC}"
echo -e "${BLUE}╚═══════════════════════════════════════════════════════════╝${NC}"
echo ""

echo "Checking wallet balance..."
WALLET_OUTPUT=$(ssh $SERVER "$OWS_BIN balance --wallet $WALLET_NAME 2>&1")

# Extract SOL balance (parsing is tricky, so we'll show full output)
echo "$WALLET_OUTPUT"

# Parse balance (attempt)
BALANCE=$(echo "$WALLET_OUTPUT" | grep -oP '\d+\.\d+(?=\s*SOL)' | head -1 || echo "0")

echo ""
echo -e "Current balance: ${CYAN}$BALANCE SOL${NC}"
echo -e "Target balance:  ${CYAN}$TARGET_BALANCE SOL${NC}"

if (( $(echo "$BALANCE < $TARGET_BALANCE" | bc -l) )); then
    echo -e "${YELLOW}⚠️  Insufficient funds!${NC}"
    echo ""
    echo -e "${YELLOW}Please transfer ${CYAN}$TARGET_BALANCE SOL${YELLOW} to:${NC}"
    WALLET_ADDRESS=$(ssh $SERVER "$OWS_BIN balance --wallet $WALLET_NAME 2>&1 | grep -oE '[1-9A-HJ-NP-Za-km-z]{32,44}' | head -1 || echo 'ADDRESS_NOT_FOUND'")
    echo -e "${CYAN}$WALLET_ADDRESS${NC}"
    echo ""
    echo "You can transfer from:"
    echo "  • Binance/Coinbase (Withdraw → Solana)"
    echo "  • Phantom/Solflare wallet"
    echo "  • Another Solana wallet"
    echo ""
    echo "Verify at: https://solscan.io/account/$WALLET_ADDRESS"
    echo ""
    read -p "Press Enter after transferring funds..."

    # Re-check balance
    echo ""
    echo "Re-checking balance..."
    ssh $SERVER "$OWS_BIN balance --wallet $WALLET_NAME"

    echo ""
    read -p "Is the wallet funded? (yes/no): " FUNDED
    if [ "$FUNDED" != "yes" ]; then
        echo -e "${RED}Aborting. Please fund wallet first.${NC}"
        exit 1
    fi
else
    echo -e "${GREEN}✓ Wallet sufficiently funded${NC}"
fi

# ============================================================================
# PHASE 3: CONFIGURATION UPDATE
# ============================================================================

echo ""
echo -e "${BLUE}╔═══════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  PHASE 3: Configuration Update                            ║${NC}"
echo -e "${BLUE}╚═══════════════════════════════════════════════════════════╝${NC}"
echo ""

echo "Checking .env.wallet configuration..."

# Check if required variables are set
ENV_VARS=(
    "COLD_WALLET_SOL"
    "OPENROUTER_API_KEY"
    "BINANCE_API_KEY"
    "BINANCE_SECRET_KEY"
)

MISSING_VARS=()

for var in "${ENV_VARS[@]}"; do
    VALUE=$(ssh $SERVER "grep '^$var=' $DEPLOY_PATH/.env.wallet 2>/dev/null | cut -d'=' -f2")

    if [ -z "$VALUE" ] || [ "$VALUE" == "REPLACE_WITH_YOUR_COLD_WALLET_ADDRESS" ] || [ "$VALUE" == "YOUR_ACTUAL_COLD_WALLET_ADDRESS" ]; then
        echo -e "  ${RED}✗${NC} $var (not configured)"
        MISSING_VARS+=("$var")
    else
        # Mask sensitive values
        MASKED="${VALUE:0:8}...${VALUE: -4}"
        echo -e "  ${GREEN}✓${NC} $var ($MASKED)"
    fi
done

if [ ${#MISSING_VARS[@]} -gt 0 ]; then
    echo ""
    echo -e "${YELLOW}⚠️  Configuration incomplete!${NC}"
    echo ""
    echo "Missing/invalid variables:"
    for var in "${MISSING_VARS[@]}"; do
        echo "  • $var"
    done
    echo ""
    echo "Please update: ssh $SERVER nano $DEPLOY_PATH/.env.wallet"
    echo ""
    read -p "Configuration updated? (yes/no): " CONFIGURED
    if [ "$CONFIGURED" != "yes" ]; then
        echo -e "${RED}Aborting. Please complete configuration.${NC}"
        exit 1
    fi
else
    echo -e "${GREEN}✓ All required variables configured${NC}"
fi

# ============================================================================
# PHASE 4: SEED PHRASE BACKUP
# ============================================================================

echo ""
echo -e "${BLUE}╔═══════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  PHASE 4: Seed Phrase Backup (CRITICAL!)                  ║${NC}"
echo -e "${BLUE}╚═══════════════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "${RED}⚠️  CRITICAL: This is your ONLY chance to backup the seed phrase.${NC}"
echo -e "${RED}    Without it, ALL FUNDS will be PERMANENTLY LOST if server fails.${NC}"
echo ""

# Check if seed already backed up
if ssh $SERVER "test -f $DEPLOY_PATH/.seed_backup_confirmed"; then
    BACKUP_DATE=$(ssh $SERVER "cat $DEPLOY_PATH/.seed_backup_confirmed | jq -r '.timestamp'")
    echo -e "${GREEN}✓ Seed backup confirmed on: $BACKUP_DATE${NC}"
    echo ""
    read -p "Do you want to view the seed phrase again? (yes/no): " VIEW_SEED
else
    VIEW_SEED="yes"
fi

if [ "$VIEW_SEED" == "yes" ]; then
    echo ""
    echo -e "${YELLOW}╔═══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${YELLOW}║         SEED PHRASE - WRITE THIS DOWN ON PAPER           ║${NC}"
    echo -e "${YELLOW}╚═══════════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo "Running: $OWS_BIN wallet export --wallet $WALLET_NAME"
    echo ""

    ssh $SERVER "$OWS_BIN wallet export --wallet $WALLET_NAME 2>&1 || echo 'ERROR: Could not export wallet'"

    echo ""
    echo -e "${YELLOW}╔═══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${YELLOW}║                      END OF SEED PHRASE                   ║${NC}"
    echo -e "${YELLOW}╚═══════════════════════════════════════════════════════════╝${NC}"
    echo ""

    echo "Backup checklist:"
    echo "  [ ] Written down on paper (NOT digital)"
    echo "  [ ] Stored in 2-3 secure locations"
    echo "  [ ] Never photographed or emailed"
    echo "  [ ] Verified by reading back"
    echo ""

    read -p "Have you securely backed up your seed phrase? (yes/no): " BACKED_UP

    if [ "$BACKED_UP" != "yes" ]; then
        echo -e "${RED}Aborting. Cannot proceed without seed backup.${NC}"
        exit 1
    fi

    # Create confirmation flag
    ssh $SERVER "echo '{\"confirmed\":true,\"timestamp\":\"$(date -Iseconds)\"}' > $DEPLOY_PATH/.seed_backup_confirmed"
    echo -e "${GREEN}✓ Seed backup confirmed${NC}"
fi

# ============================================================================
# PHASE 5: DEPLOY DATA ORACLE
# ============================================================================

echo ""
echo -e "${BLUE}╔═══════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  PHASE 5: Deploy Data Oracle                              ║${NC}"
echo -e "${BLUE}╚═══════════════════════════════════════════════════════════╝${NC}"
echo ""

echo "Uploading files..."

FILES=(
    "datagov_insight_engine.py"
    "agent_api_server.py"
    "ows_policy_production.json"
    "cetws-data-oracle.service"
)

for file in "${FILES[@]}"; do
    if [ -f "$file" ]; then
        echo -n "  Uploading $file... "
        scp -q "$file" $SERVER:$DEPLOY_PATH/
        echo -e "${GREEN}✓${NC}"
    else
        echo -e "  ${YELLOW}⚠️  $file not found locally (skipping)${NC}"
    fi
done

# Copy production policy to replace existing
echo -n "  Updating ows_policy.json... "
ssh $SERVER "cp $DEPLOY_PATH/ows_policy_production.json $DEPLOY_PATH/ows_policy.json"
echo -e "${GREEN}✓${NC}"

# Install Python dependencies
echo ""
echo "Installing Python dependencies..."
ssh $SERVER "pip3 install --quiet flask flask-cors chromadb openai redis 2>&1 | tail -3"
echo -e "${GREEN}✓ Dependencies installed${NC}"

# Install systemd service
echo ""
echo "Installing systemd service..."
ssh $SERVER "cp $DEPLOY_PATH/cetws-data-oracle.service /etc/systemd/system/"
ssh $SERVER "systemctl daemon-reload"
ssh $SERVER "systemctl enable cetws-data-oracle"
echo -e "${GREEN}✓ Service installed${NC}"

# ============================================================================
# PHASE 6: ACTIVATION
# ============================================================================

echo ""
echo -e "${BLUE}╔═══════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  PHASE 6: Production Activation                           ║${NC}"
echo -e "${BLUE}╚═══════════════════════════════════════════════════════════╝${NC}"
echo ""

echo "Running production checklist..."
echo ""

ssh $SERVER "cd $DEPLOY_PATH && python3 production_checklist.py"

echo ""
read -p "All checks passed? (yes/no): " CHECKS_PASSED

if [ "$CHECKS_PASSED" != "yes" ]; then
    echo -e "${RED}Aborting. Please resolve issues first.${NC}"
    exit 1
fi

# ============================================================================
# PHASE 7: START SERVICES
# ============================================================================

echo ""
echo -e "${BLUE}╔═══════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  PHASE 7: Start Services                                  ║${NC}"
echo -e "${BLUE}╚═══════════════════════════════════════════════════════════╝${NC}"
echo ""

echo "Starting Data Oracle service..."
ssh $SERVER "systemctl start cetws-data-oracle"
sleep 3

echo "Checking service status..."
ssh $SERVER "systemctl status cetws-data-oracle --no-pager | head -15"

echo ""
if ssh $SERVER "systemctl is-active --quiet cetws-data-oracle"; then
    echo -e "${GREEN}✓ Data Oracle is running${NC}"
else
    echo -e "${RED}✗ Data Oracle failed to start${NC}"
    echo ""
    echo "Check logs:"
    echo "  journalctl -u cetws-data-oracle -n 50"
    exit 1
fi

# ============================================================================
# PHASE 8: VERIFICATION
# ============================================================================

echo ""
echo -e "${BLUE}╔═══════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  PHASE 8: Verification                                    ║${NC}"
echo -e "${BLUE}╚═══════════════════════════════════════════════════════════╝${NC}"
echo ""

echo "Testing API endpoints..."

# Test root endpoint
echo -n "  Testing GET /... "
if ssh $SERVER "curl -s http://localhost:8444/ | grep -q 'CETWS Data Oracle'"; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗${NC}"
fi

# Test catalog endpoint
echo -n "  Testing GET /api/v1/catalog... "
if ssh $SERVER "curl -s http://localhost:8444/api/v1/catalog | grep -q 'categories'"; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗${NC}"
fi

# Test stats endpoint
echo -n "  Testing GET /api/v1/stats... "
if ssh $SERVER "curl -s http://localhost:8444/api/v1/stats | grep -q 'date'"; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗${NC}"
fi

# ============================================================================
# IGNITION COMPLETE
# ============================================================================

echo ""
echo -e "${GREEN}╔═══════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║                                                           ║${NC}"
echo -e "${GREEN}║            🎉 IGNITION COMPLETE! 🎉                      ║${NC}"
echo -e "${GREEN}║                                                           ║${NC}"
echo -e "${GREEN}║     CETWS is now a Fully Operational Data Oracle         ║${NC}"
echo -e "${GREEN}║                                                           ║${NC}"
echo -e "${GREEN}╚═══════════════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "${CYAN}🌐 System Status:${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Show all services
ALL_SERVICES=(
    "cetws-trailing-stop"
    "cetws-action-engine"
    "cetws-news-intel"
    "cetws-market-intel"
    "cetws-trader-brain"
    "cetws-telegram"
    "cetws-wallet-manager"
    "cetws-data-oracle"
)

RUNNING_COUNT=0
for service in "${ALL_SERVICES[@]}"; do
    if ssh $SERVER "systemctl is-active --quiet $service 2>/dev/null"; then
        echo -e "  ${GREEN}✓${NC} $service"
        ((RUNNING_COUNT++))
    else
        echo -e "  ${YELLOW}○${NC} $service"
    fi
done

echo ""
echo -e "Running: ${GREEN}$RUNNING_COUNT/${#ALL_SERVICES[@]}${NC} services"

# Show wallet
echo ""
echo -e "${CYAN}💰 Wallet Status:${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
WALLET_ADDRESS=$(ssh $SERVER "$OWS_BIN balance --wallet $WALLET_NAME 2>&1 | grep -oE '[1-9A-HJ-NP-Za-km-z]{32,44}' | head -1")
echo -e "  Address: ${CYAN}$WALLET_ADDRESS${NC}"
echo -e "  Balance: ${CYAN}$BALANCE SOL${NC}"
echo -e "  Verify:  https://solscan.io/account/$WALLET_ADDRESS"

# Show API
echo ""
echo -e "${CYAN}📡 Data Oracle API:${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "  Endpoint: ${CYAN}http://localhost:8444${NC}"
echo -e "  Status:   ${GREEN}LIVE${NC}"
echo -e "  Documentation: GET /"

# Show next steps
echo ""
echo -e "${CYAN}🚀 Next Steps:${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  1. Test first query:"
echo "     curl http://localhost:8444/api/v1/catalog"
echo ""
echo "  2. Monitor logs:"
echo "     tail -f $DEPLOY_PATH/logs/data_oracle.log"
echo ""
echo "  3. Check trading bot:"
echo "     python3 $DEPLOY_PATH/eye.py"
echo ""
echo "  4. Register with BOLT Marketplace"
echo ""
echo "  5. Integrate with SalaryLens"

echo ""
echo -e "${MAGENTA}╔═══════════════════════════════════════════════════════════╗${NC}"
echo -e "${MAGENTA}║  "The transition from a passive trading script to an     ║${NC}"
echo -e "${MAGENTA}║   Autonomous Economic Agent is complete."                ║${NC}"
echo -e "${MAGENTA}╚═══════════════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "${CYAN}Timestamp: $(date)${NC}"
echo -e "${CYAN}Version: 1.0.0${NC}"
echo ""
