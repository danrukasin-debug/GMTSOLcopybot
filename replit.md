# GMT.Ai - Telegram Copy Trading Bot

## Overview
GMT.Ai is a Telegram-based copy trading bot that allows a leader (master trader) to execute trades that are automatically copied by subscribed followers. The bot integrates with Binance exchange via CCXT, encrypts API keys using Fernet encryption, and stores all data securely in PostgreSQL.

## Project Status
**Date:** October 17, 2025
**Status:** Initial MVP Implementation

## Architecture

### Core Components
1. **bot.py** - Main Telegram bot interface with user and admin commands
2. **database.py** - PostgreSQL database models and CRUD operations
3. **encryption.py** - Fernet encryption utilities for secure API key storage
4. **exchange.py** - CCXT exchange integration with Binance support
5. **copy_trading.py** - Core copy trading logic and execution engine
6. **main.py** - Application entry point with environment validation

### Database Schema
- **users** - User profiles, allocation settings, subscription status
- **exchange_credentials** - Encrypted API keys for each user
- **trade_logs** - Complete trade history with execution details

### Key Features
- ✅ Telegram bot interface with comprehensive commands
- ✅ Encrypted API key storage using Fernet
- ✅ PostgreSQL database for persistent storage
- ✅ Copy trading with proportional allocation
- ✅ Leader/admin trade execution
- ✅ Real-time trade notifications
- ✅ Risk management with allocation limits
- ✅ Dry-run mode for testing
- ✅ Trade history logging

## User Commands
- `/start` - Welcome message
- `/agree` - Confirm risk and enable trading (instant, no confirmation needed)
- `/subscribe <apiKey> <apiSecret> <allocPercent>` - Connect exchange and set allocation in one command
- `/status` - View current allocation and pause status
- `/pause` - Temporarily stop copying
- `/resume` - Resume copying
- `/set_alloc <percent>` - Change allocation percentage
- `/unsubscribe` - Remove API keys and stop copying

## Admin Commands
- `/admin_trade <pair> <side> <usd_value>` - Execute USD-based trade that auto-copies to followers
- `/admin_stats` - Show active users and recent trade logs

## Environment Variables

### Required
- `TELEGRAM_BOT_TOKEN` - Telegram Bot API token from @BotFather
- `DATABASE_URL` - PostgreSQL connection string (auto-set by Replit)
- `ENCRYPTION_KEY` - Fernet encryption key (generate with `python encryption.py`)
- `ADMIN_TELEGRAM_ID` - Telegram user ID of the leader/admin

### Optional
- `DRY_RUN` - Set to "true" for testing without real trades (default: false)

## Setup Instructions

1. **Get Telegram Bot Token**
   - Message @BotFather on Telegram
   - Create new bot with `/newbot`
   - Save the token

2. **Generate Encryption Key**
   ```bash
   python encryption.py
   ```
   Copy the generated key

3. **Set Environment Variables**
   - Add `TELEGRAM_BOT_TOKEN` in Replit Secrets
   - Add `ENCRYPTION_KEY` in Replit Secrets
   - Add `ADMIN_TELEGRAM_ID` in Replit Secrets (your Telegram user ID)
   - Optionally set `DRY_RUN=true` for testing

4. **Run the Bot**
   - Click the Run button
   - Bot will start and connect to Telegram

## Security Features
- API keys encrypted with Fernet (AES-128)
- Keys stored encrypted in PostgreSQL
- No API keys logged or exposed
- User must explicitly agree to terms
- API keys deleted from message after validation
- Exchange API tested before saving credentials

## Risk Management
- Allocation percentage limits (0-100%)
- Dry-run mode for testing
- Trade logging for auditing
- User can pause/resume at any time
- Admin can view and manage all followers

## Dependencies
- python-telegram-bot - Telegram API wrapper
- ccxt - Exchange integration
- cryptography - Fernet encryption
- psycopg2-binary - PostgreSQL adapter
- sqlalchemy - ORM for database
- python-dotenv - Environment management
- aiohttp - Async HTTP client

## Next Steps (Future Enhancements)
- [ ] Multiple exchange support (Kraken, Coinbase, etc.)
- [ ] Auto-detection of leader trades via webhooks
- [ ] Web dashboard for statistics
- [ ] Leverage/futures trading support
- [ ] Performance analytics and ROI tracking
- [ ] Stop-loss and take-profit settings
