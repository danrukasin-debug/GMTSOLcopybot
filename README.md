# GMT.Ai - Telegram Copy Trading Bot

A professional Telegram bot for automated copy trading on cryptocurrency exchanges. When the leader executes a trade, it's automatically copied to all subscribed followers based on their individual allocation settings.

## 🚀 Features

- **Automated Copy Trading** - Trades are automatically mirrored from leader to all active followers
- **Secure API Key Storage** - All exchange credentials encrypted with Fernet (AES-128)
- **Proportional Allocation** - Each follower sets their own risk percentage (0-100%)
- **PostgreSQL Database** - Persistent storage for users, credentials, and complete trade history
- **Binance Integration** - Full support via CCXT library with dry-run testing mode
- **Real-time Notifications** - Instant Telegram alerts when trades are copied
- **Risk Management** - User agreement, pause/resume controls, allocation limits
- **Admin Controls** - Leader can broadcast messages, view stats, and execute trades

## 📋 Bot Commands

### User Commands
| Command | Description |
|---------|-------------|
| `/start` | Welcome message and bot overview |
| `/help` | Detailed help guide |
| `/agree` | Accept risk disclaimer (required) |
| `/connect_exchange` | Connect Binance API keys |
| `/set_allocation <percentage>` | Set trade allocation (e.g., `/set_allocation 10`) |
| `/subscribe` | Start copying trades |
| `/status` | View current settings |
| `/pause` | Pause trade copying |
| `/resume` | Resume trade copying |
| `/history` | View recent trades |

### Admin Commands (Leader Only)
| Command | Description |
|---------|-------------|
| `/admin_trade <pair> <side> <amount> [price]` | Execute trade and copy to followers |
| `/admin_stats` | View bot statistics |
| `/admin_broadcast <message>` | Send message to all followers |

### Admin Trade Examples
```
/admin_trade BTC/USDT buy 0.001
/admin_trade ETH/USDT sell 0.5 2000
/admin_trade SOL/USDT buy 10
```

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
2. **Accept terms** - User sends `/agree` and types "I AGREE"
3. **Connect exchange** - User sends `/connect_exchange` and provides API keys
4. **Set allocation** - User sends `/set_allocation 10` (for 10%)
5. **Subscribe** - User sends `/subscribe` to start copying
6. **Receive trades** - User automatically copies all leader trades

## 🔐 Security Features

- ✅ API keys encrypted with Fernet (AES-128 encryption)
- ✅ Keys stored encrypted in PostgreSQL database
- ✅ No API keys logged or exposed in errors
- ✅ User must explicitly agree to terms before trading
- ✅ API keys deleted from chat after validation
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

## 🔄 How Copy Trading Works

1. **Leader executes trade** via `/admin_trade BTC/USDT buy 0.001`
2. **Bot fetches active followers** from database (subscribed, not paused, agreed to terms)
3. **For each follower:**
   - Retrieves encrypted API keys
   - Decrypts keys and creates exchange connection
   - Calculates proportional amount based on allocation percentage
   - Executes the trade on follower's account
   - Logs trade result to database
   - Sends notification to follower
4. **Leader receives summary** of successful and failed copies

## 📊 Example Scenario

**Leader Settings:**
- Executes: BUY 1.0 BTC/USDT

**Follower A:**
- Balance: 10,000 USDT
- Allocation: 10%
- Trade: BUY ~0.1 BTC (using 1,000 USDT)

**Follower B:**
- Balance: 5,000 USDT
- Allocation: 20%
- Trade: BUY ~0.1 BTC (using 1,000 USDT)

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
print(db.session.query(db.session.query(Database).count()).scalar())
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
- Portfolio rebalancing features

## 📞 Support

For issues or questions, contact the bot administrator through Telegram.

---

**Built with ❤️ using Python, Telegram Bot API, CCXT, and PostgreSQL**
