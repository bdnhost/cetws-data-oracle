#!/usr/bin/env python3
"""
Solana Client - Blockchain interaction for CETWS DeFi Manager
Handles RPC connections, transaction building, signing, and broadcasting.

Author: CETWS Team
Version: 1.0.0
Date: 2026-03-24
"""

import logging
from typing import Optional, Dict, List, Any
from solana.rpc.api import Client
from solana.rpc.commitment import Confirmed, Finalized
from solders.pubkey import Pubkey
from solders.transaction import Transaction
from solders.message import Message
from solders.instruction import Instruction, AccountMeta
from solders.hash import Hash
from solders.keypair import Keypair
from solders.system_program import TransferParams, transfer

logger = logging.getLogger(__name__)


class SolanaClient:
    """
    Solana blockchain client for DeFi operations
    """

    def __init__(self, rpc_url: str = "https://api.mainnet-beta.solana.com"):
        """
        Initialize Solana client

        Args:
            rpc_url: Solana RPC endpoint (mainnet/devnet)
        """
        self.rpc_url = rpc_url
        self.client = Client(rpc_url, commitment=Confirmed)
        logger.info(f"Solana client initialized: {rpc_url}")

    def get_balance(self, address: str) -> float:
        """
        Get SOL balance for an address

        Args:
            address: Solana wallet address (base58)

        Returns:
            Balance in SOL (not lamports)
        """
        try:
            pubkey = Pubkey.from_string(address)
            response = self.client.get_balance(pubkey, commitment=Confirmed)

            if response.value is not None:
                # Convert lamports to SOL (1 SOL = 10^9 lamports)
                balance_sol = response.value / 1e9
                logger.info(f"Balance for {address[:16]}...: {balance_sol:.6f} SOL")
                return balance_sol
            else:
                logger.error(f"Failed to get balance: {response}")
                return 0.0

        except Exception as e:
            logger.error(f"Error getting balance: {e}")
            return 0.0

    def get_token_balance(self, wallet_address: str, token_mint: str) -> float:
        """
        Get SPL token balance for a wallet

        Args:
            wallet_address: Wallet address
            token_mint: Token mint address (e.g., mSOL mint)

        Returns:
            Token balance
        """
        try:
            wallet_pubkey = Pubkey.from_string(wallet_address)
            mint_pubkey = Pubkey.from_string(token_mint)

            # Get token accounts for this wallet
            response = self.client.get_token_accounts_by_owner(
                wallet_pubkey,
                {"mint": mint_pubkey},
                commitment=Confirmed
            )

            if response.value:
                for account in response.value:
                    # Parse token account data
                    # This is simplified - full implementation needs proper parsing
                    account_data = account.account.data
                    # Token amount is at offset 64-72 (8 bytes, little-endian)
                    # Decimals vary by token (mSOL = 9, USDC = 6)
                    pass

            return 0.0

        except Exception as e:
            logger.error(f"Error getting token balance: {e}")
            return 0.0

    def get_recent_blockhash(self) -> Optional[Hash]:
        """
        Get recent blockhash for transaction

        Returns:
            Recent blockhash or None if failed
        """
        try:
            response = self.client.get_latest_blockhash(commitment=Confirmed)
            if response.value:
                blockhash = response.value.blockhash
                logger.debug(f"Recent blockhash: {blockhash}")
                return blockhash
            else:
                logger.error("Failed to get recent blockhash")
                return None

        except Exception as e:
            logger.error(f"Error getting blockhash: {e}")
            return None

    def simulate_transaction(self, transaction: Transaction) -> Dict[str, Any]:
        """
        Simulate transaction before sending (safety check)

        Args:
            transaction: Transaction to simulate

        Returns:
            Simulation result dict
        """
        try:
            response = self.client.simulate_transaction(transaction, commitment=Confirmed)

            result = {
                "success": response.value.err is None,
                "logs": response.value.logs if response.value.logs else [],
                "units_consumed": response.value.units_consumed if response.value.units_consumed else 0,
                "error": str(response.value.err) if response.value.err else None
            }

            if result["success"]:
                logger.info(f"✅ Simulation successful, units: {result['units_consumed']}")
            else:
                logger.error(f"❌ Simulation failed: {result['error']}")
                logger.error(f"Logs: {result['logs']}")

            return result

        except Exception as e:
            logger.error(f"Error simulating transaction: {e}")
            return {"success": False, "error": str(e)}

    def send_transaction(
        self,
        transaction: Transaction,
        signers: List[Keypair],
        skip_preflight: bool = False,
        max_retries: int = 3
    ) -> Optional[str]:
        """
        Sign and send transaction to Solana

        Args:
            transaction: Transaction to send
            signers: List of keypairs to sign with
            skip_preflight: Skip simulation check
            max_retries: Max retry attempts

        Returns:
            Transaction signature (hash) or None if failed
        """
        try:
            # Sign transaction
            transaction.sign(signers)

            # Send transaction
            response = self.client.send_transaction(
                transaction,
                skip_preflight=skip_preflight,
                max_retries=max_retries
            )

            if response.value:
                signature = str(response.value)
                logger.info(f"✅ Transaction sent: {signature}")
                return signature
            else:
                logger.error(f"❌ Failed to send transaction: {response}")
                return None

        except Exception as e:
            logger.error(f"Error sending transaction: {e}")
            return None

    def confirm_transaction(
        self,
        signature: str,
        commitment: str = "confirmed",
        timeout: int = 60
    ) -> bool:
        """
        Wait for transaction confirmation

        Args:
            signature: Transaction signature to confirm
            commitment: Commitment level (confirmed/finalized)
            timeout: Max seconds to wait

        Returns:
            True if confirmed, False otherwise
        """
        try:
            from solana.rpc.commitment import Confirmed, Finalized
            commitment_level = Finalized if commitment == "finalized" else Confirmed

            response = self.client.confirm_transaction(
                signature,
                commitment=commitment_level
            )

            if response.value:
                logger.info(f"✅ Transaction confirmed: {signature}")
                return True
            else:
                logger.error(f"❌ Transaction not confirmed: {signature}")
                return False

        except Exception as e:
            logger.error(f"Error confirming transaction: {e}")
            return False

    def build_transfer_transaction(
        self,
        from_pubkey: Pubkey,
        to_pubkey: Pubkey,
        lamports: int
    ) -> Optional[Transaction]:
        """
        Build a simple SOL transfer transaction

        Args:
            from_pubkey: Sender public key
            to_pubkey: Recipient public key
            lamports: Amount in lamports (1 SOL = 10^9 lamports)

        Returns:
            Unsigned transaction or None if failed
        """
        try:
            # Get recent blockhash
            blockhash = self.get_recent_blockhash()
            if not blockhash:
                return None

            # Create transfer instruction
            transfer_ix = transfer(
                TransferParams(
                    from_pubkey=from_pubkey,
                    to_pubkey=to_pubkey,
                    lamports=lamports
                )
            )

            # Build transaction
            message = Message([transfer_ix], from_pubkey)
            transaction = Transaction([from_pubkey], message, blockhash)

            logger.info(f"Built transfer: {lamports / 1e9:.6f} SOL from {from_pubkey} to {to_pubkey}")
            return transaction

        except Exception as e:
            logger.error(f"Error building transfer transaction: {e}")
            return None

    def get_transaction_details(self, signature: str) -> Optional[Dict[str, Any]]:
        """
        Get details of a confirmed transaction

        Args:
            signature: Transaction signature

        Returns:
            Transaction details dict or None
        """
        try:
            response = self.client.get_transaction(
                signature,
                commitment=Confirmed,
                max_supported_transaction_version=0
            )

            if response.value:
                tx = response.value
                return {
                    "signature": signature,
                    "slot": tx.slot,
                    "block_time": tx.block_time,
                    "meta": tx.transaction.meta,
                    "success": tx.transaction.meta.err is None if tx.transaction.meta else False
                }
            else:
                logger.error(f"Transaction not found: {signature}")
                return None

        except Exception as e:
            logger.error(f"Error getting transaction: {e}")
            return None

    def get_account_info(self, address: str) -> Optional[Dict[str, Any]]:
        """
        Get account information

        Args:
            address: Account address

        Returns:
            Account info dict or None
        """
        try:
            pubkey = Pubkey.from_string(address)
            response = self.client.get_account_info(pubkey, commitment=Confirmed)

            if response.value:
                account = response.value
                return {
                    "lamports": account.lamports,
                    "owner": str(account.owner),
                    "executable": account.executable,
                    "rent_epoch": account.rent_epoch,
                    "data_size": len(account.data) if account.data else 0
                }
            else:
                logger.warning(f"Account not found: {address}")
                return None

        except Exception as e:
            logger.error(f"Error getting account info: {e}")
            return None

    def get_health(self) -> bool:
        """
        Check if RPC connection is healthy

        Returns:
            True if healthy, False otherwise
        """
        try:
            response = self.client.get_health()
            healthy = response.value == "ok"

            if healthy:
                logger.debug("RPC connection healthy")
            else:
                logger.warning("RPC connection unhealthy")

            return healthy

        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Initialize client (mainnet)
    client = SolanaClient()

    # Check health
    if client.get_health():
        print("✅ Solana RPC connection healthy")

    # Test balance check (OWS wallet)
    test_address = "69PFa8QqseawTvrvCjpHfgvpj52iCDGQy1111N3soKv6"
    balance = client.get_balance(test_address)
    print(f"Balance: {balance:.6f} SOL")

    # Get account info
    account_info = client.get_account_info(test_address)
    if account_info:
        print(f"Account lamports: {account_info['lamports']}")
        print(f"Account owner: {account_info['owner']}")
