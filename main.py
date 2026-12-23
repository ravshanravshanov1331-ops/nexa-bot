import os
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
