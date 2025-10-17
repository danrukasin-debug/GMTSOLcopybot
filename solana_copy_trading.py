"""
Solana copy trading engine using Jupiter DEX aggregator.
"""

import os
import asyncio
from typing import List, Dict, Optional
from decimal import Decimal

from database import Database
from solana_service import SolanaService, SolanaWallet, get_token_mint


class SolanaCopyTradingEngine:
    """Execute leader trades and automatically copy to followers on Solana."""
    
    def __init__(self, database: Database, bot, use_mainnet: bool = False):
        self.db = database
        self.bot = bot
        self.use_mainnet = use_mainnet
        self.solana_service = SolanaService(use_mainnet=use_mainnet)
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'
    
    async def execute_follower_copy_trade(
        self,
        follower_telegram_id: str,
        input_token: str,
        output_token: str,
        usd_amount: float,
        slippage_bps: int = 50
    ) -> bool:
        """
        Execute a copy trade for a specific follower with calculated USD amount.
        This is used by the transaction monitor for auto-copy.
        
        Args:
            follower_telegram_id: Telegram ID of the follower
            input_token: Input token symbol
            output_token: Output token symbol
            usd_amount: USD amount to trade (already calculated with copy %)
            slippage_bps: Slippage tolerance in basis points
            
        Returns:
            True if successful, False otherwise
        """
        await self.solana_service.connect()
        
        try:
            input_mint = get_token_mint(input_token)
            output_mint = get_token_mint(output_token)
            
            if not input_mint or not output_mint:
                return False
            
            follower_wallet_data = self.db.get_wallet(follower_telegram_id)
            if not follower_wallet_data:
                return False
            
            encryption_key = os.getenv('ENCRYPTION_KEY')
            follower_wallet = SolanaWallet.from_encrypted_key(
                follower_wallet_data.encrypted_private_key,
                encryption_key
            )
            
            amount_in_tokens = await self._convert_usd_to_tokens(
                input_token,
                input_mint,
                usd_amount
            )
            
            if self.dry_run:
                tx_signature = "DRY_RUN_TX"
            else:
                tx_signature = await self.solana_service.swap_tokens(
                    follower_wallet,
                    input_mint,
                    output_mint,
                    amount_in_tokens,
                    slippage_bps
                )
            
            self.db.log_trade(
                follower_telegram_id=str(follower_telegram_id),
                input_token=input_token,
                output_token=output_token,
                input_amount=float(amount_in_tokens),
                output_amount=0.0,
                usd_value=usd_amount,
                tx_signature=tx_signature
            )
            
            return True
            
        except Exception as e:
            import logging
            logging.error(f"Follower copy trade failed for {follower_telegram_id}: {e}")
            return False
        finally:
            await self.solana_service.disconnect()
    
    async def execute_leader_trade(
        self,
        leader_telegram_id: str,
        input_token: str,
        output_token: str,
        usd_amount: float,
        slippage_bps: int = 50
    ) -> Dict:
        """
        Execute a leader trade in USD terms and copy to all active followers.
        
        Args:
            leader_telegram_id: Telegram ID of the leader
            input_token: Input token symbol (e.g., 'SOL', 'USDC')
            output_token: Output token symbol
            usd_amount: Amount in USD to trade
            slippage_bps: Slippage tolerance in basis points
            
        Returns:
            Result summary with leader and follower trade info
        """
        await self.solana_service.connect()
        
        try:
            input_mint = get_token_mint(input_token)
            output_mint = get_token_mint(output_token)
            
            if not input_mint or not output_mint:
                raise ValueError(f"Invalid token symbols: {input_token} or {output_token}")
            
            leader_wallet_data = self.db.get_wallet(leader_telegram_id)
            if not leader_wallet_data:
                raise ValueError("Leader wallet not found")
            
            encryption_key = os.getenv('ENCRYPTION_KEY')
            leader_wallet = SolanaWallet.from_encrypted_key(
                leader_wallet_data.encrypted_private_key,
                encryption_key
            )
            
            amount_in_tokens = await self._convert_usd_to_tokens(
                input_token,
                input_mint,
                usd_amount
            )
            
            if self.dry_run:
                print(f"[DRY RUN] Leader trade: {usd_amount} USD = {amount_in_tokens} {input_token} -> {output_token}")
                leader_result = {
                    "signature": "DRY_RUN_TX",
                    "amount": amount_in_tokens,
                    "usd_value": usd_amount
                }
            else:
                leader_result = await self.solana_service.execute_swap(
                    wallet=leader_wallet,
                    input_mint=input_mint,
                    output_mint=output_mint,
                    amount=int(amount_in_tokens),
                    slippage_bps=slippage_bps
                )
            
            self.db.log_trade(
                leader_telegram_id=leader_telegram_id,
                follower_telegram_id=leader_telegram_id,
                trade_type='leader_trade',
                dex='jupiter',
                input_token=input_token,
                output_token=output_token,
                input_amount=amount_in_tokens,
                tx_signature=leader_result.get('signature'),
                explorer_url=leader_result.get('explorer_url'),
                status='completed'
            )
            
            await self.bot.send_message(
                chat_id=leader_telegram_id,
                text=f"✅ Leader trade executed!\n\n"
                     f"Trade: {input_token} → {output_token}\n"
                     f"Amount: ${usd_amount:.2f}\n"
                     f"TX: {leader_result.get('signature', 'N/A')[:16]}..."
            )
            
            followers = self.db.get_all_active_followers()
            follower_results = []
            
            for follower in followers:
                if follower.telegram_id == leader_telegram_id:
                    continue
                
                try:
                    follower_result = await self._execute_follower_trade(
                        follower=follower,
                        input_token=input_token,
                        output_token=output_token,
                        input_mint=input_mint,
                        output_mint=output_mint,
                        leader_usd_amount=usd_amount,
                        slippage_bps=slippage_bps
                    )
                    follower_results.append(follower_result)
                except Exception as e:
                    print(f"Error copying trade to follower {follower.telegram_id}: {e}")
                    follower_results.append({
                        "follower_id": follower.telegram_id,
                        "error": str(e)
                    })
            
            await self.solana_service.disconnect()
            
            return {
                "leader_trade": leader_result,
                "follower_trades": follower_results,
                "total_followers": len(follower_results)
            }
        
        except Exception as e:
            await self.solana_service.disconnect()
            raise e
    
    async def _execute_follower_trade(
        self,
        follower,
        input_token: str,
        output_token: str,
        input_mint: str,
        output_mint: str,
        leader_usd_amount: float,
        slippage_bps: int
    ) -> Dict:
        """Execute a copy trade for a single follower."""
        
        follower_wallet_data = self.db.get_wallet(follower.telegram_id)
        if not follower_wallet_data:
            raise ValueError(f"Follower {follower.telegram_id} has no wallet")
        
        encryption_key = os.getenv('ENCRYPTION_KEY')
        follower_wallet = SolanaWallet.from_encrypted_key(
            follower_wallet_data.encrypted_private_key,
            encryption_key
        )
        
        follower_usd_amount = leader_usd_amount * (follower.allocation_percentage / 100.0)
        
        follower_amount_in_tokens = await self._convert_usd_to_tokens(
            input_token,
            input_mint,
            follower_usd_amount
        )
        
        if self.dry_run:
            print(f"[DRY RUN] Follower {follower.telegram_id}: {follower_usd_amount} USD = {follower_amount_in_tokens} {input_token}")
            result = {
                "signature": "DRY_RUN_FOLLOWER_TX",
                "amount": follower_amount_in_tokens,
                "usd_value": follower_usd_amount
            }
        else:
            result = await self.solana_service.execute_swap(
                wallet=follower_wallet,
                input_mint=input_mint,
                output_mint=output_mint,
                amount=int(follower_amount_in_tokens),
                slippage_bps=slippage_bps
            )
        
        self.db.log_trade(
            leader_telegram_id=None,
            follower_telegram_id=follower.telegram_id,
            trade_type='copy_trade',
            dex='jupiter',
            input_token=input_token,
            output_token=output_token,
            input_amount=follower_amount_in_tokens,
            allocation_used=follower.allocation_percentage,
            tx_signature=result.get('signature'),
            explorer_url=result.get('explorer_url'),
            status='completed'
        )
        
        await self.bot.send_message(
            chat_id=follower.telegram_id,
            text=f"🔄 Copy trade executed!\n\n"
                 f"Trade: {input_token} → {output_token}\n"
                 f"Your amount: ${follower_usd_amount:.2f} ({follower.allocation_percentage}%)\n"
                 f"TX: {result.get('signature', 'N/A')[:16]}..."
        )
        
        return {
            "follower_id": follower.telegram_id,
            "amount": follower_amount_in_tokens,
            "usd_value": follower_usd_amount,
            "signature": result.get('signature')
        }
    
    async def _convert_usd_to_tokens(
        self,
        token_symbol: str,
        token_mint: str,
        usd_amount: float
    ) -> int:
        """Convert USD amount to token amount in lamports/smallest unit."""
        
        if token_symbol == 'USDC' or token_symbol == 'USDT':
            decimals = 6
            return int(usd_amount * (10 ** decimals))
        
        if token_symbol == 'SOL':
            price_data = await self._get_sol_price()
            sol_price = price_data.get('price', 150.0)
            sol_amount = usd_amount / sol_price
            return int(sol_amount * 1_000_000_000)
        
        return int(usd_amount * 1_000_000)
    
    async def _get_sol_price(self) -> Dict:
        """Get current SOL price in USD."""
        sol_mint = get_token_mint('SOL')
        
        if not self.solana_service.jupiter:
            temp_wallet = SolanaWallet.generate()
            self.solana_service.initialize_jupiter(temp_wallet)
        
        try:
            price_data = await self.solana_service.get_token_price(sol_mint)
            return price_data
        except:
            return {"price": 150.0}
    
    async def create_limit_order(
        self,
        telegram_id: str,
        input_token: str,
        output_token: str,
        input_amount: float,
        target_price: float
    ) -> Dict:
        """Create a limit order on Jupiter."""
        
        await self.solana_service.connect()
        
        input_mint = get_token_mint(input_token)
        output_mint = get_token_mint(output_token)
        
        wallet_data = self.db.get_wallet(telegram_id)
        if not wallet_data:
            raise ValueError("Wallet not found")
        
        encryption_key = os.getenv('ENCRYPTION_KEY')
        wallet = SolanaWallet.from_encrypted_key(
            wallet_data.encrypted_private_key,
            encryption_key
        )
        
        in_amount = int(input_amount * 1_000_000_000)
        out_amount = int((input_amount * target_price) * 1_000_000_000)
        
        result = await self.solana_service.create_limit_order(
            wallet=wallet,
            input_mint=input_mint,
            output_mint=output_mint,
            in_amount=in_amount,
            out_amount=out_amount
        )
        
        order_id = result.get('order_id', 'N/A')
        
        self.db.create_limit_order(
            telegram_id=telegram_id,
            order_id=order_id,
            input_token=input_token,
            output_token=output_token,
            input_amount=input_amount,
            expected_output=input_amount * target_price,
            status='active'
        )
        
        await self.solana_service.disconnect()
        
        return result
    
    async def get_wallet_balance(self, telegram_id: str) -> Dict:
        """Get SOL balance for a user's wallet."""
        
        wallet_data = self.db.get_wallet(telegram_id)
        if not wallet_data:
            raise ValueError("Wallet not found")
        
        await self.solana_service.connect()
        balance = await self.solana_service.get_balance(wallet_data.wallet_pubkey)
        await self.solana_service.disconnect()
        
        return {
            "pubkey": wallet_data.wallet_pubkey,
            "sol_balance": balance,
            "usd_value": balance * 150
        }
