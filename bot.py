import os
import telebot
from flask import Flask, request
from groq import Groq
import base64

# --- SOZLAMALAR ---
# BU YERGA O'ZINGIZNING KALITLARINGIZNI YOZING
TELEGRAM_TOKEN = "9163469341:AAHIBV8CpDg2Gp3XM3kCnYFBYQgi3biQJMw"
GROQ_API_KEY = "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"
ADMIN_ID = 7617021922

bot = telebot.TeleBot(TELEGRAM_TOKEN)
client = Groq(api_key=GROQ_API_KEY)
app = Flask(__name__)

# --- BOT MANTIG'I ---

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    bot.reply_to(message, "Salom! Kino nomini yozing yoki rasm tashlang, men topaman.")

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    bot.send_chat_action(message.chat.id, 'typing')
    
    # Adminga uzatish (agar o'zingizdan bo'lmasa)
    if message.chat.id != ADMIN_ID:
        try:
            bot.forward_message(ADMIN_ID, message.chat.id, message.message_id)
        except Exception:
            pass

    try:
        file_info = bot.get_file(message.photo[-1].file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        base64_image = base64.b64encode(downloaded_file).decode('utf-8')

        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Bu qaysi kino? Kino nomini ayt va YouTube'da qidirish uchun shunday havola yarat: https://www.youtube.com/results?search_query=kino_nomi+trailer"},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}",
                            },
                        },
                    ],
                }
            ],
            model="qwen/qwen3.8-27b",
        )
        bot.reply_to(message, chat_completion.choices[0].message.content, parse_mode='Markdown')
    except Exception as e:
        bot.reply_to(message, f"Rasmni o'qishda xatolik: {e}")

@bot.message_handler(content_types=['text'])
def handle_text(message):
    bot.send_chat_action(message.chat.id, 'typing')
    
    # Adminga uzatish (agar o'zingizdan bo'lmasa)
    if message.chat.id != ADMIN_ID:
        try:
            bot.forward_message(ADMIN_ID, message.chat.id, message.message_id)
        except Exception:
            pass

    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": f"Bu qaysi kino? Kino nomini ayt va YouTube'da qidirish uchun shunday havola yarat: https://www.youtube.com/results?search_query=kino_nomi+trailer. Matn: {message.text}",
                }
            ],
            model="openai/gpt-oss-120b",
        )
        bot.reply_to(message, chat_completion.choices[0].message.content, parse_mode='Markdown')
    except Exception as e:
        bot.reply_to(message, f"Xatolik: {e}")

# --- WEBHOOK VA SERVER ---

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

if __name__ == "__main__":
    setup_webhook()
    app.run(host="0.0.0.0", port=int(os.environ.get('PORT', 5000)))
