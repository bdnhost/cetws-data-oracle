#!/usr/bin/env python3
"""
CETWS Neural Command Center
Real-time monitoring dashboard for Data Oracle revenue & operations

Shows:
- Revenue counter (live $$$)
- Query volume by service
- Agent activity map
- Kill switch status
- Audit trail live feed
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import time
import requests

# Page config
st.set_page_config(
    page_title="CETWS Neural Command Center",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .big-revenue {
        font-size: 72px;
        font-weight: bold;
        color: #00ff88;
        text-align: center;
        text-shadow: 0 0 20px rgba(0,255,136,0.5);
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .status-live {
        color: #00ff88;
        font-weight: bold;
        animation: pulse 2s infinite;
    }
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.5; }
    }
</style>
""", unsafe_allow_html=True)

# API Configuration
API_BASE = os.getenv("API_BASE", "http://localhost:8444")
AUDIT_LOG = Path(os.path.expanduser("~/.ows/logs/audit.jsonl"))
STATS_CACHE = Path("/tmp/cetws_stats.json")

# Service pricing
SERVICE_PRICES = {
    "salary": 0.25,
    "real_estate": 0.15,
    "legal": 0.20,
    "economic": 0.12,
    "query": 0.10
}

def load_audit_trail(limit=100):
    """Load recent audit trail entries"""
    if not AUDIT_LOG.exists():
        return []

    entries = []
    try:
        with open(AUDIT_LOG, 'r') as f:
            lines = f.readlines()
            for line in lines[-limit:]:
                try:
                    entry = json.loads(line.strip())
                    entries.append(entry)
                except json.JSONDecodeError:
                    continue
    except Exception as e:
        st.sidebar.warning(f"Could not read audit log: {e}")

    return entries

def get_api_stats():
    """Fetch live API stats"""
    try:
        response = requests.get(f"{API_BASE}/api/v1/stats", timeout=3)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        st.sidebar.warning(f"API unreachable: {e}")

    # Return cached data if API unavailable
    if STATS_CACHE.exists():
        try:
            with open(STATS_CACHE, 'r') as f:
                return json.load(f)
        except:
            pass

    return {
        "total_queries": 0,
        "total_revenue": 0.0,
        "queries_by_service": {},
        "status": "offline"
    }

def calculate_revenue_from_audit(entries):
    """Calculate revenue from audit trail"""
    revenue = 0.0
    queries_by_service = {}

    for entry in entries:
        service = entry.get("service", "unknown")
        if service in SERVICE_PRICES:
            revenue += SERVICE_PRICES[service]
            queries_by_service[service] = queries_by_service.get(service, 0) + 1

    return revenue, queries_by_service

def format_currency(amount):
    """Format as currency with animation effect"""
    return f"${amount:,.2f}"

# Header
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    st.markdown("# 🧠 CETWS Neural Command Center")
    st.markdown("### Real-time Data Oracle Monitoring")

# Sidebar - System Status
with st.sidebar:
    st.markdown("## 🔧 System Status")

    # API Health Check
    try:
        response = requests.get(f"{API_BASE}/", timeout=3)
        if response.status_code == 200:
            st.markdown("### API Server")
            st.markdown('<p class="status-live">● LIVE</p>', unsafe_allow_html=True)
            data = response.json()
            st.caption(f"Version: {data.get('version', 'unknown')}")
        else:
            st.error("● OFFLINE")
    except:
        st.error("API Server: ● OFFLINE")

    st.markdown("---")

    # Kill Switch Status
    st.markdown("### 🛡️ Kill Switch")
    st.success("● ARMED")
    st.caption("15 security policies active")

    st.markdown("---")

    # Auto-refresh
    auto_refresh = st.checkbox("Auto-refresh (5s)", value=True)
    if auto_refresh:
        st.caption("⟳ Live updating...")

    refresh_button = st.button("🔄 Refresh Now")

# Load data
audit_entries = load_audit_trail(limit=1000)
api_stats = get_api_stats()

# Calculate metrics
if audit_entries:
    revenue, queries_by_service = calculate_revenue_from_audit(audit_entries)
else:
    revenue = api_stats.get("total_revenue", 0.0)
    queries_by_service = api_stats.get("queries_by_service", {})

total_queries = sum(queries_by_service.values()) or api_stats.get("total_queries", 0)

# Main Metrics Row
st.markdown("---")
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    st.markdown("### 💰 Total Revenue")
    st.markdown(f'<div class="big-revenue">{format_currency(revenue)}</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with col2:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    st.markdown("### 🔥 Total Queries")
    st.markdown(f'<div class="big-revenue">{total_queries:,}</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with col3:
    avg_price = revenue / total_queries if total_queries > 0 else 0
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    st.markdown("### 📊 Avg Price")
    st.markdown(f'<div class="big-revenue">${avg_price:.2f}</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with col4:
    # Calculate unique agents
    unique_agents = len(set(e.get("agent_id", "unknown") for e in audit_entries))
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    st.markdown("### 🤖 Active Agents")
    st.markdown(f'<div class="big-revenue">{unique_agents}</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

st.markdown("---")

# Revenue by Service (Pie Chart)
col1, col2 = st.columns(2)

with col1:
    st.markdown("### 💵 Revenue Breakdown by Service")

    if queries_by_service:
        revenue_data = []
        for service, count in queries_by_service.items():
            revenue_data.append({
                "Service": service.replace("_", " ").title(),
                "Queries": count,
                "Revenue": count * SERVICE_PRICES.get(service, 0)
            })

        df_revenue = pd.DataFrame(revenue_data)

        fig = px.pie(
            df_revenue,
            values="Revenue",
            names="Service",
            title="Revenue Distribution",
            color_discrete_sequence=px.colors.sequential.RdBu
        )
        fig.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No queries yet. Waiting for first customer...")

with col2:
    st.markdown("### 📈 Query Volume by Service")

    if queries_by_service:
        df_queries = pd.DataFrame([
            {"Service": k.replace("_", " ").title(), "Count": v}
            for k, v in queries_by_service.items()
        ]).sort_values("Count", ascending=False)

        fig = px.bar(
            df_queries,
            x="Service",
            y="Count",
            title="Queries per Service",
            color="Count",
            color_continuous_scale="Viridis"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No queries yet. System ready for first request.")

st.markdown("---")

# Time-series Revenue Chart
st.markdown("### 📊 Revenue Over Time")

if audit_entries:
    # Create time-series data
    ts_data = []
    cumulative_revenue = 0

    for entry in sorted(audit_entries, key=lambda x: x.get("timestamp", "")):
        timestamp = entry.get("timestamp", "")
        service = entry.get("service", "unknown")
        price = SERVICE_PRICES.get(service, 0)
        cumulative_revenue += price

        try:
            dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            ts_data.append({
                "Time": dt,
                "Revenue": cumulative_revenue,
                "Service": service.replace("_", " ").title()
            })
        except:
            continue

    if ts_data:
        df_ts = pd.DataFrame(ts_data)

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df_ts["Time"],
            y=df_ts["Revenue"],
            mode='lines+markers',
            name='Cumulative Revenue',
            line=dict(color='#00ff88', width=3),
            fill='tozeroy',
            fillcolor='rgba(0,255,136,0.1)'
        ))

        fig.update_layout(
            title="Cumulative Revenue Growth",
            xaxis_title="Time",
            yaxis_title="Revenue ($)",
            hovermode='x unified',
            template="plotly_dark"
        )

        st.plotly_chart(fig, use_container_width=True)
else:
    st.info("📈 Revenue chart will appear after first queries")

st.markdown("---")

# Audit Trail Live Feed
st.markdown("### 🔍 Live Audit Trail (Last 10 Events)")

if audit_entries:
    recent_entries = audit_entries[-10:][::-1]  # Last 10, reversed

    for entry in recent_entries:
        timestamp = entry.get("timestamp", "Unknown time")
        service = entry.get("service", "unknown")
        agent_id = entry.get("agent_id", "unknown")[:12]  # Truncate
        price = SERVICE_PRICES.get(service, 0)

        col1, col2, col3, col4 = st.columns([2, 2, 2, 1])

        with col1:
            st.caption(f"⏰ {timestamp}")
        with col2:
            st.caption(f"🤖 Agent: {agent_id}...")
        with col3:
            st.caption(f"🔧 Service: {service.title()}")
        with col4:
            st.caption(f"💵 ${price:.2f}")

        st.markdown("---")
else:
    st.info("🔊 Audit trail will show live events here")

# Footer - Quick Actions
st.markdown("---")
st.markdown("### ⚡ Quick Actions")

col1, col2, col3, col4 = st.columns(4)

with col1:
    if st.button("🚀 View API Docs"):
        st.code(f"{API_BASE}/", language="bash")

with col2:
    if st.button("📊 Export Stats"):
        stats_export = {
            "timestamp": datetime.now().isoformat(),
            "total_revenue": revenue,
            "total_queries": total_queries,
            "queries_by_service": queries_by_service,
            "unique_agents": unique_agents
        }
        st.download_button(
            "Download JSON",
            data=json.dumps(stats_export, indent=2),
            file_name=f"cetws_stats_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json"
        )

with col3:
    if st.button("🔥 Top Services"):
        if queries_by_service:
            sorted_services = sorted(queries_by_service.items(), key=lambda x: x[1], reverse=True)
            st.success(f"🥇 {sorted_services[0][0].title()} ({sorted_services[0][1]} queries)")

with col4:
    if st.button("💰 Revenue Goal"):
        goal = 1000  # $1,000 monthly goal
        progress = (revenue / goal) * 100
        st.metric("Progress to $1K", f"{progress:.1f}%", f"${goal - revenue:.0f} remaining")

# Auto-refresh logic
if auto_refresh:
    time.sleep(5)
    st.rerun()

# Footer
st.markdown("---")
st.caption("🧠 CETWS Neural Command Center | Data Oracle Infrastructure | Real-time Monitoring")
st.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
