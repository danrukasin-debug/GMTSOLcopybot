# GMT.Ai - Solana Copy Trading Bot

## Overview
GMT.Ai is a Telegram-based copy trading bot for Solana blockchain. Users can generate/link Solana wallets, enable copy trading to follow a leader's trades on Jupiter DEX, and access advanced features like limit orders, DCA, and sniper functionality.

## Project Status
**Date:** January 04, 2026
**Status:** All Trading Features Fully Functional - Complete UI with Buy/Sell, Copy Trade, Limit Orders, DCA, Sniper, Positions, Settings

## Architecture

### Core Components
1. **bot.py** - Telegram bot interface with Solana wallet and trading commands
2. **conversation_handlers.py** - Interactive multi-step conversation flows using ConversationHandler pattern
3. **database.py** - PostgreSQL database models for users, wallets, strategies, orders, and trade logs
4. **encryption.py** - Fernet encryption utilities for secure private key storage
5. **solana_service.py** - Solana RPC integration and Jupiter DEX connectivity
6. **solana_copy_trading.py** - Copy trading engine for Solana with USD-based allocation
7. **transaction_monitor.py** - Background service monitoring leader transactions for auto-copy
8. **main.py** - Application entry point with environment validation

### Database Schema
- **users** - User profiles, allocation settings, subscription status
- **wallet_credentials** - Encrypted Solana private keys and public addresses
- **leader_wallets** - Registered leader wallets (Nestor, Achilles, Odysseus, etc.)
- **follower_leaders** - Many-to-many relationship tracking who follows which leaders with copy percentages
- **strategy_config** - User strategy settings (limit orders, DCA, sniper)
- **dca_jobs** - Scheduled DCA trading jobs
- **sniper_rules** - Auto-buy rules for new token listings
- **limit_orders** - Active limit orders on Jupiter
- **trade_logs** - Complete trade history with transaction signatures

### Key Features

**✅ Fully Functional:**
- Solana wallet generation and import
- Encrypted private key storage using Fernet
- PostgreSQL database for persistent storage
- **Multi-leader copy trading system** - Follow multiple wallets with full configuration
- **Transaction monitoring** - Auto-detects and mirrors leader trades via RPC polling
- **Per-leader allocation** - Set different copy percentages for each leader
- **Trojan-style copy trade UI** - Tag, Buy %, Buy/Sell Gas, Slippage, Copy Sells, Auto Sell toggles
- USD-based proportional allocation
- Jupiter DEX integration for swaps
- **Buy/Sell tokens** - Interactive flows with actual trade execution
- Real-time trade notifications
- Risk management with allocation limits
- Dry-run mode for testing
- Balance checking and wallet management
- Settings and preferences management

**✅ Recently Added:**
- Withdraw to external wallets - Full conversation flow with token selection and address validation
- Limit orders - Interactive setup with buy/sell type, tokens, amount, and price
- DCA (Dollar Cost Averaging) - Full setup with token pair, amount, interval, duration
- Sniper bot - Token mint and amount configuration
- Positions - Portfolio view with SOL balance and USD values
- Settings - User info, wallet status, network, and default preferences
- **Copy Trade SOL Balance Check** - Users are shown "Your SOL balance is too low to copy this wallet" if their balance is insufficient
- **Database Persistence** - Copy trades now stored in PostgreSQL (survives bot restarts)
- **Global Error Handler** - Gracefully handles callback query timeouts and message errors
- **24/7 Ready** - Configured for Reserved VM deployment for continuous operation

**🚧 Coming Soon:**
- Watchlist with live price tracking
- Rewards and referral tracking
- Full SPL token positions tracking

## User Commands

### Wallet Management
- `/start` - Welcome message with Trojan-style inline buttons
- `/link_wallet <privateKey>` - Import existing Solana wallet
- `/generate_wallet` - Create new Solana wallet
- `/balance` - Check SOL balance

### Multi-Leader Copy Trading
- `/leaders` - View all available leader wallets (Nestor, Achilles, Odysseus, etc.)
- `/follow <name> [percent]` - Follow a leader wallet and set copy percentage
- `/unfollow <name>` - Unfollow a leader wallet
- `/my_leaders` - View which leaders you're following
- `/agree` - Accept terms and enable copy trading
- `/set_alloc <percent>` - Set global allocation percentage (0-100%)
- `/status` - View current settings and wallet info
- `/pause` - Temporarily stop copying trades
- `/resume` - Resume copying trades

### Interactive Trading Commands (ConversationHandler-based)
- `/buy` - Interactive buy flow: select token → enter amount → confirm → execute
- `/sell` - Interactive sell flow: select token → enter amount → confirm → execute
- `/positions` - View all token holdings with unrealized P/L and portfolio value
- `/limit_orders` - Interactive limit order setup: buy/sell → tokens → amount → price → confirm
- `/dca_orders` - Configure DCA: token pair → amount → interval (6h/12h/24h) → duration → confirm
- `/sniper` - Set auto-buy at launch: token mint → amount → confirm
- `/watchlist` - Add/remove/view tokens with live price tracking and refresh
- `/withdraw` - Withdraw tokens: select token → amount → destination address → confirm
- `/copy_trade` - **Trojan-style interface**: New → wallet → configure (tag, buy%, gas, slippage, toggles) → Add
  - Shows active (🟢) and paused (🟠) copy trades
  - Configure: Tag, Buy %, Buy/Sell Gas, Slippage, Copy Sells, Auto Sell
  - Pause All / Resume All buttons for bulk management
- `/rewards` - View referral codes and volume-based rewards tracking
- `/settings` - Manage wallet, network, and copy-trade preferences
- `/help` - Display all available commands with usage instructions
- `/refresh` - Refresh current display (positions, watchlist, etc.)

## Admin Commands
- `/add_leader <name> <wallet_address> [description]` - Register a new leader wallet
- `/admin_trade <from_token> <to_token> <usd_amount>` - Execute USD-based trade (legacy)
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

### Multi-Leader Copy Trading
```
# View available leaders
/leaders

# Follow specific leaders with custom allocations
/follow Nestor 50
/follow Achilles 30

# Check which leaders you're following
/my_leaders

# Unfollow a leader
/unfollow Nestor
```

### Admin: Register Leader Wallets
```
/add_leader Nestor 8jY3xzJ4... "Experienced DeFi trader"
/add_leader Achilles 5kT9wM2... "Solana NFT expert"
/add_leader Odysseus 9pL4nQ7... "Meme coin specialist"
```

### Admin Trade Execution (Legacy)
```
/admin_trade SOL USDC 1000
```
This will:
1. Swap $1000 worth of SOL to USDC for the leader
2. Automatically copy the trade to all active followers
3. Each follower swaps based on their allocation % (e.g., 10% = $100)
4. All transactions logged to database with signatures

### Automatic Copy Trading
When a leader wallet executes a trade:
1. Transaction monitor detects the swap on-chain
2. Identifies input/output tokens and amount
3. Calculates proportional amount for each follower (based on copy %)
4. Auto-executes the same trade for all followers
5. Sends notification to each follower

### Limit Order Example
```
/limit_order SOL USDC 1.5 180
```
Creates a limit order to sell 1.5 SOL at $180 price target.
