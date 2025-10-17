import os
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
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
/start - Welcome message
/agree - Confirm risk and enable trading
/subscribe <apiKey> <apiSecret> <allocPercent> - Connect and set allocation
/status - View current allocation and pause status
/pause - Temporarily stop copying
/resume - Resume copying
/set_alloc <percent> - Change allocation
/unsubscribe - Remove API keys and stop copying

⚠️ Quick Start:
1. /agree - Accept risk disclaimer
2. /subscribe <yourApiKey> <yourApiSecret> <percentage>
3. Start receiving copied trades!

Admin Commands:
/admin_trade <pair> <side> <usd_value> - Execute trade
/admin_stats - Show active users and logs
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
            "✅ Risk acknowledged and trading enabled!\n\n"
            "⚠️ By using this bot you accept:\n"
            "• Trading involves substantial risk of loss\n"
            "• You are solely responsible for your decisions\n"
            "• The bot operators are not liable for losses\n\n"
            "Next step:\n"
            "/subscribe <apiKey> <apiSecret> <allocPercent>\n\n"
            "Example:\n"
            "/subscribe abc123xyz xyz789abc 10"
        )
    
    async def subscribe(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user:
            await update.message.reply_text("Please use /start first.")
            return
        
        if not user.has_agreed:
            await update.message.reply_text("Please use /agree first to accept the terms.")
            return
        
        if len(context.args) != 3:
            await update.message.reply_text(
                "Usage: /subscribe <apiKey> <apiSecret> <allocPercent>\n\n"
                "Example:\n"
                "/subscribe abc123xyz xyz789abc 10\n\n"
                "This will set 10% allocation and connect your exchange."
            )
            return
        
        api_key = context.args[0]
        api_secret = context.args[1]
        
        try:
            alloc_percent = float(context.args[2])
            
            if alloc_percent <= 0 or alloc_percent > 100:
                await update.message.reply_text("Allocation must be between 0 and 100%")
                return
        except ValueError:
            await update.message.reply_text("Invalid allocation percentage. Please enter a number.")
            return
        
        await update.message.reply_text("🔄 Testing your API credentials...")
        
        success, result = self.exchange_manager.test_credentials(api_key, api_secret)
        
        if not success:
            await update.message.reply_text(
                f"❌ Failed to connect exchange:\n{result}\n\n"
                "Please check your API keys and try again."
            )
            return
        
        encrypted_key = self.encryption_manager.encrypt(api_key)
        encrypted_secret = self.encryption_manager.encrypt(api_secret)
        
        self.db.save_credentials(user_id, 'binance', encrypted_key, encrypted_secret)
        self.db.update_user(user_id, allocation_percentage=alloc_percent, is_subscribed=True, is_paused=False)
        
        await update.message.reply_text(
            f"✅ Successfully subscribed!\n\n"
            f"📊 Your Settings:\n"
            f"• Exchange: Binance\n"
            f"• Allocation: {alloc_percent}%\n"
            f"• Status: Active\n\n"
            f"You will now automatically copy all trades from the leader.\n\n"
            f"Use /pause to temporarily stop copying."
        )
        
        try:
            await update.message.delete()
        except:
            pass
    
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
    
    async def set_alloc(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user:
            await update.message.reply_text("Please use /start first.")
            return
        
        if not context.args or len(context.args) != 1:
            await update.message.reply_text(
                "Usage: /set_alloc <percentage>\n\n"
                "Example: /set_alloc 15\n"
                "This means 15% of your balance will be used per trade."
            )
            return
        
        try:
            percentage = float(context.args[0])
            
            if percentage <= 0 or percentage > 100:
                await update.message.reply_text("Allocation must be between 0 and 100%")
                return
            
            self.db.update_user(user_id, allocation_percentage=percentage)
            
            await update.message.reply_text(
                f"✅ Allocation updated to {percentage}%\n\n"
                f"This means {percentage}% of your balance will be used for each trade."
            )
        
        except ValueError:
            await update.message.reply_text("Invalid percentage. Please enter a number.")
    
    async def unsubscribe(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        
        if not user:
            await update.message.reply_text("Please use /start first.")
            return
        
        creds = self.db.get_credentials(user_id)
        if creds:
            self.db.session.delete(creds)
            self.db.session.commit()
        
        self.db.update_user(user_id, is_subscribed=False, is_paused=True, allocation_percentage=0.0)
        
        await update.message.reply_text(
            "✅ Successfully unsubscribed!\n\n"
            "• API keys removed from database\n"
            "• Trade copying stopped\n"
            "• Allocation reset to 0%\n\n"
            "You can subscribe again anytime with /subscribe"
        )
    
    async def admin_trade(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if not self.is_admin(user_id):
            await update.message.reply_text("⛔ Admin only command.")
            return
        
        if len(context.args) != 3:
            await update.message.reply_text(
                "Usage: /admin_trade <pair> <side> <usd_value>\n\n"
                "Examples:\n"
                "/admin_trade BTC/USDT buy 1000\n"
                "/admin_trade ETH/USDT sell 500\n\n"
                "The bot will calculate the amount based on current price."
            )
            return
        
        try:
            pair = context.args[0].upper()
            side = context.args[1].lower()
            usd_value = float(context.args[2])
            
            if side not in ['buy', 'sell']:
                await update.message.reply_text("Side must be 'buy' or 'sell'")
                return
            
            if usd_value <= 0:
                await update.message.reply_text("USD value must be greater than 0")
                return
            
            await update.message.reply_text(f"🔄 Executing trade: {side.upper()} ${usd_value} worth of {pair}...")
            
            results = self.copy_trading_engine.execute_leader_trade_usd(
                user_id, pair, side, usd_value
            )
            
            success_count = sum(1 for f in results['followers'] if f.get('success'))
            fail_count = len(results['followers']) - success_count
            
            response = f"✅ Trade executed!\n\n"
            response += f"📊 Results:\n"
            response += f"• Pair: {pair}\n"
            response += f"• Side: {side.upper()}\n"
            response += f"• USD Value: ${usd_value}\n"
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
                        notification += f"💰 USD Value: ${follower.get('usd_value', 0):.2f}\n"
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
        
        from database import User, TradeLog
        followers = self.db.get_all_active_followers()
        all_users = self.db.session.query(User).count()
        recent_trades = self.db.session.query(TradeLog).order_by(TradeLog.timestamp.desc()).limit(5).all()
        
        stats = f"""
📊 Bot Statistics

👥 Total Users: {all_users}
✅ Active Followers: {len(followers)}

Active Followers:
"""
        
        for follower in followers[:10]:
            stats += f"• @{follower.username or follower.telegram_id} - {follower.allocation_percentage}%\n"
        
        if len(followers) > 10:
            stats += f"\n... and {len(followers) - 10} more\n"
        
        stats += f"\n📜 Recent Trades:\n"
        for trade in recent_trades:
            status_emoji = "✅" if trade.status == "success" else "❌"
            stats += f"{status_emoji} {trade.side.upper()} {trade.pair} - @{trade.follower_telegram_id}\n"
        
        await update.message.reply_text(stats)
    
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
    application.add_handler(CommandHandler("agree", bot.agree))
    application.add_handler(CommandHandler("subscribe", bot.subscribe))
    application.add_handler(CommandHandler("status", bot.status))
    application.add_handler(CommandHandler("pause", bot.pause))
    application.add_handler(CommandHandler("resume", bot.resume))
    application.add_handler(CommandHandler("set_alloc", bot.set_alloc))
    application.add_handler(CommandHandler("unsubscribe", bot.unsubscribe))
    
    application.add_handler(CommandHandler("admin_trade", bot.admin_trade))
    application.add_handler(CommandHandler("admin_stats", bot.admin_stats))
    
    application.add_error_handler(bot.error_handler)
    
    logger.info("🤖 GMT.Ai Bot starting...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
