# GMT.Ai Bot - Quick Start Guide

## 🎯 For Bot Users (Followers)

### Quick Setup (3 Simple Steps!)

**Step 1: Start the Bot**
```
/start
```

**Step 2: Accept Terms**
```
/agree
```

**Step 3: Subscribe (All-in-One)**
```
/subscribe YOUR_API_KEY YOUR_API_SECRET 10
```
Replace with your actual Binance API keys and desired allocation percentage.

**Done!** You're now copying trades at 10% allocation.

---

### Detailed Setup Instructions

#### Creating Binance API Keys

1. Log into Binance.com
2. Go to Account → API Management
3. Create a new API key
4. **Important Settings:**
   - ✅ Enable: Spot & Margin Trading
   - ❌ Disable: Withdrawals
   - ❌ Disable: Futures
   - ❌ Disable: Internal Transfer
5. Save your API Key and Secret Key

#### Subscribe Command Format

```
/subscribe <apiKey> <apiSecret> <allocPercent>
```

**Example:**
```
/subscribe abc123defg456 xyz789mnop012 15
```
This means:
- API Key: abc123defg456
- API Secret: xyz789mnop012
- Allocation: 15% of your balance per trade

**Security Note:** The bot automatically deletes your message containing API keys for security!

---

### Managing Your Account

#### Check Status
```
/status
```
Shows your allocation, subscription status, and whether copying is paused.

#### Change Allocation
```
/set_alloc 20
```
Updates your allocation to 20% without changing API keys.

#### Pause Copying
```
/pause
```
Temporarily stops copying trades (keeps your settings).

#### Resume Copying
```
/resume
```
Resumes copying trades.

#### Unsubscribe Completely
```
/unsubscribe
```
Removes API keys from database and stops all copying.

---

## 👑 For Bot Admin (Leader)

### Execute Trades (USD-Based)

The new format uses USD value instead of specific amounts:

```
/admin_trade <pair> <side> <usd_value>
```

**Examples:**

**Buy $1000 worth of BTC:**
```
/admin_trade BTC/USDT buy 1000
```

**Sell $500 worth of ETH:**
```
/admin_trade ETH/USDT sell 500
```

**Buy $250 worth of SOL:**
```
/admin_trade SOL/USDT buy 250
```

The bot will:
1. Fetch current market price
2. Calculate the amount based on USD value
3. Execute market orders for all followers
4. Each follower gets their proportional share based on allocation%

### View Statistics
```
/admin_stats
```
Shows:
- Total users
- Active followers and their allocations
- Recent trade logs with status

---

## 📊 Understanding Allocations

### How Allocation Works

If you set allocation to 10%:
- You have 10,000 USDT total
- Each trade will use up to 1,000 USDT (10%)

### Example with USD-Based Trades

**Leader executes:**
```
/admin_trade BTC/USDT buy 1000
```
(Buy $1000 worth of BTC)

**Your account (10% allocation):**
- Your USD value: $100 (10% of $1000)
- BTC bought: Depends on current price
- If BTC = $40,000, you buy 0.0025 BTC

**Another user (20% allocation):**
- Their USD value: $200 (20% of $1000)
- If BTC = $40,000, they buy 0.005 BTC

### Allocation Strategies

| Strategy | Allocation | Risk Level |
|----------|-----------|------------|
| Conservative | 5-10% | Low risk, steady growth |
| Moderate | 10-20% | Balanced approach |
| Aggressive | 20-30% | Higher risk/reward |
| Maximum | 30%+ | Very high risk |

**Recommendation:** Start with 5-10% until you're comfortable with the bot's performance.

---

## 🔐 Security Best Practices

### For Followers:

1. **API Key Permissions:**
   - ✅ Only enable "Spot Trading"
   - ❌ Never enable "Withdrawals"
   - ❌ Never enable "Futures" unless needed
   
2. **Account Security:**
   - Use 2FA on your Binance account
   - Use a strong Binance password
   - Don't share your API keys with anyone
   
3. **Bot Usage:**
   - Start with small allocations (5-10%)
   - Use /pause during high volatility
   - Monitor your /status regularly
   - Check Binance account frequently

### For Admin:

1. **Keep admin credentials secure**
2. **Test trades with small USD values first**
3. **Use /admin_stats before large trades**
4. **Set DRY_RUN=true for testing**
5. **Monitor bot logs for errors**

---

## 🛠️ Troubleshooting

### "Failed to connect exchange"
**Cause:** Invalid API keys or wrong permissions

**Solution:**
- Verify API key is correct
- Ensure "Spot Trading" is enabled
- Check API secret is correct
- Try creating new API keys

### "Allocation must be between 0 and 100%"
**Cause:** Invalid allocation value

**Solution:**
- Use numbers between 0 and 100
- Don't use symbols like %
- Example: Use `10` not `10%`

### "Please use /agree first"
**Cause:** Haven't accepted terms

**Solution:**
- Send `/agree` command first
- Then subscribe

### "Calculated amount is too small"
**Cause:** Insufficient balance or too low allocation

**Solution:**
- Increase allocation percentage
- Add more funds to exchange
- Leader may need to use larger USD values

### Not Receiving Trade Notifications

**Check these:**
1. `/status` - Are you subscribed?
2. `/status` - Are you paused?
3. Did you `/agree` to terms?
4. Are your API keys valid?

**Quick Fix:**
```
/pause
/resume
```

---

## 🎓 Advanced Tips

### Optimal Allocation for Different Scenarios

**For Stable Markets:**
- Use higher allocation (15-25%)
- Trades are more predictable
- Lower volatility risk

**For Volatile Markets:**
- Use lower allocation (5-10%)
- Protect against large swings
- Easier to manage risk

**For Testing:**
- Use 5% allocation
- Monitor performance closely
- Adjust based on results

### When to Pause

- 📰 Major news events (Fed announcements, etc.)
- 🌙 When you're sleeping and can't monitor
- 📉 Extreme market volatility (>10% moves)
- 🔧 Before making manual trades yourself
- 🏖️ Going on vacation

### Monitoring Best Practices

1. **Check /status daily**
   - Verify you're active
   - Confirm allocation is correct
   
2. **Compare with leader**
   - Check if trades are executing
   - Verify proportions are correct
   
3. **Track performance**
   - Keep your own trade log
   - Calculate profit/loss weekly
   - Adjust allocation based on results

### Working with Multiple Bots

If using multiple copy trading bots:
- Divide allocation across bots
- Example: 30% total → 10% per bot
- Never exceed 30-40% total allocation
- Keep emergency funds available

---

## 📈 Example Daily Workflow

### Morning Routine
```
/status          # Check overnight status
```

### During Trading Hours
- Monitor Telegram for trade notifications
- Keep Binance app handy to check balances
- Be ready to /pause if needed

### Evening Routine
```
/status          # Check day's activity
```
- Review performance on Binance
- Adjust /set_alloc if needed
- /pause if going offline

### Weekly Review
- Calculate total profit/loss
- Compare with leader's performance
- Adjust allocation based on results
- Consider /unsubscribe if not profitable

---

## 🚨 Emergency Procedures

### If Bot is Acting Strange
1. `/pause` immediately
2. Check /status
3. Contact admin
4. If needed: `/unsubscribe`

### If Exchange is Down
1. Bot will show errors
2. Trades will fail automatically
3. Wait for exchange to recover
4. Resume when stable

### If You Want to Stop
```
/unsubscribe
```
This immediately:
- Stops all trade copying
- Removes your API keys
- Resets allocation to 0%

You can re-subscribe anytime with new API keys.

---

## 💡 Pro Tips

1. **Start Small:** Begin with 5% allocation for first week
2. **Monitor Closely:** Check status multiple times daily at first
3. **Test with Dry-Run:** Ask admin to enable DRY_RUN=true for testing
4. **Keep Records:** Screenshot all trades for your records
5. **Set Alerts:** Enable Telegram notifications on your phone
6. **Diversify:** Don't put all funds in copy trading
7. **Have Exit Plan:** Know when you'll /unsubscribe (profit target or loss limit)

---

## ❓ FAQ

**Q: Can I change allocation after subscribing?**
A: Yes! Use `/set_alloc <percent>` anytime.

**Q: Are my API keys safe?**
A: Yes, they're encrypted with AES-128 and the bot deletes your subscribe message.

**Q: Can I pause during a trade?**
A: Yes, but it won't stop trades already in progress.

**Q: What happens if my balance is too low?**
A: The trade will fail for you, but succeed for others.

**Q: Can I use multiple exchanges?**
A: Currently only Binance is supported.

**Q: How do I know a trade was copied?**
A: You'll get a Telegram notification with all details.

**Q: What's the minimum allocation?**
A: Technically >0%, but recommended minimum is 5%.

**Q: Can I copy only some trades?**
A: No, it's all or nothing. Use /pause to skip trades.

---

**Remember:** Trading involves risk. Only invest what you can afford to lose. This bot automates execution but doesn't guarantee profits. Always do your own research and trade responsibly.
