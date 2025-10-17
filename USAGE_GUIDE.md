# GMT.Ai Bot - Quick Start Guide

## 🎯 For Bot Users (Followers)

### Step 1: Start the Bot
Open Telegram and search for your bot, then send:
```
/start
```

### Step 2: Accept Terms
Read the disclaimer and send:
```
/agree
```
Then type:
```
I AGREE
```

### Step 3: Connect Your Exchange
Send:
```
/connect_exchange
```
Then follow the instructions to provide your Binance API keys in this format:
```
YOUR_API_KEY:YOUR_API_SECRET
```

**Important:** Create your Binance API keys with:
- ✅ Enable Spot Trading
- ❌ Disable Withdrawals
- ❌ Disable Futures
- ❌ Disable Margin

### Step 4: Set Allocation
Decide what percentage of your balance to use per trade (recommended: 5-20%):
```
/set_allocation 10
```
This means 10% of your balance will be used for each trade.

### Step 5: Subscribe
Start copying trades:
```
/subscribe
```

### Managing Your Account
```
/status          # Check your current settings
/pause           # Temporarily stop copying trades
/resume          # Resume copying trades
/history         # View your recent trades
```

---

## 👑 For Bot Admin (Leader)

### Execute a Trade
Send a trade command to execute it for yourself and automatically copy it to all followers:

**Market Order (Buy):**
```
/admin_trade BTC/USDT buy 0.001
```

**Market Order (Sell):**
```
/admin_trade ETH/USDT sell 0.5
```

**Limit Order (Buy at specific price):**
```
/admin_trade SOL/USDT buy 10 150.50
```

**Limit Order (Sell at specific price):**
```
/admin_trade BTC/USDT sell 0.001 45000
```

### View Statistics
```
/admin_stats
```
Shows total users, active followers, and their allocations.

### Broadcast Message
Send a message to all followers:
```
/admin_broadcast Important update: Market is volatile today!
```

---

## 📊 Understanding Allocations

**Example with 10% allocation:**
- Follower has 10,000 USDT
- Allocation is 10%
- Each trade will use up to 1,000 USDT

**Leader executes:** BUY 0.1 BTC/USDT (costs ~$4,000)

**Follower copies:** BUY 0.025 BTC/USDT (costs ~$1,000)
- The follower's trade is proportional to their 10% allocation

---

## 🔐 Security Best Practices

### For Followers:
1. **Never enable withdrawal permissions** on your API keys
2. **Use 2FA** on your Binance account
3. **Start with small allocations** (5-10%) until you're comfortable
4. **Monitor your account regularly**
5. **Use /pause if needed** when market is too volatile

### For Admin:
1. **Keep your ADMIN_TELEGRAM_ID secret**
2. **Test with /admin_stats** before executing large trades
3. **Use DRY_RUN=true** in development to test without real trades
4. **Monitor bot logs** for errors
5. **Communicate with followers** via /admin_broadcast before major trades

---

## ⚠️ Risk Management

- **Start small:** Use low allocation percentages (5-10%)
- **Diversify:** Don't put all funds in one exchange
- **Monitor:** Check trades regularly with /history
- **Pause when needed:** Use /pause during uncertain times
- **Understand leverage:** This bot only supports spot trading (no leverage)

---

## 🛠️ Troubleshooting

### "Failed to connect exchange"
- Check your API key and secret are correct
- Ensure API key has Spot Trading enabled
- Make sure IP restrictions (if any) allow Replit servers

### "Calculated amount is too small"
- Your allocation percentage may be too low
- Your balance may be insufficient
- Try increasing allocation with /set_allocation

### "Trade execution failed"
- Check your exchange balance
- Ensure the trading pair is available on Binance
- Verify API permissions are correct

### Not receiving trade notifications
- Make sure you're subscribed (/subscribe)
- Check you're not paused (/status)
- Verify you accepted terms (/agree)

---

## 📞 Getting Help

If you encounter issues:
1. Check /status to see your current settings
2. Review /history for recent trades
3. Try /pause then /resume to reset
4. Contact the bot admin via Telegram

---

## 🚀 Advanced Tips

### Optimal Allocation Strategies
- **Conservative:** 5-10% (lower risk, smaller gains)
- **Moderate:** 10-20% (balanced risk/reward)
- **Aggressive:** 20-30% (higher risk, larger gains)
- **Never exceed 30%** to maintain safety margin

### When to Pause
- During major news events
- When you'll be away and can't monitor
- During extreme market volatility
- Before making manual trades yourself

### Monitoring Performance
- Check /history regularly
- Compare your results with the leader's trades
- Adjust allocation based on performance
- Keep track of your overall profit/loss

---

**Remember:** Trading cryptocurrencies involves risk. Only invest what you can afford to lose. This bot automates trade execution but doesn't guarantee profits.
