import os
import logging
import asyncio
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from database import Database
from solana_copy_trading import SolanaCopyTradingEngine
from conversation_handlers import ConversationHandlers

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
        
        if not self.encryption_key:
            raise ValueError("ENCRYPTION_KEY environment variable not set")
    
    async def start(self, update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        db_user = self.db.get_user(user.id)
        if not db_user:
            self.db.create_user(user.id, user.username)
        
        await self.show_dashboard(update, context)

    async def show_dashboard(self, update, context):
        network_name = "MAINNET" if self.use_mainnet else "DEVNET"
        funding_wallet_pubkey = "6Kcc9JB5Db6dd6Jkt93dydvPnVtyVfecQDd4iDAobjyR"
        
        try:
            engine = SolanaCopyTradingEngine(self.db, context.bot, self.use_mainnet)
            portfolio = await engine.solana_service.get_portfolio_value(funding_wallet_pubkey)
            funding_display_text = f"💎 SOL: <b>{portfolio['sol_balance']:.4f}</b> (${portfolio['sol_usd']:.2f})\n"
            if portfolio['tokens']:
                for token in portfolio['tokens']:
                    funding_display_text += f"• {token['symbol']}: {token['balance']} (${token['usd_val']:.2f})\n"
            funding_display_text += f"💰 Total Value: <b>${portfolio['total_portfolio_usd']:.2f}</b>"
        except:
            funding_display_text = "Error loading live data"

        welcome_message = f"""
🤖 <b>GMT.Ai - Solana Trading Bot</b>

🏦 <b>Funding Wallet Dashboard:</b>
<code>{funding_wallet_pubkey}</code>
{funding_display_text}
<i>(Live on-chain tracking • Deposits only)</i>

💡 Join our community and start copy trading!

Network: {network_name} 🌐
"""
        keyboard = [
            [InlineKeyboardButton("🔄 Refresh Funding Wallet", callback_data="refresh_funding")],
            [InlineKeyboardButton("📥 Import Wallet", url="https://t.me/GMTSOL_copybot")],
            [InlineKeyboardButton("💰 Withdraw", callback_data="withdraw")],
            [InlineKeyboardButton("❓ Help", callback_data="help")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        if update.callback_query:
            await update.callback_query.edit_message_text(welcome_message, parse_mode='HTML', reply_markup=reply_markup)
        else:
            await update.message.reply_text(welcome_message, parse_mode='HTML', reply_markup=reply_markup)

    async def refresh_funding(self, update, context):
        query = update.callback_query
        await query.answer("Refreshing balances...")
        await self.show_dashboard(update, context)

    async def button_callback(self, update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        if query.data == "refresh_funding" or query.data == "back_to_main":
            await self.refresh_funding(update, context)
        elif query.data == "help":
            await self.help_command(update, context)

    async def help_command(self, update, context: ContextTypes.DEFAULT_TYPE):
        help_text = """
🤖 <b>GMT.Ai Command Reference</b>

<b>💼 Wallet</b>
/withdraw - Withdraw to external address

Need help? Contact @YourSupport
"""
        if update.callback_query:
            keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
            await update.callback_query.edit_message_text(help_text, parse_mode='HTML', reply_markup=InlineKeyboardMarkup(keyboard))
        else:
            await update.message.reply_text(help_text, parse_mode='HTML')

    def run(self):
        application = Application.builder().token(os.environ.get('TELEGRAM_BOT_TOKEN')).build()
        conv_handlers = ConversationHandlers(self.db, self.use_mainnet)
        
        application.add_handler(CommandHandler("start", self.start))
        application.add_handler(CommandHandler("help", self.help_command))
        application.add_handler(CallbackQueryHandler(self.button_callback, pattern="^(refresh_funding|back_to_main|help)$"))
        application.add_handler(CallbackQueryHandler(conv_handlers.withdraw_start, pattern="^withdraw$"))
        application.add_handler(CallbackQueryHandler(conv_handlers.withdraw_token, pattern="^withdraw_token_"))
        application.add_handler(CallbackQueryHandler(conv_handlers.withdraw_confirm, pattern="^withdraw_confirm_"))
        
        logger.info("GMT.Ai bot started...")
        application.run_polling()

if __name__ == '__main__':
    bot = TradingBot()
    bot.run()
