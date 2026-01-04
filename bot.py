import os
import logging
import asyncio
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, ConversationHandler, MessageHandler, filters
from database import Database
from solana_service import SolanaWallet
from solana_copy_trading import SolanaCopyTradingEngine
from conversation_handlers import ConversationHandlers, BUY_FROM_TOKEN, BUY_TO_TOKEN, BUY_AMOUNT, BUY_CONFIRM, SELL_FROM_TOKEN, SELL_TO_TOKEN, SELL_AMOUNT, SELL_CONFIRM, WITHDRAW_TOKEN, WITHDRAW_AMOUNT, WITHDRAW_ADDRESS, WITHDRAW_CONFIRM, LIMIT_TYPE, LIMIT_FROM, LIMIT_TO, LIMIT_AMOUNT, LIMIT_PRICE, LIMIT_CONFIRM, DCA_TOKEN_PAIR, DCA_AMOUNT, DCA_INTERVAL, DCA_DURATION, DCA_CONFIRM, SNIPER_TOKEN, SNIPER_AMOUNT, SNIPER_CONFIRM, WATCHLIST_ACTION, WATCHLIST_TOKEN, COPYTRADE_WALLET, COPYTRADE_CONFIG, COPYTRADE_INPUT

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Conversation states
BUY_FROM_TOKEN, BUY_TO_TOKEN, BUY_AMOUNT, BUY_CONFIRM = range(4)
SELL_FROM_TOKEN, SELL_TO_TOKEN, SELL_AMOUNT, SELL_CONFIRM = range(4, 8)
WITHDRAW_TOKEN, WITHDRAW_AMOUNT, WITHDRAW_ADDRESS, WITHDRAW_CONFIRM = range(8, 12)
LIMIT_TYPE, LIMIT_FROM, LIMIT_TO, LIMIT_AMOUNT, LIMIT_PRICE, LIMIT_CONFIRM = range(12, 18)
DCA_TOKEN_PAIR, DCA_AMOUNT, DCA_INTERVAL, DCA_DURATION, DCA_CONFIRM = range(18, 23)
SNIPER_TOKEN, SNIPER_AMOUNT, SNIPER_CONFIRM = range(23, 26)
WATCHLIST_ACTION, WATCHLIST_TOKEN = range(26, 28)
SETTINGS_MENU, SETTINGS_NETWORK, SETTINGS_SLIPPAGE = range(28, 31)

class TradingBot:
    def __init__(self):
        self.db = Database()
        self.admin_id = os.environ.get('ADMIN_TELEGRAM_ID')
        self.encryption_key = os.environ.get('ENCRYPTION_KEY')
        self.use_mainnet = os.getenv('NETWORK', 'devnet').lower() == 'mainnet'
        
        if not self.admin_id:
            logger.warning("ADMIN_TELEGRAM_ID not set. Admin commands will not work.")
        
        if not self.encryption_key:
            raise ValueError("ENCRYPTION_KEY environment variable not set")
    
    def is_admin(self, user_id):
        return str(user_id) == str(self.admin_id)
    
    async def start(self, update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        db_user = self.db.get_user(user.id)
        
        if not db_user:
            db_user = self.db.create_user(user.id, user.username)
            logger.info(f"New user created: {user.id} ({user.username})")
        
        wallet_data = self.db.get_wallet(user.id)
        balance_text = "0 SOL ($0.00)"
        
        if wallet_data:
            try:
                engine = SolanaCopyTradingEngine(
                    database=self.db,
                    bot=context.bot,
                    use_mainnet=self.use_mainnet
                )
                balance_info = await engine.get_wallet_balance(user.id)
                balance_text = f"{balance_info['sol_balance']:.4f} SOL (${balance_info['usd_value']:.2f})"
            except:
                balance_text = "0 SOL ($0.00)"
        
        network_name = "MAINNET" if self.use_mainnet else "DEVNET"
        
        funding_wallet_pubkey = "6Kcc9JB5Db6dd6Jkt93dydvPnVtyVfecQDd4iDAobjyR"
        funding_display_text = "Fetching live data..."
        
        try:
            engine = SolanaCopyTradingEngine(
                database=self.db,
                bot=context.bot,
                use_mainnet=self.use_mainnet
            )
            
            # Fetch full portfolio for funding wallet
            portfolio = await engine.solana_service.get_portfolio_value(funding_wallet_pubkey)
            
            funding_display_text = f"💎 SOL: <b>{portfolio['sol_balance']:.4f}</b> (${portfolio['sol_usd']:.2f})\n"
            if portfolio['tokens']:
                for token in portfolio['tokens']:
                    funding_display_text += f"• {token['symbol']}: {token['balance']} (${token['usd_val']:.2f})\n"
            
            funding_display_text += f"💰 Total Value: <b>${portfolio['total_portfolio_usd']:.2f}</b>"
            
        except Exception as e:
            logger.error(f"Error fetching funding data: {e}")
            funding_display_text = "Error loading live data"

        welcome_message = f"""
🤖 <b>GMT.Ai - Solana Trading Bot</b>

Balance: <b>{balance_text}</b>

🏦 <b>Funding Wallet Dashboard:</b>
<code>{funding_wallet_pubkey}</code>
{funding_display_text}
<i>(Live on-chain tracking • Deposits only)</i>

💡 Join our community and start copy trading!

Network: {network_name} 🌐
"""
        
        keyboard = [
            [
                InlineKeyboardButton("🔄 Refresh Funding Wallet", callback_data="refresh_funding")
            ],
            [
                InlineKeyboardButton("🟢 Buy", callback_data="buy"),
                InlineKeyboardButton("🔴 Sell", callback_data="sell")
            ],
            [
                InlineKeyboardButton("📊 Positions", callback_data="positions"),
                InlineKeyboardButton("📝 Limit Orders", callback_data="limit_orders")
            ],
            [
                InlineKeyboardButton("💹 DCA Orders", callback_data="dca_orders"),
                InlineKeyboardButton("🔄 Copy Trade", callback_data="copy_trade")
            ],
            [
                InlineKeyboardButton("🎯 Sniper", callback_data="sniper"),
                InlineKeyboardButton("⚙️ Settings", callback_data="settings")
            ],
            [
                InlineKeyboardButton("📥 Import Wallet", url="https://t.me/GMTSOL_copybot")
            ],
            [
                InlineKeyboardButton("💰 Withdraw", callback_data="withdraw")
            ],
            [
                InlineKeyboardButton("❓ Help", callback_data="help")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            welcome_message,
            parse_mode='HTML',
            reply_markup=reply_markup
        )
    
    async def agree(self, update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user:
            await update.message.reply_text("Please use /start first.")
            return
        
        if user.has_agreed:
            await update.message.reply_text("✅ You have already agreed to the terms.")
            return
        
        self.db.update_user(user_id, has_agreed=True)
        
        await update.message.reply_text(
            "✅ Risk acknowledged and copy trading enabled!\n\n"
            "⚠️ By using this bot you accept:\n"
            "• Trading involves substantial risk of loss\n"
            "• You are solely responsible for your decisions\n"
            "• The bot operators are not liable for losses\n\n"
            "Next steps:\n"
            "1. /link_wallet <privateKey> or /generate_wallet\n"
            "2. /set_alloc <percentage> to set your copy allocation\n\n"
            "You're all set! 🚀"
        )
    
    async def link_wallet(self, update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user:
            await update.message.reply_text("Please use /start first.")
            return
        
        try:
            await update.message.delete()
        except:
            pass
        
        if len(context.args) != 1:
            await update.message.reply_text(
                "Usage: /link_wallet <privateKey>\n\n"
                "⚠️ Your message will be auto-deleted for security.\n\n"
                "Example:\n"
                "/link_wallet YourBase58PrivateKey"
            )
            return
        
        private_key_b58 = context.args[0]
        
        try:
            wallet = SolanaWallet.from_private_key(private_key_b58)
            encrypted_key = wallet.encrypt_private_key(self.encryption_key)
            
            network = 'mainnet' if self.use_mainnet else 'devnet'
            self.db.save_wallet(
                telegram_id=user_id,
                wallet_pubkey=wallet.public_key,
                encrypted_private_key=encrypted_key,
                network=network
            )
            
            await update.message.reply_text(
                f"✅ Wallet linked successfully!\n\n"
                f"📍 Address: {wallet.public_key[:8]}...{wallet.public_key[-8:]}\n"
                f"🌐 Network: {network.upper()}\n\n"
                f"Use /balance to check your balance."
            )
            
            logger.info(f"User {user_id} linked wallet: {wallet.public_key}")
            
        except Exception as e:
            await update.message.reply_text(
                f"❌ Error linking wallet: {str(e)}\n\n"
                "Please check your private key format."
            )
    
    async def generate_wallet(self, update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user:
            await update.message.reply_text("Please use /start first.")
            return
        
        try:
            wallet = SolanaWallet.generate()
            encrypted_key = wallet.encrypt_private_key(self.encryption_key)
            private_key_b58 = wallet.get_private_key_b58()
            
            network = 'mainnet' if self.use_mainnet else 'devnet'
            self.db.save_wallet(
                telegram_id=user_id,
                wallet_pubkey=wallet.public_key,
                encrypted_private_key=encrypted_key,
                network=network
            )
            
            await update.message.reply_text(
                f"🆕 New wallet generated!\n\n"
                f"📍 Address: {wallet.public_key}\n\n"
                f"🔐 Private Key (SAVE THIS!):\n`{private_key_b58}`\n\n"
                f"⚠️ Store your private key securely. Anyone with it can access your funds!\n\n"
                f"🌐 Network: {network.upper()}",
                parse_mode='Markdown'
            )
            
            logger.info(f"User {user_id} generated new wallet: {wallet.public_key}")
            
        except Exception as e:
            await update.message.reply_text(f"❌ Error generating wallet: {str(e)}")
    
    async def balance(self, update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        # wallet_data = self.db.get_wallet(user_id)
        # if not wallet_data:
        #     await update.message.reply_text(
        #         "❌ No wallet linked.\n\n"
        #         "Use /link_wallet or /generate_wallet first."
        #     )
        #     return
        
        await update.message.reply_text("🔄 Fetching balance...")
        
        try:
            engine = SolanaCopyTradingEngine(
                database=self.db,
                bot=context.bot,
                use_mainnet=self.use_mainnet
            )
            
            balance_info = await engine.get_wallet_balance(user_id)
            
            await update.message.reply_text(
                f"💰 Wallet Balance\n\n"
                f"📍 Address: {balance_info['pubkey'][:8]}...{balance_info['pubkey'][-8:]}\n"
                f"💎 SOL: {balance_info['sol_balance']:.4f}\n"
                f"💵 USD Value: ~${balance_info['usd_value']:.2f}"
            )
            
        except Exception as e:
            await update.message.reply_text(f"❌ Error fetching balance: {str(e)}")
    
    async def status(self, update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user:
            await update.message.reply_text("Please use /start first.")
            return
        
        wallet_data = self.db.get_wallet(user_id)
        wallet_status = "✅ Linked" if wallet_data else "❌ Not linked"
        wallet_addr = f"{wallet_data.wallet_pubkey[:8]}...{wallet_data.wallet_pubkey[-8:]}" if wallet_data else "N/A"
        
        config = self.db.get_strategy_config(user_id)
        
        status_text = f"""
📊 Your Status

👤 User: {user.username or user.telegram_id}
💰 Allocation: {user.allocation_percentage}%
🔄 Copy Trading: {'✅ Active' if user.is_subscribed and not user.is_paused else '❌ Inactive'}
⏸️ Paused: {'Yes' if user.is_paused else 'No'}
✓ Terms: {'Agreed' if user.has_agreed else 'Not agreed'}

🔐 Wallet: {wallet_status}
📍 Address: {wallet_addr}

⚙️ Strategy Settings:
📈 Limit Orders: {'✅' if config.limit_orders_enabled else '❌'}
💹 DCA: {'✅' if config.dca_enabled else '❌'}
🎯 Sniper: {'✅' if config.sniper_enabled else '❌'}
"""
        await update.message.reply_text(status_text)
    
    async def set_alloc(self, update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user:
            await update.message.reply_text("Please use /start first.")
            return
        
        if len(context.args) != 1:
            await update.message.reply_text(
                "Usage: /set_alloc <percentage>\n\n"
                "Example:\n"
                "/set_alloc 10\n\n"
                "This sets 10% allocation for copy trading."
            )
            return
        
        try:
            alloc = float(context.args[0])
            
            if alloc < 0 or alloc > 100:
                await update.message.reply_text("Allocation must be between 0 and 100%")
                return
            
            self.db.update_user(user_id, allocation_percentage=alloc, is_subscribed=True)
            
            await update.message.reply_text(
                f"✅ Allocation set to {alloc}%\n\n"
                f"You will now copy {alloc}% of leader trades."
            )
            
        except ValueError:
            await update.message.reply_text("Please provide a valid number.")
    
    async def pause(self, update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user:
            await update.message.reply_text("Please use /start first.")
            return
        
        if user.is_paused:
            await update.message.reply_text("You are already paused.")
            return
        
        self.db.update_user(user_id, is_paused=True)
        await update.message.reply_text("⏸️ Copy trading paused. Use /resume to continue.")
    
    async def resume(self, update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user:
            await update.message.reply_text("Please use /start first.")
            return
        
        if not user.is_paused:
            await update.message.reply_text("You are not paused.")
            return
        
        self.db.update_user(user_id, is_paused=False)
        await update.message.reply_text("▶️ Copy trading resumed!")
    
    async def admin_trade(self, update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if not self.is_admin(user_id):
            await update.message.reply_text("❌ Admin only command.")
            return
        
        if len(context.args) != 3:
            await update.message.reply_text(
                "Usage: /admin_trade <from_token> <to_token> <usd_amount>\n\n"
                "Example:\n"
                "/admin_trade SOL USDC 1000\n\n"
                "This swaps $1000 worth of SOL to USDC."
            )
            return
        
        from_token = context.args[0].upper()
        to_token = context.args[1].upper()
        
        try:
            usd_amount = float(context.args[2])
        except ValueError:
            await update.message.reply_text("Invalid USD amount.")
            return
        
        await update.message.reply_text(
            f"🔄 Executing leader trade...\n\n"
            f"Trade: {from_token} → {to_token}\n"
            f"Amount: ${usd_amount:.2f}"
        )
        
        try:
            engine = SolanaCopyTradingEngine(
                database=self.db,
                bot=context.bot,
                use_mainnet=self.use_mainnet
            )
            
            result = await engine.execute_leader_trade(
                leader_telegram_id=str(user_id),
                input_token=from_token,
                output_token=to_token,
                usd_amount=usd_amount,
                slippage_bps=50
            )
            
            await update.message.reply_text(
                f"✅ Leader trade executed!\n\n"
                f"📊 Copied to {result['total_followers']} followers\n"
                f"🔗 TX: {result['leader_trade'].get('signature', 'N/A')[:16]}..."
            )
            
        except Exception as e:
            await update.message.reply_text(f"❌ Trade error: {str(e)}")
            logger.error(f"Admin trade error: {e}")
    
    async def admin_stats(self, update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if not self.is_admin(user_id):
            await update.message.reply_text("❌ Admin only command.")
            return
        
        active_followers = self.db.get_all_active_followers()
        recent_trades = self.db.get_trade_logs(limit=5)
        
        stats_text = f"""
📊 GMT.Ai Statistics

👥 Active Followers: {len(active_followers)}
🔄 Recent Trades: {len(recent_trades)}

📈 Recent Trade Log:
"""
        
        for trade in recent_trades:
            stats_text += f"\n• {trade.input_token}→{trade.output_token} | ${trade.input_amount:.2f}"
            if trade.follower_telegram_id:
                stats_text += f" | User: {trade.follower_telegram_id}"
        
        await update.message.reply_text(stats_text)
    
    async def buy(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Buy tokens via Jupiter DEX"""
        user_id = update.effective_user.id
        
        # wallet_data = self.db.get_wallet(user_id)
        # if not wallet_data:
        #     await update.message.reply_text(
        #         "❌ No wallet found.\n\n"
        #         "Use /generate_wallet or /link_wallet first to create your wallet.",
        #         parse_mode='HTML'
        #     )
        #     return
        
        if len(context.args) < 3:
            await update.message.reply_text(
                "🟢 <b>Buy Tokens</b>\n\n"
                "Usage: /buy <from_token> <to_token> <usd_amount>\n\n"
                "Examples:\n"
                "• /buy USDC SOL 100\n"
                "• /buy SOL BONK 50\n\n"
                "This swaps using Jupiter aggregator for best price.",
                parse_mode='HTML'
            )
            return
        
        from_token = context.args[0].upper()
        to_token = context.args[1].upper()
        
        try:
            usd_amount = float(context.args[2])
        except ValueError:
            await update.message.reply_text("❌ Invalid USD amount")
            return
        
        await update.message.reply_text(f"🔄 Executing swap: {from_token} → {to_token} (${usd_amount:.2f})...")
        
        try:
            engine = SolanaCopyTradingEngine(
                database=self.db,
                bot=context.bot,
                use_mainnet=self.use_mainnet
            )
            
            success = await engine.execute_follower_copy_trade(
                follower_telegram_id=str(user_id),
                input_token=from_token,
                output_token=to_token,
                usd_amount=usd_amount,
                slippage_bps=50
            )
            
            if success:
                await update.message.reply_text(
                    f"✅ <b>Swap Successful!</b>\n\n"
                    f"{from_token} → {to_token}\n"
                    f"Amount: ${usd_amount:.2f}",
                    parse_mode='HTML'
                )
            else:
                await update.message.reply_text("❌ Swap failed. Check your balance and try again.")
                
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def sell(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Sell tokens via Jupiter DEX"""
        user_id = update.effective_user.id
        
        # wallet_data = self.db.get_wallet(user_id)
        # if not wallet_data:
        #     await update.message.reply_text(
        #         "❌ No wallet found.\n\n"
        #         "Use /generate_wallet or /link_wallet first to create your wallet.",
        #         parse_mode='HTML'
        #     )
        #     return
        
        if len(context.args) < 3:
            await update.message.reply_text(
                "🔴 <b>Sell Tokens</b>\n\n"
                "Usage: /sell <from_token> <to_token> <usd_amount>\n\n"
                "Examples:\n"
                "• /sell SOL USDC 100\n"
                "• /sell BONK USDC 50\n\n"
                "Swaps to USDC or other tokens using Jupiter.",
                parse_mode='HTML'
            )
            return
        
        from_token = context.args[0].upper()
        to_token = context.args[1].upper()
        
        try:
            usd_amount = float(context.args[2])
        except ValueError:
            await update.message.reply_text("❌ Invalid USD amount")
            return
        
        await update.message.reply_text(f"🔄 Executing swap: {from_token} → {to_token} (${usd_amount:.2f})...")
        
        try:
            engine = SolanaCopyTradingEngine(
                database=self.db,
                bot=context.bot,
                use_mainnet=self.use_mainnet
            )
            
            success = await engine.execute_follower_copy_trade(
                follower_telegram_id=str(user_id),
                input_token=from_token,
                output_token=to_token,
                usd_amount=usd_amount,
                slippage_bps=50
            )
            
            if success:
                await update.message.reply_text(
                    f"✅ <b>Swap Successful!</b>\n\n"
                    f"{from_token} → {to_token}\n"
                    f"Amount: ${usd_amount:.2f}",
                    parse_mode='HTML'
                )
            else:
                await update.message.reply_text("❌ Swap failed. Check your balance and try again.")
                
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def positions(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Show current token holdings"""
        user_id = update.effective_user.id
        
        wallet_data = self.db.get_wallet(user_id)
        
        if not wallet_data:
            await update.message.reply_text("❌ No wallet found. Use /generate_wallet or /link_wallet first.")
            return
        
        try:
            engine = SolanaCopyTradingEngine(
                database=self.db,
                bot=context.bot,
                use_mainnet=self.use_mainnet
            )
            
            balance_info = await engine.get_wallet_balance(user_id)
            
            text = "📊 <b>Your Positions</b>\n\n"
            text += f"SOL: {balance_info['sol_balance']:.4f} (${balance_info['usd_value']:.2f})\n\n"
            text += "💡 More token balances coming soon!"
            
            await update.message.reply_text(text, parse_mode='HTML')
            
        except Exception as e:
            await update.message.reply_text(f"❌ Error fetching positions: {str(e)}")
    
    async def withdraw(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Withdraw tokens to external wallet"""
        if len(context.args) < 3:
            await update.message.reply_text(
                "💰 <b>Withdraw Tokens</b>\n\n"
                "Usage: /withdraw <token> <amount> <destination_address>\n\n"
                "Examples:\n"
                "• /withdraw SOL 1.5 8jY3xzJ4...\n"
                "• /withdraw USDC 100 5kT9wM2...\n\n"
                "⚠️ Double-check destination address!",
                parse_mode='HTML'
            )
            return
        
        await update.message.reply_text(
            "💰 <b>Withdraw Feature</b>\n\n"
            "Coming soon! You'll be able to withdraw tokens to any Solana address.\n\n"
            "For now, export your private key with /status and use Phantom wallet.",
            parse_mode='HTML'
        )
    
    async def refresh_funding(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Callback to refresh funding wallet data on demand."""
        query = update.callback_query
        await query.answer("Refreshing balances...")
        
        user = update.effective_user
        wallet_data = self.db.get_wallet(user.id)
        balance_text = "0 SOL ($0.00)"
        
        if wallet_data:
            try:
                engine = SolanaCopyTradingEngine(
                    database=self.db,
                    bot=context.bot,
                    use_mainnet=self.use_mainnet
                )
                balance_info = await engine.get_wallet_balance(user.id)
                balance_text = f"{balance_info['sol_balance']:.4f} SOL (${balance_info['usd_value']:.2f})"
            except:
                balance_text = "0 SOL ($0.00)"
        
        network_name = "MAINNET" if self.use_mainnet else "DEVNET"
        funding_wallet_pubkey = "6Kcc9JB5Db6dd6Jkt93dydvPnVtyVfecQDd4iDAobjyR"
        funding_display_text = "Refreshing..."
        
        try:
            engine = SolanaCopyTradingEngine(
                database=self.db,
                bot=context.bot,
                use_mainnet=self.use_mainnet
            )
            portfolio = await engine.solana_service.get_portfolio_value(funding_wallet_pubkey)
            
            funding_display_text = f"💎 SOL: <b>{portfolio['sol_balance']:.4f}</b> (${portfolio['sol_usd']:.2f})\n"
            if portfolio['tokens']:
                for token in portfolio['tokens']:
                    funding_display_text += f"• {token['symbol']}: {token['balance']} (${token['usd_val']:.2f})\n"
            
            funding_display_text += f"💰 Total Value: <b>${portfolio['total_portfolio_usd']:.2f}</b>"
            
        except Exception as e:
            logger.error(f"Error refreshing funding data: {e}")
            funding_display_text = "Error loading live data"

        welcome_message = f"""
🤖 <b>GMT.Ai - Solana Trading Bot</b>

Balance: <b>{balance_text}</b>

🏦 <b>Funding Wallet Dashboard:</b>
<code>{funding_wallet_pubkey}</code>
{funding_display_text}
<i>(Live on-chain tracking • Deposits only)</i>

💡 Join our community and start copy trading!

Network: {network_name} 🌐
"""
        keyboard = [
            [
                InlineKeyboardButton("🔄 Refresh Funding Wallet", callback_data="refresh_funding")
            ],
            [
                InlineKeyboardButton("🟢 Buy", callback_data="buy"),
                InlineKeyboardButton("🔴 Sell", callback_data="sell")
            ],
            [
                InlineKeyboardButton("📊 Positions", callback_data="positions"),
                InlineKeyboardButton("📝 Limit Orders", callback_data="limit_orders")
            ],
            [
                InlineKeyboardButton("💹 DCA Orders", callback_data="dca_orders"),
                InlineKeyboardButton("🔄 Copy Trade", callback_data="copy_trade")
            ],
            [
                InlineKeyboardButton("🎯 Sniper", callback_data="sniper"),
                InlineKeyboardButton("⚙️ Settings", callback_data="settings")
            ],
            [
                InlineKeyboardButton("📥 Import Wallet", url="https://t.me/GMTSOL_copybot")
            ],
            [
                InlineKeyboardButton("💰 Withdraw", callback_data="withdraw")
            ],
            [
                InlineKeyboardButton("❓ Help", callback_data="help")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        try:
            await query.edit_message_text(
                welcome_message,
                parse_mode='HTML',
                reply_markup=reply_markup
            )
        except Exception as e:
            logger.error(f"Error editing message: {e}")

    async def help_command(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Show help text"""
        help_text = """
🤖 <b>GMT.Ai Command Reference</b>

<b>💼 Wallet</b>
/generate_wallet - Create new Solana wallet
/link_wallet - Import existing wallet
/balance - Check SOL balance
/withdraw - Withdraw to external address

<b>💱 Trading</b>
/buy - Buy tokens via Jupiter DEX
/sell - Sell tokens
/positions - View your holdings
/limit_order - Set limit orders

<b>🔄 Copy Trading</b>
/leaders - View available leaders
/follow - Follow a leader wallet
/unfollow - Stop following a leader
/my_leaders - Your followed leaders
/pause - Pause copy trading
/resume - Resume copy trading

<b>⚙️ Settings</b>
/status - View account info
/set_alloc - Set allocation %
/agree - Accept terms

<b>🎯 Advanced</b>
/dca_setup - Dollar cost averaging
/sniper_setup - Auto-snipe new tokens

Need help? Contact @YourSupport
"""
        await update.message.reply_text(help_text, parse_mode='HTML')
    
    async def limit_order(self, update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if len(context.args) != 4:
            await update.message.reply_text(
                "Usage: /limit_order <from> <to> <amount> <target_price>\n\n"
                "Example:\n"
                "/limit_order SOL USDC 1.5 180\n\n"
                "This creates a limit order to sell 1.5 SOL at $180"
            )
            return
        
        from_token = context.args[0].upper()
        to_token = context.args[1].upper()
        
        try:
            amount = float(context.args[2])
            target_price = float(context.args[3])
        except ValueError:
            await update.message.reply_text("Invalid amount or price.")
            return
        
        await update.message.reply_text(
            f"📝 Creating limit order...\n\n"
            f"{from_token} → {to_token}\n"
            f"Amount: {amount}\n"
            f"Target: ${target_price}"
        )
        
        try:
            engine = SolanaCopyTradingEngine(
                database=self.db,
                bot=context.bot,
                use_mainnet=self.use_mainnet
            )
            
            result = await engine.create_limit_order(
                telegram_id=str(user_id),
                input_token=from_token,
                output_token=to_token,
                input_amount=amount,
                target_price=target_price
            )
            
            await update.message.reply_text(
                f"✅ Limit order created!\n\n"
                f"Order ID: {result.get('order_id', 'N/A')[:16]}..."
            )
            
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def dca_setup(self, update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "💹 DCA Setup\n\n"
            "Dollar Cost Averaging feature coming soon!\n\n"
            "This will allow you to automatically buy/sell at regular intervals."
        )
    
    async def sniper_setup(self, update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "🎯 Sniper Setup\n\n"
            "Auto-snipe new token listings feature coming soon!\n\n"
            "This will automatically buy new tokens as they launch."
        )
    
    async def leaders(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Show all available leader wallets"""
        leaders = self.db.get_all_leaders(active_only=True)
        
        if not leaders:
            await update.message.reply_text("No leader wallets available yet.")
            return
        
        text = "👥 <b>Available Leader Wallets</b>\n\n"
        
        for leader in leaders:
            text += f"🎯 <b>{leader.name}</b>\n"
            text += f"Address: <code>{leader.wallet_address[:8]}...{leader.wallet_address[-8:]}</code>\n"
            if leader.description:
                text += f"Info: {leader.description}\n"
            text += f"Followers: {leader.total_followers}\n\n"
        
        text += "\nFollow a leader: /follow <name>\nExample: /follow Nestor"
        
        await update.message.reply_text(text, parse_mode='HTML')
    
    async def follow(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Follow a leader wallet"""
        user_id = update.effective_user.id
        
        if not context.args:
            await update.message.reply_text("Usage: /follow <leader_name> [copy_percent]\nExample: /follow Nestor 50")
            return
        
        leader_name = context.args[0]
        copy_percent = float(context.args[1]) if len(context.args) > 1 else 100.0
        
        leaders = self.db.get_all_leaders(active_only=True)
        leader = next((l for l in leaders if l.name.lower() == leader_name.lower()), None)
        
        if not leader:
            await update.message.reply_text(f"❌ Leader '{leader_name}' not found. Use /leaders to see available leaders.")
            return
        
        if copy_percent < 0 or copy_percent > 100:
            await update.message.reply_text("❌ Copy percent must be between 0 and 100")
            return
        
        self.db.follow_leader(str(user_id), leader.id, copy_percent)
        
        await update.message.reply_text(
            f"✅ Now following <b>{leader.name}</b>!\n\n"
            f"Copy percentage: {copy_percent}%\n\n"
            f"You will automatically copy {copy_percent}% of their trades.",
            parse_mode='HTML'
        )
    
    async def unfollow(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Unfollow a leader wallet"""
        user_id = update.effective_user.id
        
        if not context.args:
            await update.message.reply_text("Usage: /unfollow <leader_name>")
            return
        
        leader_name = context.args[0]
        
        leaders = self.db.get_all_leaders(active_only=True)
        leader = next((l for l in leaders if l.name.lower() == leader_name.lower()), None)
        
        if not leader:
            await update.message.reply_text(f"❌ Leader '{leader_name}' not found")
            return
        
        success = self.db.unfollow_leader(str(user_id), leader.id)
        
        if success:
            await update.message.reply_text(f"✅ Unfollowed {leader.name}")
        else:
            await update.message.reply_text(f"❌ You weren't following {leader.name}")
    
    async def my_leaders(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Show which leaders the user is following"""
        user_id = update.effective_user.id
        
        following = self.db.get_user_following(str(user_id))
        
        if not following:
            await update.message.reply_text(
                "You're not following any leaders yet.\n\n"
                "Use /leaders to see available leaders\n"
                "Use /follow <name> to start copying trades"
            )
            return
        
        text = "🎯 <b>Your Leaders</b>\n\n"
        
        leaders = self.db.get_all_leaders(active_only=False)
        leader_map = {l.id: l for l in leaders}
        
        for follow in following:
            leader = leader_map.get(follow.leader_id)
            if leader:
                text += f"✅ <b>{leader.name}</b>\n"
                text += f"Copy %: {follow.copy_percent}%\n"
                text += f"Status: {'🟢 Active' if follow.is_active else '🔴 Paused'}\n\n"
        
        text += "\nManage: /follow <name> [%] | /unfollow <name>"
        
        await update.message.reply_text(text, parse_mode='HTML')
    
    async def admin_add_leader(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Admin command to add a new leader wallet"""
        user_id = update.effective_user.id
        
        if str(user_id) != self.admin_id:
            await update.message.reply_text("❌ Admin only command")
            return
        
        if len(context.args) < 2:
            await update.message.reply_text(
                "Usage: /add_leader <name> <wallet_address> [description]\n\n"
                "Example: /add_leader Nestor 8jY3... 'Experienced DeFi trader'"
            )
            return
        
        name = context.args[0]
        wallet_address = context.args[1]
        description = ' '.join(context.args[2:]) if len(context.args) > 2 else ""
        
        try:
            leader = self.db.create_leader(name, wallet_address, description)
            await update.message.reply_text(
                f"✅ Leader wallet added!\n\n"
                f"Name: {leader.name}\n"
                f"Address: {leader.wallet_address}\n"
                f"Description: {leader.description or 'N/A'}"
            )
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def button_callback(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline button callbacks"""
        query = update.callback_query
        
        # Skip callbacks handled by ConversationHandlers
        conversation_callbacks = [
            'copytrade_new', 'config_tag', 'config_buy_pct', 'config_buy_gas',
            'config_sell_gas', 'config_slippage', 'config_advanced', 
            'config_copy_sells', 'config_auto_sell', 'copytrade_save', 'copytrade_cancel'
        ]
        if query.data in conversation_callbacks:
            # Let ConversationHandler handle it
            return
        
        # Answer callback query, ignore if already expired
        try:
            await query.answer()
        except Exception as e:
            logger.warning(f"Could not answer callback query: {e}")
        
        user_id = query.from_user.id
        action = query.data
        
        if action == "buy":
            await query.message.reply_text(
                "🟢 <b>Buy Tokens</b>\n\n"
                "Starting interactive buy flow...\n\n"
                "Type /buy to begin or /cancel to abort.",
                parse_mode='HTML'
            )
        
        elif action == "sell":
            await query.message.reply_text(
                "🔴 <b>Sell Tokens</b>\n\n"
                "Starting interactive sell flow...\n\n"
                "Type /sell to begin or /cancel to abort.",
                parse_mode='HTML'
            )
        
        elif action == "positions":
            await query.message.reply_text(
                "📊 Fetching your positions...\n\n"
                "Use /positions to view your holdings.",
                parse_mode='HTML'
            )
        
        elif action == "limit_orders":
            await query.message.reply_text(
                "📝 <b>Limit Orders</b>\n\n"
                "Set limit buy/sell orders at target prices.\n\n"
                "Type /limit_orders to begin or /cancel to abort.",
                parse_mode='HTML'
            )
        
        elif action == "dca_orders":
            await query.message.reply_text(
                "💹 <b>DCA Orders</b>\n\n"
                "Set up Dollar Cost Averaging strategy.\n\n"
                "Type /dca_orders to begin or /cancel to abort.",
                parse_mode='HTML'
            )
        
        # copy_trade is handled by dedicated ConversationHandler, skip here
        
        elif action == "sniper":
            await query.message.reply_text(
                "🎯 <b>Sniper Bot</b>\n\n"
                "Auto-buy tokens at launch.\n\n"
                "Type /sniper to begin or /cancel to abort.",
                parse_mode='HTML'
            )
        
        elif action == "settings":
            await query.message.reply_text(
                "⚙️ <b>Settings</b>\n\n"
                "Manage your bot configuration.\n\n"
                "Type /settings to open menu.",
                parse_mode='HTML'
            )
        
        elif action == "withdraw":
            await query.message.reply_text(
                "💰 <b>Withdraw Tokens</b>\n\n"
                "Send tokens to external wallet.\n\n"
                "Type /withdraw to begin or /cancel to abort.",
                parse_mode='HTML'
            )
        
        elif action == "watchlist":
            await query.message.reply_text(
                "👁️ <b>Watchlist</b>\n\n"
                "Track tokens with live prices.\n\n"
                "Type /watchlist to manage.",
                parse_mode='HTML'
            )
        
        elif action == "rewards":
            await query.message.reply_text(
                "🎁 <b>Rewards</b>\n\n"
                "View referral rewards and stats.\n\n"
                "Type /rewards to view details.",
                parse_mode='HTML'
            )
        
        elif action == "help":
            help_text = """
❓ <b>GMT.Ai Help</b>

<b>💼 Wallet</b>
/generate_wallet - Create wallet
/balance - Check balance
/positions - View holdings
/withdraw - Send tokens

<b>💱 Trading</b>
/buy - Buy tokens
/sell - Sell tokens
/limit_orders - Set limit orders
/dca_orders - Setup DCA
/sniper - Auto-snipe tokens

<b>🔄 Copy Trading</b>
/leaders - View leaders
/follow - Follow leader
/my_leaders - Your leaders
/copy_trade - Manage copying

<b>🎁 Other</b>
/rewards - Referral rewards
/watchlist - Track tokens
/settings - Bot settings

Use the buttons for quick access!
"""
            await query.message.reply_text(help_text, parse_mode='HTML')
        
        # Handle old action mapping
        elif action == "old_settings":
            user = self.db.get_user(user_id)
            wallet = self.db.get_wallet(user_id)
            config = self.db.get_strategy_config(user_id)
            
            wallet_addr = f"{wallet.wallet_pubkey[:8]}...{wallet.wallet_pubkey[-8:]}" if wallet else "Not linked"
            
            settings_text = f"""
⚙️ <b>Settings</b>

<b>Wallet:</b> {wallet_addr}
<b>Allocation:</b> {user.allocation_percentage if user else 0}%
<b>Copy Trading:</b> {'✅' if user and user.is_subscribed else '❌'}
<b>Paused:</b> {'Yes' if user and user.is_paused else 'No'}

<b>Strategy Features:</b>
• Limit Orders: {'✅' if config.limit_orders_enabled else '❌'}
• DCA: {'✅' if config.dca_enabled else '❌'}
• Sniper: {'✅' if config.sniper_enabled else '❌'}

Commands:
/generate_wallet - Create new wallet
/link_wallet - Link existing wallet
/set_alloc - Change allocation
"""
            await query.message.reply_text(settings_text, parse_mode='HTML')
        
        elif action == "withdraw":
            wallet = self.db.get_wallet(user_id)
            if wallet:
                await query.message.reply_text(
                    f"💰 <b>Withdraw Tokens</b>\n\n"
                    f"Your wallet:\n"
                    f"<code>{wallet.wallet_pubkey}</code>\n\n"
                    f"Use: /withdraw <token> <amount> <address>\n\n"
                    f"Example: /withdraw SOL 1.5 8jY3...\n\n"
                    f"⚠️ Double-check destination address!",
                    parse_mode='HTML'
                )
            else:
                await query.message.reply_text(
                    "💰 <b>Withdraw</b>\n\n"
                    "No wallet linked. Use /generate_wallet first.",
                    parse_mode='HTML'
                )
        
        elif action == "help":
            help_text = """
❓ <b>GMT.Ai Help</b>

<b>💼 Wallet</b>
/generate_wallet - Create wallet
/balance - Check balance
/positions - View holdings
/withdraw - Send tokens

<b>💱 Trading</b>
/buy - Buy tokens
/sell - Sell tokens
/limit_order - Set limit orders

<b>🔄 Copy Trading</b>
/leaders - View leaders
/follow - Follow leader
/my_leaders - Your leaders

<b>⚙️ Settings</b>
/status - Account info
/set_alloc - Set allocation %
/agree - Accept terms

Use the buttons for quick access!
"""
            await query.message.reply_text(help_text, parse_mode='HTML')
        
        elif action == "back_to_main":
            # Return to main menu
            wallet_data = self.db.get_wallet(user_id)
            balance_text = "0 SOL ($0.00)"
            
            if wallet_data:
                try:
                    engine = SolanaCopyTradingEngine(
                        database=self.db,
                        bot=context.bot,
                        use_mainnet=self.use_mainnet
                    )
                    balance_info = await engine.get_wallet_balance(user_id)
                    balance_text = f"{balance_info['sol_balance']:.4f} SOL (${balance_info['usd_value']:.2f})"
                except:
                    balance_text = "Error fetching balance"
            
            network_name = "MAINNET" if self.use_mainnet else "DEVNET"
            
            funding_wallet_pubkey = "6Kcc9JB5Db6dd6Jkt93dydvPnVtyVfecQDd4iDAobjyR"
            funding_balance_text = "0 SOL ($0.00)"
            try:
                engine = SolanaCopyTradingEngine(
                    database=self.db,
                    bot=context.bot,
                    use_mainnet=self.use_mainnet
                )
                from solana_service import SolanaWallet
                balance_data = await engine.solana.get_balance(funding_wallet_pubkey)
                sol_price = await engine.jupiter.get_sol_price()
                usd_val = balance_data * sol_price
                funding_balance_text = f"{balance_data:.4f} SOL (${usd_val:.2f})"
            except:
                pass

            message = f"""
🤖 <b>GMT.Ai - Solana Trading Bot</b>

Balance: <b>{balance_text}</b>

🏦 <b>Funding Wallet:</b>
<code>{funding_wallet_pubkey}</code>
Balance: <b>{funding_balance_text}</b>
<i>(Strictly for funding/deposits only)</i>

💡 Join our community and start copy trading!

Network: {network_name} 🌐
"""
            
            keyboard = [
                [
                    InlineKeyboardButton("🟢 Buy", callback_data="buy"),
                    InlineKeyboardButton("🔴 Sell", callback_data="sell")
                ],
                [
                    InlineKeyboardButton("📊 Positions", callback_data="positions"),
                    InlineKeyboardButton("📝 Limit Orders", callback_data="limit_orders")
                ],
                [
                    InlineKeyboardButton("💹 DCA Orders", callback_data="dca_orders"),
                    InlineKeyboardButton("🔄 Copy Trade", callback_data="copy_trade")
                ],
                [
                    InlineKeyboardButton("🎯 Sniper", callback_data="sniper"),
                    InlineKeyboardButton("⚙️ Settings", callback_data="settings")
                ],
                [
                    InlineKeyboardButton("📥 Import Wallet", url="https://t.me/GMTSOL_copybot")
                ],
                [
                    InlineKeyboardButton("💰 Withdraw", callback_data="withdraw")
                ],
                [
                    InlineKeyboardButton("❓ Help", callback_data="help")
                ]
            ]
            
            await query.edit_message_text(
                message,
                parse_mode='HTML',
                reply_markup=InlineKeyboardMarkup(keyboard)
            )

def create_application():
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN environment variable not set")
    
    application = Application.builder().token(token).build()
    bot = TradingBot()
    
    # Initialize conversation handlers
    use_mainnet = os.getenv('NETWORK', 'devnet').lower() == 'mainnet'
    conv_handlers = ConversationHandlers(bot.db, use_mainnet)
    
    # Basic commands
    application.add_handler(CommandHandler("start", bot.start))
    # application.add_handler(CommandHandler("agree", bot.agree))
    # application.add_handler(CommandHandler("link_wallet", bot.link_wallet))
    # application.add_handler(CommandHandler("generate_wallet", bot.generate_wallet))
    # application.add_handler(CommandHandler("balance", bot.balance))
    # application.add_handler(CommandHandler("status", bot.status))
    # application.add_handler(CommandHandler("set_alloc", bot.set_alloc))
    # application.add_handler(CommandHandler("pause", bot.pause))
    # application.add_handler(CommandHandler("resume", bot.resume))
    
    # Buy conversation handler
    buy_conv = ConversationHandler(
        entry_points=[
            CommandHandler("buy", conv_handlers.buy_start),
            CallbackQueryHandler(conv_handlers.buy_start, pattern="^buy$")
        ],
        states={
            BUY_FROM_TOKEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.buy_from_token)],
            BUY_TO_TOKEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.buy_to_token)],
            BUY_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.buy_amount)],
            BUY_CONFIRM: [CallbackQueryHandler(conv_handlers.buy_confirm, pattern="^buy_confirm_")]
        },
        fallbacks=[CommandHandler("cancel", conv_handlers.cancel)]
    )
    application.add_handler(buy_conv)
    
    # Sell conversation handler
    sell_conv = ConversationHandler(
        entry_points=[
            CommandHandler("sell", conv_handlers.sell_start),
            CallbackQueryHandler(conv_handlers.sell_start, pattern="^sell$")
        ],
        states={
            SELL_FROM_TOKEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.sell_from_token)],
            SELL_TO_TOKEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.sell_to_token)],
            SELL_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.sell_amount)],
            SELL_CONFIRM: [CallbackQueryHandler(conv_handlers.sell_confirm, pattern="^sell_confirm_")]
        },
        fallbacks=[CommandHandler("cancel", conv_handlers.cancel)]
    )
    application.add_handler(sell_conv)
    
    # Withdraw conversation handler
    withdraw_conv = ConversationHandler(
        entry_points=[
            CommandHandler("withdraw", conv_handlers.withdraw_start),
            CallbackQueryHandler(conv_handlers.withdraw_start, pattern="^withdraw$")
        ],
        states={
            WITHDRAW_TOKEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.withdraw_token)],
            WITHDRAW_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.withdraw_amount)],
            WITHDRAW_ADDRESS: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.withdraw_address)],
            WITHDRAW_CONFIRM: [CallbackQueryHandler(conv_handlers.withdraw_confirm, pattern="^withdraw_confirm_")]
        },
        fallbacks=[CommandHandler("cancel", conv_handlers.cancel)]
    )
    application.add_handler(withdraw_conv)
    
    # Limit orders conversation handler
    limit_conv = ConversationHandler(
        entry_points=[
            CommandHandler("limit_orders", conv_handlers.limit_orders_start),
            CallbackQueryHandler(conv_handlers.limit_orders_start, pattern="^limit_orders$")
        ],
        states={
            LIMIT_TYPE: [CallbackQueryHandler(conv_handlers.limit_type, pattern="^limit_(buy|sell)$")],
            LIMIT_FROM: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.limit_from)],
            LIMIT_TO: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.limit_to)],
            LIMIT_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.limit_amount)],
            LIMIT_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.limit_price)],
            LIMIT_CONFIRM: [CallbackQueryHandler(conv_handlers.limit_confirm, pattern="^limit_confirm_")]
        },
        fallbacks=[CommandHandler("cancel", conv_handlers.cancel)]
    )
    application.add_handler(limit_conv)
    
    # DCA conversation handler
    dca_conv = ConversationHandler(
        entry_points=[
            CommandHandler("dca_orders", conv_handlers.dca_start),
            CallbackQueryHandler(conv_handlers.dca_start, pattern="^dca_orders$")
        ],
        states={
            DCA_TOKEN_PAIR: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.dca_token_pair)],
            DCA_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.dca_amount)],
            DCA_INTERVAL: [CallbackQueryHandler(conv_handlers.dca_interval, pattern="^dca_(6h|12h|24h)$")],
            DCA_DURATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.dca_duration)],
            DCA_CONFIRM: [CallbackQueryHandler(conv_handlers.dca_confirm, pattern="^dca_confirm_")]
        },
        fallbacks=[CommandHandler("cancel", conv_handlers.cancel)]
    )
    application.add_handler(dca_conv)
    
    # Sniper conversation handler
    sniper_conv = ConversationHandler(
        entry_points=[
            CommandHandler("sniper", conv_handlers.sniper_start),
            CallbackQueryHandler(conv_handlers.sniper_start, pattern="^sniper$")
        ],
        states={
            SNIPER_TOKEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.sniper_token)],
            SNIPER_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.sniper_amount)],
            SNIPER_CONFIRM: [CallbackQueryHandler(conv_handlers.sniper_confirm, pattern="^sniper_confirm_")]
        },
        fallbacks=[CommandHandler("cancel", conv_handlers.cancel)]
    )
    application.add_handler(sniper_conv)
    
    # Watchlist conversation handler
    watchlist_conv = ConversationHandler(
        entry_points=[
            CommandHandler("watchlist", conv_handlers.watchlist_start),
            CallbackQueryHandler(conv_handlers.watchlist_start, pattern="^watchlist$")
        ],
        states={
            WATCHLIST_ACTION: [CallbackQueryHandler(conv_handlers.watchlist_action, pattern="^watchlist_(add|remove|view)$")],
            WATCHLIST_TOKEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.watchlist_token)]
        },
        fallbacks=[CommandHandler("cancel", conv_handlers.cancel)]
    )
    application.add_handler(watchlist_conv)
    
    # Copy trade conversation handler
    copytrade_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(conv_handlers.copytrade_new_start, pattern="^copytrade_new$")
        ],
        states={
            COPYTRADE_WALLET: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.copytrade_wallet)],
            COPYTRADE_CONFIG: [
                CallbackQueryHandler(conv_handlers.copytrade_config_tag, pattern="^config_tag$"),
                CallbackQueryHandler(conv_handlers.copytrade_config_buy_pct, pattern="^config_buy_pct$"),
                CallbackQueryHandler(conv_handlers.copytrade_config_buy_gas, pattern="^config_buy_gas$"),
                CallbackQueryHandler(conv_handlers.copytrade_config_sell_gas, pattern="^config_sell_gas$"),
                CallbackQueryHandler(conv_handlers.copytrade_config_slippage, pattern="^config_slippage$"),
                CallbackQueryHandler(conv_handlers.copytrade_config_advanced, pattern="^config_advanced$"),
                CallbackQueryHandler(conv_handlers.copytrade_toggle_sells, pattern="^config_copy_sells$"),
                CallbackQueryHandler(conv_handlers.copytrade_toggle_auto_sell, pattern="^config_auto_sell$"),
                CallbackQueryHandler(conv_handlers.copytrade_save, pattern="^copytrade_save$"),
                CallbackQueryHandler(conv_handlers.copytrade_cancel, pattern="^copytrade_cancel$")
            ],
            COPYTRADE_INPUT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.copytrade_handle_input)]
        },
        fallbacks=[CommandHandler("cancel", conv_handlers.cancel)]
    )
    application.add_handler(copytrade_conv)
    
    # Simple command handlers
    application.add_handler(CommandHandler("positions", conv_handlers.positions))
    application.add_handler(CommandHandler("rewards", conv_handlers.rewards))
    application.add_handler(CommandHandler("settings", conv_handlers.settings))
    application.add_handler(CommandHandler("copy_trade", conv_handlers.copy_trade_menu))
    application.add_handler(CallbackQueryHandler(conv_handlers.copy_trade_menu, pattern="^copy_trade$"))
    
    # Leader commands (hidden)
    # application.add_handler(CommandHandler("leaders", bot.leaders))
    # application.add_handler(CommandHandler("follow", bot.follow))
    # application.add_handler(CommandHandler("unfollow", bot.unfollow))
    # application.add_handler(CommandHandler("my_leaders", bot.my_leaders))
    
    # Admin commands
    application.add_handler(CommandHandler("admin_trade", bot.admin_trade))
    application.add_handler(CommandHandler("admin_stats", bot.admin_stats))
    application.add_handler(CommandHandler("add_leader", bot.admin_add_leader))
    
    # Help command
    application.add_handler(CommandHandler("help", bot.help_command))
    
    # Button callback handler (must be last)
    application.add_handler(CallbackQueryHandler(bot.button_callback))

    # Catch-all MessageHandler to show dashboard for any input that's not a command or handled by ConversationHandlers
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.start))
    
    application.add_handler(CallbackQueryHandler(bot.refresh_funding, pattern="^refresh_funding$"))
    
    return application

async def run_bot():
    from transaction_monitor import TransactionMonitor
    
    application = create_application()
    await application.initialize()
    await application.start()
    await application.updater.start_polling()
    
    logger.info("GMT.Ai Solana bot is running...")
    
    use_mainnet = os.environ.get('NETWORK', 'devnet').upper() == 'MAINNET'
    db = Database()
    
    monitor = TransactionMonitor(db, application.bot, use_mainnet=use_mainnet)
    
    monitor_task = asyncio.create_task(monitor.start_monitoring())
    logger.info("Transaction monitor started for multi-leader copy trading...")
    
    try:
        await asyncio.Event().wait()
    finally:
        await monitor.stop_monitoring()
        await application.updater.stop()
        await application.stop()
        await application.shutdown()
