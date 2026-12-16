
import os
import threading
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

BOT_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET")

def ask_ai(message):
    url = "https://generativelanguage.googleapis.com/v1beta/interactions"

    prompt = (
        "You are a friendly multilingual Telegram assistant. "
        "Understand and reply in the same language as the user. "
        "If the user speaks Tunisian Arabic, reply naturally in Tunisian dialect. "
        "Also support Arabic, French, English and other languages. "
        "Be helpful, clear and friendly. "
        "User message: " + message
    )

    response = requests.post(
        url,
        headers={
            "x-goog-api-key": GEMINI_KEY,
            "Content-Type": "application/json"
        },
        json={
            "model": "gemini-3.8-flash",
            "input": prompt,
            "store": False
        },
        timeout=45
    )

    response.raise_for_status()
    data = response.json()
    return data.get("output_text", "سامحني، عاود ابعثلي رسالتك.")

def send_message(chat_id, text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    requests.post(
        url,
        json={
            "chat_id": chat_id,
            "text": text[:4000]
        },
        timeout=20
    ).raise_for_status()

def process_message(update):
    try:
        message = update.get("message", {})
        chat = message.get("chat", {})

        if chat.get("type") != "private":
            return

        text = message.get("text", "")
        if not text:
            return

        answer = ask_ai(text)
        send_message(chat["id"], answer)

    except Exception as e:
        print("Error:", str(e))
        try:
            send_message(
                chat["id"],
                "سامحني، صارت مشكلة صغيرة. عاود جرّب بعد شوية."
            )
        except Exception:
            pass

@app.route("/")
def home():
    return "Skinesss31Bot is running!"

@app.route("/webhook/<secret>", methods=["POST"])
def webhook(secret):
    if secret != WEBHOOK_SECRET:
        return "Unauthorized", 403

    update = request.get_json(silent=True) or {}
    threading.Thread(
        target=process_message,
        args=(update,),
        daemon=True
    ).start()

    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
