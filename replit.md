# GMT.Ai - Solana Copy Trading Bot

## Overview
GMT.Ai is a Telegram-based copy trading bot for Solana blockchain. Users can generate/link Solana wallets, enable copy trading to follow a leader's trades on Jupiter DEX, and access advanced features like limit orders, DCA, and sniper functionality.

## Project Status
**Date:** October 17, 2025
**Status:** Solana Integration Complete - MVP Ready

## Architecture

### Core Components
1. **bot.py** - Telegram bot interface with Solana wallet and trading commands
2. **database.py** - PostgreSQL database models for users, wallets, strategies, orders, and trade logs
3. **encryption.py** - Fernet encryption utilities for secure private key storage
4. **solana_service.py** - Solana RPC integration and Jupiter DEX connectivity
5. **solana_copy_trading.py** - Copy trading engine for Solana with USD-based allocation
6. **main.py** - Application entry point with environment validation

### Database Schema
- **users** - User profiles, allocation settings, subscription status
- **wallet_credentials** - Encrypted Solana private keys and public addresses
- **strategy_config** - User strategy settings (limit orders, DCA, sniper)
- **dca_jobs** - Scheduled DCA trading jobs
- **sniper_rules** - Auto-buy rules for new token listings
- **limit_orders** - Active limit orders on Jupiter
- **trade_logs** - Complete trade history with transaction signatures

### Key Features
- ✅ Solana wallet generation and import
- ✅ Encrypted private key storage using Fernet
- ✅ PostgreSQL database for persistent storage
- ✅ Copy trading with USD-based proportional allocation
- ✅ Jupiter DEX integration for swaps
- ✅ Leader/admin trade execution
- ✅ Real-time trade notifications
- ✅ Risk management with allocation limits
- ✅ Dry-run mode for testing
- ✅ Limit orders (Jupiter API)
- ✅ Balance checking and wallet management
- 🔄 DCA (Dollar Cost Averaging) - Coming soon
- 🔄 Sniper for new token listings - Coming soon

## User Commands

### Wallet Management
- `/start` - Welcome message and command list
- `/link_wallet <privateKey>` - Import existing Solana wallet
- `/generate_wallet` - Create new Solana wallet
- `/balance` - Check SOL balance

### Copy Trading
- `/agree` - Accept terms and enable copy trading
- `/set_alloc <percent>` - Set copy allocation percentage (0-100%)
- `/status` - View current settings and wallet info
- `/pause` - Temporarily stop copying trades
- `/resume` - Resume copying trades

### Advanced Features
- `/positions` - View open positions (coming soon)
- `/limit_order <from> <to> <amount> <price>` - Create limit order
- `/dca_setup` - Configure DCA strategy (coming soon)
- `/sniper_setup` - Configure sniper bot (coming soon)

## Admin Commands (Leader Only)
- `/admin_trade <from_token> <to_token> <usd_amount>` - Execute USD-based trade that auto-copies to followers
- `/admin_stats` - Show active users and recent trade logs

## Environment Variables

### Required
- `TELEGRAM_BOT_TOKEN` - Telegram Bot API token from @BotFather
- `DATABASE_URL` - PostgreSQL connection string (auto-set by Replit)
- `ENCRYPTION_KEY` - Fernet encryption key (generate with `python encryption.py`)
- `ADMIN_TELEGRAM_ID` - Telegram user ID of the leader/admin

### Optional
- `DRY_RUN` - Set to "true" for testing without real trades (default: false)
- `NETWORK` - Set to "mainnet" for mainnet, defaults to "devnet"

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
   - Optionally set `NETWORK=mainnet` for production

4. **Run the Bot**
   - Click the Run button
   - Bot will start and connect to Telegram
   - Default network is Solana DEVNET

## Security Features
- Private keys encrypted with Fernet (AES-128)
- Keys stored encrypted in PostgreSQL
- No private keys logged or exposed
- User must explicitly agree to terms
- Wallet import messages auto-deleted
- Separate devnet/mainnet environments

## Risk Management
- Allocation percentage limits (0-100%)
- Dry-run mode for testing
- Trade logging for auditing
- User can pause/resume at any time
- Admin can view and manage all followers

## Technical Stack
- **Language:** Python 3.11+
- **Blockchain:** Solana (devnet/mainnet)
- **DEX:** Jupiter Aggregator
- **Database:** PostgreSQL
- **Encryption:** Fernet (AES-128)

## Dependencies
- python-telegram-bot - Telegram API wrapper
- solana - Solana Python SDK
- solders - Solana types and utilities
- jupiter-python-sdk - Jupiter DEX integration
- base58 - Base58 encoding for keys
- cryptography - Fernet encryption
- psycopg2-binary - PostgreSQL adapter
- sqlalchemy - ORM for database
- python-dotenv - Environment management
- aiohttp - Async HTTP client

## Migration from CEX
This bot was migrated from centralized exchange (Binance/CCXT) integration to Solana blockchain. The new architecture:
- Replaced API keys with Solana wallet management
- Replaced CCXT with Jupiter DEX integration
- Added blockchain-specific features (limit orders, DCA, sniper)
- Maintained USD-based copy trading logic
- Enhanced security with on-chain transaction verification

## Next Steps (Future Enhancements)
- [x] Solana wallet integration
- [x] Jupiter DEX swaps
- [x] Limit orders
- [ ] DCA scheduler and execution
- [ ] Sniper module with mempool monitoring
- [ ] Multi-wallet support
- [ ] Web dashboard for statistics
- [ ] Performance analytics and ROI tracking
- [ ] Stop-loss and take-profit strategies
- [ ] Support for other Solana DEXs (Raydium, Orca)

## Network Information
- **Devnet RPC:** https://api.devnet.solana.com
- **Mainnet RPC:** https://api.mainnet-beta.solana.com
- **Jupiter API:** Via jupiter-python-sdk
- **Block Explorer:** https://explorer.solana.com

## Example Usage

### User Onboarding Flow
```
/start
/agree
/generate_wallet  (or /link_wallet <privateKey>)
/set_alloc 10
```

### Admin Trade Execution
```
/admin_trade SOL USDC 1000
```
This will:
1. Swap $1000 worth of SOL to USDC for the leader
2. Automatically copy the trade to all active followers
3. Each follower swaps based on their allocation % (e.g., 10% = $100)
4. All transactions logged to database with signatures

### Limit Order Example
```
/limit_order SOL USDC 1.5 180
```
Creates a limit order to sell 1.5 SOL at $180 price target.
