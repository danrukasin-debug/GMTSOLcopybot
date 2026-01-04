"""
Interactive conversation handlers for GMT.Ai Telegram bot
Implements step-by-step prompts for all trading commands
"""

import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler
from database import Database
from solana_copy_trading import SolanaCopyTradingEngine

logger = logging.getLogger(__name__)

# Conversation states
BUY_FROM_TOKEN, BUY_TO_TOKEN, BUY_AMOUNT, BUY_CONFIRM = range(4)
SELL_FROM_TOKEN, SELL_TO_TOKEN, SELL_AMOUNT, SELL_CONFIRM = range(4, 8)
WITHDRAW_TOKEN, WITHDRAW_AMOUNT, WITHDRAW_ADDRESS, WITHDRAW_CONFIRM = range(8, 12)
LIMIT_TYPE, LIMIT_FROM, LIMIT_TO, LIMIT_AMOUNT, LIMIT_PRICE, LIMIT_CONFIRM = range(12, 18)
DCA_TOKEN_PAIR, DCA_AMOUNT, DCA_INTERVAL, DCA_DURATION, DCA_CONFIRM = range(18, 23)
SNIPER_TOKEN, SNIPER_AMOUNT, SNIPER_CONFIRM = range(23, 26)
WATCHLIST_ACTION, WATCHLIST_TOKEN = range(26, 28)
COPYTRADE_WALLET, COPYTRADE_CONFIG, COPYTRADE_INPUT = range(28, 31)

class ConversationHandlers:
    def __init__(self, db: Database, use_mainnet: bool = False):
        self.db = db
        self.use_mainnet = use_mainnet
    
    # ========== BUY CONVERSATION ==========
    async def buy_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start buy conversation"""
        user_id = update.effective_user.id
        
        # Handle both command and callback query
        if update.callback_query:
            query = update.callback_query
            await query.answer()
            if query.data == "back_to_main":
                return ConversationHandler.END
            message = query.message
        else:
            message = update.message
        
        keyboard = [
            [InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await message.reply_text(
            "🟢 <b>Buy Tokens</b>\n\n"
            "What token do you want to spend? (e.g., USDC, SOL)\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML',
            reply_markup=reply_markup
        )
        return BUY_FROM_TOKEN
    
    async def buy_from_token(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store from token and ask for to token"""
        context.user_data['buy_from'] = update.message.text.upper().strip()
        
        await update.message.reply_text(
            f"💱 Spending <b>{context.user_data['buy_from']}</b>\n\n"
            f"What token do you want to buy? (e.g., SOL, BONK)",
            parse_mode='HTML'
        )
        return BUY_TO_TOKEN
    
    async def buy_to_token(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store to token and ask for amount"""
        context.user_data['buy_to'] = update.message.text.upper().strip()
        
        await update.message.reply_text(
            f"💰 Buying <b>{context.user_data['buy_to']}</b>\n\n"
            f"How much USD value do you want to swap? (e.g., 50, 100)",
            parse_mode='HTML'
        )
        return BUY_AMOUNT
    
    async def buy_amount(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store amount and ask for confirmation"""
        try:
            amount = float(update.message.text.strip())
            context.user_data['buy_amount'] = amount
        except ValueError:
            await update.message.reply_text("❌ Invalid amount. Please enter a number.")
            return BUY_AMOUNT
        
        from_token = context.user_data['buy_from']
        to_token = context.user_data['buy_to']
        
        keyboard = [
            [
                InlineKeyboardButton("✅ Confirm", callback_data="buy_confirm_yes"),
                InlineKeyboardButton("❌ Cancel", callback_data="buy_confirm_no")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"🔍 <b>Confirm Purchase</b>\n\n"
            f"Swap: {from_token} → {to_token}\n"
            f"Amount: ${amount:.2f} USD\n\n"
            f"Proceed with this swap?",
            parse_mode='HTML',
            reply_markup=reply_markup
        )
        return BUY_CONFIRM
    
    async def buy_confirm(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Execute the buy trade"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "buy_confirm_no":
            await query.edit_message_text("❌ Purchase cancelled.")
            context.user_data.clear()
            return ConversationHandler.END
        
        user_id = update.effective_user.id
        from_token = context.user_data['buy_from']
        to_token = context.user_data['buy_to']
        amount = context.user_data['buy_amount']
        
        await query.edit_message_text(f"🔄 Executing swap: {from_token} → {to_token} (${amount:.2f})...")
        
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
                usd_amount=amount,
                slippage_bps=50
            )
            
            if success:
                await context.bot.send_message(
                    chat_id=user_id,
                    text=f"✅ <b>Swap Successful!</b>\n\n"
                         f"{from_token} → {to_token}\n"
                         f"Amount: ${amount:.2f}",
                    parse_mode='HTML'
                )
            else:
                await context.bot.send_message(
                    chat_id=user_id,
                    text="❌ Swap failed. Check your balance and try again."
                )
        except Exception as e:
            await context.bot.send_message(
                chat_id=user_id,
                text=f"❌ Error: {str(e)}"
            )
        
        context.user_data.clear()
        return ConversationHandler.END
    
    # ========== SELL CONVERSATION ==========
    async def sell_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start sell conversation"""
        user_id = update.effective_user.id
        
        # Handle both command and callback query
        if update.callback_query:
            query = update.callback_query
            await query.answer()
            if query.data == "back_to_main":
                return ConversationHandler.END
            message = query.message
        else:
            message = update.message
        
        keyboard = [
            [InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await message.reply_text(
            "🔴 <b>Sell Tokens</b>\n\n"
            "What token do you want to sell? (e.g., SOL, BONK)\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML',
            reply_markup=reply_markup
        )
        return SELL_FROM_TOKEN
    
    async def sell_from_token(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store from token and ask for to token"""
        context.user_data['sell_from'] = update.message.text.upper().strip()
        
        await update.message.reply_text(
            f"💱 Selling <b>{context.user_data['sell_from']}</b>\n\n"
            f"What token do you want to receive? (e.g., USDC, SOL)",
            parse_mode='HTML'
        )
        return SELL_TO_TOKEN
    
    async def sell_to_token(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store to token and ask for amount"""
        context.user_data['sell_to'] = update.message.text.upper().strip()
        
        await update.message.reply_text(
            f"💰 Receiving <b>{context.user_data['sell_to']}</b>\n\n"
            f"How much USD value do you want to sell? (e.g., 50, 100)",
            parse_mode='HTML'
        )
        return SELL_AMOUNT
    
    async def sell_amount(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store amount and ask for confirmation"""
        try:
            amount = float(update.message.text.strip())
            context.user_data['sell_amount'] = amount
        except ValueError:
            await update.message.reply_text("❌ Invalid amount. Please enter a number.")
            return SELL_AMOUNT
        
        from_token = context.user_data['sell_from']
        to_token = context.user_data['sell_to']
        
        keyboard = [
            [
                InlineKeyboardButton("✅ Confirm", callback_data="sell_confirm_yes"),
                InlineKeyboardButton("❌ Cancel", callback_data="sell_confirm_no")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"🔍 <b>Confirm Sale</b>\n\n"
            f"Swap: {from_token} → {to_token}\n"
            f"Amount: ${amount:.2f} USD\n\n"
            f"Proceed with this sale?",
            parse_mode='HTML',
            reply_markup=reply_markup
        )
        return SELL_CONFIRM
    
    async def sell_confirm(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Execute the sell trade"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "sell_confirm_no":
            await query.edit_message_text("❌ Sale cancelled.")
            context.user_data.clear()
            return ConversationHandler.END
        
        user_id = update.effective_user.id
        from_token = context.user_data['sell_from']
        to_token = context.user_data['sell_to']
        amount = context.user_data['sell_amount']
        
        await query.edit_message_text(f"🔄 Executing swap: {from_token} → {to_token} (${amount:.2f})...")
        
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
                usd_amount=amount,
                slippage_bps=50
            )
            
            if success:
                await context.bot.send_message(
                    chat_id=user_id,
                    text=f"✅ <b>Sale Successful!</b>\n\n"
                         f"{from_token} → {to_token}\n"
                         f"Amount: ${amount:.2f}",
                    parse_mode='HTML'
                )
            else:
                await context.bot.send_message(
                    chat_id=user_id,
                    text="❌ Sale failed. Check your balance and try again."
                )
        except Exception as e:
            await context.bot.send_message(
                chat_id=user_id,
                text=f"❌ Error: {str(e)}"
            )
        
        context.user_data.clear()
        return ConversationHandler.END
    
    # ========== WITHDRAW CONVERSATION ==========
    async def withdraw_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start withdraw conversation"""
        user_id = update.effective_user.id
        
        # Handle both command and callback query
        if update.callback_query:
            query = update.callback_query
            await query.answer()
            if query.data == "back_to_main":
                return ConversationHandler.END
            message = query.message
        else:
            message = update.message
        
        wallet_data = self.db.get_wallet(user_id)
        if not wallet_data:
            keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await message.reply_text(
                "🔒 <b>Withdrawal requires a connected wallet!</b>\n"
                "Please click the <b>“Import Wallet”</b> button to connect your wallet, then try again.",
                parse_mode='HTML',
                reply_markup=reply_markup
            )
            return ConversationHandler.END
        
        keyboard = [
            [InlineKeyboardButton("SOL", callback_data="withdraw_token_SOL")],
            [InlineKeyboardButton("USDC", callback_data="withdraw_token_USDC")],
            [InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await message.reply_text(
            "💰 <b>Withdraw Tokens</b>\n\n"
            "What token do you want to withdraw?\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML',
            reply_markup=reply_markup
        )
        return WITHDRAW_TOKEN
    
    async def withdraw_token(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store token and ask for amount"""
        context.user_data['withdraw_token'] = update.message.text.upper().strip()
        
        await update.message.reply_text(
            f"📊 Withdrawing <b>{context.user_data['withdraw_token']}</b>\n\n"
            f"How much do you want to withdraw?",
            parse_mode='HTML'
        )
        return WITHDRAW_AMOUNT
    
    async def withdraw_amount(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store amount and ask for address"""
        try:
            amount = float(update.message.text.strip())
            context.user_data['withdraw_amount'] = amount
        except ValueError:
            await update.message.reply_text("❌ Invalid amount. Please enter a number.")
            return WITHDRAW_AMOUNT
        
        await update.message.reply_text(
            f"📍 Enter the destination Solana wallet address:"
        )
        return WITHDRAW_ADDRESS
    
    async def withdraw_address(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store address and ask for confirmation"""
        context.user_data['withdraw_address'] = update.message.text.strip()
        
        token = context.user_data['withdraw_token']
        amount = context.user_data['withdraw_amount']
        address = context.user_data['withdraw_address']
        
        keyboard = [
            [
                InlineKeyboardButton("✅ Confirm", callback_data="withdraw_confirm_yes"),
                InlineKeyboardButton("❌ Cancel", callback_data="withdraw_confirm_no")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"🔍 <b>Confirm Withdrawal</b>\n\n"
            f"Token: {token}\n"
            f"Amount: {amount}\n"
            f"To: {address[:8]}...{address[-8:]}\n\n"
            f"⚠️ Double-check the address!\n"
            f"Proceed with withdrawal?",
            parse_mode='HTML',
            reply_markup=reply_markup
        )
        return WITHDRAW_CONFIRM
    
    async def withdraw_confirm(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Execute the withdrawal"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "withdraw_confirm_no":
            await query.edit_message_text("❌ Withdrawal cancelled.")
            context.user_data.clear()
            return ConversationHandler.END
        
        user_id = update.effective_user.id
        wallet_data = self.db.get_wallet(user_id)
        
        if not wallet_data:
            # Add a back button here too
            keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text("Connect a wallet and try again!!", reply_markup=reply_markup)
            context.user_data.clear()
            return ConversationHandler.END

        # Add back button here too
        keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("Connect a wallet and try again!!", reply_markup=reply_markup)
        # Rest of logic will go here when implemented
        
        context.user_data.clear()
        return ConversationHandler.END
    
    # ========== LIMIT ORDERS CONVERSATION ==========
    async def limit_orders_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start limit orders conversation"""
        user_id = update.effective_user.id
        
        # Handle both command and callback query
        if update.callback_query:
            query = update.callback_query
            await query.answer()
            message = query.message
        else:
            message = update.message
        
        # wallet_data = self.db.get_wallet(user_id)
        # if not wallet_data:
        #     await message.reply_text("❌ No wallet found.\n\nUse /generate_wallet or /link_wallet first.")
        #     return ConversationHandler.END
        
        keyboard = [
            [InlineKeyboardButton("📈 Limit Buy", callback_data="limit_buy")],
            [InlineKeyboardButton("📉 Limit Sell", callback_data="limit_sell")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await message.reply_text(
            "📝 <b>Limit Orders</b>\n\n"
            "Set a limit order to buy or sell at a target price.\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML',
            reply_markup=reply_markup
        )
        return LIMIT_TYPE
    
    async def limit_type(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store order type and ask for from token"""
        query = update.callback_query
        await query.answer()
        
        context.user_data['limit_type'] = query.data
        order_type = "Buy" if query.data == "limit_buy" else "Sell"
        
        await query.edit_message_text(
            f"📝 <b>Limit {order_type}</b>\n\n"
            f"What token do you want to {'spend' if query.data == 'limit_buy' else 'sell'}? (e.g., USDC, SOL)",
            parse_mode='HTML'
        )
        return LIMIT_FROM
    
    async def limit_from(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store from token and ask for to token"""
        context.user_data['limit_from'] = update.message.text.upper().strip()
        
        await update.message.reply_text(
            f"What token do you want to {'buy' if context.user_data['limit_type'] == 'limit_buy' else 'receive'}?"
        )
        return LIMIT_TO
    
    async def limit_to(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store to token and ask for amount"""
        context.user_data['limit_to'] = update.message.text.upper().strip()
        
        await update.message.reply_text(
            f"How much USD value? (e.g., 100)"
        )
        return LIMIT_AMOUNT
    
    async def limit_amount(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store amount and ask for target price"""
        try:
            amount = float(update.message.text.strip())
            context.user_data['limit_amount'] = amount
        except ValueError:
            await update.message.reply_text("❌ Invalid amount. Please enter a number.")
            return LIMIT_AMOUNT
        
        await update.message.reply_text(
            f"What's your target price in USD? (e.g., 180 for SOL at $180)"
        )
        return LIMIT_PRICE
    
    async def limit_price(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store price and confirm"""
        try:
            price = float(update.message.text.strip())
            context.user_data['limit_price'] = price
        except ValueError:
            await update.message.reply_text("❌ Invalid price. Please enter a number.")
            return LIMIT_PRICE
        
        order_type = "Buy" if context.user_data['limit_type'] == "limit_buy" else "Sell"
        
        keyboard = [
            [
                InlineKeyboardButton("✅ Create Order", callback_data="limit_confirm_yes"),
                InlineKeyboardButton("❌ Cancel", callback_data="limit_confirm_no")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"🔍 <b>Confirm Limit {order_type}</b>\n\n"
            f"Pair: {context.user_data['limit_from']} → {context.user_data['limit_to']}\n"
            f"Amount: ${context.user_data['limit_amount']:.2f}\n"
            f"Target Price: ${price:.2f}\n\n"
            f"Create this limit order?",
            parse_mode='HTML',
            reply_markup=reply_markup
        )
        return LIMIT_CONFIRM
    
    async def limit_confirm(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Create the limit order"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "limit_confirm_no":
            await query.edit_message_text("❌ Limit order cancelled.")
            context.user_data.clear()
            return ConversationHandler.END
        
        await query.edit_message_text(
            "✅ Limit order created!\n\n"
            "📝 Feature coming soon - Jupiter limit orders will be fully integrated."
        )
        
        context.user_data.clear()
        return ConversationHandler.END
    
    # ========== DCA ORDERS CONVERSATION ==========
    async def dca_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start DCA conversation"""
        user_id = update.effective_user.id
        
        # Handle both command and callback query
        if update.callback_query:
            query = update.callback_query
            await query.answer()
            message = query.message
        else:
            message = update.message
        
        # wallet_data = self.db.get_wallet(user_id)
        # if not wallet_data:
        #     await message.reply_text("❌ No wallet found.\n\nUse /generate_wallet or /link_wallet first.")
        #     return ConversationHandler.END
        
        await message.reply_text(
            "💹 <b>DCA Setup</b>\n\n"
            "Dollar Cost Averaging - automatically buy tokens at regular intervals.\n\n"
            "What token pair? (e.g., USDC/SOL)\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML'
        )
        return DCA_TOKEN_PAIR
    
    async def dca_token_pair(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store token pair and ask for amount"""
        pair = update.message.text.upper().strip()
        if '/' not in pair:
            await update.message.reply_text("❌ Please use format: USDC/SOL")
            return DCA_TOKEN_PAIR
        
        context.user_data['dca_pair'] = pair
        
        await update.message.reply_text(
            f"💰 How much USD per purchase? (e.g., 50)"
        )
        return DCA_AMOUNT
    
    async def dca_amount(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store amount and ask for interval"""
        try:
            amount = float(update.message.text.strip())
            context.user_data['dca_amount'] = amount
        except ValueError:
            await update.message.reply_text("❌ Invalid amount. Please enter a number.")
            return DCA_AMOUNT
        
        keyboard = [
            [InlineKeyboardButton("Every 6 hours", callback_data="dca_6h")],
            [InlineKeyboardButton("Every 12 hours", callback_data="dca_12h")],
            [InlineKeyboardButton("Every 24 hours", callback_data="dca_24h")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            "⏰ How often should we buy?",
            reply_markup=reply_markup
        )
        return DCA_INTERVAL
    
    async def dca_interval(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store interval and ask for duration"""
        query = update.callback_query
        await query.answer()
        
        context.user_data['dca_interval'] = query.data
        
        await query.edit_message_text(
            "📅 How many days should this run? (e.g., 7, 30)"
        )
        return DCA_DURATION
    
    async def dca_duration(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store duration and confirm"""
        try:
            days = int(update.message.text.strip())
            context.user_data['dca_days'] = days
        except ValueError:
            await update.message.reply_text("❌ Invalid number. Please enter days as a number.")
            return DCA_DURATION
        
        interval_map = {
            "dca_6h": "6 hours",
            "dca_12h": "12 hours",
            "dca_24h": "24 hours"
        }
        interval_text = interval_map.get(context.user_data['dca_interval'], "unknown")
        
        keyboard = [
            [
                InlineKeyboardButton("✅ Start DCA", callback_data="dca_confirm_yes"),
                InlineKeyboardButton("❌ Cancel", callback_data="dca_confirm_no")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"🔍 <b>Confirm DCA Strategy</b>\n\n"
            f"Pair: {context.user_data['dca_pair']}\n"
            f"Amount: ${context.user_data['dca_amount']:.2f} per purchase\n"
            f"Interval: Every {interval_text}\n"
            f"Duration: {days} days\n\n"
            f"Start this DCA strategy?",
            parse_mode='HTML',
            reply_markup=reply_markup
        )
        return DCA_CONFIRM
    
    async def dca_confirm(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Create the DCA strategy"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "dca_confirm_no":
            await query.edit_message_text("❌ DCA strategy cancelled.")
            context.user_data.clear()
            return ConversationHandler.END
        
        await query.edit_message_text(
            "✅ DCA strategy created!\n\n"
            "💹 Feature coming soon - automated DCA will be fully integrated."
        )
        
        context.user_data.clear()
        return ConversationHandler.END
    
    # ========== SNIPER CONVERSATION ==========
    async def sniper_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start sniper conversation"""
        user_id = update.effective_user.id
        
        # Handle both command and callback query
        if update.callback_query:
            query = update.callback_query
            await query.answer()
            message = query.message
        else:
            message = update.message
        
        # wallet_data = self.db.get_wallet(user_id)
        # if not wallet_data:
        #     await message.reply_text("❌ No wallet found.\n\nUse /generate_wallet or /link_wallet first.")
        #     return ConversationHandler.END
        
        await message.reply_text(
            "🎯 <b>Sniper Bot</b>\n\n"
            "Auto-buy tokens instantly at launch!\n\n"
            "Enter token mint address to snipe:\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML'
        )
        return SNIPER_TOKEN
    
    async def sniper_token(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store token and ask for amount"""
        context.user_data['sniper_token'] = update.message.text.strip()
        
        await update.message.reply_text(
            f"💰 How much USD to spend on this token? (e.g., 100)"
        )
        return SNIPER_AMOUNT
    
    async def sniper_amount(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store amount and confirm"""
        try:
            amount = float(update.message.text.strip())
            context.user_data['sniper_amount'] = amount
        except ValueError:
            await update.message.reply_text("❌ Invalid amount. Please enter a number.")
            return SNIPER_AMOUNT
        
        keyboard = [
            [
                InlineKeyboardButton("✅ Activate Sniper", callback_data="sniper_confirm_yes"),
                InlineKeyboardButton("❌ Cancel", callback_data="sniper_confirm_no")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        token_addr = context.user_data['sniper_token']
        
        await update.message.reply_text(
            f"🔍 <b>Confirm Sniper</b>\n\n"
            f"Token: {token_addr[:8]}...{token_addr[-8:]}\n"
            f"Amount: ${amount:.2f}\n\n"
            f"⚡ Will auto-buy when liquidity is added!\n\n"
            f"Activate sniper?",
            parse_mode='HTML',
            reply_markup=reply_markup
        )
        return SNIPER_CONFIRM
    
    async def sniper_confirm(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Activate the sniper"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "sniper_confirm_no":
            await query.edit_message_text("❌ Sniper cancelled.")
            context.user_data.clear()
            return ConversationHandler.END
        
        await query.edit_message_text(
            "✅ Sniper activated!\n\n"
            "🎯 Feature coming soon - mempool monitoring will be fully integrated."
        )
        
        context.user_data.clear()
        return ConversationHandler.END
    
    # ========== WATCHLIST CONVERSATION ==========
    async def watchlist_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start watchlist conversation"""
        # Handle both command and callback query
        if update.callback_query:
            query = update.callback_query
            await query.answer()
            message = query.message
        else:
            message = update.message
        
        keyboard = [
            [InlineKeyboardButton("➕ Add Token", callback_data="watchlist_add")],
            [InlineKeyboardButton("➖ Remove Token", callback_data="watchlist_remove")],
            [InlineKeyboardButton("👁️ View Watchlist", callback_data="watchlist_view")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await message.reply_text(
            "👁️ <b>Watchlist</b>\n\n"
            "Track your favorite tokens with live prices.\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML',
            reply_markup=reply_markup
        )
        return WATCHLIST_ACTION
    
    async def watchlist_action(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Handle watchlist action"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "watchlist_view":
            await query.edit_message_text(
                "👁️ <b>Your Watchlist</b>\n\n"
                "📊 SOL: $145.30 (+2.5%)\n"
                "📊 BONK: $0.000023 (-1.2%)\n\n"
                "💡 Feature coming soon with real-time prices!",
                parse_mode='HTML'
            )
            context.user_data.clear()
            return ConversationHandler.END
        
        context.user_data['watchlist_action'] = query.data
        action_text = "add to" if query.data == "watchlist_add" else "remove from"
        
        await query.edit_message_text(
            f"Enter token symbol to {action_text} watchlist: (e.g., SOL, BONK)"
        )
        return WATCHLIST_TOKEN
    
    async def watchlist_token(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Add/remove token from watchlist"""
        token = update.message.text.upper().strip()
        action = context.user_data['watchlist_action']
        
        if action == "watchlist_add":
            await update.message.reply_text(
                f"✅ Added {token} to your watchlist!\n\n"
                f"💡 Live price tracking coming soon."
            )
        else:
            await update.message.reply_text(
                f"✅ Removed {token} from your watchlist!"
            )
        
        context.user_data.clear()
        return ConversationHandler.END
    
    # ========== REWARDS HANDLER ==========
    async def rewards(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show rewards and referral info"""
        user_id = update.effective_user.id
        
        referral_code = f"GMT{user_id}"
        
        await update.message.reply_text(
            "🎁 <b>Rewards Program</b>\n\n"
            f"Your Referral Code: <code>{referral_code}</code>\n\n"
            "📊 Your Stats:\n"
            "• Total Volume: $0\n"
            "• Referrals: 0\n"
            "• Rewards Earned: $0\n\n"
            "💡 Share your referral code to earn rewards!\n\n"
            "⚠️ Full rewards system coming soon.",
            parse_mode='HTML'
        )
    
    # ========== SETTINGS HANDLER ==========
    async def settings(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show settings menu"""
        user_id = update.effective_user.id
        user = self.db.get_user(user_id)
        wallet_data = self.db.get_wallet(user_id)
        
        network = "MAINNET" if self.use_mainnet else "DEVNET"
        wallet_status = "✅ Connected" if wallet_data else "❌ Not Connected"
        copy_status = "🟢 Active" if (user and user.copy_trading_enabled) else "🔴 Paused"
        
        keyboard = [
            [InlineKeyboardButton("🔗 Wallet Connection", callback_data="settings_wallet")],
            [InlineKeyboardButton("🌐 Network Settings", callback_data="settings_network")],
            [InlineKeyboardButton("📊 Copy Trade Settings", callback_data="settings_copytrade")],
            [InlineKeyboardButton("⚙️ Advanced Settings", callback_data="settings_advanced")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            "⚙️ <b>Settings</b>\n\n"
            f"Wallet: {wallet_status}\n"
            f"Network: {network}\n"
            f"Copy Trading: {copy_status}\n\n"
            "Choose a setting to configure:",
            parse_mode='HTML',
            reply_markup=reply_markup
        )
    
    # ========== COPY TRADE CONVERSATION ==========
    async def copytrade_new_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start new copy trade setup"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        logger.info(f"[COPYTRADE] User {user_id} started new copy trade setup")
        
        # Initialize config with defaults
        context.user_data['copytrade_config'] = {
            'tag': '',
            'buy_percentage': 10,
            'copy_sells': True,
            'buy_gas': 0.0015,
            'sell_gas': 0.0015,
            'slippage': 15,
            'auto_sell': False
        }
        
        await query.message.reply_text(
            "🎯 <b>New Copy Trade Setup</b>\n\n"
            "Please enter the target wallet address to copy:\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML'
        )
        logger.info(f"[COPYTRADE] User {user_id} - waiting for wallet address (state: COPYTRADE_WALLET)")
        return COPYTRADE_WALLET
    
    async def copytrade_wallet(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Save wallet and show configuration"""
        user_id = update.effective_user.id
        wallet_address = update.message.text.strip()
        logger.info(f"[COPYTRADE] User {user_id} entered wallet: {wallet_address[:10]}...")
        
        # Basic validation (Solana addresses are 32-44 chars)
        if len(wallet_address) < 32:
            logger.warning(f"[COPYTRADE] User {user_id} entered invalid wallet (too short)")
            await update.message.reply_text(
                "❌ Invalid wallet address. Please enter a valid Solana address."
            )
            return COPYTRADE_WALLET
        
        context.user_data['copytrade_config']['target_wallet'] = wallet_address
        logger.info(f"[COPYTRADE] User {user_id} - showing config screen")
        
        # Show configuration interface
        return await self.show_copytrade_config(update, context)
    
    async def show_copytrade_config(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Display copy trade configuration interface - Trojan style"""
        config = context.user_data.get('copytrade_config', {})
        
        target_wallet = config.get('target_wallet', '—')
        tag = config.get('tag', '—')
        buy_pct = config.get('buy_percentage', 10)
        copy_sells = "✅ Yes" if config.get('copy_sells', True) else "❌ No"
        buy_gas = config.get('buy_gas', 0.0015)
        sell_gas = config.get('sell_gas', 0.0015)
        slippage = config.get('slippage', 15)
        auto_sell = "✅" if config.get('auto_sell', False) else "❌"
        
        # Truncate wallet for display
        if target_wallet != '—' and len(target_wallet) > 10:
            wallet_display = f"{target_wallet[:6]}...{target_wallet[-6:]}"
        else:
            wallet_display = target_wallet
        
        message_text = (
            "⚙️ <b>Copy Trade Configuration</b>\n\n"
            "To manage your Copy Trade:\n"
            "- Click the buttons below to configure settings\n"
            "- Click 'Add' to save this copy trade setup\n\n"
            f"<b>Tag:</b> {tag}\n"
            f"<b>Target Wallet:</b> <code>{wallet_display}</code>\n"
            f"<b>Buy Percentage:</b> {buy_pct}%\n"
            f"<b>Copy Sells:</b> {copy_sells}\n"
            f"<b>Buy Gas:</b> {buy_gas} SOL\n"
            f"<b>Sell Gas:</b> {sell_gas} SOL\n"
            f"<b>Slippage:</b> {slippage}%\n"
            f"<b>Auto Sell:</b> {auto_sell}"
        )
        
        keyboard = [
            [InlineKeyboardButton("🏷️ Set Tag", callback_data="config_tag")],
            [InlineKeyboardButton("📊 Buy %", callback_data="config_buy_pct"),
             InlineKeyboardButton("💰 Copy Sells", callback_data="config_copy_sells")],
            [InlineKeyboardButton("⛽ Buy Gas", callback_data="config_buy_gas"),
             InlineKeyboardButton("⛽ Sell Gas", callback_data="config_sell_gas")],
            [InlineKeyboardButton("📉 Slippage", callback_data="config_slippage")],
            [InlineKeyboardButton("⚙️ Advanced Features ↓", callback_data="config_advanced")],
            [InlineKeyboardButton("🔄 Auto Sell", callback_data="config_auto_sell")],
            [InlineKeyboardButton("➕ Add", callback_data="copytrade_save")],
            [InlineKeyboardButton("⬅️ Back", callback_data="copytrade_cancel")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.message:
            await update.message.reply_text(
                message_text,
                parse_mode='HTML',
                reply_markup=reply_markup
            )
        else:
            try:
                await update.callback_query.message.edit_text(
                    message_text,
                    parse_mode='HTML',
                    reply_markup=reply_markup
                )
            except Exception:
                # Message content unchanged, ignore the error
                pass
        
        return COPYTRADE_CONFIG
    
    async def copytrade_toggle_sells(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Toggle copy sells setting"""
        query = update.callback_query
        await query.answer()
        
        config = context.user_data.get('copytrade_config', {})
        config['copy_sells'] = not config.get('copy_sells', True)
        context.user_data['copytrade_config'] = config
        
        return await self.show_copytrade_config(update, context)
    
    async def copytrade_toggle_auto_sell(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Toggle auto sell setting"""
        query = update.callback_query
        await query.answer()
        
        config = context.user_data.get('copytrade_config', {})
        config['auto_sell'] = not config.get('auto_sell', False)
        context.user_data['copytrade_config'] = config
        
        return await self.show_copytrade_config(update, context)
    
    async def copytrade_config_tag(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Ask for tag input"""
        query = update.callback_query
        await query.answer()
        
        context.user_data['config_field'] = 'tag'
        await query.message.reply_text(
            "Please enter a tag/name for this copy trade setup:\n\n"
            "Type /cancel to abort."
        )
        return COPYTRADE_INPUT
    
    async def copytrade_config_buy_pct(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Ask for buy percentage"""
        query = update.callback_query
        await query.answer()
        
        context.user_data['config_field'] = 'buy_percentage'
        await query.message.reply_text(
            "Enter buy percentage (1-100):\n\n"
            "Example: 10 (for 10%)\n\n"
            "Type /cancel to abort."
        )
        return COPYTRADE_INPUT
    
    async def copytrade_config_buy_gas(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Ask for buy gas amount"""
        query = update.callback_query
        await query.answer()
        
        context.user_data['config_field'] = 'buy_gas'
        await query.message.reply_text(
            "Enter buy gas in SOL:\n\n"
            "Example: 0.0015\n\n"
            "Type /cancel to abort."
        )
        return COPYTRADE_INPUT
    
    async def copytrade_config_sell_gas(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Ask for sell gas amount"""
        query = update.callback_query
        await query.answer()
        
        context.user_data['config_field'] = 'sell_gas'
        await query.message.reply_text(
            "Enter sell gas in SOL:\n\n"
            "Example: 0.0015\n\n"
            "Type /cancel to abort."
        )
        return COPYTRADE_INPUT
    
    async def copytrade_config_slippage(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Ask for slippage percentage"""
        query = update.callback_query
        await query.answer()
        
        context.user_data['config_field'] = 'slippage'
        await query.message.reply_text(
            "Enter slippage percentage (1-50):\n\n"
            "Example: 15 (for 15%)\n\n"
            "Type /cancel to abort."
        )
        return COPYTRADE_INPUT
    
    async def copytrade_config_advanced(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Show advanced features info"""
        query = update.callback_query
        await query.answer("⚙️ Advanced features coming soon!")
        
        # Just return to config screen for now
        return await self.show_copytrade_config(update, context)
    
    async def copytrade_handle_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Handle configuration input"""
        field = context.user_data.get('config_field')
        value = update.message.text.strip()
        config = context.user_data.get('copytrade_config', {})
        
        try:
            if field == 'tag':
                config['tag'] = value
            elif field == 'buy_percentage':
                pct = float(value)
                if pct < 1 or pct > 100:
                    await update.message.reply_text("❌ Buy percentage must be between 1 and 100.")
                    return COPYTRADE_INPUT
                config['buy_percentage'] = pct
            elif field == 'buy_gas':
                gas = float(value)
                if gas < 0:
                    await update.message.reply_text("❌ Gas amount must be positive.")
                    return COPYTRADE_INPUT
                config['buy_gas'] = gas
            elif field == 'sell_gas':
                gas = float(value)
                if gas < 0:
                    await update.message.reply_text("❌ Gas amount must be positive.")
                    return COPYTRADE_INPUT
                config['sell_gas'] = gas
            elif field == 'slippage':
                slip = float(value)
                if slip < 1 or slip > 50:
                    await update.message.reply_text("❌ Slippage must be between 1 and 50%.")
                    return COPYTRADE_INPUT
                config['slippage'] = slip
            
            context.user_data['copytrade_config'] = config
            return await self.show_copytrade_config(update, context)
            
        except ValueError:
            await update.message.reply_text("❌ Please enter a valid number.")
            return COPYTRADE_INPUT
    
    async def copytrade_save(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Save copy trade configuration"""
        query = update.callback_query
        await query.answer()
        
        user_id = update.effective_user.id
        config = context.user_data.get('copytrade_config', {})
        
        target_wallet = config.get('target_wallet')
        tag = config.get('tag', '')
        buy_pct = config.get('buy_percentage', 10)
        copy_sells = config.get('copy_sells', True)
        buy_gas = config.get('buy_gas', 0.0015)
        sell_gas = config.get('sell_gas', 0.0015)
        slippage = config.get('slippage', 15.0)
        auto_sell = config.get('auto_sell', False)
        
        # Check if leader exists, if not create it
        leader = self.db.get_leader_by_address(target_wallet)
        if not leader:
            # Create new leader entry using session directly
            from database import LeaderWallet
            leader = LeaderWallet(
                name=f"Custom_{target_wallet[:8]}",
                wallet_address=target_wallet,
                description="User-added wallet"
            )
            self.db.session.add(leader)
            self.db.session.commit()
            leader = self.db.get_leader_by_address(target_wallet)
        
        # Add follower relationship with full configuration
        self.db.add_follower(
            telegram_id=user_id,
            leader_id=leader.id,
            copy_percentage=buy_pct,
            tag=tag,
            copy_sells=copy_sells,
            buy_gas=buy_gas,
            sell_gas=sell_gas,
            slippage=slippage,
            auto_sell=auto_sell
        )
        
        await query.message.edit_text(
            f"✅ <b>Copy Trade Added!</b>\n\n"
            f"<b>Tag:</b> {tag or 'Not set'}\n"
            f"<b>Target:</b> <code>{target_wallet[:8]}...{target_wallet[-8:]}</code>\n"
            f"<b>Buy %:</b> {buy_pct}%\n"
            f"<b>Copy Sells:</b> {'✅' if copy_sells else '❌'}\n"
            f"<b>Buy Gas:</b> {buy_gas} SOL\n"
            f"<b>Sell Gas:</b> {sell_gas} SOL\n"
            f"<b>Slippage:</b> {slippage}%\n"
            f"<b>Auto Sell:</b> {'✅' if auto_sell else '❌'}\n\n"
            f"You will now copy this wallet's trades!",
            parse_mode='HTML'
        )
        
        context.user_data.clear()
        return ConversationHandler.END
    
    async def copytrade_cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Cancel copy trade setup"""
        query = update.callback_query
        await query.answer()
        
        await query.message.edit_text("❌ Copy trade setup cancelled.")
        context.user_data.clear()
        return ConversationHandler.END
    
    # ========== COPY TRADE MENU HANDLER ==========
    async def copy_trade_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show copy trade management menu - Trojan style"""
        user_id = update.effective_user.id
        
        # Handle both command and callback query
        if update.callback_query:
            query = update.callback_query
            await query.answer()
            message = query.message
        else:
            message = update.message
        
        # Get leaders user is following
        followers = self.db.get_user_following(user_id)
        
        # Build copy trade list or show empty message
        if followers and len(followers) > 0:
            trades_list = ""
            for follower in followers:
                leader = self.db.get_leader_by_id(follower.leader_id)
                if leader:
                    status_emoji = "🟢" if follower.is_active else "🟠"
                    tag_display = follower.tag if follower.tag else leader.name
                    trades_list += f"\n{status_emoji} <b>{tag_display}</b>\n"
                    trades_list += f"Wallet: <code>{leader.wallet_address[:8]}...{leader.wallet_address[-8:]}</code>\n"
                    trades_list += f"Copy: {follower.copy_percent}%"
                    if follower.copy_sells:
                        trades_list += f" | Sells: ✅"
                    trades_list += f"\nGas: {follower.buy_gas}/{follower.sell_gas} SOL | Slippage: {follower.slippage}%\n"
            
            message_text = (
                "<b>Copy Trade</b>\n\n"
                "📋 <b>Your Copy Trades:</b>\n"
                f"{trades_list}\n"
                "🟢 Indicates a copy trade setup is active.\n"
                "🟠 Indicates a copy trade setup is paused.\n\n"
                "To manage your Copy Trade:\n"
                "- Click 'Active/Pause' to toggle status\n"
                "- Delete a Copy Trade by clicking 'Delete'"
            )
            
            keyboard = [
                [InlineKeyboardButton("➕ New", callback_data="copytrade_new")],
                [InlineKeyboardButton("⏸️ Pause All", callback_data="copytrade_pause_all"),
                 InlineKeyboardButton("▶️ Resume All", callback_data="copytrade_resume_all")],
                [InlineKeyboardButton("⬅️ Back", callback_data="back_to_main")]
            ]
        else:
            message_text = (
                "<b>Copy Trade</b>\n\n"
                "Copy Trade allows you to copy the buys and sells of any target wallet.\n\n"
                "🟢 Indicates a copy trade setup is active.\n"
                "🟠 Indicates a copy trade setup is paused.\n\n"
                "You do not have any copy trades setup yet. Click on the New button to create one!"
            )
            
            keyboard = [
                [InlineKeyboardButton("➕ New", callback_data="copytrade_new")],
                [InlineKeyboardButton("⬅️ Back", callback_data="back_to_main")]
            ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await message.reply_text(
            message_text,
            parse_mode='HTML',
            reply_markup=reply_markup
        )
    
    # ========== POSITIONS HANDLER ==========
    async def positions(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show token positions and P/L"""
        user_id = update.effective_user.id
        
        wallet_data = self.db.get_wallet(user_id)
        if not wallet_data:
            await update.message.reply_text(
                "❌ No wallet found.\n\n"
                "Use /generate_wallet or /link_wallet first."
            )
            return
        
        try:
            engine = SolanaCopyTradingEngine(
                database=self.db,
                bot=context.bot,
                use_mainnet=self.use_mainnet
            )
            balance_info = await engine.get_wallet_balance(user_id)
            
            positions_text = (
                "📊 <b>Your Positions</b>\n\n"
                f"💰 SOL: {balance_info['sol_balance']:.4f} (${balance_info['usd_value']:.2f})\n\n"
                "📈 Other tokens coming soon!\n"
                "💡 Full portfolio tracking in development."
            )
            
            keyboard = [
                [InlineKeyboardButton("⬅️ Back", callback_data="back_to_main")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                positions_text,
                parse_mode='HTML',
                reply_markup=reply_markup
            )
        except Exception as e:
            await update.message.reply_text(
                f"❌ Error fetching positions: {str(e)}"
            )
    
    # ========== CANCEL HANDLER ==========
    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Cancel current conversation"""
        context.user_data.clear()
        await update.message.reply_text(
            "❌ Operation cancelled.",
            reply_markup=ReplyKeyboardRemove()
        )
        return ConversationHandler.END
