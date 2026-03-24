#!/usr/bin/env python3
"""
CETWS Wallet Manager - OpenWallet Standard Integration
Manages auto-withdrawal, DeFi yield, and DEX operations for the trading bot.

Author: CETWS Team
Version: 1.0.0
Date: 2026-03-24
"""

import os
import sys
import json
import time
import redis
import logging
import subprocess
from datetime import datetime
from typing import Dict, Optional, Tuple
from binance.client import Client
from binance.exceptions import BinanceAPIException

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    handlers=[
        logging.FileHandler('/opt/neural-trade/logs/wallet_manager.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class OWSWallet:
    """OpenWallet Standard integration wrapper"""

    def __init__(self, wallet_name: str = "cetws-bot"):
        self.wallet_name = wallet_name
        self.ows_bin = "/root/.ows/bin/ows"

        # Get Solana address
        self.solana_address = self._get_solana_address()
        logger.info(f"OWS Wallet initialized: {self.solana_address}")

    def _get_solana_address(self) -> str:
        """Extract Solana address from wallet"""
        try:
            result = subprocess.run(
                [self.ows_bin, "wallet", "list"],
                capture_output=True,
                text=True,
                check=True
            )

            # Parse output for Solana address
            for line in result.stdout.split('\n'):
                if 'solana:' in line and '→' in line:
                    address = line.split('→')[1].strip()
                    return address

            raise Exception("Solana address not found in wallet")

        except Exception as e:
            logger.error(f"Failed to get Solana address: {e}")
            raise

    def get_balance(self) -> float:
        """Get SOL balance via RPC (using solana CLI or web3)"""
        # Note: OWS doesn't have balance command, need to query blockchain
        # For now, return 0.0 - will implement proper RPC call
        return 0.0

    def send_sol(self, to_address: str, amount: float) -> Dict:
        """
        Send SOL using OWS signing

        Args:
            to_address: Recipient Solana address
            amount: Amount of SOL to send

        Returns:
            Transaction details dict
        """
        try:
            # Build transaction using solana-py or web3
            # Then sign with OWS
            # This is a placeholder - full implementation needs Solana web3

            logger.info(f"Sending {amount} SOL to {to_address[:16]}...")

            # For now, return mock tx
            return {
                "hash": "mock_tx_hash",
                "status": "pending",
                "from": self.solana_address,
                "to": to_address,
                "amount": amount
            }

        except Exception as e:
            logger.error(f"Failed to send SOL: {e}")
            raise


class WalletManager:
    """Main wallet management class"""

    def __init__(self):
        # Configuration
        self.PROFIT_THRESHOLD = float(os.getenv("WALLET_PROFIT_THRESHOLD", "150.0"))
        self.WITHDRAW_AMOUNT = float(os.getenv("WALLET_WITHDRAW_AMOUNT", "20.0"))
        self.CONSERVATIVE_PCT = float(os.getenv("WALLET_CONSERVATIVE_PCT", "0.80"))
        self.EXPERIMENTAL_PCT = float(os.getenv("WALLET_EXPERIMENTAL_PCT", "0.20"))

        # Cold wallet address (Solana)
        self.COLD_WALLET = os.getenv("COLD_WALLET_SOL")
        if not self.COLD_WALLET:
            logger.warning("COLD_WALLET_SOL not set! Auto-withdraw will be disabled.")

        # Binance API
        self.binance = Client(
            os.getenv("BINANCE_API_KEY"),
            os.getenv("BINANCE_SECRET_KEY")
        )

        # OWS Wallet
        self.ows = OWSWallet("cetws-bot")

        # Redis connection (external port 6399)
        self.redis = redis.Redis(
            host='localhost',
            port=6399,
            decode_responses=True
        )

        # Telegram bot (if configured)
        self.telegram_token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID")

        logger.info("WalletManager initialized")
        logger.info(f"Profit threshold: ${self.PROFIT_THRESHOLD}")
        logger.info(f"Withdraw amount: ${self.WITHDRAW_AMOUNT}")
        logger.info(f"Split: {self.CONSERVATIVE_PCT*100:.0f}% cold / {self.EXPERIMENTAL_PCT*100:.0f}% experimental")

    def get_total_balance(self) -> Tuple[float, float, float]:
        """
        Get total balance from Binance

        Returns:
            Tuple of (futures_balance, spot_balance, total_balance)
        """
        try:
            # Futures balance
            futures_account = self.binance.futures_account()
            futures_balance = float(futures_account['totalWalletBalance'])

            # Spot balance (USDT)
            spot_account = self.binance.get_account()
            usdt_asset = next((a for a in spot_account['balances'] if a['asset'] == 'USDT'), None)
            spot_balance = float(usdt_asset['free']) if usdt_asset else 0.0

            total_balance = futures_balance + spot_balance

            logger.info(f"Balance: Futures=${futures_balance:.2f} Spot=${spot_balance:.2f} Total=${total_balance:.2f}")

            return futures_balance, spot_balance, total_balance

        except BinanceAPIException as e:
            logger.error(f"Binance API error: {e}")
            return 0.0, 0.0, 0.0

    def get_sol_price(self) -> float:
        """Get current SOL/USDT price from Binance"""
        try:
            ticker = self.binance.futures_symbol_ticker(symbol='SOLUSDT')
            price = float(ticker['price'])
            return price
        except Exception as e:
            logger.error(f"Failed to get SOL price: {e}")
            return 0.0

    def check_and_withdraw(self):
        """Main logic: check balance and auto-withdraw if needed"""
        logger.info("=" * 60)
        logger.info("Wallet Manager - Check & Withdraw Cycle")
        logger.info("=" * 60)

        # Get current balance
        futures_bal, spot_bal, total_bal = self.get_total_balance()

        if total_bal == 0:
            logger.warning("Balance is 0, skipping withdrawal check")
            return

        # Check if above profit threshold
        initial_capital = 110.0
        profit = total_bal - initial_capital

        logger.info(f"Current profit: ${profit:.2f}")

        if total_bal <= self.PROFIT_THRESHOLD:
            logger.info(f"Balance ${total_bal:.2f} below threshold ${self.PROFIT_THRESHOLD:.2f}, no action")
            return

        # Calculate withdrawal amount (max $20 or 80% of profit)
        withdraw_usd = min(profit * self.CONSERVATIVE_PCT, self.WITHDRAW_AMOUNT)

        if withdraw_usd < 1.0:
            logger.info(f"Withdraw amount ${withdraw_usd:.2f} too small, skipping")
            return

        if not self.COLD_WALLET:
            logger.warning("Cold wallet not configured, cannot withdraw")
            return

        # Execute withdrawal
        logger.info(f"🚀 Triggering auto-withdrawal: ${withdraw_usd:.2f}")
        self._execute_withdrawal(withdraw_usd)

    def _execute_withdrawal(self, amount_usd: float):
        """
        Execute 3-step withdrawal:
        1. Convert USDT to SOL on Binance
        2. Withdraw SOL to OWS wallet
        3. Split 80/20 and send to cold wallet

        Args:
            amount_usd: Amount in USD to withdraw
        """
        try:
            # Step 1: Get SOL price
            sol_price = self.get_sol_price()
            if sol_price == 0:
                logger.error("Cannot get SOL price, aborting")
                return

            sol_amount = amount_usd / sol_price
            logger.info(f"Step 1: Convert ${amount_usd:.2f} USDT → {sol_amount:.4f} SOL @ ${sol_price:.2f}")

            # Check if we have enough USDT
            spot_account = self.binance.get_account()
            usdt_asset = next((a for a in spot_account['balances'] if a['asset'] == 'USDT'), None)
            usdt_free = float(usdt_asset['free']) if usdt_asset else 0.0

            if usdt_free < amount_usd:
                # Transfer from futures to spot
                logger.info(f"Transferring ${amount_usd:.2f} from futures to spot...")
                self.binance.futures_account_transfer(
                    asset='USDT',
                    amount=amount_usd,
                    type=2  # 2 = FUTURES to SPOT
                )
                time.sleep(2)

            # Buy SOL with USDT (spot market)
            logger.info(f"Buying {sol_amount:.4f} SOL on spot market...")
            order = self.binance.order_market_buy(
                symbol='SOLUSDT',
                quantity=round(sol_amount, 2)  # Round to 2 decimals for Binance
            )
            logger.info(f"Buy order executed: {order['orderId']}")

            time.sleep(3)  # Wait for order to fill

            # Step 2: Withdraw SOL to OWS wallet
            logger.info(f"Step 2: Withdrawing {sol_amount:.4f} SOL to OWS wallet...")
            logger.info(f"OWS Address: {self.ows.solana_address}")

            # Note: Binance withdrawal requires address whitelisting first!
            # For safety, we'll skip actual withdrawal in POC and log it
            logger.warning("⚠️  POC Mode: Skipping actual Binance withdrawal (requires whitelist)")
            logger.info(f"   To enable: Whitelist {self.ows.solana_address} in Binance")

            # In production:
            # withdraw_result = self.binance.withdraw(
            #     coin='SOL',
            #     address=self.ows.solana_address,
            #     amount=sol_amount
            # )

            # For POC, simulate as if we have SOL in OWS
            # Step 3: Split 80/20
            conservative_sol = sol_amount * self.CONSERVATIVE_PCT
            experimental_sol = sol_amount * self.EXPERIMENTAL_PCT

            logger.info(f"Step 3: Splitting {sol_amount:.4f} SOL:")
            logger.info(f"  → 🔒 Cold Wallet: {conservative_sol:.4f} SOL ({self.CONSERVATIVE_PCT*100:.0f}%)")
            logger.info(f"  → 🧪 Experimental: {experimental_sol:.4f} SOL ({self.EXPERIMENTAL_PCT*100:.0f}%)")

            # Send to cold wallet (when SOL arrives in OWS)
            # tx = self.ows.send_sol(self.COLD_WALLET, conservative_sol)
            # logger.info(f"✅ Sent to cold wallet: TX {tx['hash']}")

            # Log to Redis
            withdrawal_data = {
                "timestamp": time.time(),
                "amount_usd": amount_usd,
                "sol_amount": sol_amount,
                "sol_price": sol_price,
                "conservative_sol": conservative_sol,
                "experimental_sol": experimental_sol,
                "cold_wallet": self.COLD_WALLET,
                "ows_address": self.ows.solana_address,
                "status": "poc_simulated"
            }

            self.redis.set(
                "wallet:last_withdraw",
                json.dumps(withdrawal_data)
            )

            # Push to history
            self.redis.lpush(
                "wallet:withdraw_history",
                json.dumps(withdrawal_data)
            )

            # Telegram alert
            self._send_telegram_alert(
                f"💰 Auto-Withdrawal Executed\\n"
                f"━━━━━━━━━━━━━━━━━━━━\\n"
                f"Amount: ${amount_usd:.2f} → {sol_amount:.4f} SOL\\n"
                f"Price: ${sol_price:.2f}/SOL\\n"
                f"\\n"
                f"Split:\\n"
                f"🔒 Cold: {conservative_sol:.4f} SOL ({self.CONSERVATIVE_PCT*100:.0f}%)\\n"
                f"🧪 Exp: {experimental_sol:.4f} SOL ({self.EXPERIMENTAL_PCT*100:.0f}%)\\n"
                f"\\n"
                f"⚠️ POC Mode: Withdrawal simulated\\n"
                f"To enable: Whitelist OWS address"
            )

            logger.info("✅ Withdrawal process completed (POC mode)")

        except Exception as e:
            logger.error(f"❌ Withdrawal failed: {e}", exc_info=True)
            self._send_telegram_alert(f"❌ Withdrawal Error\\n{str(e)}")

    def _send_telegram_alert(self, message: str):
        """Send alert to Telegram"""
        if not self.telegram_token or not self.telegram_chat_id:
            logger.debug("Telegram not configured, skipping alert")
            return

        try:
            import requests
            url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
            data = {
                "chat_id": self.telegram_chat_id,
                "text": message,
                "parse_mode": "Markdown"
            }
            response = requests.post(url, data=data, timeout=10)
            if response.status_code == 200:
                logger.info("Telegram alert sent")
            else:
                logger.warning(f"Telegram alert failed: {response.status_code}")
        except Exception as e:
            logger.error(f"Failed to send Telegram alert: {e}")

    def get_status(self) -> Dict:
        """Get wallet manager status"""
        futures_bal, spot_bal, total_bal = self.get_total_balance()

        last_withdraw = self.redis.get("wallet:last_withdraw")
        last_withdraw_data = json.loads(last_withdraw) if last_withdraw else None

        return {
            "balance": {
                "futures": futures_bal,
                "spot": spot_bal,
                "total": total_bal
            },
            "config": {
                "profit_threshold": self.PROFIT_THRESHOLD,
                "withdraw_amount": self.WITHDRAW_AMOUNT,
                "conservative_pct": self.CONSERVATIVE_PCT,
                "experimental_pct": self.EXPERIMENTAL_PCT
            },
            "ows": {
                "wallet_name": self.ows.wallet_name,
                "solana_address": self.ows.solana_address
            },
            "last_withdraw": last_withdraw_data
        }


def main():
    """Main execution loop"""
    logger.info("=" * 60)
    logger.info("CETWS Wallet Manager - Starting")
    logger.info("=" * 60)

    try:
        wm = WalletManager()

        # Run check and withdraw
        wm.check_and_withdraw()

        # Print status
        status = wm.get_status()
        logger.info("\\nCurrent Status:")
        logger.info(f"  Total Balance: ${status['balance']['total']:.2f}")
        logger.info(f"  OWS Address: {status['ows']['solana_address']}")
        logger.info(f"  Profit Threshold: ${status['config']['profit_threshold']:.2f}")

        if status['last_withdraw']:
            lw = status['last_withdraw']
            logger.info(f"\\nLast Withdrawal:")
            logger.info(f"  Date: {datetime.fromtimestamp(lw['timestamp']).strftime('%Y-%m-%d %H:%M:%S')}")
            logger.info(f"  Amount: ${lw['amount_usd']:.2f} ({lw['sol_amount']:.4f} SOL)")
            logger.info(f"  Status: {lw['status']}")

        logger.info("=" * 60)
        logger.info("Wallet Manager - Cycle Complete")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"Fatal error in main: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
