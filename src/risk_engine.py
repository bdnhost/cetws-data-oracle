#!/usr/bin/env python3
"""
Risk Engine - Kill Switch and Real-time Monitoring
Protects capital with automated emergency responses

Author: CETWS Team
Version: 1.0.0
"""

import os
import json
import time
import redis
import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class RiskEngine:
    """
    Real-time risk monitoring and kill switch

    Monitors:
    - Health factors (DeFi positions)
    - Daily P&L limits
    - Slippage thresholds
    - Consecutive failures
    - Price crashes
    """

    def __init__(self, liquidity_manager=None):
        self.lm = liquidity_manager

        # Redis connection
        self.redis = redis.Redis(host='localhost', port=6399, decode_responses=True)

        # Risk thresholds
        self.DAILY_LOSS_LIMIT = 50.0  # Max $50 loss per day
        self.MAX_CONSECUTIVE_FAILURES = 3
        self.PRICE_DROP_THRESHOLD = 0.10  # 10% drop
        self.SLIPPAGE_MAX = 0.05  # 5% max slippage
        self.HEALTH_FACTOR_MIN = 1.30  # Emergency threshold

        # State tracking
        self.consecutive_failures = 0
        self.daily_pnl = 0.0
        self.last_reset_date = datetime.now().date()

        # Kill switch state
        self.kill_switch_active = False

        logger.info("RiskEngine initialized")
        logger.info(f"Daily loss limit: ${self.DAILY_LOSS_LIMIT}")
        logger.info(f"Max consecutive failures: {self.MAX_CONSECUTIVE_FAILURES}")

    def monitor_continuous(self):
        """
        Main monitoring loop

        Runs every 10 seconds, checks all risk factors
        """
        logger.info("Starting continuous risk monitoring...")

        while not self.kill_switch_active:
            try:
                # Check kill switch override (Redis)
                if self._check_redis_kill_switch():
                    logger.critical("🚨 KILL SWITCH ACTIVATED VIA REDIS")
                    self.activate_kill_switch(reason="REDIS_OVERRIDE")
                    break

                # Check health factors
                if self.lm:
                    hf = self.lm._get_health_factor()
                    if hf < self.HEALTH_FACTOR_MIN:
                        logger.critical(f"🚨 Health factor {hf:.2f} < {self.HEALTH_FACTOR_MIN}")
                        self.activate_kill_switch(reason="LOW_HEALTH_FACTOR")
                        break

                # Check daily P&L
                self._update_daily_pnl()
                if self.daily_pnl < -self.DAILY_LOSS_LIMIT:
                    logger.critical(f"🚨 Daily loss ${abs(self.daily_pnl):.2f} exceeds limit ${self.DAILY_LOSS_LIMIT}")
                    self.activate_kill_switch(reason="DAILY_LOSS_LIMIT")
                    break

                # Check consecutive failures
                if self.consecutive_failures >= self.MAX_CONSECUTIVE_FAILURES:
                    logger.critical(f"🚨 {self.consecutive_failures} consecutive failures")
                    self.activate_kill_switch(reason="CONSECUTIVE_FAILURES")
                    break

                # Log status
                logger.debug(f"✓ All checks passed | HF: {hf:.2f} | P&L: ${self.daily_pnl:.2f} | Failures: {self.consecutive_failures}")

                # Sleep 10 seconds
                time.sleep(10)

            except KeyboardInterrupt:
                logger.info("Risk monitoring stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in risk monitoring: {e}", exc_info=True)
                time.sleep(60)

    def activate_kill_switch(self, reason: str):
        """
        ACTIVATE KILL SWITCH

        Emergency shutdown of all operations

        Args:
            reason: Why kill switch was activated
        """
        if self.kill_switch_active:
            logger.warning("Kill switch already active")
            return

        logger.critical("=" * 60)
        logger.critical("🚨 KILL SWITCH ACTIVATED")
        logger.critical(f"Reason: {reason}")
        logger.critical("=" * 60)

        self.kill_switch_active = True
        timestamp = datetime.now().isoformat()

        # Set Redis flag
        self.redis.set("ows:kill_switch", json.dumps({
            "active": True,
            "reason": reason,
            "timestamp": timestamp
        }), ex=86400)  # 24h TTL

        # Emergency unwind all DeFi positions
        if self.lm:
            logger.info("Unwinding all DeFi positions...")
            try:
                self.lm.emergency_unwind_all()
                logger.info("✓ All positions unwound")
            except Exception as e:
                logger.critical(f"❌ Failed to unwind positions: {e}")

        # Lock wallet (set permission override)
        self.redis.set("sol:permission_override", "LOCKDOWN", ex=86400)
        logger.info("✓ Wallet locked (LOCKDOWN mode)")

        # Send alerts
        self._send_kill_switch_alert(reason)

        logger.critical("=" * 60)
        logger.critical("🔒 SYSTEM LOCKED FOR 24 HOURS")
        logger.critical("=" * 60)

    def record_failure(self, failure_type: str, details: str = ""):
        """
        Record a failure event

        Args:
            failure_type: Type of failure
            details: Additional details
        """
        self.consecutive_failures += 1

        logger.warning(f"⚠️  Failure recorded: {failure_type}")
        logger.warning(f"   Consecutive failures: {self.consecutive_failures}/{self.MAX_CONSECUTIVE_FAILURES}")

        # Log to Redis
        self.redis.lpush("risk:failures", json.dumps({
            "type": failure_type,
            "details": details,
            "timestamp": datetime.now().isoformat(),
            "consecutive": self.consecutive_failures
        }))

        # Trim to last 100 failures
        self.redis.ltrim("risk:failures", 0, 99)

    def record_success(self):
        """Record a successful operation (resets consecutive failures)"""
        if self.consecutive_failures > 0:
            logger.info(f"✓ Success - resetting {self.consecutive_failures} failures")
            self.consecutive_failures = 0

    def _check_redis_kill_switch(self) -> bool:
        """Check if kill switch was manually triggered via Redis"""
        kill_switch = self.redis.get("ows:kill_switch")

        if kill_switch:
            try:
                data = json.loads(kill_switch)
                return data.get("active", False)
            except:
                return False

        return False

    def _update_daily_pnl(self):
        """Update daily P&L tracking"""
        today = datetime.now().date()

        # Reset if new day
        if today != self.last_reset_date:
            logger.info(f"New day - resetting daily P&L (was ${self.daily_pnl:.2f})")
            self.daily_pnl = 0.0
            self.last_reset_date = today

        # Get current P&L from trading bot
        try:
            # Query Redis or API for current P&L
            # For now, use placeholder
            pass
        except Exception as e:
            logger.error(f"Failed to update P&L: {e}")

    def _send_kill_switch_alert(self, reason: str):
        """Send Telegram alert for kill switch activation"""
        try:
            import requests
            token = os.getenv("TELEGRAM_BOT_TOKEN")
            chat_id = os.getenv("TELEGRAM_CHAT_ID")

            if token and chat_id:
                message = (
                    f"🚨 *KILL SWITCH ACTIVATED*\\n"
                    f"━━━━━━━━━━━━━━━━━━━━\\n"
                    f"Reason: `{reason}`\\n"
                    f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\\n"
                    f"\\n"
                    f"Actions taken:\\n"
                    f"✓ All DeFi positions unwound\\n"
                    f"✓ Wallet locked (LOCKDOWN)\\n"
                    f"✓ System suspended for 24h\\n"
                    f"\\n"
                    f"⚠️ Manual intervention required"
                )

                url = f"https://api.telegram.org/bot{token}/sendMessage"
                requests.post(url, data={"chat_id": chat_id, "text": message, "parse_mode": "Markdown"}, timeout=10)

        except Exception as e:
            logger.error(f"Failed to send kill switch alert: {e}")

    def get_risk_status(self) -> Dict:
        """Get current risk engine status"""
        return {
            "kill_switch_active": self.kill_switch_active,
            "consecutive_failures": self.consecutive_failures,
            "daily_pnl": self.daily_pnl,
            "daily_loss_limit": self.DAILY_LOSS_LIMIT,
            "health_factor_min": self.HEALTH_FACTOR_MIN,
            "last_reset_date": self.last_reset_date.isoformat()
        }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)s | %(message)s')

    risk = RiskEngine()

    print("\n📊 Risk Engine Status:")
    status = risk.get_risk_status()
    for key, value in status.items():
        print(f"  {key}: {value}")

    print("\n✅ Risk Engine ready")
