"""
Solana blockchain service for wallet management, DEX swaps, and trading operations.
"""

import os
import json
import base58
import base64
from typing import Optional, Dict, List
from decimal import Decimal

from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.transaction import VersionedTransaction
from solders import message
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Confirmed, Processed
from solana.rpc.types import TxOpts
from jupiter_python_sdk.jupiter import Jupiter

from encryption import encrypt_data, decrypt_data


class SolanaWallet:
    """Represents a Solana wallet with encrypted private key storage."""
    
    def __init__(self, keypair: Keypair):
        self.keypair = keypair
        self.public_key = str(keypair.pubkey())
    
    @classmethod
    def generate(cls) -> 'SolanaWallet':
        """Generate a new random wallet."""
        keypair = Keypair()
        return cls(keypair)
    
    @classmethod
    def from_private_key(cls, private_key_b58: str) -> 'SolanaWallet':
        """Load wallet from base58-encoded private key."""
        keypair = Keypair.from_base58_string(private_key_b58)
        return cls(keypair)
    
    def get_private_key_b58(self) -> str:
        """Get base58-encoded private key (64 bytes)."""
        return base58.b58encode(bytes(self.keypair)).decode()
    
    def encrypt_private_key(self, encryption_key: str) -> str:
        """Encrypt and return private key as base64."""
        private_key_b58 = self.get_private_key_b58()
        return encrypt_data(private_key_b58, encryption_key)
    
    @classmethod
    def from_encrypted_key(cls, encrypted_key: str, encryption_key: str) -> 'SolanaWallet':
        """Load wallet from encrypted private key."""
        private_key_b58 = decrypt_data(encrypted_key, encryption_key)
        return cls.from_private_key(private_key_b58)


class SolanaService:
    """Main service for interacting with Solana blockchain and Jupiter DEX."""
    
    def __init__(self, rpc_url: Optional[str] = None, use_mainnet: bool = False):
        """
        Initialize Solana service.
        
        Args:
            rpc_url: Custom RPC endpoint (optional)
            use_mainnet: If True, use mainnet-beta; if False, use devnet
        """
        if rpc_url:
            self.rpc_url = rpc_url
        elif use_mainnet:
            self.rpc_url = "https://api.mainnet-beta.solana.com"
        else:
            self.rpc_url = "https://api.devnet.solana.com"
        
        self.client: Optional[AsyncClient] = None
        self.jupiter: Optional[Jupiter] = None
    
    async def connect(self):
        """Initialize async client and Jupiter instance."""
        self.client = AsyncClient(self.rpc_url)
        
    async def disconnect(self):
        """Close async client connection."""
        if self.client:
            await self.client.close()
    
    async def get_balance(self, public_key: str) -> float:
        """
        Get SOL balance for a wallet.
        
        Args:
            public_key: Wallet public key as base58 string
            
        Returns:
            Balance in SOL (not lamports)
        """
        if not self.client:
            await self.connect()
        
        pubkey = Pubkey.from_string(public_key)
        response = await self.client.get_balance(pubkey)
        lamports = response.value
        return lamports / 1_000_000_000  # Convert lamports to SOL
    
    async def get_token_balance(self, wallet_pubkey: str, token_mint: str) -> Dict:
        """
        Get SPL token balance for a wallet.
        
        Args:
            wallet_pubkey: Wallet public key
            token_mint: Token mint address
            
        Returns:
            Dict with balance info
        """
        if not self.client:
            await self.connect()
        
        # This is a simplified version - full implementation would use getTokenAccountsByOwner
        return {
            "mint": token_mint,
            "balance": 0,
            "decimals": 9
        }
    
    def initialize_jupiter(self, wallet: SolanaWallet):
        """Initialize Jupiter for trading with a specific wallet."""
        if not self.client:
            raise Exception("Must connect to RPC first")
        
        self.jupiter = Jupiter(
            async_client=self.client,
            keypair=wallet.keypair
        )
    
    async def get_quote(
        self,
        input_mint: str,
        output_mint: str,
        amount: int,
        slippage_bps: int = 50
    ) -> Dict:
        """
        Get swap quote from Jupiter.
        
        Args:
            input_mint: Input token mint address
            output_mint: Output token mint address
            amount: Amount in smallest units (lamports for SOL)
            slippage_bps: Slippage in basis points (50 = 0.5%)
            
        Returns:
            Quote response dict
        """
        if not self.jupiter:
            raise Exception("Jupiter not initialized. Call initialize_jupiter() first.")
        
        quote = await self.jupiter.quote(
            input_mint=input_mint,
            output_mint=output_mint,
            amount=amount,
            slippage_bps=slippage_bps
        )
        return quote
    
    async def execute_swap(
        self,
        wallet: SolanaWallet,
        input_mint: str,
        output_mint: str,
        amount: int,
        slippage_bps: int = 50
    ) -> Dict:
        """
        Execute a token swap on Jupiter.
        
        Args:
            wallet: SolanaWallet instance
            input_mint: Input token mint address
            output_mint: Output token mint address
            amount: Amount in smallest units
            slippage_bps: Slippage tolerance in basis points
            
        Returns:
            Transaction result with signature
        """
        if not self.client:
            await self.connect()
        
        # Initialize Jupiter with this wallet
        self.initialize_jupiter(wallet)
        
        # Execute swap
        transaction_data = await self.jupiter.swap(
            input_mint=input_mint,
            output_mint=output_mint,
            amount=amount,
            slippage_bps=slippage_bps
        )
        
        # Sign and send transaction
        raw_transaction = VersionedTransaction.from_bytes(
            base64.b64decode(transaction_data)
        )
        signature = wallet.keypair.sign_message(
            message.to_bytes_versioned(raw_transaction.message)
        )
        signed_txn = VersionedTransaction.populate(
            raw_transaction.message,
            [signature]
        )
        
        opts = TxOpts(skip_preflight=False, preflight_commitment=Processed)
        result = await self.client.send_raw_transaction(
            txn=bytes(signed_txn),
            opts=opts
        )
        
        transaction_id = json.loads(result.to_json())['result']
        
        return {
            "signature": transaction_id,
            "explorer_url": f"https://explorer.solana.com/tx/{transaction_id}",
            "input_mint": input_mint,
            "output_mint": output_mint,
            "amount": amount
        }
    
    async def create_limit_order(
        self,
        wallet: SolanaWallet,
        input_mint: str,
        output_mint: str,
        in_amount: int,
        out_amount: int
    ) -> Dict:
        """
        Create a limit order on Jupiter.
        
        Args:
            wallet: SolanaWallet instance
            input_mint: Input token mint
            output_mint: Output token mint
            in_amount: Input amount
            out_amount: Expected output amount
            
        Returns:
            Order creation result
        """
        if not self.jupiter:
            self.initialize_jupiter(wallet)
        
        result = await self.jupiter.open_order(
            input_mint=input_mint,
            output_mint=output_mint,
            in_amount=in_amount,
            out_amount=out_amount
        )
        
        return result
    
    async def get_open_orders(self, wallet_address: str) -> List[Dict]:
        """Get all open limit orders for a wallet."""
        if not self.jupiter:
            raise Exception("Jupiter not initialized")
        
        orders = await self.jupiter.query_open_orders(wallet_address)
        return orders
    
    async def cancel_orders(self, wallet: SolanaWallet, order_ids: List[str]) -> Dict:
        """Cancel specific limit orders."""
        if not self.jupiter:
            self.initialize_jupiter(wallet)
        
        result = await self.jupiter.cancel_orders(order_ids)
        return result
    
    async def get_token_price(self, token_id: str) -> Dict:
        """Get current price for a token from Jupiter."""
        if not self.jupiter:
            raise Exception("Jupiter not initialized")
        
        price_data = await self.jupiter.get_token_price(token_id)
        return price_data


# Common Solana token mint addresses
TOKENS = {
    "SOL": "So11111111111111111111111111111111111111112",
    "USDC": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
    "USDT": "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB",
    "BONK": "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263",
}


def get_token_mint(symbol: str) -> Optional[str]:
    """Get token mint address by symbol."""
    return TOKENS.get(symbol.upper())
