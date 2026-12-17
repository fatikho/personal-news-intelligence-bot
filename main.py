import asyncio
import html
import logging
import os
from urllib.parse import urlencode

import feedparser
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from telegram import Bot

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
RSS_QUERY = "(akusisi OR merger) (perusahaan OR saham) (SOL OR Solana OR Indonesia IPO)"
RSS_PARAMS = urlencode({"q": RSS_QUERY, "hl": "id", "gl": "ID", "ceid": "ID:id"})
RSS_URL = f"https://news.google.com/rss/search?{RSS_PARAMS}"
POLL_INTERVAL_SECONDS = 300
PRICE_UPDATE_EVERY_POLLS = 6

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)
sent_links = set()


def clean_html(raw_html):
    """Return readable text from an RSS HTML fragment."""
    return BeautifulSoup(raw_html or "", "html.parser").get_text(" ", strip=True)


async def check_news(bot):
    logger.info("Checking news feed")
    feed = await asyncio.to_thread(feedparser.parse, RSS_URL)
    logger.info("Found %s feed entries", len(feed.entries))

    for entry in feed.entries[:5]:
        link = entry.get("link")
        if not link or link in sent_links:
            continue

        title = html.escape(clean_html(entry.get("title", "Untitled")))
        summary = html.escape(clean_html(entry.get("summary", ""))[:900])
        safe_link = html.escape(link, quote=True)
        message = f'<b>News alert</b>\n<b>{title}</b>\n{summary}\n<a href="{safe_link}">Read more</a>'

        try:
            await bot.send_message(chat_id=CHAT_ID, text=message, parse_mode="HTML")
            sent_links.add(link)
        except Exception:
            logger.exception("Could not send news item")


def fetch_harga_emas_perak():
    """Fetch gold and silver prices from the configured public page."""
    try:
        response = requests.get("https://harga-emas.org/1-gram/", timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        harga_emas = "Gold price: https://harga-emas.org/1-gram/"
        harga_perak = "Silver price: https://harga-emas.org/perak/"
        for item in soup.find_all("li"):
            text = item.get_text(" ", strip=True)
            if "Harga Emas" in text:
                harga_emas = text
            if "Harga Perak" in text:
                harga_perak = text
        return harga_emas, harga_perak
    except requests.RequestException:
        logger.exception("Could not fetch gold and silver prices")
        return "Could not fetch gold price", "Could not fetch silver price"


def fetch_kurs_usd():
    """Fetch the USD/IDR rate from exchangerate.host."""
    try:
        response = requests.get(
            "https://api.exchangerate.host/latest?base=USD&symbols=IDR",
            timeout=10,
        )
        response.raise_for_status()
        rate = response.json()["rates"]["IDR"]
        return f"1 USD = {rate:,.0f} IDR"
    except (requests.RequestException, KeyError, TypeError, ValueError):
        logger.exception("Could not fetch the USD/IDR rate")
        return "Could not fetch the USD/IDR rate"


async def check_emas_perak_kurs(bot):
    (emas, perak), kurs = await asyncio.gather(
        asyncio.to_thread(fetch_harga_emas_perak),
        asyncio.to_thread(fetch_kurs_usd),
    )
    message = "<b>Gold, silver &amp; USD/IDR update</b>\n\n"
    message += "\n".join(html.escape(value) for value in (emas, perak, kurs))
    try:
        await bot.send_message(chat_id=CHAT_ID, text=message, parse_mode="HTML")
    except Exception:
        logger.exception("Could not send price update")


async def main():
    if not TELEGRAM_TOKEN:
        raise SystemExit("TELEGRAM_TOKEN is missing. Set it in your .env file.")
    if not CHAT_ID:
        raise SystemExit("TELEGRAM_CHAT_ID is missing. Set it in your .env file.")

    counter = 0
    async with Bot(token=TELEGRAM_TOKEN) as bot:
        while True:
            try:
                await check_news(bot)
                if counter % PRICE_UPDATE_EVERY_POLLS == 0:
                    await check_emas_perak_kurs(bot)
                counter += 1
                await asyncio.sleep(POLL_INTERVAL_SECONDS)
            except Exception:
                logger.exception("Polling cycle failed")
                await asyncio.sleep(60)


if __name__ == "__main__":
    asyncio.run(main())
