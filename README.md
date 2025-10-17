# GMT.Ai - Telegram Copy Trading Bot

A professional Telegram bot for automated copy trading on cryptocurrency exchanges. When the leader executes a trade, it's automatically copied to all subscribed followers based on their individual allocation settings.

## 🚀 Features

- **Automated Copy Trading** - Trades are automatically mirrored from leader to all active followers
- **Secure API Key Storage** - All exchange credentials encrypted with Fernet (AES-128)
- **USD-Based Trading** - Leader specifies trade value in USD for easy management
- **Proportional Allocation** - Each follower sets their own risk percentage (0-100%)
- **PostgreSQL Database** - Persistent storage for users, credentials, and complete trade history
- **Binance Integration** - Full support via CCXT library with dry-run testing mode
- **Real-time Notifications** - Instant Telegram alerts when trades are copied
- **One-Command Subscribe** - Simple setup with API keys and allocation in single command
- **Risk Management** - User agreement, pause/resume controls, allocation limits

## 📋 Bot Commands

### User Commands
| Command | Description |
|---------|-------------|
| `/start` | Welcome message |
| `/agree` | Confirm risk and enable trading |
| `/subscribe <apiKey> <apiSecret> <allocPercent>` | Connect and set allocation |
| `/status` | View current allocation and pause status |
| `/pause` | Temporarily stop copying |
| `/resume` | Resume copying |
| `/set_alloc <percent>` | Change allocation |
| `/unsubscribe` | Remove API keys and stop copying |

### Admin Commands (Leader Only)
| Command | Description |
|---------|-------------|
| `/admin_trade <pair> <side> <usd_value>` | Execute trade (USD-based) |
| `/admin_stats` | Show active users and logs |

### Command Examples

**Subscribe (All-in-One):**
```
/subscribe abc123xyz xyz789abc 10
```
This connects your Binance API, sets 10% allocation, and starts copying in one command!

**Admin Trades (USD-Based):**
```
/admin_trade BTC/USDT buy 1000
/admin_trade ETH/USDT sell 500
/admin_trade SOL/USDT buy 250
```
The bot automatically calculates the amount based on current market price.

## 🔧 Setup Instructions

### 1. Create Telegram Bot
1. Open Telegram and message [@BotFather](https://t.me/BotFather)
2. Send `/newbot` command
3. Follow prompts to name your bot
4. Save the bot token (looks like `123456789:ABCdefGHI...`)

### 2. Get Your Telegram ID
1. Message [@userinfobot](https://t.me/userinfobot) on Telegram
2. It will reply with your user ID (e.g., `987654321`)
3. Save this number

### 3. Set Environment Variables in Replit Secrets
Add these three secrets:
- `TELEGRAM_BOT_TOKEN` - Your bot token from BotFather
- `ENCRYPTION_KEY` - Run `python encryption.py` to generate one
- `ADMIN_TELEGRAM_ID` - Your Telegram user ID from userinfobot

### 4. Optional: Enable Dry-Run Mode
For testing without real trades, add:
- `DRY_RUN` - Set to `true`

### 5. Start the Bot
Click the Run button in Replit. The bot will start automatically and connect to Telegram.

## 📱 User Onboarding Flow

1. **Start the bot** - User sends `/start` to the bot on Telegram
2. **Accept terms** - User sends `/agree` (instant confirmation)
3. **Subscribe** - User sends `/subscribe <apiKey> <apiSecret> <allocPercent>` (all-in-one!)
4. **Receive trades** - User automatically copies all leader trades

**Example:**
```
/start
/agree
/subscribe myApiKey myApiSecret 10
```
Done! User is now copying trades at 10% allocation.

## 🔐 Security Features

- ✅ API keys encrypted with Fernet (AES-128 encryption)
- ✅ Keys stored encrypted in PostgreSQL database
- ✅ Subscribe message automatically deleted to hide API keys
- ✅ No API keys logged or exposed in errors
- ✅ User must explicitly agree to terms before trading
- ✅ Exchange credentials tested before saving
- ✅ Secure environment variable management

## 💾 Database Schema

### Users Table
- User profiles, allocation settings, subscription status
- Fields: telegram_id, username, allocation_percentage, is_subscribed, is_paused, has_agreed

### Exchange Credentials Table
- Encrypted API keys for each user
- Fields: telegram_id, exchange_name, encrypted_api_key, encrypted_api_secret

### Trade Logs Table
- Complete trade history for auditing
- Fields: leader_id, follower_id, pair, side, order_type, amount, price, status, exchange_order_id, timestamp

## 🏗️ Architecture

```
main.py                 # Application entry point
├── bot.py              # Telegram bot handlers and commands
├── database.py         # PostgreSQL models and CRUD operations
├── encryption.py       # Fernet encryption utilities
├── exchange.py         # CCXT exchange integration
└── copy_trading.py     # Core copy trading engine
```

## 🔄 How USD-Based Copy Trading Works

1. **Leader executes trade** via `/admin_trade BTC/USDT buy 1000` (1000 USD)
2. **Bot fetches current market price** for BTC/USDT
3. **Bot fetches active followers** from database (subscribed, not paused, agreed to terms)
4. **For each follower:**
   - Retrieves encrypted API keys and decrypts them
   - Creates exchange connection
   - Calculates follower's USD value: `$1000 × (allocation% / 100)`
   - Converts USD to crypto amount: `follower_usd / current_price`
   - Executes market order on follower's account
   - Logs trade result to database
   - Sends notification to follower with USD value and amount
5. **Leader receives summary** of successful and failed copies

## 📊 Example Scenario

**Leader executes:**
```
/admin_trade BTC/USDT buy 1000
```
(Buy $1000 worth of BTC at current market price)

**Follower A:**
- Allocation: 10%
- USD value: $100 (10% of $1000)
- Current BTC price: $40,000
- Amount bought: 0.0025 BTC

**Follower B:**
- Allocation: 20%
- USD value: $200 (20% of $1000)
- Current BTC price: $40,000
- Amount bought: 0.005 BTC

## ⚠️ Risk Disclaimer

Trading cryptocurrencies involves substantial risk of loss. This bot is for educational purposes. Users are solely responsible for their trading decisions. The bot operators are not liable for any losses.

## 🛠️ Dependencies

- `python-telegram-bot` - Telegram API wrapper
- `ccxt` - Multi-exchange cryptocurrency trading library
- `cryptography` - Fernet encryption for API keys
- `psycopg2-binary` - PostgreSQL database adapter
- `sqlalchemy` - SQL toolkit and ORM
- `python-dotenv` - Environment variable management
- `aiohttp` - Async HTTP client

## 📝 Development

### Generate New Encryption Key
```bash
python encryption.py
```

### Test Database Connection
```python
from database import Database
db = Database()
```

### View Logs
Check the Replit console output for bot status and error messages.

## 🚀 Future Enhancements

- Multiple exchange support (Kraken, Coinbase, Bybit)
- Auto-detection of leader trades via webhooks
- Web dashboard for analytics
- Leverage/futures trading support
- Performance tracking and ROI calculations
- Stop-loss and take-profit automation

## 📞 Support

For issues or questions, contact the bot administrator through Telegram.

---

**Built with ❤️ using Python, Telegram Bot API, CCXT, and PostgreSQL**
