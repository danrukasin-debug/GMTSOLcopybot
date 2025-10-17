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
            message = query.message
        else:
            message = update.message
        
        wallet_data = self.db.get_wallet(user_id)
        if not wallet_data:
            await message.reply_text(
                "❌ No wallet found.\n\n"
                "Use /generate_wallet or /link_wallet first to create your wallet."
            )
            return ConversationHandler.END
        
        await message.reply_text(
            "🟢 <b>Buy Tokens</b>\n\n"
            "What token do you want to spend? (e.g., USDC, SOL)\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML'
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
            message = query.message
        else:
            message = update.message
        
        wallet_data = self.db.get_wallet(user_id)
        if not wallet_data:
            await message.reply_text(
                "❌ No wallet found.\n\n"
                "Use /generate_wallet or /link_wallet first to create your wallet."
            )
            return ConversationHandler.END
        
        await message.reply_text(
            "🔴 <b>Sell Tokens</b>\n\n"
            "What token do you want to sell? (e.g., SOL, BONK)\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML'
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
            message = query.message
        else:
            message = update.message
        
        wallet_data = self.db.get_wallet(user_id)
        if not wallet_data:
            await message.reply_text(
                "❌ No wallet found.\n\n"
                "Use /generate_wallet or /link_wallet first."
            )
            return ConversationHandler.END
        
        await message.reply_text(
            "💰 <b>Withdraw Tokens</b>\n\n"
            "What token do you want to withdraw? (e.g., SOL, USDC)\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML'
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
        
        await query.edit_message_text(
            "🔄 Withdrawal feature coming soon!\n\n"
            "For now, you can use your private key with any Solana wallet app to withdraw."
        )
        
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
        
        wallet_data = self.db.get_wallet(user_id)
        if not wallet_data:
            await message.reply_text("❌ No wallet found.\n\nUse /generate_wallet or /link_wallet first.")
            return ConversationHandler.END
        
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
        
        wallet_data = self.db.get_wallet(user_id)
        if not wallet_data:
            await message.reply_text("❌ No wallet found.\n\nUse /generate_wallet or /link_wallet first.")
            return ConversationHandler.END
        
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
        
        wallet_data = self.db.get_wallet(user_id)
        if not wallet_data:
            await message.reply_text("❌ No wallet found.\n\nUse /generate_wallet or /link_wallet first.")
            return ConversationHandler.END
        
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
    
    # ========== COPY TRADE MENU HANDLER ==========
    async def copy_trade_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show copy trade management menu"""
        user_id = update.effective_user.id
        
        # Get leaders user is following
        followers = self.db.get_user_followers(user_id)
        
        keyboard = [
            [InlineKeyboardButton("➕ Follow New Leader", callback_data="copytrade_add")],
            [InlineKeyboardButton("➖ Unfollow Leader", callback_data="copytrade_remove")],
            [InlineKeyboardButton("👥 My Leaders", callback_data="copytrade_view")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        following_count = len(followers) if followers else 0
        
        await update.message.reply_text(
            "🔄 <b>Copy Trade Manager</b>\n\n"
            f"Following: {following_count} leaders\n\n"
            "Choose an action:",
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
                [InlineKeyboardButton("🔄 Refresh", callback_data="refresh")]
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
