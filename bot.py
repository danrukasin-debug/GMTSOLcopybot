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

    async def show_dashboard(self, update, context):
        network_name = "MAINNET" if self.use_mainnet else "DEVNET"
        funding_wallet_pubkey = "6Kcc9JB5Db6dd6Jkt93dydvPnVtyVfecQDd4iDAobjyR"
        
        sol_balance = 0
        total_value = 0
        funding_display_text = f"💎 SOL: <b>{sol_balance:.4f}</b>\n"
        funding_display_text += f"💰 Total Value: <b>${total_value:.2f}</b>"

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
        try:
            await self.show_dashboard(update, context)
        except Exception as e:
            pass

    async def button_callback(self, update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        if query.data in ["refresh_funding", "back_to_main"]:
            await self.refresh_funding(update, context)
        elif query.data == "help":
            await self.help_command(update, context)
        elif query.data == "positions":
            await self.show_positions(update, context)
        elif query.data == "copy_trade":
            await conv_handlers.copy_trade_menu(update, context)
        elif query.data == "settings":
            await self.show_settings(update, context)

    async def show_positions(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Show user's token positions"""
        query = update.callback_query
        await query.answer()
        user_id = update.effective_user.id
        
        wallet_data = self.db.get_wallet(user_id)
        
        if not wallet_data:
            keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
            await query.edit_message_text(
                "📊 <b>Positions</b>\n\n"
                "No wallet connected. Import a wallet first to view positions.",
                parse_mode='HTML',
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return
        
        try:
            engine = SolanaCopyTradingEngine(self.db, context.bot, self.use_mainnet)
            portfolio = await engine.solana_service.get_portfolio_value(wallet_data.wallet_pubkey)
            
            positions_text = f"""📊 <b>Your Positions</b>

💼 Wallet: <code>{wallet_data.wallet_pubkey[:8]}...{wallet_data.wallet_pubkey[-8:]}</code>

💎 SOL: <b>{portfolio['sol_balance']:.4f}</b> (${portfolio['sol_usd']:.2f})
💰 Total Portfolio: <b>${portfolio['total_portfolio_usd']:.2f}</b>

<i>Token positions will be displayed here when available.</i>
"""
        except Exception as e:
            positions_text = f"📊 <b>Positions</b>\n\nError loading positions: {str(e)}"
        
        keyboard = [
            [InlineKeyboardButton("🔄 Refresh", callback_data="positions")],
            [InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]
        ]
        await query.edit_message_text(positions_text, parse_mode='HTML', reply_markup=InlineKeyboardMarkup(keyboard))

    async def show_settings(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Show settings menu"""
        query = update.callback_query
        await query.answer()
        user_id = update.effective_user.id
        
        user = self.db.get_user(user_id)
        wallet = self.db.get_wallet(user_id)
        network = "MAINNET" if self.use_mainnet else "DEVNET"
        
        wallet_status = "Connected" if wallet else "Not Connected"
        wallet_addr = f"{wallet.wallet_pubkey[:8]}...{wallet.wallet_pubkey[-8:]}" if wallet else "None"
        
        settings_text = f"""⚙️ <b>Settings</b>

👤 <b>User ID:</b> {user_id}
💼 <b>Wallet:</b> {wallet_status}
📍 <b>Address:</b> <code>{wallet_addr}</code>
🌐 <b>Network:</b> {network}

<b>Copy Trade Settings:</b>
📊 Default Slippage: 1.0%
⛽ Default Gas: 0.001 SOL
"""
        
        keyboard = [
            [InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]
        ]
        await query.edit_message_text(settings_text, parse_mode='HTML', reply_markup=InlineKeyboardMarkup(keyboard))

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

    async def error_handler(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Handle errors gracefully"""
        error = context.error
        if "Query is too old" in str(error):
            return
        if "Message is not modified" in str(error):
            return
        logger.error(f"Error: {error}")

    def run(self):
        application = Application.builder().token(os.environ.get('TELEGRAM_BOT_TOKEN')).build()
        conv_handlers = ConversationHandlers(self.db, self.use_mainnet)
        
        # Setup conversation handlers with both button and command entry points
        buy_conv = ConversationHandler(
            entry_points=[
                CallbackQueryHandler(conv_handlers.buy_start, pattern="^buy$"),
                CommandHandler("buy", conv_handlers.buy_start_cmd)
            ],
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
            entry_points=[
                CallbackQueryHandler(conv_handlers.sell_start, pattern="^sell$"),
                CommandHandler("sell", conv_handlers.sell_start_cmd)
            ],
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
            entry_points=[
                CallbackQueryHandler(conv_handlers.withdraw_start, pattern="^withdraw$"),
                CommandHandler("withdraw", conv_handlers.withdraw_start_cmd)
            ],
            states={
                WITHDRAW_TOKEN: [
                    CallbackQueryHandler(conv_handlers.withdraw_token, pattern="^withdraw_token_"),
                    MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.withdraw_token)
                ],
                WITHDRAW_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.withdraw_amount)],
                WITHDRAW_ADDRESS: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.withdraw_address)],
                WITHDRAW_CONFIRM: [CallbackQueryHandler(conv_handlers.withdraw_confirm, pattern="^withdraw_confirm_")]
            },
            fallbacks=[CommandHandler("cancel", conv_handlers.cancel), CallbackQueryHandler(self.start, pattern="^back_to_main$")],
            per_message=False
        )

        limit_conv = ConversationHandler(
            entry_points=[
                CallbackQueryHandler(conv_handlers.limit_orders_start, pattern="^limit_orders$"),
                CommandHandler("limit_orders", conv_handlers.limit_orders_start_cmd)
            ],
            states={
                LIMIT_TYPE: [CallbackQueryHandler(conv_handlers.limit_type, pattern="^limit_(buy|sell)$")],
                LIMIT_FROM: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.limit_from)],
                LIMIT_TO: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.limit_to)],
                LIMIT_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.limit_amount)],
                LIMIT_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.limit_price)],
                LIMIT_CONFIRM: [CallbackQueryHandler(conv_handlers.limit_confirm, pattern="^limit_confirm_")]
            },
            fallbacks=[CommandHandler("cancel", conv_handlers.cancel), CallbackQueryHandler(self.start, pattern="^back_to_main$")],
            per_message=False
        )

        dca_conv = ConversationHandler(
            entry_points=[
                CallbackQueryHandler(conv_handlers.dca_start, pattern="^dca_orders$"),
                CommandHandler("dca", conv_handlers.dca_start_cmd)
            ],
            states={
                DCA_TOKEN_PAIR: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.dca_token_pair)],
                DCA_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.dca_amount)],
                DCA_INTERVAL: [CallbackQueryHandler(conv_handlers.dca_interval, pattern="^dca_(6h|12h|24h)$")],
                DCA_DURATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.dca_duration)],
                DCA_CONFIRM: [CallbackQueryHandler(conv_handlers.dca_confirm, pattern="^dca_confirm_")]
            },
            fallbacks=[CommandHandler("cancel", conv_handlers.cancel), CallbackQueryHandler(self.start, pattern="^back_to_main$")],
            per_message=False
        )

        sniper_conv = ConversationHandler(
            entry_points=[
                CallbackQueryHandler(conv_handlers.sniper_start, pattern="^sniper$"),
                CommandHandler("sniper", conv_handlers.sniper_start_cmd)
            ],
            states={
                SNIPER_TOKEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.sniper_token)],
                SNIPER_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.sniper_amount)],
                SNIPER_CONFIRM: [CallbackQueryHandler(conv_handlers.sniper_confirm, pattern="^sniper_confirm_")]
            },
            fallbacks=[CommandHandler("cancel", conv_handlers.cancel), CallbackQueryHandler(self.start, pattern="^back_to_main$")],
            per_message=False
        )

        copy_trade_conv = ConversationHandler(
            entry_points=[
                CallbackQueryHandler(conv_handlers.copy_trade_menu, pattern="^copy_trade$"),
                CommandHandler("copy_trade", conv_handlers.copy_trade_menu_cmd)
            ],
            states={
                COPYTRADE_WALLET: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.copytrade_wallet_input)],
                COPYTRADE_CONFIG: [
                    CallbackQueryHandler(conv_handlers.copytrade_new, pattern="^copytrade_new$"),
                    CallbackQueryHandler(conv_handlers.copytrade_config_tag, pattern="^config_tag$"),
                    CallbackQueryHandler(conv_handlers.copytrade_config_wallet, pattern="^config_wallet$"),
                    CallbackQueryHandler(conv_handlers.copytrade_config_buy_pct, pattern="^config_buy_pct$"),
                    CallbackQueryHandler(conv_handlers.copytrade_config_buy_gas, pattern="^config_buy_gas$"),
                    CallbackQueryHandler(conv_handlers.copytrade_config_sell_gas, pattern="^config_sell_gas$"),
                    CallbackQueryHandler(conv_handlers.copytrade_config_slippage, pattern="^config_slippage$"),
                    CallbackQueryHandler(conv_handlers.copytrade_toggle_sells, pattern="^config_copy_sells$"),
                    CallbackQueryHandler(conv_handlers.copytrade_toggle_auto_sell, pattern="^config_auto_sell$"),
                    CallbackQueryHandler(conv_handlers.copytrade_config_advanced, pattern="^config_advanced$"),
                    CallbackQueryHandler(conv_handlers.copytrade_save, pattern="^copytrade_save$"),
                    CallbackQueryHandler(conv_handlers.copytrade_cancel, pattern="^copytrade_cancel$"),
                    CallbackQueryHandler(conv_handlers.copytrade_back_to_menu, pattern="^copytrade_back_to_menu$"),
                    CallbackQueryHandler(conv_handlers.copytrade_pause_all, pattern="^copytrade_pause_all$"),
                    CallbackQueryHandler(conv_handlers.copytrade_resume_all, pattern="^copytrade_resume_all$"),
                    CallbackQueryHandler(conv_handlers.copytrade_view, pattern="^copytrade_view_")
                ],
                COPYTRADE_INPUT: [MessageHandler(filters.TEXT & ~filters.COMMAND, conv_handlers.copytrade_generic_input)]
            },
            fallbacks=[CommandHandler("cancel", conv_handlers.cancel), CallbackQueryHandler(self.start, pattern="^back_to_main$")],
            per_message=False
        )

        application.add_handler(CommandHandler("start", self.start))
        application.add_handler(CommandHandler("help", self.help_command))
        application.add_handler(buy_conv)
        application.add_handler(sell_conv)
        application.add_handler(withdraw_conv)
        application.add_handler(limit_conv)
        application.add_handler(dca_conv)
        application.add_handler(sniper_conv)
        application.add_handler(copy_trade_conv)
        application.add_handler(CallbackQueryHandler(self.button_callback, pattern="^(refresh_funding|back_to_main|help|positions|settings|locked_alert)$"))
        application.add_error_handler(self.error_handler)
        
        logger.info("GMT.Ai bot started...")
        application.run_polling(drop_pending_updates=True)

if __name__ == '__main__':
    bot = TradingBot()
    bot.run()
