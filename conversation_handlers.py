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
        
        await query.edit_message_text(f"🔄 Executing withdrawal: {amount} {token} to {address[:8]}...")
        
        try:
            engine = SolanaCopyTradingEngine(
                database=self.db,
                bot=context.bot,
                use_mainnet=self.use_mainnet
            )
            
            # Using the solana_service to perform the transfer
            success = await engine.solana_service.transfer_tokens(
                from_telegram_id=str(user_id),
                to_address=address,
                token_symbol=token,
                amount=amount
            )
            
            if success:
                await context.bot.send_message(
                    chat_id=user_id,
                    text=f"✅ <b>Withdrawal Successful!</b>\n\n"
                         f"Amount: {amount} {token}\n"
                         f"To: <code>{address}</code>",
                    parse_mode='HTML'
                )
            else:
                await context.bot.send_message(
                    chat_id=user_id,
                    text="❌ Withdrawal failed. Check your balance and destination address."
                )
        except Exception as e:
            await context.bot.send_message(
                chat_id=user_id,
                text=f"❌ Error: {str(e)}"
            )
        
        context.user_data.clear()
        return ConversationHandler.END

    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Cancel the conversation"""
        await update.message.reply_text("❌ Operation cancelled.", reply_markup=ReplyKeyboardRemove())
        context.user_data.clear()
        return ConversationHandler.END
