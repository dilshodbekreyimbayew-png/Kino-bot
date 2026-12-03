import os
import telebot
from flask import Flask, request
import google.generativeai as genai
from PIL import Image
import io

# --- SOZLAMALAR ---
TELEGRAM_TOKEN = "9163469341:AAHIBV8CpDg2Gp3XM3kCnYFBYQgi3biQJMw"
GEMINI_API_KEY = "AQ.Ab8RN6Kogmecr0SBmTpiVMXULh9BLjHi9y8oAL9HzsvzdiifPA"

bot = telebot.TeleBot(TELEGRAM_TOKEN)
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')

app = Flask(__name__)

SYSTEM_PROMPT = """
Sen kino bo'yicha mutaxassissan. 
1. Agar foydalanuvchi rasm tashlasa yoki kino nomini yozsa, o'sha kinoni aniqlang.
2. Kinoning nomini, chiqqan yilini va qisqacha mazmunini O'ZBEK TILIDA yozing.
3. Har doim kinoning YouTube'dagi treyleriga yoki to'liq versiyasiga havola (link) bering. Havolani shunday formatda yozing: [Kino nomi YouTube'da](https://www.youtube.com/results?search_query=Kino+nomi+treyler)
4. Agar kino topilmasa, "Kechirasiz, bunday kino topilmadi" deb javob bering.
"""

@app.route('/')
def health():
    return "Bot is running!", 200

@app.route(f'/{TELEGRAM_TOKEN}', methods=['POST'])
def webhook():
    if request.headers.get('content-type') == 'application/json':
        json_string = request.get_data().decode('utf-8')
        update = telebot.types.Update.de_json(json_string)
        bot.process_new_updates([update])
        return '', 200
    else:
        return '', 403

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    bot.reply_to(message, "Salom! Men Kino Botman. Menga kino rasmini tashlang yoki kino nomini yozing, men topib, YouTube havolasini beraman!")

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    bot.send_chat_action(message.chat.id, 'typing')
    try:
        file_info = bot.get_file(message.photo[-1].file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        image = Image.open(io.BytesIO(downloaded_file))
        
        response = model.generate_content([SYSTEM_PROMPT, image])
        bot.reply_to(message, response.text, parse_mode='Markdown')
    except Exception as e:
        bot.reply_to(message, f"Rasmni o'qishda xatolik: {e}")

@bot.message_handler(content_types=['text'])
def handle_text(message):
    bot.send_chat_action(message.chat.id, 'typing')
    try:
        response = model.generate_content([SYSTEM_PROMPT, message.text])
        bot.reply_to(message, response.text, parse_mode='Markdown')
    except Exception as e:
        bot.reply_to(message, f"Xatolik: {e}")

# --- WEBHOOK O'RNATISH ---
def setup_webhook():
    render_url = os.environ.get("RENDER_EXTERNAL_URL")
    if render_url:
        webhook_url = f"{render_url}/{TELEGRAM_TOKEN}"
        bot.remove_webhook()
        bot.set_webhook(url=webhook_url)
        print(f"Webhook: {webhook_url}")

with app.app_context():
    setup_webhook()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
