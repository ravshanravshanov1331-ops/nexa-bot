import os, threading, tempfile, requests
from flask import Flask
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import yt_dlp

TOKEN = os.environ.get("BOT_TOKEN")
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

@app.route("/")
def home():
    return "NexaBot ishlayapti"

def run_web():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

OPTS = {
    "quiet": True,
    "no_warnings": True,
    "noplaylist": True,
    "extractor_args": {"youtube": {"player_client": ["android", "ios", "web"]}},
    "http_headers": {"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36"},
}

def resolve(url):
    try:
        r = requests.get(url, headers=OPTS["http_headers"], timeout=15, allow_redirects=True)
        return r.url
    except Exception:
        return url

def download(url, audio=False):
    url = resolve(url)
    folder = tempfile.mkdtemp()
    opts = dict(OPTS)
    opts["outtmpl"] = os.path.join(folder, "%(id)s.%(ext)s")
    opts["format"] = "bestaudio/best" if audio else "best[ext=mp4]/best"
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        path = ydl.prepare_filename(info)
    return path, info.get("title", "NexaBot")

@bot.message_handler(commands=["start"])
def start(m):
    bot.reply_to(m, "Assalomu alaykum!\n\nMen NexaBotman:\n1. Video yuklash - video linkini yuboring\n2. MP3 ajratish - video tagidagi tugmani bosing\n3. Musiqa topish - qo'shiq nomini yozing")

@bot.callback_query_handler(func=lambda c: c.data.startswith("mp3|"))
def mp3(c):
    url = c.data.split("|", 1)[1]
    bot.answer_callback_query(c.id, "MP3 tayyorlanmoqda...")
    try:
        path, title = download(url, audio=True)
        with open(path, "rb") as f:
            bot.send_audio(c.message.chat.id, f, title=title[:60])
    except Exception as e:
        print("MP3 xato:", e)
        bot.send_message(c.message.chat.id, "MP3 ajratib bo'lmadi.")

@bot.message_handler(func=lambda m: True)
def handle(m):
    text = (m.text or "").strip()
    try:
        if text.startswith("http"):
            bot.reply_to(m, "⏳ Yuklanmoqda, kuting...")
            path, title = download(text)
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("🎵 MP3 ajratish", callback_data="mp3|" + text[:50]))
            with open(path, "rb") as f:
                bot.send_video(m.chat.id, f, caption=title[:200], reply_markup=kb)
        else:
            bot.reply_to(m, "🔍 Qidirilmoqda...")
            path, title = download("ytsearch1:" + text, audio=True)
            with open(path, "rb") as f:
                bot.send_audio(m.chat.id, f, title=title[:60], caption=title[:200])
    except Exception as e:
        print("Xato:", e)
        bot.reply_to(m, "Yuklab bo'lmadi. Boshqa link yoki nom yuborib ko'ring.")

threading.Thread(target=run_web, daemon=True).start()
bot.infinity_polling() os
import threading
from flask import Flask
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import yt_dlp

app = Flask(__name__)

@app.route('/')
def home():
    return "NexaBot ishlayapti!"

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

BOT_TOKEN = os.environ.get("BOT_TOKEN")
bot = telebot.TeleBot(BOT_TOKEN)
user_links = {}

@bot.message_handler(commands=['start', 'yordam'])
def start(message):
    text = (
        "Assalomu alaykum!\n\n"
        "Men NexaBotman:\n"
        "1. Video yuklash - video linkini yuboring\n"
        "2. MP3 ajratish - video tagidagi tugmani bosing\n"
        "3. Musiqa topish - qoshiq nomini yozing"
    )
    bot.reply_to(message, text)

def download_media(url, audio_only=False):
    os.makedirs("downloads", exist_ok=True)
    ydl_opts = {
        'outtmpl': 'downloads/%(id)s.%(ext)s',
        'quiet': True,
        'noplaylist': True
    }
    if audio_only:
        ydl_opts['format'] = 'bestaudio/best'
        ydl_opts['postprocessors'] = [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192'
        }]
    else:
        ydl_opts['format'] = 'best[ext=mp4]/best'
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        if audio_only:
            filename = os.path.splitext(filename)[0] + ".mp3"
        return filename, info.get('title', 'Media')

@bot.message_handler(func=lambda m: m.text and m.text.startswith('http'))
def handle_link(message):
    url = message.text.strip()
    user_links[message.chat.id] = url
    msg = bot.reply_to(message, "Video yuklanmoqda, kuting...")
    try:
        filename, title = download_media(url, audio_only=False)
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("MP3 qilib ber", callback_data="mp3"))
        with open(filename, 'rb') as video:
            bot.send_video(message.chat.id, video, caption=title, reply_markup=markup)
        os.remove(filename)
        bot.delete_message(message.chat.id, msg.message_id)
    except Exception:
        bot.edit_message_text("Yuklab bolmadi. Linkni tekshirib qayta yuboring.", message.chat.id, msg.message_id)

@bot.callback_query_handler(func=lambda call: call.data == "mp3")
def handle_mp3(call):
    url = user_links.get(call.message.chat.id)
    if not url:
        bot.answer_callback_query(call.id, "Avval video linkini yuboring")
        return
    bot.answer_callback_query(call.id, "MP3 tayyorlanmoqda...")
    try:
        filename, title = download_media(url, audio_only=True)
        with open(filename, 'rb') as audio:
            bot.send_audio(call.message.chat.id, audio, title=title)
        os.remove(filename)
    except Exception:
        bot.send_message(call.message.chat.id, "MP3 qilib bolmadi.")

@bot.message_handler(func=lambda m: m.text and not m.text.startswith('/'))
def search_music(message):
    query = message.text.strip()
    msg = bot.reply_to(message, "Qidirilmoqda: " + query)
    try:
        filename, title = download_media("ytsearch1:" + query, audio_only=True)
        with open(filename, 'rb') as audio:
            bot.send_audio(message.chat.id, audio, title=title, caption=title)
        os.remove(filename)
        bot.delete_message(message.chat.id, msg.message_id)
    except Exception:
        bot.edit_message_text("Musiqa topilmadi. Nomini aniqroq yozing.", message.chat.id, msg.message_id)

if __name__ == "__main__":
    threading.Thread(target=run_web).start()
    print("Bot ishga tushdi...")
    bot.infinity_polling()
