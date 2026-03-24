#!/bin/bash
# CETWS Data Oracle - Cold Email Sender
# Uses server's Postfix to send emails

set -e

echo "════════════════════════════════════════════════════════════"
echo "  📧 CETWS Data Oracle - Cold Email Campaign"
echo "════════════════════════════════════════════════════════════"
echo ""

# Configuration
FROM_EMAIL="oracle@legalnexus.top"
FROM_NAME="CETWS Data Oracle"
REPLY_TO="yaaqovb@gmail.com"

# Function to send email
send_email() {
    local to_email="$1"
    local to_name="$2"
    local subject="$3"
    local body="$4"

    echo "Sending to: $to_name <$to_email>"

    # Create email with proper headers
    cat <<EOF | /usr/sbin/sendmail -t
From: $FROM_NAME <$FROM_EMAIL>
To: $to_name <$to_email>
Reply-To: $REPLY_TO
Subject: $subject
Content-Type: text/plain; charset=UTF-8
MIME-Version: 1.0

$body

---
CETWS Data Oracle
Israeli Government Data for AI Agents
🔗 https://oracle.legalnexus.top
📊 https://api.legalnexus.top
EOF

    if [ $? -eq 0 ]; then
        echo "✓ Email sent successfully"
    else
        echo "✗ Failed to send email"
    fi

    echo ""
}

# Email Template 1: HR Tech (Salary Benchmarking)
send_email_drushim() {
    send_email \
        "contact@drushim.co.il" \
        "Drushim Product Team" \
        "Give your users instant salary benchmarks (Israeli Ministry of Finance data)" \
        "Hi Drushim Team,

I noticed Drushim helps job seekers with their career search. Quick question:

Do you currently provide salary benchmarking data to your users?

We just launched an API that gives instant access to Israeli government salary data:
• 📊 Official Ministry of Finance records
• 🎯 Filterable by job title, sector, region
• ⚡ Sub-second response time
• 💰 \$0.25 per query (no monthly fee)

Example use case for Drushim:
When a candidate views a \"Software Engineer in Tel Aviv\" job → show them: \"Market range: ₪8,000-35,000/month, Average: ₪18,500 (based on Ministry of Finance data)\"

3-minute integration:
curl -X POST https://api.legalnexus.top/api/v1/insight/salary \\
  -H \"Content-Type: application/json\" \\
  -d '{\"job_title\":\"Software Engineer\"}'

This could make Drushim the most trusted salary data source in Israel.

Would you be open to a 10-minute demo this week?

We're offering the first 100 users 50% off for 3 months.

Best regards"
}

# Email Template 2: Real Estate (Yad2)
send_email_yad2() {
    send_email \
        "info@yad2.co.il" \
        "Yad2 Product Team" \
        "Land Registry data API for property valuations" \
        "Hi Yad2 Team,

Impressive work with Yad2 - it's the go-to platform for real estate in Israel!

Quick idea: What if every listing showed \"Recent sales in this area\"?

We just launched an API with Israeli Land Registry transaction data:
• 🏠 Actual sale prices (not estimates)
• 📍 Neighborhood-level trends
• 📊 Price per sqm, avg/median
• ⚡ Real-time updates

Example integration:
User views 3-room apartment in Florentin → Show:
\"Recent 3-room sales in Florentin: ₪2.5M avg (₪28K/sqm), based on 47 Land Registry transactions\"

Why this matters:
• Builds trust (official government data)
• Reduces price negotiations
• Increases time-on-site

Pricing: \$0.15 per query, no monthly fee.

Can I show you a 5-minute demo?

Best regards"
}

# Email Template 3: Legal Tech
send_email_lawgeex() {
    send_email \
        "info@lawgeex.com" \
        "LawGeex Team" \
        "Israeli court precedents API (for your legal AI)" \
        "Hi LawGeex Team,

I've been following LawGeex's work on legal AI - really innovative approach.

Are you currently integrating Israeli court precedents into your platform?

We just launched a legal data API:
• ⚖️ Israeli court decisions (District, Supreme)
• 🔍 Semantic search (AI-powered)
• 🔐 Blockchain-signed authenticity
• 📊 Case statistics & trends

Example query:
\"Find precedents on wrongful termination in tech sector\"

Returns:
• 47 relevant cases
• 68% ruled in favor of employee
• Average compensation: ₪120,000
• Full citations & case numbers

Pricing: \$0.20 per query

This could be a game-changer for legal AI platforms.

Open to a quick call this week?

Best regards"
}

# Main menu
echo "Select email campaign:"
echo "1. Drushim (HR Tech - Salary data)"
echo "2. Yad2 (PropTech - Real estate data)"
echo "3. LawGeex (LegalTech - Court precedents)"
echo "4. Send all 3"
echo "5. Custom email"
echo ""
read -p "Choice (1-5): " choice

case $choice in
    1)
        send_email_drushim
        ;;
    2)
        send_email_yad2
        ;;
    3)
        send_email_lawgeex
        ;;
    4)
        echo "Sending all 3 emails..."
        send_email_drushim
        sleep 2
        send_email_yad2
        sleep 2
        send_email_lawgeex
        echo "✅ All emails sent!"
        ;;
    5)
        echo "Custom email:"
        read -p "To email: " to_email
        read -p "To name: " to_name
        read -p "Subject: " subject
        echo "Body (press Ctrl+D when done):"
        body=$(cat)
        send_email "$to_email" "$to_name" "$subject" "$body"
        ;;
    *)
        echo "Invalid choice"
        exit 1
        ;;
esac

echo "════════════════════════════════════════════════════════════"
echo "  ✅ Email Campaign Complete"
echo "════════════════════════════════════════════════════════════"
echo ""
echo "📊 Track responses in your email (Reply-To: $REPLY_TO)"
echo "📈 Monitor API signups at: https://dashboard.legalnexus.top"
echo ""
echo "Next steps:"
echo "  1. Wait 2-3 days for responses"
echo "  2. Follow up if no response"
echo "  3. Book demos with interested parties"
echo ""
echo "════════════════════════════════════════════════════════════"
