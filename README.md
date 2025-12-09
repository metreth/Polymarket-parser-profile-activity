# Polymarket Activity Tracker Bot 🎰

Telegram bot for tracking Polymarket users' betting activity in real-time.

## Features

- 📊 Track multiple Polymarket users
- 🔔 Real-time notifications for new bets
- 📋 View recent bets on command
- 🔗 Support for profile links and wallet addresses

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/polymarket-tracker.git
cd polymarket-tracker
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create a Telegram bot via [@BotFather](https://t.me/BotFather) and get the token

4. Edit `bot.py` and replace the token:
```python
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"
```

5. Run the bot:
```bash
python bot.py
```

## Usage

### Adding Users

**Method 1 - Profile Link:**
Just send a Polymarket profile link:
```
https://polymarket.com/@username
```

**Method 2 - Wallet Address:**
Send a wallet address directly:
```
0x2B5EF92de415c159C6fB31ADDE7Bb2297D475F62
```

### How to Find Wallet Address

1. Open user's profile on Polymarket
2. Open DevTools (`F12`) → `Network` tab
3. Refresh the page
4. Find a request with `user=0x...` parameter
5. Copy the wallet address

### Bot Commands

| Command | Description |
|---------|-------------|
| `/start` | Start the bot |
| `/add <link/wallet>` | Add user for tracking |
| `/remove <name>` | Remove user |
| `/list` | List of tracked users |
| `/check <name>` | View recent bets |
| `/help` | Help |

## Configuration

Edit `bot.py` to configure:

```python
# Bot token from @BotFather
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"

# Check interval in seconds (default: 30)
CHECK_INTERVAL = 30
```

## API

This bot uses the official [Polymarket Data API](https://docs.polymarket.com/developers/misc-endpoints/data-api-activity).

### Endpoints Used

- `GET /activity` - Get user trading activity
- `GET /profiles/{username}` - Get user profile info

## Project Structure

```
polymarket-tracker/
├── bot.py           # Telegram bot
├── parser.py        # Polymarket API parser
├── data.json        # User data storage (auto-created)
├── requirements.txt # Python dependencies
└── README.md        # Documentation
```

## Testing the Parser

To test the parser without running the bot:
```bash
python parser.py
```

## License

MIT License - feel free to use and modify.

## Contributing

Pull requests are welcome! For major changes, please open an issue first.

## Disclaimer

This bot is for educational purposes only. Use at your own risk. The developers are not responsible for any financial decisions made based on the information provided by this bot.
