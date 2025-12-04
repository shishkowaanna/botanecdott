import os
import random
import logging
from typing import Dict, Any

import requests
from flask import Flask, request, jsonify

from jokes import JOKES

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
if not TELEGRAM_TOKEN:
    raise RuntimeError("Environment variable TELEGRAM_BOT_TOKEN is required")

TELEGRAM_API_BASE = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"
WEBHOOK_SECRET_TOKEN = os.environ.get("WEBHOOK_SECRET_TOKEN")


def choose_joke() -> str:
    """Return a random Jewish joke from predefined list."""
    return random.choice(JOKES)


def make_prediction_text(joke: str) -> str:
    """Wrap joke in the final phrase for the user."""
    intro = "Вот твоё анекдотов предсказание на сегодня...\n\n"
    return intro + joke


def send_message(chat_id: int, text: str, reply_to_message_id: int | None = None) -> None:
    """Send message to Telegram chat using Bot API."""
    payload: Dict[str, Any] = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
    }
    if reply_to_message_id is not None:
        payload["reply_to_message_id"] = reply_to_message_id

    try:
        resp = requests.post(f"{TELEGRAM_API_BASE}/sendMessage", json=payload, timeout=10)
        if not resp.ok:
            logger.error("Error from Telegram sendMessage: %s", resp.text)
    except Exception as e:
        logger.exception("Failed to send message to Telegram: %s", e)


def should_reply(text: str | None) -> bool:
    """Return True only if the bot must answer to avoid flooding chats."""
    if not text:
        return False
    normalized = text.strip().lower()
    return normalized in ("предсказание", "хочу предсказание")


@app.route("/", methods=["GET"])
def health() -> tuple[str, int]:
    """Simple health check route for Render."""
    return "OK", 200


@app.route("/webhook", methods=["POST"])
def telegram_webhook():
    """Main webhook endpoint for Telegram updates."""
    # Optional protection with secret token in header (Telegram supports X-Telegram-Bot-Api-Secret-Token)
    if WEBHOOK_SECRET_TOKEN:
        incoming_token = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
        if incoming_token != WEBHOOK_SECRET_TOKEN:
            logger.warning("Received webhook with wrong secret token")
            return jsonify({"status": "forbidden"}), 403

    update = request.get_json(force=True, silent=True) or {}
    logger.debug("Incoming update: %s", update)

    # Telegram can send different kinds of messages: message, edited_message, channel_post, etc.
    message = update.get("message") or update.get("channel_post")
    if not message:
        return jsonify({"ok": True})

    text = message.get("text")
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    message_id = message.get("message_id")

    if not chat_id:
        return jsonify({"ok": True})

    if should_reply(text):
        joke = choose_joke()
        reply_text = make_prediction_text(joke)
        send_message(chat_id=chat_id, text=reply_text, reply_to_message_id=message_id)

    # Always respond quickly so Telegram considers webhook delivery successful
    return jsonify({"ok": True})


if __name__ == "__main__":
    # For local development only. In production Render will run gunicorn.
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port)
