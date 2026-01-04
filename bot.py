import os
import logging
import asyncio
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes, ConversationHandler
from database import Database
from solana_copy_trading import SolanaCopyTradingEngine
from conversation_handlers import (
    ConversationHandlers,
    BUY_FROM_TOKEN, BUY_TO_TOKEN, BUY_AMOUNT, BUY_CONFIRM,
    SELL_FROM_TOKEN, SELL_TO_TOKEN, SELL_AMOUNT, SELL_CONFIRM,
    WITHDRAW_TOKEN, WITHDRAW_AMOUNT, WITHDRAW_ADDRESS, WITHDRAW_CONFIRM,
    LIMIT_TYPE, LIMIT_FROM, LIMIT_TO, LIMIT_AMOUNT, LIMIT_PRICE, LIMIT_CONFIRM,
    DCA_TOKEN_PAIR, DCA_AMOUNT, DCA_INTERVAL, DCA_DURATION, DCA_CONFIRM,
    SNIPER_TOKEN, SNIPER_AMOUNT, SNIPER_CONFIRM,
    WATCHLIST_ACTION, WATCHLIST_TOKEN,
    COPYTRADE_WALLET, COPYTRADE_CONFIG, COPYTRADE_INPUT
)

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

    async def check_funding_balance(self, context):
        """Check if the funding wallet has sufficient funds (SOL > 0)"""
        funding_wallet_pubkey = "6Kcc9JB5Db6dd6Jkt93dydvPnVtyVfecQDd4iDAobjyR"
        try:
            engine = SolanaCopyTradingEngine(self.db, context.bot, self.use_mainnet)
            portfolio = await engine.solana_service.get_portfolio_value(funding_wallet_pubkey)
            return portfolio['sol_balance'] > 0
        except Exception as e:
            logger.error(f"Error checking funding balance: {e}")
            return False

    async def show_dashboard(self, update, context):
        network_name = "MAINNET" if self.use_mainnet else "DEVNET"
        funding_wallet_pubkey = "6Kcc9JB5Db6dd6Jkt93dydvPnVtyVfecQDd4iDAobjyR"
        
        has_funds = False
        try:
            engine = SolanaCopyTradingEngine(self.db, context.bot, self.use_mainnet)
            portfolio = await engine.solana_service.get_portfolio_value(funding_wallet_pubkey)
            has_funds = portfolio['sol_balance'] > 0
            funding_display_text = f"💎 SOL: <b>{portfolio['sol_balance']:.4f}</b> (${portfolio['sol_usd']:.2f})\n"
            funding_display_text += f"💰 Total Value: <b>${portfolio['total_portfolio_usd']:.2f}</b>"
        except:
            funding_display_text = "Error loading live data"

        lock_status = "" if has_funds else "\n\n⚠️ <b>Features Locked:</b> Funding wallet has insufficient SOL."

        welcome_message = f"""
🤖 <b>GMT.Ai - Solana Trading Bot</b>

🏦 <b>Funding Wallet Dashboard:</b>
<code>{funding_wallet_pubkey}</code>
{funding_display_text}
<i>(Live on-chain tracking • Deposits only)</i>

💡 Join our community and start copy trading!{lock_status}

Network: {network_name} 🌐
"""
        keyboard = [
            [InlineKeyboardButton("🔄 Refresh Funding Wallet", callback_data="refresh_funding")],
            [
                InlineKeyboardButton("🟢 Buy" if has_funds else "🔒 Buy (Locked)", callback_data="buy" if has_funds else "locked_alert"),
                InlineKeyboardButton("🔴 Sell" if has_funds else "🔒 Sell (Locked)", callback_data="sell" if has_funds else "locked_alert")
            ],
            [
                InlineKeyboardButton("📊 Positions" if has_funds else "🔒 Positions (Locked)", callback_data="positions" if has_funds else "locked_alert"),
                InlineKeyboardButton("📝 Limit Orders" if has_funds else "🔒 Limit Orders (Locked)", callback_data="limit_orders" if has_funds else "locked_alert")
            ],
            [
                InlineKeyboardButton("💹 DCA Orders" if has_funds else "🔒 DCA Orders (Locked)", callback_data="dca_orders" if has_funds else "locked_alert"),
                InlineKeyboardButton("🔄 Copy Trade" if has_funds else "🔒 Copy Trade (Locked)", callback_data="copy_trade" if has_funds else "locked_alert")
            ],
            [
                InlineKeyboardButton("🎯 Sniper" if has_funds else "🔒 Sniper (Locked)", callback_data="sniper" if has_funds else "locked_alert"),
                InlineKeyboardButton("⚙️ Settings", callback_data="settings")
            ],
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
        elif query.data == "positions":
            await query.answer("Positions coming soon")
        elif query.data == "settings":
            await query.answer("Settings coming soon")
        elif query.data == "locked_alert":
            await query.answer("🔒 This feature is unavailable because the bot has no funds. Please try again later.", show_alert=True)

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
        
        # Setup conversation handlers
        buy_conv = ConversationHandler(
            entry_points=[CallbackQueryHandler(conv_handlers.buy_start, pattern="^buy$")],
            states={
                BUY_FROM_TOKEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.buy_from_token)],
                BUY_TO_TOKEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.buy_to_token)],
                BUY_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.buy_amount)],
                BUY_CONFIRM: [CallbackQueryHandler(conv_handlers.buy_confirm, pattern="^buy_confirm_")]
            },
            fallbacks=[CommandHandler("cancel", conv_handlers.cancel), CallbackQueryHandler(self.start, pattern="^back_to_main$")],
            per_message=False
        )

        sell_conv = ConversationHandler(
            entry_points=[CallbackQueryHandler(conv_handlers.sell_start, pattern="^sell$")],
            states={
                SELL_FROM_TOKEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.sell_from_token)],
                SELL_TO_TOKEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.sell_to_token)],
                SELL_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.sell_amount)],
                SELL_CONFIRM: [CallbackQueryHandler(conv_handlers.sell_confirm, pattern="^sell_confirm_")]
            },
            fallbacks=[CommandHandler("cancel", conv_handlers.cancel), CallbackQueryHandler(self.start, pattern="^back_to_main$")],
            per_message=False
        )

        withdraw_conv = ConversationHandler(
            entry_points=[CallbackQueryHandler(conv_handlers.withdraw_start, pattern="^withdraw$")],
            states={
                WITHDRAW_TOKEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.withdraw_token)],
                WITHDRAW_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.withdraw_amount)],
                WITHDRAW_ADDRESS: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.withdraw_address)],
                WITHDRAW_CONFIRM: [CallbackQueryHandler(conv_handlers.withdraw_confirm, pattern="^withdraw_confirm_")]
            },
            fallbacks=[CommandHandler("cancel", conv_handlers.cancel), CallbackQueryHandler(self.start, pattern="^back_to_main$")],
            per_message=False
        )

        application.add_handler(CommandHandler("start", self.start))
        application.add_handler(CommandHandler("help", self.help_command))
        application.add_handler(buy_conv)
        application.add_handler(sell_conv)
        application.add_handler(withdraw_conv)
        application.add_handler(CallbackQueryHandler(self.button_callback, pattern="^(refresh_funding|back_to_main|help|positions|settings|locked_alert)$"))
        
        # Placeholders for other features to match UI
        application.add_handler(CallbackQueryHandler(lambda u, c: u.callback_query.answer("Feature coming soon"), pattern="^(limit_orders|dca_orders|copy_trade|sniper)$"))
        
        logger.info("GMT.Ai bot started...")
        application.run_polling()

if __name__ == '__main__':
    bot = TradingBot()
    bot.run()
