import os
import telebot
from flask import Flask, request
from google import genai
from PIL import Image
import io

# --- SOZLAMALAR ---
# BU YERGA O'ZINGIZNING HAQIQIY KALITLARINGIZNI YOZING:
TELEGRAM_TOKEN = "9163469341:AAHIBV8CpDg2Gp3XM3kCnYFBYQgi3biQJMw"
GEMINI_API_KEY = "AQ.Ab8RN6Kogmecr0SBmTpiVMXULh9BLjHi9y8oAL9HzsvzdiifPA"

# Bot va Gemini mijozini ishga tushirish
bot = telebot.TeleBot(TELEGRAM_TOKEN)
client = genai.Client(api_key=GEMINI_API_KEY)
app = Flask(__name__)

# --- BOT BUYRUQLARI ---

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    bot.reply_to(message, "Salom! Men Kino tanish botiman. Menga kino nomini yozing yoki kino rasmini tashlang, men uni topishga harakat qilaman.")

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    bot.send_chat_action(message.chat.id, 'typing')
    try:
        # Rasmni yuklab olish
        file_info = bot.get_file(message.photo[-1].file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        image = Image.open(io.BytesIO(downloaded_file))

        # Gemini orqali rasmni tahlil qilish
        response = client.models.generate_content(
            model='gemini-1.5-flash',
            contents=["Bu qaysi kino? Kino nomini aniqla va YouTube'dagi treyler havolasini yozib ber.", image]
        )
        bot.reply_to(message, response.text)
    except Exception as e:
        bot.reply_to(message, f"Rasmni o'qishda xatolik yuz berdi: {e}")

@bot.message_handler(content_types=['text'])
def handle_text(message):
    bot.send_chat_action(message.chat.id, 'typing')
    try:
        # Gemini orqali matnni tahlil qilish
        response = client.models.generate_content(
            model='gemini-1.5-flash',
            contents=f"Quyidagi matnda qaysi kino nazarda tutilgan? Kino nomini aniqla va YouTube'dagi treyler havolasini topib ber: {message.text}"
        )
        bot.reply_to(message, response.text)
    except Exception as e:
        bot.reply_to(message, f"Xatolik yuz berdi: {e}")

# --- WEBHOOK SOZLAMALARI ---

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

def setup_webhook():
    render_url = os.environ.get("RENDER_EXTERNAL_URL")
    if render_url:
        webhook_url = f"{render_url}/{TELEGRAM_TOKEN}"
        bot.remove_webhook()
        bot.set_webhook(url=webhook_url)
        print(f"Webhook o'rnatildi: {webhook_url}")

# Render'da ishga tushganda webhookni sozlash
if __name__ == "__main__":
    setup_webhook()
    app.run(host="0.0.0.0", port=int(os.environ.get('PORT', 5000)))
