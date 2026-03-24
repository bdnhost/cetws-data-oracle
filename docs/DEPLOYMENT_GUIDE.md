# 🌐 DNS Setup Guide for CETWS Data Oracle

## Quick Reference

**Domain:** legalnexus.top
**Server IP:** 76.13.14.82
**Subdomains Needed:** 3

---

## DNS Records to Add

Add these **A records** to your DNS provider (Cloudflare, Namecheap, etc.):

| Type | Name | Value | TTL | Purpose |
|------|------|-------|-----|---------|
| A | api | 76.13.14.82 | 300 | API Server |
| A | oracle | 76.13.14.82 | 300 | Landing Page |
| A | dashboard | 76.13.14.82 | 300 | Command Center |

### Full Domain Names:
- `api.legalnexus.top` → 76.13.14.82
- `oracle.legalnexus.top` → 76.13.14.82
- `dashboard.legalnexus.top` → 76.13.14.82

---

## Step-by-Step (Cloudflare Example)

### If Using Cloudflare:

1. **Log in to Cloudflare Dashboard**
   - Go to: https://dash.cloudflare.com
   - Select domain: `legalnexus.top`

2. **Navigate to DNS**
   - Click "DNS" in left sidebar
   - Click "Add record"

3. **Add API Subdomain**
   ```
   Type: A
   Name: api
   IPv4 address: 76.13.14.82
   Proxy status: DNS only (grey cloud) ⚠️ IMPORTANT!
   TTL: Auto
   ```
   - Click "Save"

4. **Add Oracle Subdomain**
   ```
   Type: A
   Name: oracle
   IPv4 address: 76.13.14.82
   Proxy status: DNS only (grey cloud)
   TTL: Auto
   ```
   - Click "Save"

5. **Add Dashboard Subdomain**
   ```
   Type: A
   Name: dashboard
   IPv4 address: 76.13.14.82
   Proxy status: DNS only (grey cloud)
   TTL: Auto
   ```
   - Click "Save"

### ⚠️ Important: Disable Cloudflare Proxy Initially

**Why?** Let's Encrypt needs direct access to the server for SSL certificate verification.

**Steps:**
1. Click the orange cloud icon next to each record
2. It should turn **grey** (DNS only)
3. After SSL is set up, you can re-enable proxy if desired

---

## Step-by-Step (Other DNS Providers)

### Namecheap:

1. Log in to Namecheap account
2. Go to "Domain List" → Select `legalnexus.top`
3. Click "Manage" → "Advanced DNS"
4. Add records:

```
Type: A Record
Host: api
Value: 76.13.14.82
TTL: 5 min

Type: A Record
Host: oracle
Value: 76.13.14.82
TTL: 5 min

Type: A Record
Host: dashboard
Value: 76.13.14.82
TTL: 5 min
```

### GoDaddy:

1. Log in to GoDaddy
2. My Products → DNS → Manage DNS
3. Add records:

```
Type: A
Name: api
Value: 76.13.14.82
TTL: 600 seconds

(Repeat for oracle and dashboard)
```

### Google Domains:

1. Log in to Google Domains
2. Select `legalnexus.top` → DNS
3. Custom records → Manage custom records
4. Add:

```
api.legalnexus.top → A → 76.13.14.82
oracle.legalnexus.top → A → 76.13.14.82
dashboard.legalnexus.top → A → 76.13.14.82
```

---

## Verification

### Check DNS Propagation

**Method 1: Using dig (from any terminal)**
```bash
dig api.legalnexus.top
dig oracle.legalnexus.top
dig dashboard.legalnexus.top
```

Expected output should show:
```
;; ANSWER SECTION:
api.legalnexus.top.    300    IN    A    76.13.14.82
```

**Method 2: Online Tool**
- Visit: https://dnschecker.org
- Enter: `api.legalnexus.top`
- Should show `76.13.14.82` globally

**Method 3: Simple curl**
```bash
curl -I http://api.legalnexus.top
```

If you get a response (even if it's an error), DNS is working!

---

## Propagation Time

| Provider | Typical Time |
|----------|--------------|
| Cloudflare | 1-5 minutes |
| Namecheap | 5-30 minutes |
| GoDaddy | 10-60 minutes |
| Google Domains | 5-15 minutes |

**Note:** Global propagation can take up to 24-48 hours, but usually within 1 hour.

---

## After DNS is Configured

### Run the Setup Script

```bash
# SSH to server
ssh root@mail.legalnexus.top

# Navigate to directory
cd /opt/neural-trade

# Run domain setup
chmod +x setup_domains.sh
./setup_domains.sh
```

The script will:
1. ✅ Check DNS propagation
2. ✅ Install Nginx config
3. ✅ Obtain SSL certificates (Let's Encrypt)
4. ✅ Configure HTTPS redirects
5. ✅ Update services
6. ✅ Test all domains

---

## Manual SSL Setup (If Script Fails)

If the automated script doesn't work, here's the manual process:

### 1. Install Certbot
```bash
apt-get update
apt-get install -y certbot python3-certbot-nginx
```

### 2. Obtain Certificates
```bash
# For each domain
certbot --nginx -d api.legalnexus.top
certbot --nginx -d oracle.legalnexus.top
certbot --nginx -d dashboard.legalnexus.top
```

### 3. Auto-renewal
```bash
# Test renewal
certbot renew --dry-run

# Enable auto-renewal (already enabled by default)
systemctl enable certbot.timer
```

---

## Testing After Setup

### 1. API Server
```bash
curl https://api.legalnexus.top/api/v1/catalog
```

Expected: JSON response with service list

### 2. Landing Page
```bash
curl -I https://oracle.legalnexus.top
```

Expected: HTTP 200 OK

### 3. Dashboard
Open browser: https://dashboard.legalnexus.top

Expected: Streamlit dashboard loads

---

## Troubleshooting

### Problem: DNS not resolving

**Check:**
```bash
nslookup api.legalnexus.top 8.8.8.8
```

**Solution:**
- Wait 5-10 more minutes
- Clear local DNS cache: `ipconfig /flushdns` (Windows) or `sudo dscacheutil -flushcache` (Mac)
- Try from different network (mobile hotspot)

### Problem: SSL certificate fails

**Error:** "Couldn't connect to server"

**Solution:**
- Ensure DNS points to correct IP
- Check firewall: `ufw allow 80` and `ufw allow 443`
- Disable Cloudflare proxy (grey cloud)
- Wait 5 minutes and retry

### Problem: Nginx returns 502 Bad Gateway

**Check services:**
```bash
systemctl status cetws-data-oracle
systemctl status cetws-dashboard
```

**Restart if needed:**
```bash
systemctl restart cetws-data-oracle
systemctl restart cetws-dashboard
systemctl restart nginx
```

### Problem: "Too many certificates" error

**Cause:** Let's Encrypt rate limit (5 certs per domain per week)

**Solution:**
- Use staging mode first: `certbot --staging`
- Or wait 1 week
- Or use different subdomains

---

## Security Recommendations

### 1. Enable HSTS (after SSL works)

Add to Nginx config:
```nginx
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
```

### 2. Enable Cloudflare Proxy (Optional)

After SSL is working:
- Go back to Cloudflare DNS
- Click grey cloud → turns orange
- Benefits: DDoS protection, caching, analytics

### 3. Configure Firewall

```bash
# Allow only necessary ports
ufw allow 22    # SSH
ufw allow 80    # HTTP
ufw allow 443   # HTTPS
ufw enable
```

---

## URLs Summary

After successful setup:

| Service | HTTP (redirects to HTTPS) | HTTPS (final) |
|---------|---------------------------|---------------|
| **API** | http://api.legalnexus.top | https://api.legalnexus.top |
| **Landing** | http://oracle.legalnexus.top | https://oracle.legalnexus.top |
| **Dashboard** | http://dashboard.legalnexus.top | https://dashboard.legalnexus.top |

---

## Marketing Materials Update

After domains are live, update these files:

### Files to Update:
- `index.html` → Change API examples to use `https://api.legalnexus.top`
- `TWITTER_LAUNCH_THREAD.md` → Update URLs
- `COLD_EMAIL_TEMPLATES.md` → Update URLs
- `bolt_marketplace_registration.json` → Update `api_endpoint`
- `READY_TO_LAUNCH.md` → Update access URLs

### Quick Replace:
```bash
# On server
cd /opt/neural-trade

# Replace all occurrences
sed -i 's|https://api.legalnexus.top|https://api.legalnexus.top|g' *.html *.md
sed -i 's|https://oracle.legalnexus.top|https://oracle.legalnexus.top|g' *.html *.md
sed -i 's|https://dashboard.legalnexus.top|https://dashboard.legalnexus.top|g' *.html *.md
```

---

## Monitoring

### Check SSL Certificate Expiry
```bash
certbot certificates
```

Certificates auto-renew 30 days before expiry.

### Check Nginx Access Logs
```bash
tail -f /var/log/nginx/api.legalnexus.top.access.log
tail -f /var/log/nginx/oracle.legalnexus.top.access.log
tail -f /var/log/nginx/dashboard.legalnexus.top.access.log
```

### Check Nginx Error Logs
```bash
tail -f /var/log/nginx/api.legalnexus.top.error.log
```

---

## Final Checklist

Before going live:

- [ ] DNS records added (3 A records)
- [ ] DNS propagated (verify with `dig`)
- [ ] Nginx installed and configured
- [ ] SSL certificates obtained (Let's Encrypt)
- [ ] HTTPS redirects working
- [ ] All 3 services accessible via HTTPS
- [ ] Dashboard loads at https://dashboard.legalnexus.top
- [ ] API responds at https://api.legalnexus.top/api/v1/catalog
- [ ] Landing page shows at https://oracle.legalnexus.top
- [ ] Marketing materials updated with new URLs

---

**Need help?** Check `/var/log/nginx/error.log` for detailed errors.

**Ready to launch?** 🚀
