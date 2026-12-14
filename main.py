import os
import asyncio
import feedparser
from dotenv import load_dotenv
from telegram import Bot
import re
import requests
from bs4 import BeautifulSoup

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

bot = Bot(token=TELEGRAM_TOKEN)

RSS_URL = "https://news.google.com/rss/search?q=(akusisi+OR+Merger)+(PERUSAHAAN+OR+Saham)+(SOL halving+OR+OR+Solana breakout+OR+Indonesia IPO)&hl=id&gl=ID&ceid=ID:id"

sent_links = set()

def clean_html(raw_html):
    cleanr = re.compile('<.*?>')
    cleantext = re.sub(cleanr, '', raw_html)
    return cleantext.strip()

async def check_news():
    print("Checking news feed...")
    feed = feedparser.parse(RSS_URL)
    print(f"Found {len(feed.entries)} entries")
    for entry in feed.entries[:5]:
        if entry.link in sent_links:
            continue
        sent_links.add(entry.link)
        title = clean_html(entry.title)
        link = entry.link
        summary = clean_html(entry.get("summary", ""))
        msg = f"""<b>News Alert</b>\n<b>{title}</b>\n{summary}\n<a href="{link}">Read more</a>"""
        try:
            await bot.send_message(chat_id=CHAT_ID, text=msg, parse_mode="HTML")
        except Exception as e:
            print(f"Send error: {e}")

def fetch_harga_emas_perak():
    """Ambil harga emas & perak"""
    try:
        r = requests.get("https://harga-emas.org/1-gram/", timeout=10)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")

        harga_emas = "Cek harga emas: https://harga-emas.org/1-gram/"
        harga_perak = "Cek harga perak: https://harga-emas.org/perak/ \nAntam: https://www.logammulia.com/id/harga-emas-hari-ini"

        for li in soup.find_all("li"):
            text = li.get_text(strip=True)
            if "Harga Emas" in text:
                harga_emas = text
            if "Harga Perak" in text:
                harga_perak = text

        return harga_emas, harga_perak
    except Exception as e:
        print(f"Error ambil harga emas/perak: {e}")
        return "Gagal ambil harga", "Gagal ambil harga"

def fetch_kurs_usd():
    """Ambil kurs USD/IDR dari exchangerate.host"""
    try:
        r = requests.get("https://api.exchangerate.host/latest?base=USD&symbols=IDR", timeout=10)
        r.raise_for_status()
        data = r.json()
        kurs = data["rates"]["IDR"]
        return f"1 USD = {kurs:,.0f} IDR"
    except Exception as e:
        print(f"Error ambil kurs USD: {e}")
        return "Gagal ambil kurs"

async def check_emas_perak_kurs():
    emas, perak = fetch_harga_emas_perak()
    kurs = fetch_kurs_usd()
    msg = f"""<b>Update Harga Emas, Perak & USD/IDR</b>\n\n
<b>{emas}</b>\n<b>{perak}</b>\n<b>{kurs}</b>"""
    try:
        await bot.send_message(chat_id=CHAT_ID, text=msg, parse_mode="HTML")
    except Exception as e:
        print(f"Send error (emas/perak/kurs): {e}")

async def main():
    counter = 0
    while True:
        try:
            await check_news()
            if counter % 6 == 0:  # setiap 30 menit
                await check_emas_perak_kurs()
            counter += 1
            await asyncio.sleep(300)  # 5 menit
        except Exception as e:
            print(f"Error: {e}")
            await asyncio.sleep(60)

if __name__ == "__main__":
    asyncio.run(main())
