#!/usr/bin/env python3
"""
Predator Module - Social Sentiment Sniper (POC)
Monitors social media for alpha signals and executes rapid trades

Features:
- Claude LLM sentiment analysis
- Contract address extraction
- Burner wallet rotation
- Legal Navigator context injection

Author: CETWS Team
Version: 1.0.0 (POC)
"""

import os
import re
import json
import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class PredatorModule:
    """
    Aggressive trading module based on social sentiment

    WARNING: HIGH RISK - Use only with experimental capital (20% bucket)
    """

    def __init__(self, ows_bridge, jupiter_client=None):
        self.ows = ows_bridge
        self.jupiter = jupiter_client

        # Claude API for sentiment analysis
        self.claude_api_key = os.getenv("OPENROUTER_API_KEY")

        # Risk limits (experimental bucket)
        self.MAX_POSITION_SIZE_SOL = 0.5  # Max 0.5 SOL per snipe
        self.MAX_POSITIONS = 3  # Max 3 concurrent positions
        self.MAX_SLIPPAGE = 0.10  # 10% slippage tolerance (memecoins)

        # Take profit / Stop loss
        self.TAKE_PROFIT_PCT = 0.30  # +30% TP
        self.STOP_LOSS_PCT = -0.15  # -15% SL

        # Burner wallets
        self.burner_wallets = []
        self.current_burner_index = 0

        # Active positions
        self.positions = []

        logger.info("PredatorModule initialized (POC)")
        logger.warning("⚠️  HIGH RISK MODE - Experimental capital only")

    def analyze_sentiment(self, text: str, source: str = "twitter") -> Dict:
        """
        Analyze sentiment using Claude LLM

        Args:
            text: Social media text to analyze
            source: Source platform (twitter, telegram, etc)

        Returns:
            Sentiment analysis dict
        """
        logger.info(f"Analyzing sentiment from {source}...")

        # Extract contract address if present
        contract_address = self._extract_contract_address(text)

        if not contract_address:
            logger.debug("No contract address found in text")
            return {"valid": False, "reason": "no_contract_address"}

        # Call Claude for sentiment analysis
        sentiment_score = self._call_claude_sentiment(text)

        # Check for bullish keywords
        bullish_keywords = ["moon", "100x", "gem", "hidden", "alpha", "early"]
        bearish_keywords = ["rug", "scam", "dump", "exit", "warning"]

        bullish_count = sum(1 for kw in bullish_keywords if kw in text.lower())
        bearish_count = sum(1 for kw in bearish_keywords if kw in text.lower())

        # Calculate final score
        final_score = sentiment_score

        if bearish_count > 0:
            logger.warning(f"⚠️  Bearish keywords detected: {bearish_count}")
            final_score *= 0.5  # Heavily penalize

        result = {
            "valid": True,
            "contract_address": contract_address,
            "sentiment_score": final_score,
            "bullish_keywords": bullish_count,
            "bearish_keywords": bearish_count,
            "source": source,
            "timestamp": datetime.now().isoformat()
        }

        logger.info(f"Sentiment score: {final_score:.2f} | CA: {contract_address[:16]}...")

        return result

    def execute_snipe(self, contract_address: str, sentiment_score: float):
        """
        Execute snipe trade

        Args:
            contract_address: Token contract address
            sentiment_score: Sentiment score (0-1)
        """
        logger.info("=" * 60)
        logger.info(f"🎯 EXECUTING SNIPE")
        logger.info(f"Contract: {contract_address[:32]}...")
        logger.info(f"Sentiment: {sentiment_score:.2f}")
        logger.info("=" * 60)

        # Safety check: sentiment threshold
        if sentiment_score < 0.80:
            logger.warning(f"⚠️  Sentiment {sentiment_score:.2f} < 0.80 threshold, skipping")
            return

        # Safety check: max positions
        if len(self.positions) >= self.MAX_POSITIONS:
            logger.warning(f"⚠️  Max positions ({self.MAX_POSITIONS}) reached, skipping")
            return

        # Safety check: verify contract (not honeypot)
        if not self._is_safe_contract(contract_address):
            logger.error(f"❌ Contract failed safety checks")
            return

        # Get burner wallet
        burner_wallet = self._get_next_burner_wallet()
        logger.info(f"Using burner wallet: {burner_wallet[:16]}...")

        # Calculate position size (0.5 SOL max)
        position_size = min(self.MAX_POSITION_SIZE_SOL, sentiment_score * 0.7)
        logger.info(f"Position size: {position_size:.4f} SOL")

        # Execute buy via Jupiter (simulated for POC)
        logger.info("Executing buy order...")
        buy_result = self._execute_jupiter_swap(
            from_token="SOL",
            to_token=contract_address,
            amount=position_size,
            wallet=burner_wallet
        )

        if buy_result["success"]:
            # Track position
            position = {
                "contract_address": contract_address,
                "entry_price": buy_result["price"],
                "amount": buy_result["token_amount"],
                "sol_spent": position_size,
                "wallet": burner_wallet,
                "entry_time": datetime.now().isoformat(),
                "tp_price": buy_result["price"] * (1 + self.TAKE_PROFIT_PCT),
                "sl_price": buy_result["price"] * (1 + self.STOP_LOSS_PCT),
                "status": "open"
            }

            self.positions.append(position)

            logger.info(f"✅ Position opened")
            logger.info(f"   Entry: ${buy_result['price']:.6f}")
            logger.info(f"   TP: ${position['tp_price']:.6f} (+30%)")
            logger.info(f"   SL: ${position['sl_price']:.6f} (-15%)")

            # Monitor position
            self._monitor_position(position)

        else:
            logger.error(f"❌ Buy failed: {buy_result['error']}")

    def _extract_contract_address(self, text: str) -> Optional[str]:
        """
        Extract Solana contract address from text

        Solana addresses are base58, ~32-44 chars

        Args:
            text: Text to search

        Returns:
            Contract address or None
        """
        # Regex for Solana address (base58, 32-44 chars)
        pattern = r'\b[1-9A-HJ-NP-Za-km-z]{32,44}\b'

        matches = re.findall(pattern, text)

        if matches:
            # Return first match
            return matches[0]

        return None

    def _call_claude_sentiment(self, text: str) -> float:
        """
        Call Claude API for sentiment analysis

        Args:
            text: Text to analyze

        Returns:
            Sentiment score (0-1)
        """
        try:
            import requests

            if not self.claude_api_key:
                logger.warning("Claude API key not set, using fallback")
                return 0.5  # Neutral

            url = "https://openrouter.ai/api/v1/chat/completions"

            headers = {
                "Authorization": f"Bearer {self.claude_api_key}",
                "Content-Type": "application/json"
            }

            prompt = f"""Analyze this crypto social media post and give a sentiment score (0-1):
- 0 = very bearish/scam
- 0.5 = neutral
- 1 = very bullish/legitimate

Post: "{text}"

Respond with ONLY a number between 0 and 1."""

            data = {
                "model": "anthropic/claude-3.5-sonnet",
                "messages": [{"role": "user", "content": prompt}]
            }

            response = requests.post(url, headers=headers, json=data, timeout=30)

            if response.status_code == 200:
                result = response.json()
                score_text = result["choices"][0]["message"]["content"].strip()

                # Extract number
                score = float(score_text)
                return max(0.0, min(1.0, score))  # Clamp to 0-1

            else:
                logger.error(f"Claude API error: {response.status_code}")
                return 0.5

        except Exception as e:
            logger.error(f"Claude sentiment failed: {e}")
            return 0.5  # Neutral on error

    def _is_safe_contract(self, contract_address: str) -> bool:
        """
        Safety checks for contract

        Checks:
        - Not a known scam
        - Has liquidity (min $10K)
        - Not a honeypot
        - Recent activity

        Args:
            contract_address: Contract to check

        Returns:
            True if safe, False otherwise
        """
        logger.debug(f"Running safety checks on {contract_address[:16]}...")

        # In production: query rugcheck.xyz, birdeye.so, etc.
        # For POC: always return True (DANGEROUS - don't use with real money!)

        logger.warning("⚠️  POC MODE: Safety checks bypassed")
        return True

    def _get_next_burner_wallet(self) -> str:
        """
        Get next burner wallet (rotation for anti-detection)

        Returns:
            Burner wallet address
        """
        if not self.burner_wallets:
            # Create first burner
            burner = self._create_burner_wallet()
            self.burner_wallets.append(burner)

        # Rotate every 10 trades
        if len(self.positions) % 10 == 0 and len(self.positions) > 0:
            logger.info("Rotating to new burner wallet...")
            burner = self._create_burner_wallet()
            self.burner_wallets.append(burner)
            self.current_burner_index = len(self.burner_wallets) - 1

        return self.burner_wallets[self.current_burner_index]

    def _create_burner_wallet(self) -> str:
        """
        Create burner wallet from same seed (different derivation path)

        Returns:
            Burner wallet address
        """
        # Derivation path: m/44'/501'/0'/<burner_index>'
        burner_index = len(self.burner_wallets) + 1

        # In production: use OWS to derive account
        # For POC: simulate
        burner_address = f"Burner{burner_index}..." + "x" * 32

        logger.info(f"Created burner wallet #{burner_index}: {burner_address[:16]}...")

        return burner_address

    def _execute_jupiter_swap(self, from_token: str, to_token: str, amount: float, wallet: str) -> Dict:
        """
        Execute swap via Jupiter DEX

        Args:
            from_token: Source token (SOL)
            to_token: Target token (contract address)
            amount: Amount to swap
            wallet: Wallet to use

        Returns:
            Swap result dict
        """
        logger.info(f"Swapping {amount:.4f} {from_token} → {to_token[:16]}...")

        # In production: use actual Jupiter SDK
        # For POC: simulate

        return {
            "success": True,
            "price": 0.000123,  # Simulated price
            "token_amount": amount / 0.000123,  # Simulated token amount
            "slippage": 0.05,
            "tx_hash": "simulated_tx_hash"
        }

    def _monitor_position(self, position: Dict):
        """
        Monitor position for TP/SL

        Args:
            position: Position dict to monitor
        """
        logger.info(f"Monitoring position: {position['contract_address'][:16]}...")

        # In production: continuous price monitoring
        # Execute sell when TP or SL hit

        logger.debug("Position monitoring started (background)")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)s | %(message)s')

    from ows_bridge import OWSBridge

    ows = OWSBridge()
    predator = PredatorModule(ows)

    # Test sentiment analysis
    test_tweet = "🚀 New gem found! CA: 7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU - Early alpha, 100x potential! Moon soon! 🌙"

    print("\n🧪 Testing sentiment analysis...")
    result = predator.analyze_sentiment(test_tweet, source="twitter")

    if result["valid"]:
        print(f"\n✅ Sentiment Analysis:")
        print(f"  Contract: {result['contract_address']}")
        print(f"  Score: {result['sentiment_score']:.2f}")
        print(f"  Bullish keywords: {result['bullish_keywords']}")
        print(f"  Bearish keywords: {result['bearish_keywords']}")

        if result["sentiment_score"] > 0.80:
            print(f"\n🎯 HIGH CONVICTION - Would execute snipe (POC mode, skipping)")
