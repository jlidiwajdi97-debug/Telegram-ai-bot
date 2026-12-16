
import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

BOT_TOKEN = os.environ["TELEGRAM_TOKEN"]
GEMINI_KEY = os.environ["GEMINI_API_KEY"]
SECRET = os.environ["WEBHOOK_SECRET"]

@app.route("/")
def home():
    return "Skinesss31Bot is running!"

def ask_ai(message):
    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        "models/gemini-3.8-flash:generateContent"
    )

    prompt = (
        "You are a helpful multilingual assistant. "
        "Reply in the same language as the user. "
        "If the user speaks Tunisian Arabic, reply naturally "
        "in Tunisian dialect. Support all languages. "
        "Be friendly and clear.\n\nUser: " + message
    )

    r = requests.post(
        url,
        params={"key": GEMINI_KEY},
        json={
            "contents": [{
                "parts": [{"text": prompt}]
            }]
        },
        timeout=45
    )
    r.raise_for_status()
    data = r.json()

    return data["candidates"][0]["content"]["parts"][0]["text"]

def send_message(chat_id, text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    requests.post(
        url,
        json={"chat_id": chat_id, "text": text[:4000]},
        timeout=20
    ).raise_for_status()

@app.route("/webhook/<secret>", methods=["POST"])
def webhook(secret):
    if secret != SECRET:
        return "Forbidden", 403

    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != SECRET:
        return "Forbidden", 403

    update = request.get_json(silent=True) or {}
    message = update.get("message", {})
    chat = message.get("chat", {})
    text = message.get("text", "")

    if chat.get("type") == "private" and text:
        try:
            answer = ask_ai(text)
            send_message(chat["id"], answer)
        except Exception as e:
            print("Error:", str(e))
            send_message(
                chat["id"],
                "سامحني، صارت مشكلة. عاود جرّب بعد شوية."
            )

    return jsonify({"ok": True})

@app.route("/setup/<secret>")
def setup(secret):
    if secret != SECRET:
        return "Forbidden", 403

    base_url = os.environ.get("RENDER_EXTERNAL_URL")
    if not base_url:
        return "Render URL missing", 500

    r = requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook",
        json={
            "url": f"{base_url}/webhook/{SECRET}",
            "secret_token": SECRET
        },
        timeout=20
    )

    return jsonify(r.json())
