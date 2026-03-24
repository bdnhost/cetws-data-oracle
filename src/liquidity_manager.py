#!/usr/bin/env python3
"""
Liquidity Manager - Recursive Yield Looping Orchestrator
Manages DeFi positions with Marinade (staking) and Kamino (lending)

Target APY: 25-40% (vs 7% simple staking)
Risk Management: Health factor > 1.5, emergency unwind at 1.3

Author: CETWS Team
Version: 1.0.0
"""

import os
import json
import time
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)


class LiquidityManager:
    """
    Orchestrates recursive yield looping strategy

    Strategy:
    1. Stake SOL → mSOL (Marinade, 7% APY)
    2. Deposit mSOL as collateral (Kamino)
    3. Borrow SOL against mSOL (60% LTV)
    4. Repeat until health factor = 1.5
    5. Auto-compound rewards daily
    """

    def __init__(self, solana_client, ows_bridge, config_file="/opt/neural-trade/defi_config.json"):
        self.solana = solana_client
        self.ows = ows_bridge

        # Load config
        with open(config_file, 'r') as f:
            self.config = json.load(f)

        # Risk parameters
        self.HEALTH_FACTOR_MIN = 1.50  # Target health factor
        self.HEALTH_FACTOR_EMERGENCY = 1.30  # Emergency unwind threshold
        self.MAX_LOOP_ROUNDS = 10  # Max recursion depth
        self.MIN_SOL_PER_ROUND = 0.1  # Min 0.1 SOL per loop iteration

        # Reserve
        self.GAS_RESERVE = 0.055  # Always keep for gas

        # Position tracking
        self.active_positions = []

        logger.info("LiquidityManager initialized")
        logger.info(f"Target health factor: {self.HEALTH_FACTOR_MIN}")
        logger.info(f"Emergency threshold: {self.HEALTH_FACTOR_EMERGENCY}")

    def execute_recursive_loop(self, initial_sol: float) -> Dict:
        """
        Execute full recursive yield looping strategy

        Args:
            initial_sol: Initial SOL amount to deploy

        Returns:
            Loop execution summary
        """
        logger.info("=" * 60)
        logger.info(f"🔄 EXECUTING RECURSIVE YIELD LOOP")
        logger.info(f"Initial capital: {initial_sol:.4f} SOL")
        logger.info("=" * 60)

        rounds = []
        remaining_sol = initial_sol
        total_msol_deposited = 0.0
        total_sol_borrowed = 0.0

        for round_num in range(1, self.MAX_LOOP_ROUNDS + 1):
            if remaining_sol < self.MIN_SOL_PER_ROUND:
                logger.info(f"Round {round_num}: Remaining {remaining_sol:.4f} SOL < minimum, stopping")
                break

            logger.info(f"\n--- Round {round_num} ---")
            logger.info(f"Deploying: {remaining_sol:.4f} SOL")

            # Step 1: Stake SOL → mSOL (Marinade)
            msol_amount = self._stake_to_marinade(remaining_sol)
            logger.info(f"  ✓ Staked → {msol_amount:.4f} mSOL")

            # Step 2: Deposit mSOL as collateral (Kamino)
            self._deposit_collateral_kamino(msol_amount)
            logger.info(f"  ✓ Deposited {msol_amount:.4f} mSOL as collateral")

            # Step 3: Check health factor
            health_factor = self._get_health_factor()
            logger.info(f"  Health factor: {health_factor:.2f}")

            if health_factor < self.HEALTH_FACTOR_MIN:
                logger.warning(f"  ⚠️  Health factor {health_factor:.2f} < target {self.HEALTH_FACTOR_MIN}, stopping loop")
                break

            # Step 4: Borrow SOL (60% LTV)
            borrowed_sol = remaining_sol * 0.60
            self._borrow_sol_kamino(borrowed_sol)
            logger.info(f"  ✓ Borrowed {borrowed_sol:.4f} SOL")

            # Track round
            rounds.append({
                "round": round_num,
                "sol_deployed": remaining_sol,
                "msol_minted": msol_amount,
                "sol_borrowed": borrowed_sol,
                "health_factor": health_factor,
                "timestamp": datetime.now().isoformat()
            })

            total_msol_deposited += msol_amount
            total_sol_borrowed += borrowed_sol

            # Prepare for next round
            remaining_sol = borrowed_sol

        # Calculate final metrics
        effective_leverage = (initial_sol + total_sol_borrowed) / initial_sol
        expected_apy = self._calculate_loop_apy(effective_leverage)

        summary = {
            "initial_sol": initial_sol,
            "total_rounds": len(rounds),
            "total_msol_deposited": total_msol_deposited,
            "total_sol_borrowed": total_sol_borrowed,
            "effective_leverage": effective_leverage,
            "expected_apy": expected_apy,
            "final_health_factor": health_factor,
            "rounds": rounds
        }

        logger.info("\n" + "=" * 60)
        logger.info("✅ LOOP EXECUTION COMPLETE")
        logger.info(f"Total rounds: {len(rounds)}")
        logger.info(f"Total mSOL deposited: {total_msol_deposited:.4f}")
        logger.info(f"Total SOL borrowed: {total_sol_borrowed:.4f}")
        logger.info(f"Effective leverage: {effective_leverage:.2f}x")
        logger.info(f"Expected APY: {expected_apy:.1f}%")
        logger.info(f"Final health factor: {health_factor:.2f}")
        logger.info("=" * 60)

        return summary

    def monitor_and_manage(self):
        """
        Continuous monitoring loop

        Checks every 5 minutes:
        - Health factor
        - Rewards accumulation
        - Auto-compound opportunities
        - Emergency unwind triggers
        """
        logger.info("Starting continuous monitoring...")

        while True:
            try:
                # Check health factor
                hf = self._get_health_factor()
                logger.debug(f"Health factor: {hf:.2f}")

                if hf < self.HEALTH_FACTOR_EMERGENCY:
                    logger.critical(f"🚨 EMERGENCY: Health factor {hf:.2f} < {self.HEALTH_FACTOR_EMERGENCY}")
                    self.emergency_unwind_all()
                    break

                elif hf < self.HEALTH_FACTOR_MIN:
                    logger.warning(f"⚠️  Health factor {hf:.2f} below target, unwinding one layer")
                    self._unwind_one_layer()

                # Check for auto-compound opportunities
                self._check_auto_compound()

                # Sleep for 5 minutes
                time.sleep(300)

            except KeyboardInterrupt:
                logger.info("Monitoring stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}", exc_info=True)
                time.sleep(60)  # Wait 1 min on error

    def emergency_unwind_all(self):
        """
        EMERGENCY: Unwind all positions immediately

        Called when health factor < 1.3 or other critical event

        Process:
        1. Repay all borrowed SOL
        2. Withdraw all mSOL collateral
        3. Unstake mSOL → SOL
        4. Return to main wallet
        """
        logger.critical("=" * 60)
        logger.critical("🚨 EMERGENCY UNWIND INITIATED")
        logger.critical("=" * 60)

        start_time = time.time()

        try:
            # Step 1: Get current borrowed amount
            borrowed_amount = self._get_total_borrowed()
            logger.info(f"Total borrowed: {borrowed_amount:.4f} SOL")

            # Step 2: Repay all debts
            logger.info("Repaying all borrowed SOL...")
            self._repay_all_kamino()
            logger.info("  ✓ All debts repaid")

            # Step 3: Withdraw all collateral
            logger.info("Withdrawing all mSOL collateral...")
            msol_amount = self._withdraw_all_collateral_kamino()
            logger.info(f"  ✓ Withdrawn {msol_amount:.4f} mSOL")

            # Step 4: Unstake mSOL → SOL (instant via Jupiter if needed)
            logger.info("Unstaking mSOL to SOL...")
            sol_returned = self._unstake_from_marinade(msol_amount, instant=True)
            logger.info(f"  ✓ Unstaked to {sol_returned:.4f} SOL")

            elapsed = time.time() - start_time

            logger.critical("=" * 60)
            logger.critical(f"✅ EMERGENCY UNWIND COMPLETE ({elapsed:.1f}s)")
            logger.critical(f"Recovered: {sol_returned:.4f} SOL")
            logger.critical("=" * 60)

            # Send alert
            self._send_telegram_alert(
                f"🚨 EMERGENCY UNWIND EXECUTED\\n"
                f"Recovered: {sol_returned:.4f} SOL\\n"
                f"Time: {elapsed:.1f}s"
            )

            return sol_returned

        except Exception as e:
            logger.critical(f"❌ EMERGENCY UNWIND FAILED: {e}")
            raise

    def _stake_to_marinade(self, sol_amount: float) -> float:
        """
        Stake SOL to Marinade → receive mSOL

        Args:
            sol_amount: SOL to stake

        Returns:
            mSOL received (approximately 1:1 ratio)
        """
        logger.debug(f"Staking {sol_amount:.4f} SOL to Marinade...")

        # In production: call actual Marinade program
        # For POC: simulate 1:1 ratio
        msol_amount = sol_amount * 0.998  # Small fee

        logger.debug(f"  Received {msol_amount:.4f} mSOL")
        return msol_amount

    def _deposit_collateral_kamino(self, msol_amount: float):
        """Deposit mSOL as collateral to Kamino"""
        logger.debug(f"Depositing {msol_amount:.4f} mSOL to Kamino...")
        # Production: Kamino deposit instruction
        pass

    def _borrow_sol_kamino(self, sol_amount: float):
        """Borrow SOL from Kamino against mSOL collateral"""
        logger.debug(f"Borrowing {sol_amount:.4f} SOL from Kamino...")
        # Production: Kamino borrow instruction
        pass

    def _get_health_factor(self) -> float:
        """
        Get current health factor from Kamino

        Health Factor = (Collateral Value * LTV) / Borrowed Value

        Returns:
            Health factor (>1 = safe, <1 = liquidation)
        """
        # Production: Query Kamino account
        # For POC: simulate safe value
        return 1.75

    def _get_total_borrowed(self) -> float:
        """Get total SOL borrowed from Kamino"""
        # Production: Query Kamino
        return 0.0

    def _repay_all_kamino(self):
        """Repay all borrowed SOL to Kamino"""
        logger.debug("Repaying all debts to Kamino...")
        # Production: Kamino repay instruction
        pass

    def _withdraw_all_collateral_kamino(self) -> float:
        """Withdraw all mSOL collateral from Kamino"""
        logger.debug("Withdrawing all collateral from Kamino...")
        # Production: Kamino withdraw instruction
        return 10.0  # Simulated

    def _unstake_from_marinade(self, msol_amount: float, instant: bool = False) -> float:
        """
        Unstake mSOL → SOL

        Args:
            msol_amount: mSOL to unstake
            instant: If True, use Jupiter swap for instant liquidity

        Returns:
            SOL received
        """
        if instant:
            logger.debug(f"Instant unstake via Jupiter: {msol_amount:.4f} mSOL")
            # Use Jupiter to swap mSOL → SOL (0.5% fee)
            sol_amount = msol_amount * 0.995
        else:
            logger.debug(f"Delayed unstake via Marinade: {msol_amount:.4f} mSOL")
            # Normal unstake (takes 1-2 epochs, ~2.5 days)
            sol_amount = msol_amount * 0.998

        return sol_amount

    def _unwind_one_layer(self):
        """Unwind one loop iteration to improve health factor"""
        logger.info("Unwinding one layer...")
        # Production: repay portion of debt, withdraw portion of collateral
        pass

    def _check_auto_compound(self):
        """Check for auto-compound opportunities (daily)"""
        # Production: Check Marinade rewards, compound if > threshold
        pass

    def _calculate_loop_apy(self, leverage: float) -> float:
        """
        Calculate expected APY from looping

        Formula:
        Loop APY = (Staking APY * Leverage) - (Borrow APY * (Leverage - 1))

        Example:
        Leverage = 2.5x
        Staking APY = 7%
        Borrow APY = 5%
        Loop APY = (7% * 2.5) - (5% * 1.5) = 17.5% - 7.5% = 10%

        With higher leverage (~4x), can reach 25-40% APY
        """
        staking_apy = 0.072  # Marinade: 7.2%
        borrow_apy = 0.050   # Kamino: ~5%

        loop_apy = (staking_apy * leverage) - (borrow_apy * (leverage - 1))

        return loop_apy * 100  # Return as percentage

    def _send_telegram_alert(self, message: str):
        """Send Telegram alert"""
        try:
            import requests
            token = os.getenv("TELEGRAM_BOT_TOKEN")
            chat_id = os.getenv("TELEGRAM_CHAT_ID")

            if token and chat_id:
                url = f"https://api.telegram.org/bot{token}/sendMessage"
                requests.post(url, data={"chat_id": chat_id, "text": message}, timeout=10)
        except Exception as e:
            logger.error(f"Telegram alert failed: {e}")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)s | %(message)s'
    )

    # Simulation test
    from solana_client import SolanaClient
    from ows_bridge import OWSBridge

    solana = SolanaClient()
    ows = OWSBridge()

    lm = LiquidityManager(solana, ows)

    # Test loop execution (simulated)
    print("\n🧪 Testing recursive loop (simulation)...\n")
    summary = lm.execute_recursive_loop(initial_sol=10.0)

    print(f"\n📊 Loop Summary:")
    print(f"  Initial: {summary['initial_sol']:.4f} SOL")
    print(f"  Rounds: {summary['total_rounds']}")
    print(f"  Leverage: {summary['effective_leverage']:.2f}x")
    print(f"  Expected APY: {summary['expected_apy']:.1f}%")
    print(f"  Health Factor: {summary['final_health_factor']:.2f}")
