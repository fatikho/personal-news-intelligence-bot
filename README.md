# Personal News Intelligence Bot

A small Python bot that polls a Google News RSS query and sends new headlines to Telegram. It can also send periodic gold, silver, and USD/IDR information from external sources.

## How it works

- Checks the configured Google News RSS query every five minutes.
- Examines up to five feed entries per check and avoids resending links while the process is running.
- Sends a gold, silver, and USD/IDR update at startup and then every 30 minutes.

The query in `main.py` currently covers acquisitions, companies and shares, SOL/Solana, and Indonesia IPOs. Duplicate tracking is held in memory and resets when the bot restarts. External feeds and price sources can change or become unavailable.

## Setup

Use Python 3.10 or newer and a Telegram bot token from [BotFather](https://t.me/BotFather).

```bash
git clone https://github.com/fatikho/personal-news-intelligence-bot.git
cd personal-news-intelligence-bot
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Set `TELEGRAM_TOKEN` and `TELEGRAM_CHAT_ID` in `.env`, then start the bot:

```bash
python main.py
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1` and copy the sample file with `Copy-Item .env.example .env`.

Keep `.env` private. Do not commit bot tokens or chat credentials.

## Current scope

This is a personal automation project. It uses one RSS query and basic in-process link deduplication; it does not provide persistent storage, a configuration interface, or guaranteed delivery. Gold, silver, and exchange-rate messages depend on third-party sources and should be treated as informational.
