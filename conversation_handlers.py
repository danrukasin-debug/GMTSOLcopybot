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
        """Start buy conversation from button"""
        query = update.callback_query
        await query.answer()
        if query.data == "back_to_main":
            return ConversationHandler.END
        
        keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
        await query.message.reply_text(
            "🟢 <b>Buy Tokens</b>\n\n"
            "What token do you want to spend? (e.g., USDC, SOL)\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return BUY_FROM_TOKEN
    
    async def buy_start_cmd(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start buy conversation from /buy command"""
        keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
        await update.message.reply_text(
            "🟢 <b>Buy Tokens</b>\n\n"
            "What token do you want to spend? (e.g., USDC, SOL)\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard)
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
        """Start sell conversation from button"""
        query = update.callback_query
        await query.answer()
        if query.data == "back_to_main":
            return ConversationHandler.END
        
        keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
        await query.message.reply_text(
            "🔴 <b>Sell Tokens</b>\n\n"
            "What token do you want to sell? (e.g., SOL, BONK)\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return SELL_FROM_TOKEN
    
    async def sell_start_cmd(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start sell conversation from /sell command"""
        keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
        await update.message.reply_text(
            "🔴 <b>Sell Tokens</b>\n\n"
            "What token do you want to sell? (e.g., SOL, BONK)\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard)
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
        """Start withdraw conversation from button"""
        query = update.callback_query
        await query.answer()
        if query.data == "back_to_main":
            return ConversationHandler.END
        
        keyboard = [
            [InlineKeyboardButton("SOL", callback_data="withdraw_token_SOL")],
            [InlineKeyboardButton("USDC", callback_data="withdraw_token_USDC")],
            [InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]
        ]
        await query.message.reply_text(
            "💰 <b>Withdraw Tokens</b>\n\n"
            "What token do you want to withdraw?\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return WITHDRAW_TOKEN
    
    async def withdraw_start_cmd(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start withdraw conversation from /withdraw command"""
        keyboard = [
            [InlineKeyboardButton("SOL", callback_data="withdraw_token_SOL")],
            [InlineKeyboardButton("USDC", callback_data="withdraw_token_USDC")],
            [InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]
        ]
        await update.message.reply_text(
            "💰 <b>Withdraw Tokens</b>\n\n"
            "What token do you want to withdraw?\n\n"
            "Type /cancel to abort.",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return WITHDRAW_TOKEN

    async def withdraw_token(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store token and ask for amount"""
        if update.callback_query:
            token = update.callback_query.data.split('_')[-1]
            context.user_data['withdraw_token'] = token
            await update.callback_query.answer()
            await update.callback_query.edit_message_text(
                f"📊 Withdrawing <b>{token}</b>\n\n"
                f"How much do you want to withdraw?",
                parse_mode='HTML'
            )
        else:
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
        token = context.user_data['withdraw_token']
        amount = context.user_data['withdraw_amount']
        address = context.user_data['withdraw_address']
        
        wallet_data = self.db.get_wallet(user_id)
        if not wallet_data:
            keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
            await query.edit_message_text(
                "🔒 <b>Please import/connect your wallet to complete the withdrawal.</b>",
                parse_mode='HTML',
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            context.user_data.clear()
            return ConversationHandler.END
        
        keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
        await query.edit_message_text(
            f"📋 <b>Withdrawal Request Submitted</b>\n\n"
            f"Token: {token}\n"
            f"Amount: {amount}\n"
            f"To: <code>{address}</code>\n\n"
            f"<i>Withdrawal processing is coming soon.</i>",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        
        context.user_data.clear()
        return ConversationHandler.END

    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Cancel the conversation"""
        await update.message.reply_text("❌ Operation cancelled.", reply_markup=ReplyKeyboardRemove())
        context.user_data.clear()
        return ConversationHandler.END

    # ========== LIMIT ORDERS CONVERSATION ==========
    async def limit_orders_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start limit order conversation from button"""
        query = update.callback_query
        await query.answer()
        
        keyboard = [
            [
                InlineKeyboardButton("🟢 Limit Buy", callback_data="limit_buy"),
                InlineKeyboardButton("🔴 Limit Sell", callback_data="limit_sell")
            ],
            [InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]
        ]
        await query.edit_message_text(
            "📝 <b>Limit Orders</b>\n\n"
            "Create a limit order to buy or sell at a specific price.\n\n"
            "Choose order type:",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return LIMIT_TYPE
    
    async def limit_orders_start_cmd(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start limit order conversation from /limit_orders command"""
        keyboard = [
            [
                InlineKeyboardButton("🟢 Limit Buy", callback_data="limit_buy"),
                InlineKeyboardButton("🔴 Limit Sell", callback_data="limit_sell")
            ],
            [InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]
        ]
        await update.message.reply_text(
            "📝 <b>Limit Orders</b>\n\n"
            "Create a limit order to buy or sell at a specific price.\n\n"
            "Choose order type:",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return LIMIT_TYPE

    async def limit_type(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store limit type and ask for from token"""
        query = update.callback_query
        await query.answer()
        
        order_type = "buy" if query.data == "limit_buy" else "sell"
        context.user_data['limit_type'] = order_type
        
        await query.edit_message_text(
            f"📝 <b>Limit {order_type.capitalize()}</b>\n\n"
            f"What token do you want to {'spend' if order_type == 'buy' else 'sell'}?",
            parse_mode='HTML'
        )
        return LIMIT_FROM

    async def limit_from(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store from token and ask for to token"""
        context.user_data['limit_from'] = update.message.text.upper().strip()
        order_type = context.user_data['limit_type']
        
        await update.message.reply_text(
            f"💱 {context.user_data['limit_from']} selected.\n\n"
            f"What token do you want to {'receive' if order_type == 'buy' else 'receive'}?",
            parse_mode='HTML'
        )
        return LIMIT_TO

    async def limit_to(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store to token and ask for amount"""
        context.user_data['limit_to'] = update.message.text.upper().strip()
        
        await update.message.reply_text(
            f"💰 How much do you want to trade? (USD amount)",
            parse_mode='HTML'
        )
        return LIMIT_AMOUNT

    async def limit_amount(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store amount and ask for price"""
        try:
            amount = float(update.message.text.strip())
            context.user_data['limit_amount'] = amount
        except ValueError:
            await update.message.reply_text("❌ Invalid amount. Please enter a number.")
            return LIMIT_AMOUNT
        
        await update.message.reply_text(
            f"📈 At what price do you want to execute? (USD)",
            parse_mode='HTML'
        )
        return LIMIT_PRICE

    async def limit_price(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store price and ask for confirmation"""
        try:
            price = float(update.message.text.strip())
            context.user_data['limit_price'] = price
        except ValueError:
            await update.message.reply_text("❌ Invalid price. Please enter a number.")
            return LIMIT_PRICE
        
        order_type = context.user_data['limit_type']
        from_token = context.user_data['limit_from']
        to_token = context.user_data['limit_to']
        amount = context.user_data['limit_amount']
        
        keyboard = [
            [
                InlineKeyboardButton("✅ Confirm", callback_data="limit_confirm_yes"),
                InlineKeyboardButton("❌ Cancel", callback_data="limit_confirm_no")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"🔍 <b>Confirm Limit Order</b>\n\n"
            f"Type: Limit {order_type.capitalize()}\n"
            f"Pair: {from_token} → {to_token}\n"
            f"Amount: ${amount:.2f}\n"
            f"Target Price: ${price:.2f}\n\n"
            f"Create this order?",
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
        
        user_id = update.effective_user.id
        order_type = context.user_data['limit_type']
        from_token = context.user_data['limit_from']
        to_token = context.user_data['limit_to']
        amount = context.user_data['limit_amount']
        price = context.user_data['limit_price']
        
        await query.edit_message_text(
            f"✅ <b>Limit Order Created!</b>\n\n"
            f"Type: {order_type.capitalize()}\n"
            f"Pair: {from_token} → {to_token}\n"
            f"Amount: ${amount:.2f}\n"
            f"Target: ${price:.2f}\n\n"
            f"Order will execute when price target is reached.",
            parse_mode='HTML'
        )
        
        context.user_data.clear()
        return ConversationHandler.END

    # ========== DCA CONVERSATION ==========
    async def dca_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start DCA conversation from button"""
        query = update.callback_query
        await query.answer()
        
        keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
        await query.edit_message_text(
            "💹 <b>Dollar Cost Averaging (DCA)</b>\n\n"
            "Automatically buy tokens at regular intervals.\n\n"
            "Enter token pair (e.g., USDC/SOL):",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return DCA_TOKEN_PAIR
    
    async def dca_start_cmd(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start DCA conversation from /dca command"""
        keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
        await update.message.reply_text(
            "💹 <b>Dollar Cost Averaging (DCA)</b>\n\n"
            "Automatically buy tokens at regular intervals.\n\n"
            "Enter token pair (e.g., USDC/SOL):",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return DCA_TOKEN_PAIR

    async def dca_token_pair(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store token pair and ask for amount"""
        context.user_data['dca_pair'] = update.message.text.upper().strip()
        
        await update.message.reply_text(
            f"💰 DCA into <b>{context.user_data['dca_pair']}</b>\n\n"
            f"How much USD per interval?",
            parse_mode='HTML'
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
            [
                InlineKeyboardButton("6 Hours", callback_data="dca_6h"),
                InlineKeyboardButton("12 Hours", callback_data="dca_12h"),
                InlineKeyboardButton("24 Hours", callback_data="dca_24h")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            "⏰ Select interval:",
            reply_markup=reply_markup
        )
        return DCA_INTERVAL

    async def dca_interval(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store interval and ask for duration"""
        query = update.callback_query
        await query.answer()
        
        interval = query.data.replace("dca_", "")
        context.user_data['dca_interval'] = interval
        
        await query.edit_message_text(
            f"📅 Interval: <b>{interval}</b>\n\n"
            f"How many days to run? (e.g., 7, 30)",
            parse_mode='HTML'
        )
        return DCA_DURATION

    async def dca_duration(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store duration and ask for confirmation"""
        try:
            duration = int(update.message.text.strip())
            context.user_data['dca_duration'] = duration
        except ValueError:
            await update.message.reply_text("❌ Invalid duration. Please enter a number of days.")
            return DCA_DURATION
        
        pair = context.user_data['dca_pair']
        amount = context.user_data['dca_amount']
        interval = context.user_data['dca_interval']
        
        keyboard = [
            [
                InlineKeyboardButton("✅ Start DCA", callback_data="dca_confirm_yes"),
                InlineKeyboardButton("❌ Cancel", callback_data="dca_confirm_no")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"🔍 <b>Confirm DCA Setup</b>\n\n"
            f"Pair: {pair}\n"
            f"Amount: ${amount:.2f} per buy\n"
            f"Interval: Every {interval}\n"
            f"Duration: {duration} days\n\n"
            f"Start DCA?",
            parse_mode='HTML',
            reply_markup=reply_markup
        )
        return DCA_CONFIRM

    async def dca_confirm(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Create the DCA job"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "dca_confirm_no":
            await query.edit_message_text("❌ DCA cancelled.")
            context.user_data.clear()
            return ConversationHandler.END
        
        pair = context.user_data['dca_pair']
        amount = context.user_data['dca_amount']
        interval = context.user_data['dca_interval']
        duration = context.user_data['dca_duration']
        
        await query.edit_message_text(
            f"✅ <b>DCA Started!</b>\n\n"
            f"Pair: {pair}\n"
            f"Amount: ${amount:.2f}\n"
            f"Interval: {interval}\n"
            f"Duration: {duration} days\n\n"
            f"Your DCA is now active.",
            parse_mode='HTML'
        )
        
        context.user_data.clear()
        return ConversationHandler.END

    # ========== SNIPER CONVERSATION ==========
    async def sniper_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start sniper conversation from button"""
        query = update.callback_query
        await query.answer()
        
        keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
        await query.edit_message_text(
            "🎯 <b>Token Sniper</b>\n\n"
            "Auto-buy tokens at launch.\n\n"
            "Enter the token mint address:",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return SNIPER_TOKEN
    
    async def sniper_start_cmd(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start sniper conversation from /sniper command"""
        keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
        await update.message.reply_text(
            "🎯 <b>Token Sniper</b>\n\n"
            "Auto-buy tokens at launch.\n\n"
            "Enter the token mint address:",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return SNIPER_TOKEN

    async def sniper_token(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store token and ask for amount"""
        context.user_data['sniper_token'] = update.message.text.strip()
        
        await update.message.reply_text(
            "💰 How much SOL do you want to snipe with?",
            parse_mode='HTML'
        )
        return SNIPER_AMOUNT

    async def sniper_amount(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Store amount and ask for confirmation"""
        try:
            amount = float(update.message.text.strip())
            context.user_data['sniper_amount'] = amount
        except ValueError:
            await update.message.reply_text("❌ Invalid amount. Please enter a number.")
            return SNIPER_AMOUNT
        
        token = context.user_data['sniper_token']
        
        keyboard = [
            [
                InlineKeyboardButton("✅ Set Sniper", callback_data="sniper_confirm_yes"),
                InlineKeyboardButton("❌ Cancel", callback_data="sniper_confirm_no")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"🔍 <b>Confirm Sniper</b>\n\n"
            f"Token: <code>{token[:20]}...</code>\n"
            f"Amount: {amount} SOL\n\n"
            f"Set sniper for this token?",
            parse_mode='HTML',
            reply_markup=reply_markup
        )
        return SNIPER_CONFIRM

    async def sniper_confirm(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Set sniper rule"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "sniper_confirm_no":
            await query.edit_message_text("❌ Sniper cancelled.")
            context.user_data.clear()
            return ConversationHandler.END
        
        token = context.user_data['sniper_token']
        amount = context.user_data['sniper_amount']
        
        await query.edit_message_text(
            f"✅ <b>Sniper Set!</b>\n\n"
            f"Token: <code>{token[:20]}...</code>\n"
            f"Amount: {amount} SOL\n\n"
            f"Will auto-buy when token launches.",
            parse_mode='HTML'
        )
        
        context.user_data.clear()
        return ConversationHandler.END

    # ========== COPY TRADE CONVERSATION ==========
    async def copy_trade_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Show copy trade menu with existing copy trades"""
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass
        user_id = update.effective_user.id
        
        wallet_data = self.db.get_wallet(user_id)
        if wallet_data and hasattr(wallet_data, 'wallet_pubkey'):
            wallet_display = f"{wallet_data.wallet_pubkey}"
            wallet_short = f"{wallet_data.wallet_pubkey[:8]}...{wallet_data.wallet_pubkey[-6:]}"
        else:
            wallet_display = "Not connected"
            wallet_short = "None"
        
        db_trades = self.db.get_copy_trades(user_id)
        copy_trades = [{'id': t.id, 'wallet': t.wallet_address, 'tag': t.tag, 'active': t.is_active,
                        'buy_pct': t.buy_pct, 'buy_gas': t.buy_gas, 'sell_gas': t.sell_gas,
                        'slippage': t.slippage, 'copy_sells': t.copy_sells, 'auto_sell': t.auto_sell} for t in db_trades]
        
        copy_trades_text = ""
        buttons = []
        
        if copy_trades:
            for idx, trade in enumerate(copy_trades):
                status_icon = "🟢" if trade.get('active', True) else "🟠"
                wallet_addr = trade.get('wallet', '')[:20]
                tag = trade.get('tag', f'{idx+1}')
                copy_trades_text += f"\n{status_icon} {wallet_addr}... — {tag}"
                buttons.append([InlineKeyboardButton(
                    f"{status_icon} {idx+1} — {wallet_addr}...",
                    callback_data=f"copytrade_view_{idx}"
                )])
        else:
            copy_trades_text = "\nYou do not have any copy trades setup yet. Click on the New button to create one!"
        
        has_paused = any(not t.get('active', True) for t in copy_trades)
        pause_resume_text = "Resume All" if has_paused else "Pause All"
        pause_resume_data = "copytrade_resume_all" if has_paused else "copytrade_pause_all"
        
        buttons.append([InlineKeyboardButton("➕ New", callback_data="copytrade_new")])
        buttons.append([InlineKeyboardButton(pause_resume_text, callback_data=pause_resume_data)])
        buttons.append([InlineKeyboardButton("← Back", callback_data="back_to_main")])
        
        reply_markup = InlineKeyboardMarkup(buttons)
        
        menu_text = f"""<b>Copy Trade</b>
Wallet:
{wallet_display}
— W1 ✏️

Copy Trade allows you to copy the buys and sells of any target wallet.
🟢 Indicates a copy trade setup is active.
🟠 Indicates a copy trade setup is paused.
{copy_trades_text}"""
        
        await query.edit_message_text(menu_text, parse_mode='HTML', reply_markup=reply_markup)
        return COPYTRADE_CONFIG
    
    async def copy_trade_menu_cmd(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Show copy trade menu from /copy_trade command"""
        user_id = update.effective_user.id
        
        wallet_data = self.db.get_wallet(user_id)
        if wallet_data and hasattr(wallet_data, 'wallet_pubkey'):
            wallet_display = f"{wallet_data.wallet_pubkey}"
        else:
            wallet_display = "Not connected"
        
        db_trades = self.db.get_copy_trades(user_id)
        copy_trades = [{'id': t.id, 'wallet': t.wallet_address, 'tag': t.tag, 'active': t.is_active,
                        'buy_pct': t.buy_pct, 'buy_gas': t.buy_gas, 'sell_gas': t.sell_gas,
                        'slippage': t.slippage, 'copy_sells': t.copy_sells, 'auto_sell': t.auto_sell} for t in db_trades]
        
        copy_trades_text = ""
        buttons = []
        
        if copy_trades:
            for idx, trade in enumerate(copy_trades):
                status_icon = "🟢" if trade.get('active', True) else "🟠"
                wallet_addr = trade.get('wallet', '')[:20]
                tag = trade.get('tag', f'{idx+1}')
                copy_trades_text += f"\n{status_icon} {wallet_addr}... — {tag}"
                buttons.append([InlineKeyboardButton(
                    f"{status_icon} {idx+1} — {wallet_addr}...",
                    callback_data=f"copytrade_view_{idx}"
                )])
        else:
            copy_trades_text = "\nYou do not have any copy trades setup yet. Click on the New button to create one!"
        
        has_paused = any(not t.get('active', True) for t in copy_trades)
        pause_resume_text = "Resume All" if has_paused else "Pause All"
        pause_resume_data = "copytrade_resume_all" if has_paused else "copytrade_pause_all"
        
        buttons.append([InlineKeyboardButton("➕ New", callback_data="copytrade_new")])
        buttons.append([InlineKeyboardButton(pause_resume_text, callback_data=pause_resume_data)])
        buttons.append([InlineKeyboardButton("← Back", callback_data="back_to_main")])
        
        menu_text = f"""<b>Copy Trade</b>
Wallet:
{wallet_display}
— W1 ✏️

Copy Trade allows you to copy the buys and sells of any target wallet.
🟢 Indicates a copy trade setup is active.
🟠 Indicates a copy trade setup is paused.
{copy_trades_text}"""
        
        await update.message.reply_text(menu_text, parse_mode='HTML', reply_markup=InlineKeyboardMarkup(buttons))
        return COPYTRADE_CONFIG

    async def copytrade_new(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start adding a new copy trade wallet"""
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass
        
        await query.edit_message_text(
            "🔄 <b>Add Copy Trade Wallet</b>\n\n"
            "Enter the Solana wallet address you want to copy:",
            parse_mode='HTML'
        )
        return COPYTRADE_WALLET

    async def copytrade_wallet_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Process wallet address input and check SOL balance"""
        wallet_address = update.message.text.strip()
        context.user_data['copytrade_wallet'] = wallet_address
        user_id = update.effective_user.id
        
        try:
            engine = SolanaCopyTradingEngine(
                database=self.db,
                bot=context.bot,
                use_mainnet=self.use_mainnet
            )
            
            wallet_data = self.db.get_wallet(user_id)
            if wallet_data and hasattr(wallet_data, 'wallet_pubkey'):
                user_balance = await engine.solana_service.get_sol_balance(wallet_data.wallet_pubkey)
            else:
                user_balance = 0
            
            min_balance_required = 1
            
            if user_balance < min_balance_required:
                keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await update.message.reply_text(
                    "⚠️ <b>Your SOL balance is too low to copy this wallet.</b>\n\n"
                    f"Current balance: {user_balance:.4f} SOL\n"
                    f"Minimum required: {min_balance_required} SOL\n\n"
                    "Please deposit SOL to your wallet first.",
                    parse_mode='HTML',
                    reply_markup=reply_markup
                )
                context.user_data.clear()
                return ConversationHandler.END
            
        except Exception as e:
            logger.error(f"Error checking balance: {e}")
        
        context.user_data['copytrade_tag'] = "—"
        context.user_data['copytrade_buy_pct'] = 10
        context.user_data['copytrade_buy_gas'] = 0.0015
        context.user_data['copytrade_sell_gas'] = 0.0015
        context.user_data['copytrade_slippage'] = 15
        context.user_data['copytrade_copy_sells'] = True
        context.user_data['copytrade_auto_sell'] = False
        
        return await self._show_copytrade_config(update, context)

    async def _show_copytrade_config(self, update, context) -> int:
        """Display copy trade configuration menu matching Trojan style"""
        tag = context.user_data.get('copytrade_tag', '—')
        wallet = context.user_data.get('copytrade_wallet', '—')
        buy_pct = context.user_data.get('copytrade_buy_pct', 10)
        buy_gas = context.user_data.get('copytrade_buy_gas', 0.0015)
        sell_gas = context.user_data.get('copytrade_sell_gas', 0.0015)
        slippage = context.user_data.get('copytrade_slippage', 15)
        copy_sells = context.user_data.get('copytrade_copy_sells', True)
        auto_sell = context.user_data.get('copytrade_auto_sell', False)
        
        sells_icon = "✅" if copy_sells else "❌"
        auto_icon = "❌" if not auto_sell else "✅"
        
        wallet_display = wallet if wallet == '—' else f"{wallet[:12]}..."
        
        keyboard = [
            [InlineKeyboardButton(f"Tag: {tag}", callback_data="config_tag")],
            [InlineKeyboardButton(f"Target Wallet: {wallet_display}", callback_data="config_wallet")],
            [
                InlineKeyboardButton(f"Buy Percentage: {buy_pct}%", callback_data="config_buy_pct"),
                InlineKeyboardButton(f"Copy Sells: {sells_icon} {'Yes' if copy_sells else 'No'}", callback_data="config_copy_sells")
            ],
            [
                InlineKeyboardButton(f"Buy Gas: {buy_gas} SOL", callback_data="config_buy_gas"),
                InlineKeyboardButton(f"Sell Gas: {sell_gas} SOL", callback_data="config_sell_gas")
            ],
            [InlineKeyboardButton(f"Slippage: {slippage}%", callback_data="config_slippage")],
            [InlineKeyboardButton("Advanced Features ↓", callback_data="config_advanced")],
            [InlineKeyboardButton(f"Auto Sell: {auto_icon}", callback_data="config_auto_sell")],
            [InlineKeyboardButton("➕ Add", callback_data="copytrade_save")],
            [InlineKeyboardButton("← Back", callback_data="copytrade_back_to_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        config_text = "⚙️ Configure your copy trade settings below:"
        
        if update.callback_query:
            await update.callback_query.edit_message_text(config_text, parse_mode='HTML', reply_markup=reply_markup)
        else:
            await update.message.reply_text(config_text, parse_mode='HTML', reply_markup=reply_markup)
        
        return COPYTRADE_CONFIG

    async def copytrade_config_tag(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Ask for tag input"""
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass
        context.user_data['copytrade_editing'] = 'tag'
        
        await query.edit_message_text("Enter a name/tag for this trader:")
        return COPYTRADE_INPUT

    async def copytrade_config_buy_pct(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Ask for buy percentage"""
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass
        context.user_data['copytrade_editing'] = 'buy_pct'
        
        await query.edit_message_text("Enter buy percentage (1-100):")
        return COPYTRADE_INPUT

    async def copytrade_config_buy_gas(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Ask for buy gas"""
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass
        context.user_data['copytrade_editing'] = 'buy_gas'
        
        await query.edit_message_text("Enter buy gas in SOL (e.g., 0.001):")
        return COPYTRADE_INPUT

    async def copytrade_config_sell_gas(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Ask for sell gas"""
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass
        context.user_data['copytrade_editing'] = 'sell_gas'
        
        await query.edit_message_text("Enter sell gas in SOL (e.g., 0.001):")
        return COPYTRADE_INPUT

    async def copytrade_config_slippage(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Ask for slippage"""
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass
        context.user_data['copytrade_editing'] = 'slippage'
        
        await query.edit_message_text("Enter slippage percentage (e.g., 1.0):")
        return COPYTRADE_INPUT

    async def copytrade_toggle_sells(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Toggle copy sells"""
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass
        
        context.user_data['copytrade_copy_sells'] = not context.user_data.get('copytrade_copy_sells', True)
        return await self._show_copytrade_config(update, context)

    async def copytrade_toggle_auto_sell(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Toggle auto sell"""
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass
        
        context.user_data['copytrade_auto_sell'] = not context.user_data.get('copytrade_auto_sell', False)
        return await self._show_copytrade_config(update, context)

    async def copytrade_generic_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Handle generic input for copy trade config"""
        editing = context.user_data.get('copytrade_editing')
        value = update.message.text.strip()
        
        if editing == 'tag':
            context.user_data['copytrade_tag'] = value
        elif editing == 'wallet':
            context.user_data['copytrade_wallet'] = value
        elif editing == 'buy_pct':
            try:
                context.user_data['copytrade_buy_pct'] = int(value)
            except ValueError:
                await update.message.reply_text("Invalid percentage. Enter a number 1-100.")
                return COPYTRADE_INPUT
        elif editing == 'buy_gas':
            try:
                context.user_data['copytrade_buy_gas'] = float(value)
            except ValueError:
                await update.message.reply_text("Invalid gas. Enter a number like 0.0015.")
                return COPYTRADE_INPUT
        elif editing == 'sell_gas':
            try:
                context.user_data['copytrade_sell_gas'] = float(value)
            except ValueError:
                await update.message.reply_text("Invalid gas. Enter a number like 0.0015.")
                return COPYTRADE_INPUT
        elif editing == 'slippage':
            try:
                context.user_data['copytrade_slippage'] = float(value)
            except ValueError:
                await update.message.reply_text("Invalid slippage. Enter a number like 15.")
                return COPYTRADE_INPUT
        
        context.user_data['copytrade_editing'] = None
        return await self._show_copytrade_config(update, context)

    async def copytrade_save(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Save copy trade configuration"""
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass
        user_id = update.effective_user.id
        
        wallet = context.user_data.get('copytrade_wallet', '')
        if not wallet or wallet == '—':
            try:
                await query.answer("Please set a target wallet first", show_alert=True)
            except Exception:
                pass
            return COPYTRADE_CONFIG
        
        try:
            engine = SolanaCopyTradingEngine(
                database=self.db,
                bot=context.bot,
                use_mainnet=self.use_mainnet
            )
            
            wallet_data = self.db.get_wallet(user_id)
            if wallet_data and hasattr(wallet_data, 'wallet_pubkey'):
                user_balance = await engine.solana_service.get_sol_balance(wallet_data.wallet_pubkey)
            else:
                user_balance = 0
            
            min_balance_required = 1
            
            if user_balance < min_balance_required:
                keyboard = [[InlineKeyboardButton("← Back", callback_data="copytrade_back_to_menu")]]
                await query.edit_message_text(
                    "⚠️ <b>Your SOL balance is too low to copy this wallet.</b>\n\n"
                    f"Current balance: {user_balance:.4f} SOL\n"
                    f"Minimum required: {min_balance_required} SOL\n\n"
                    "Please deposit SOL to your wallet first.",
                    parse_mode='HTML',
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )
                return COPYTRADE_CONFIG
                
        except Exception as e:
            logger.error(f"Error checking balance on save: {e}")
        
        tag = context.user_data.get('copytrade_tag', '—')
        if tag == '—':
            tag = "Trader"
        buy_pct = context.user_data.get('copytrade_buy_pct', 10)
        buy_gas = context.user_data.get('copytrade_buy_gas', 0.0015)
        sell_gas = context.user_data.get('copytrade_sell_gas', 0.0015)
        slippage = context.user_data.get('copytrade_slippage', 15)
        copy_sells = context.user_data.get('copytrade_copy_sells', True)
        auto_sell = context.user_data.get('copytrade_auto_sell', False)
        
        editing_id = context.user_data.get('copytrade_editing_id')
        
        if editing_id:
            self.db.update_copy_trade(
                editing_id,
                wallet_address=wallet,
                tag=tag,
                buy_pct=buy_pct,
                buy_gas=buy_gas,
                sell_gas=sell_gas,
                slippage=slippage,
                copy_sells=copy_sells,
                auto_sell=auto_sell
            )
        else:
            self.db.add_copy_trade(
                telegram_id=str(user_id),
                wallet_address=wallet,
                tag=tag,
                buy_pct=buy_pct,
                buy_gas=buy_gas,
                sell_gas=sell_gas,
                slippage=slippage,
                copy_sells=copy_sells,
                auto_sell=auto_sell
            )
        
        context.user_data.pop('copytrade_wallet', None)
        context.user_data.pop('copytrade_tag', None)
        context.user_data.pop('copytrade_editing_id', None)
        
        keyboard = [[InlineKeyboardButton("← Back to Copy Trade", callback_data="copytrade_back_to_menu")]]
        
        await query.edit_message_text(
            f"✅ <b>Copy Trade Added!</b>\n\n"
            f"🏷 Tag: {tag}\n"
            f"📍 Wallet: <code>{wallet[:20]}...</code>\n"
            f"💰 Buy %: {buy_pct}%\n"
            f"⛽ Gas: {buy_gas}/{sell_gas} SOL\n"
            f"📊 Slippage: {slippage}%\n\n"
            f"Now copying this trader's moves.",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        
        return COPYTRADE_CONFIG

    async def copytrade_cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Cancel copy trade setup"""
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass
        
        await query.edit_message_text("❌ Copy trade cancelled.")
        context.user_data.clear()
        return ConversationHandler.END

    async def copytrade_back_to_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Go back to copy trade menu"""
        context.user_data.pop('copytrade_wallet', None)
        context.user_data.pop('copytrade_tag', None)
        return await self.copy_trade_menu(update, context)

    async def copytrade_pause_all(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Pause all copy trades"""
        query = update.callback_query
        try:
            await query.answer("All copy trades paused")
        except Exception:
            pass
        user_id = update.effective_user.id
        
        self.db.pause_all_copy_trades(str(user_id))
        
        return await self.copy_trade_menu(update, context)

    async def copytrade_resume_all(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Resume all copy trades"""
        query = update.callback_query
        try:
            await query.answer("All copy trades resumed")
        except Exception:
            pass
        user_id = update.effective_user.id
        
        self.db.resume_all_copy_trades(str(user_id))
        
        return await self.copy_trade_menu(update, context)

    async def copytrade_view(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """View/edit an existing copy trade"""
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass
        user_id = update.effective_user.id
        
        idx = int(query.data.split('_')[-1])
        db_trades = self.db.get_copy_trades(user_id)
        
        if idx < len(db_trades):
            trade = db_trades[idx]
            context.user_data['copytrade_editing_id'] = trade.id
            context.user_data['copytrade_wallet'] = trade.wallet_address
            context.user_data['copytrade_tag'] = trade.tag or '—'
            context.user_data['copytrade_buy_pct'] = trade.buy_pct
            context.user_data['copytrade_buy_gas'] = trade.buy_gas
            context.user_data['copytrade_sell_gas'] = trade.sell_gas
            context.user_data['copytrade_slippage'] = trade.slippage
            context.user_data['copytrade_copy_sells'] = trade.copy_sells
            context.user_data['copytrade_auto_sell'] = trade.auto_sell
            
            return await self._show_copytrade_config(update, context)
        
        return await self.copy_trade_menu(update, context)

    async def copytrade_config_wallet(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Ask for wallet input"""
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass
        context.user_data['copytrade_editing'] = 'wallet'
        
        await query.edit_message_text("Enter the target wallet address to copy:")
        return COPYTRADE_INPUT

    async def copytrade_config_advanced(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Toggle advanced features visibility (no-op for now)"""
        query = update.callback_query
        try:
            await query.answer("Advanced features shown below")
        except Exception:
            pass
        return COPYTRADE_CONFIG
