"""
Transaction monitoring service for tracking leader wallet trades.
"""

import os
import asyncio
import logging
from typing import List, Dict, Optional
from datetime import datetime

from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Confirmed
from solders.pubkey import Pubkey
from solders.signature import Signature

from database import Database
from solana_service import SolanaService, SolanaWallet, get_token_mint
from solana_copy_trading import SolanaCopyTradingEngine

logger = logging.getLogger(__name__)


class TransactionMonitor:
    """Monitor leader wallet transactions and auto-execute follower trades."""
    
    def __init__(self, database: Database, bot, use_mainnet: bool = False):
        self.db = database
        self.bot = bot
        self.use_mainnet = use_mainnet
        self.solana_service = SolanaService(use_mainnet=use_mainnet)
        self.copy_engine = SolanaCopyTradingEngine(database, bot, use_mainnet)
        self.running = False
        self.monitored_signatures = set()
        
    async def start_monitoring(self):
        """Start monitoring all leader wallets."""
        self.running = True
        await self.solana_service.connect()
        
        logger.info("Starting transaction monitoring service...")
        
        while self.running:
            try:
                leaders = self.db.get_all_leaders(active_only=True)
                
                for leader in leaders:
                    await self._check_leader_transactions(leader)
                
                await asyncio.sleep(5)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(10)
    
    async def stop_monitoring(self):
        """Stop the monitoring service."""
        self.running = False
        await self.solana_service.disconnect()
        logger.info("Transaction monitoring stopped")
    
    async def _check_leader_transactions(self, leader):
        """Check for new transactions from a leader wallet."""
        try:
            pubkey = Pubkey.from_string(leader.wallet_address)
            
            signatures_response = await self.solana_service.client.get_signatures_for_address(
                pubkey,
                limit=10
            )
            
            if not signatures_response.value:
                return
            
            for sig_info in signatures_response.value:
                sig_str = str(sig_info.signature)
                
                if sig_str in self.monitored_signatures:
                    continue
                
                self.monitored_signatures.add(sig_str)
                
                if len(self.monitored_signatures) > 1000:
                    self.monitored_signatures = set(list(self.monitored_signatures)[-500:])
                
                tx_response = await self.solana_service.client.get_transaction(
                    Signature.from_string(sig_str),
                    encoding="jsonParsed",
                    max_supported_transaction_version=0
                )
                
                if not tx_response.value:
                    continue
                
                await self._process_transaction(leader, tx_response.value)
                
        except Exception as e:
            logger.error(f"Error checking transactions for {leader.name}: {e}")
    
    async def _process_transaction(self, leader, transaction):
        """Process a leader transaction and execute follower copies."""
        try:
            if not transaction.transaction:
                return
            
            tx_data = transaction.transaction
            
            if hasattr(tx_data, 'message') and hasattr(tx_data.message, 'instructions'):
                instructions = tx_data.message.instructions
            else:
                return
            
            for instruction in instructions:
                if not hasattr(instruction, 'parsed'):
                    continue
                
                parsed = instruction.parsed
                
                if not isinstance(parsed, dict):
                    continue
                
                if 'type' in parsed:
                    if parsed['type'] == 'transfer':
                        await self._handle_token_transfer(leader, parsed, transaction)
                    elif 'swap' in parsed.get('type', '').lower():
                        await self._handle_swap(leader, parsed, transaction)
                        
        except Exception as e:
            logger.error(f"Error processing transaction: {e}")
    
    async def _handle_swap(self, leader, swap_data, transaction):
        """Handle Jupiter swap detected in leader transaction."""
        try:
            if 'info' not in swap_data:
                return
            
            info = swap_data['info']
            
            input_mint = info.get('inputMint')
            output_mint = info.get('outputMint')
            amount_in = info.get('amountIn', 0)
            
            if not input_mint or not output_mint:
                return
            
            input_symbol = self._get_token_symbol(input_mint)
            output_symbol = self._get_token_symbol(output_mint)
            
            logger.info(f"Detected swap from {leader.name}: {input_symbol} -> {output_symbol}, amount: {amount_in}")
            
            usd_amount = await self._estimate_usd_value(input_symbol, amount_in)
            
            followers = self.db.get_leader_followers(leader.id)
            
            for follower_rel in followers:
                try:
                    user = self.db.get_user(follower_rel.telegram_id)
                    
                    if not user or user.is_paused or not user.has_agreed:
                        continue
                    
                    wallet = self.db.get_wallet(follower_rel.telegram_id)
                    if not wallet:
                        continue
                    
                    follower_usd = usd_amount * (follower_rel.copy_percent / 100.0)
                    
                    if follower_usd < 0.01:
                        continue
                    
                    success = await self.copy_engine.execute_follower_copy_trade(
                        follower_telegram_id=follower_rel.telegram_id,
                        input_token=input_symbol,
                        output_token=output_symbol,
                        usd_amount=follower_usd,
                        slippage_bps=50
                    )
                    
                    if success:
                        await self.bot.send_message(
                            chat_id=follower_rel.telegram_id,
                            text=f"🔄 <b>Auto-Copy Trade Executed!</b>\n\n"
                                 f"Leader: {leader.name}\n"
                                 f"Trade: {input_symbol} → {output_symbol}\n"
                                 f"Your Amount: ${follower_usd:.2f}\n"
                                 f"Copy %: {follower_rel.copy_percent}%",
                            parse_mode='HTML'
                        )
                    
                except Exception as e:
                    logger.error(f"Error copying trade for follower {follower_rel.telegram_id}: {e}")
        
        except Exception as e:
            logger.error(f"Error handling swap: {e}")
    
    async def _handle_token_transfer(self, leader, transfer_data, transaction):
        """Handle regular token transfer."""
        pass
    
    def _get_token_symbol(self, mint_address: str) -> str:
        """Get token symbol from mint address."""
        known_mints = {
            "So11111111111111111111111111111111111111112": "SOL",
            "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": "USDC",
            "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB": "USDT",
            "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263": "BONK",
        }
        
        return known_mints.get(mint_address, mint_address[:8])
    
    async def _estimate_usd_value(self, token_symbol: str, amount: int) -> float:
        """Estimate USD value of token amount."""
        if token_symbol == 'USDC' or token_symbol == 'USDT':
            return amount / 1_000_000
        
        if token_symbol == 'SOL':
            sol_amount = amount / 1_000_000_000
            return sol_amount * 150
        
        return amount / 1_000_000
