import os
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters
from database import Database
from encryption import EncryptionManager
from exchange import ExchangeManager
from copy_trading import CopyTradingEngine

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class TradingBot:
    def __init__(self):
        self.db = Database()
        self.encryption_manager = EncryptionManager()
        self.exchange_manager = ExchangeManager(self.encryption_manager)
        self.copy_trading_engine = CopyTradingEngine(self.db, self.exchange_manager)
        self.admin_id = os.environ.get('ADMIN_TELEGRAM_ID')
        
        if not self.admin_id:
            logger.warning("ADMIN_TELEGRAM_ID not set. Admin commands will not work.")
    
    def is_admin(self, user_id):
        return str(user_id) == str(self.admin_id)
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        db_user = self.db.get_user(user.id)
        
        if not db_user:
            db_user = self.db.create_user(user.id, user.username)
            logger.info(f"New user created: {user.id} ({user.username})")
        
        welcome_message = f"""
🤖 Welcome to GMT.Ai Copy Trading Bot!

Hello {user.first_name}! I'm your automated copy trading assistant.

📋 Available Commands:
/start - Show this welcome message
/subscribe - Subscribe to copy trades
/set_allocation <percentage> - Set your allocation (e.g., /set_allocation 10)
/connect_exchange - Connect your Binance API keys
/status - Check your current status
/pause - Pause trade copying
/resume - Resume trade copying
/history - View your recent trades

⚠️ Important:
Before you can start copying trades, you must:
1. Read and accept the disclaimer with /agree
2. Connect your exchange API keys with /connect_exchange
3. Set your allocation percentage with /set_allocation
4. Subscribe with /subscribe

Type /help for more information.
"""
        await update.message.reply_text(welcome_message)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        help_text = """
📚 GMT.Ai Help Guide

🔹 Getting Started:
1. Use /agree to accept terms
2. Use /connect_exchange to add your API keys
3. Use /set_allocation to set trade size
4. Use /subscribe to start copying

🔹 Managing Your Account:
• /status - View current settings
• /pause - Temporarily stop copying
• /resume - Resume copying trades
• /history - See your trade history

🔹 How It Works:
When the leader executes a trade, it will be automatically copied to your account based on your allocation percentage.

For example, with 10% allocation:
- If you have 1000 USDT
- You'll use 100 USDT per trade (10%)

⚠️ Risk Warning:
Trading carries risk. Only invest what you can afford to lose. This bot copies trades automatically - make sure you understand the risks.

Need help? Contact support.
"""
        await update.message.reply_text(help_text)
    
    async def agree(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user:
            await update.message.reply_text("Please use /start first.")
            return
        
        disclaimer = """
⚠️ RISK DISCLAIMER ⚠️

By using GMT.Ai copy trading bot, you acknowledge:

1. Trading cryptocurrencies involves substantial risk of loss
2. Past performance does not guarantee future results
3. You are solely responsible for your trading decisions
4. The bot operators are not liable for any losses
5. You should only trade with funds you can afford to lose
6. API keys are encrypted but you assume security risks
7. Market conditions can change rapidly

Type "I AGREE" to accept these terms.
"""
        
        if user.has_agreed:
            await update.message.reply_text("You have already agreed to the terms.")
            return
        
        await update.message.reply_text(disclaimer)
    
    async def handle_agreement(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        text = update.message.text.strip().upper()
        
        if text == "I AGREE":
            user = self.db.get_user(user_id)
            if user and not user.has_agreed:
                self.db.update_user(user_id, has_agreed=True)
                await update.message.reply_text(
                    "✅ Terms accepted! You can now connect your exchange and subscribe.\n\n"
                    "Next steps:\n"
                    "1. /connect_exchange - Add your API keys\n"
                    "2. /set_allocation <percentage> - Set your allocation\n"
                    "3. /subscribe - Start copying trades"
                )
    
    async def connect_exchange(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user or not user.has_agreed:
            await update.message.reply_text("Please use /agree first to accept the terms.")
            return
        
        message = """
🔑 Connect Your Binance Exchange

To connect your exchange, send your API credentials in this format:
API_KEY:API_SECRET

Example:
abcd1234efgh5678:xyz9876mnop5432

⚠️ Important Security Notes:
• Create API keys with SPOT TRADING permission only
• DO NOT enable withdrawal permissions
• Your keys are encrypted and stored securely
• Never share your keys with anyone else

Send your credentials now:
"""
        await update.message.reply_text(message)
        context.user_data['awaiting_api_keys'] = True
    
    async def handle_api_keys(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not context.user_data.get('awaiting_api_keys'):
            return
        
        user_id = update.effective_user.id
        text = update.message.text.strip()
        
        if ':' not in text:
            await update.message.reply_text("Invalid format. Use: API_KEY:API_SECRET")
            return
        
        parts = text.split(':', 1)
        if len(parts) != 2:
            await update.message.reply_text("Invalid format. Use: API_KEY:API_SECRET")
            return
        
        api_key, api_secret = parts[0].strip(), parts[1].strip()
        
        await update.message.reply_text("🔄 Testing your API credentials...")
        
        success, result = self.exchange_manager.test_credentials(api_key, api_secret)
        
        if success:
            encrypted_key = self.encryption_manager.encrypt(api_key)
            encrypted_secret = self.encryption_manager.encrypt(api_secret)
            
            self.db.save_credentials(user_id, 'binance', encrypted_key, encrypted_secret)
            
            await update.message.reply_text(
                "✅ Exchange connected successfully!\n\n"
                "Your API keys have been encrypted and saved.\n\n"
                "Next step: /set_allocation <percentage>"
            )
            
            await update.message.delete()
            
        else:
            await update.message.reply_text(
                f"❌ Failed to connect exchange:\n{result}\n\n"
                "Please check your API keys and try again."
            )
        
        context.user_data['awaiting_api_keys'] = False
    
    async def set_allocation(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user or not user.has_agreed:
            await update.message.reply_text("Please use /agree first.")
            return
        
        if not context.args or len(context.args) != 1:
            await update.message.reply_text(
                "Usage: /set_allocation <percentage>\n\n"
                "Example: /set_allocation 10\n"
                "This means 10% of your balance will be used per trade."
            )
            return
        
        try:
            percentage = float(context.args[0])
            
            if percentage <= 0 or percentage > 100:
                await update.message.reply_text("Allocation must be between 0 and 100%")
                return
            
            self.db.update_user(user_id, allocation_percentage=percentage)
            
            await update.message.reply_text(
                f"✅ Allocation set to {percentage}%\n\n"
                f"This means {percentage}% of your balance will be used for each trade.\n\n"
                "Use /subscribe to start copying trades."
            )
        
        except ValueError:
            await update.message.reply_text("Invalid percentage. Please enter a number.")
    
    async def subscribe(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user:
            await update.message.reply_text("Please use /start first.")
            return
        
        if not user.has_agreed:
            await update.message.reply_text("Please use /agree first to accept the terms.")
            return
        
        creds = self.db.get_credentials(user_id)
        if not creds:
            await update.message.reply_text("Please connect your exchange with /connect_exchange first.")
            return
        
        if user.allocation_percentage <= 0:
            await update.message.reply_text("Please set your allocation with /set_allocation first.")
            return
        
        if user.is_subscribed:
            await update.message.reply_text("You are already subscribed!")
            return
        
        self.db.update_user(user_id, is_subscribed=True, is_paused=False)
        
        await update.message.reply_text(
            f"✅ Successfully subscribed!\n\n"
            f"📊 Your Settings:\n"
            f"• Allocation: {user.allocation_percentage}%\n"
            f"• Exchange: Binance\n"
            f"• Status: Active\n\n"
            f"You will now automatically copy all trades from the leader.\n\n"
            f"Use /pause to temporarily stop copying."
        )
    
    async def status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user:
            await update.message.reply_text("Please use /start first.")
            return
        
        creds = self.db.get_credentials(user_id)
        
        status_text = f"""
📊 Your Status

👤 User: @{user.username or 'N/A'}
📝 Agreed to Terms: {'✅ Yes' if user.has_agreed else '❌ No'}
🔑 Exchange Connected: {'✅ Yes' if creds else '❌ No'}
📈 Allocation: {user.allocation_percentage}%
🔔 Subscribed: {'✅ Yes' if user.is_subscribed else '❌ No'}
⏸️ Paused: {'✅ Yes' if user.is_paused else '❌ No'}

Current Status: {'🟢 ACTIVE' if (user.is_subscribed and not user.is_paused) else '🔴 INACTIVE'}
"""
        await update.message.reply_text(status_text)
    
    async def pause(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user or not user.is_subscribed:
            await update.message.reply_text("You are not subscribed.")
            return
        
        if user.is_paused:
            await update.message.reply_text("You are already paused.")
            return
        
        self.db.update_user(user_id, is_paused=True)
        await update.message.reply_text("⏸️ Trade copying paused. Use /resume to continue.")
    
    async def resume(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user or not user.is_subscribed:
            await update.message.reply_text("You are not subscribed.")
            return
        
        if not user.is_paused:
            await update.message.reply_text("You are not paused.")
            return
        
        self.db.update_user(user_id, is_paused=False)
        await update.message.reply_text("▶️ Trade copying resumed!")
    
    async def history(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        trades = self.db.get_trade_logs(telegram_id=user_id, limit=10)
        
        if not trades:
            await update.message.reply_text("No trade history found.")
            return
        
        history_text = "📜 Recent Trades:\n\n"
        
        for trade in trades:
            status_emoji = "✅" if trade.status == "success" else "❌"
            history_text += f"{status_emoji} {trade.side.upper()} {trade.amount:.6f} {trade.pair}\n"
            history_text += f"   Price: {trade.price or 'Market'} | {trade.timestamp.strftime('%Y-%m-%d %H:%M')}\n\n"
        
        await update.message.reply_text(history_text)
    
    async def admin_trade(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if not self.is_admin(user_id):
            await update.message.reply_text("⛔ Admin only command.")
            return
        
        if len(context.args) < 3:
            await update.message.reply_text(
                "Usage: /admin_trade <pair> <side> <amount> [price]\n\n"
                "Examples:\n"
                "/admin_trade BTC/USDT buy 0.001\n"
                "/admin_trade ETH/USDT sell 0.5 2000"
            )
            return
        
        try:
            pair = context.args[0].upper()
            side = context.args[1].lower()
            amount = float(context.args[2])
            price = float(context.args[3]) if len(context.args) > 3 else None
            
            order_type = 'limit' if price else 'market'
            
            if side not in ['buy', 'sell']:
                await update.message.reply_text("Side must be 'buy' or 'sell'")
                return
            
            await update.message.reply_text(f"🔄 Executing trade: {side.upper()} {amount} {pair}...")
            
            results = self.copy_trading_engine.execute_leader_trade(
                user_id, pair, side, order_type, amount, price
            )
            
            success_count = sum(1 for f in results['followers'] if f.get('success'))
            fail_count = len(results['followers']) - success_count
            
            response = f"✅ Trade executed!\n\n"
            response += f"📊 Results:\n"
            response += f"• Followers: {len(results['followers'])}\n"
            response += f"• Successful: {success_count}\n"
            response += f"• Failed: {fail_count}\n\n"
            
            if fail_count > 0:
                response += "Failed trades:\n"
                for follower in results['followers']:
                    if not follower.get('success'):
                        response += f"• @{follower.get('username', 'unknown')}: {follower.get('error', 'Unknown error')}\n"
            
            await update.message.reply_text(response)
            
            for follower in results['followers']:
                if follower.get('success'):
                    try:
                        notification = f"🔔 Trade Copied!\n\n"
                        notification += f"📈 {side.upper()} {follower['amount']:.6f} {pair}\n"
                        notification += f"💰 Price: {price or 'Market'}\n"
                        notification += f"📊 Allocation: {follower['allocation']}%\n"
                        notification += f"🆔 Order ID: {follower['order_id']}"
                        
                        await context.bot.send_message(
                            chat_id=follower['telegram_id'],
                            text=notification
                        )
                    except Exception as e:
                        logger.error(f"Failed to send notification to {follower['telegram_id']}: {e}")
        
        except ValueError as e:
            await update.message.reply_text(f"Invalid parameters: {e}")
        except Exception as e:
            logger.error(f"Admin trade failed: {e}")
            await update.message.reply_text(f"❌ Trade failed: {str(e)}")
    
    async def admin_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if not self.is_admin(user_id):
            await update.message.reply_text("⛔ Admin only command.")
            return
        
        followers = self.db.get_all_active_followers()
        all_users = self.db.session.query(self.db.session.query(Database).count()).scalar()
        
        stats = f"""
📊 Bot Statistics

👥 Total Users: {all_users}
✅ Active Followers: {len(followers)}

Active Followers:
"""
        
        for follower in followers[:10]:
            stats += f"• @{follower.username or follower.telegram_id} - {follower.allocation_percentage}%\n"
        
        if len(followers) > 10:
            stats += f"\n... and {len(followers) - 10} more"
        
        await update.message.reply_text(stats)
    
    async def admin_broadcast(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if not self.is_admin(user_id):
            await update.message.reply_text("⛔ Admin only command.")
            return
        
        if not context.args:
            await update.message.reply_text("Usage: /admin_broadcast <message>")
            return
        
        message = ' '.join(context.args)
        followers = self.db.get_all_active_followers()
        
        sent = 0
        failed = 0
        
        for follower in followers:
            try:
                await context.bot.send_message(
                    chat_id=follower.telegram_id,
                    text=f"📢 Broadcast Message:\n\n{message}"
                )
                sent += 1
            except Exception as e:
                logger.error(f"Failed to send broadcast to {follower.telegram_id}: {e}")
                failed += 1
        
        await update.message.reply_text(f"✅ Broadcast sent!\n\nSent: {sent}\nFailed: {failed}")
    
    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        logger.error(f"Update {update} caused error {context.error}")

def main():
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN not set!")
        return
    
    bot = TradingBot()
    
    application = Application.builder().token(token).build()
    
    application.add_handler(CommandHandler("start", bot.start))
    application.add_handler(CommandHandler("help", bot.help_command))
    application.add_handler(CommandHandler("agree", bot.agree))
    application.add_handler(CommandHandler("connect_exchange", bot.connect_exchange))
    application.add_handler(CommandHandler("set_allocation", bot.set_allocation))
    application.add_handler(CommandHandler("subscribe", bot.subscribe))
    application.add_handler(CommandHandler("status", bot.status))
    application.add_handler(CommandHandler("pause", bot.pause))
    application.add_handler(CommandHandler("resume", bot.resume))
    application.add_handler(CommandHandler("history", bot.history))
    
    application.add_handler(CommandHandler("admin_trade", bot.admin_trade))
    application.add_handler(CommandHandler("admin_stats", bot.admin_stats))
    application.add_handler(CommandHandler("admin_broadcast", bot.admin_broadcast))
    
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_agreement))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_api_keys))
    
    application.add_error_handler(bot.error_handler)
    
    logger.info("🤖 GMT.Ai Bot starting...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
