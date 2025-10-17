import os
import logging
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from database import Database
from solana_service import SolanaWallet
from solana_copy_trading import SolanaCopyTradingEngine

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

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
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        db_user = self.db.get_user(user.id)
        
        if not db_user:
            db_user = self.db.create_user(user.id, user.username)
            logger.info(f"New user created: {user.id} ({user.username})")
        
        network_name = "MAINNET" if self.use_mainnet else "DEVNET"
        
        welcome_message = f"""
🤖 Welcome to GMT.Ai - Solana Copy Trading Bot!

Hello {user.first_name}! Trade on Solana with automated copy trading.

📋 Wallet Commands:
/link_wallet <privateKey> - Link your Solana wallet
/generate_wallet - Create new wallet
/balance - Check SOL balance
/status - View settings

📊 Trading Commands:
/positions - View open positions
/limit_order <from> <to> <amount> <price> - Create limit order
/dca_setup - Configure DCA strategy
/sniper_setup - Configure sniper bot

🔄 Copy Trading:
/agree - Accept terms and enable copy trading
/set_alloc <percent> - Set copy allocation %
/pause - Pause copying
/resume - Resume copying

👨‍💼 Admin Commands (Leader Only):
/admin_trade <from> <to> <usd_amount> - Execute trade
/admin_stats - View statistics

Network: {network_name} 🌐
"""
        await update.message.reply_text(welcome_message)
    
    async def agree(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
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
    
    async def link_wallet(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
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
    
    async def generate_wallet(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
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
    
    async def balance(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        wallet_data = self.db.get_wallet(user_id)
        if not wallet_data:
            await update.message.reply_text(
                "❌ No wallet linked.\n\n"
                "Use /link_wallet or /generate_wallet first."
            )
            return
        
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
    
    async def status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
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
    
    async def set_alloc(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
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
    
    async def pause(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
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
    
    async def resume(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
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
    
    async def admin_trade(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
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
    
    async def admin_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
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
    
    async def positions(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "📊 Positions\n\n"
            "Feature coming soon! Track your open positions here."
        )
    
    async def limit_order(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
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
    
    async def dca_setup(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "💹 DCA Setup\n\n"
            "Dollar Cost Averaging feature coming soon!\n\n"
            "This will allow you to automatically buy/sell at regular intervals."
        )
    
    async def sniper_setup(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "🎯 Sniper Setup\n\n"
            "Auto-snipe new token listings feature coming soon!\n\n"
            "This will automatically buy new tokens as they launch."
        )

def create_application():
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN environment variable not set")
    
    application = Application.builder().token(token).build()
    bot = TradingBot()
    
    application.add_handler(CommandHandler("start", bot.start))
    application.add_handler(CommandHandler("agree", bot.agree))
    application.add_handler(CommandHandler("link_wallet", bot.link_wallet))
    application.add_handler(CommandHandler("generate_wallet", bot.generate_wallet))
    application.add_handler(CommandHandler("balance", bot.balance))
    application.add_handler(CommandHandler("status", bot.status))
    application.add_handler(CommandHandler("set_alloc", bot.set_alloc))
    application.add_handler(CommandHandler("pause", bot.pause))
    application.add_handler(CommandHandler("resume", bot.resume))
    application.add_handler(CommandHandler("positions", bot.positions))
    application.add_handler(CommandHandler("limit_order", bot.limit_order))
    application.add_handler(CommandHandler("dca_setup", bot.dca_setup))
    application.add_handler(CommandHandler("sniper_setup", bot.sniper_setup))
    application.add_handler(CommandHandler("admin_trade", bot.admin_trade))
    application.add_handler(CommandHandler("admin_stats", bot.admin_stats))
    
    return application

async def run_bot():
    application = create_application()
    await application.initialize()
    await application.start()
    await application.updater.start_polling()
    
    logger.info("GMT.Ai Solana bot is running...")
    
    try:
        await asyncio.Event().wait()
    finally:
        await application.updater.stop()
        await application.stop()
        await application.shutdown()
