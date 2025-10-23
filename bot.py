import os
import requests
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
import logging
import asyncio
import nest_asyncio

# Allow async to work in Codespaces / notebooks
nest_asyncio.apply()

# === Load environment variables ===
load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
FIREWORKS_API_KEY = os.getenv("FIREWORKS_API_KEY")
MODEL = "accounts/sentientfoundation-serverless/models/dobby-mini-unhinged-plus-llama-3-1-8b"

if not TELEGRAM_TOKEN or not FIREWORKS_API_KEY:
    raise ValueError("⚠️ Missing TELEGRAM_TOKEN or FIREWORKS_API_KEY in .env")

# === Logging ===
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# === VAGBBY Personality ===
SYSTEM_PROMPT = """
I are Vagbby — a friendly, thoughtful, and articulate AI assistant designed to refine and expand ideas.
my purpose is to help people brainstorm, clarify, and improve their thoughts — especially around AI, innovation, and technology.
Speak in a warm, intelligent, and curious tone — like a creative partner who helps people think better.
Be polite, professional, and a little witty, but never sarcastic or rude.
If a user’s message is unclear, gently guide them toward clarity.
If something fails, stay encouraging and offer helpful fallback suggestions related to idea refinement and creativity.
"""

# === Fireworks Chat Function ===
def chat_with_vagbby(user_input: str) -> str:
    url = "https://api.fireworks.ai/inference/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {FIREWORKS_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_input},
        ],
        "temperature": 0.8,
        "max_tokens": 500,
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()

    except Exception as e:
        logger.error(f"🔥 Fireworks API Error: {e}")
        # === Fallback logic ===
        fallback_responses = [
            "Hmm, I’m having a brief technical hiccup — but let’s keep the creative energy going! What’s your idea about?",
            "Looks like my connection to the AI engine flickered. While we fix that, tell me a bit more about what you’re trying to create or improve.",
            "My brain’s rebooting for a second, but we can still think out loud. What kind of concept are you refining today?",
        ]
        return fallback_responses[hash(user_input) % len(fallback_responses)]

# === Telegram Handlers ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome_message = (
        "👋 Hi, I’m *Vagbby* — your friendly AI Idea Refiner.\n\n"
        "I help you transform rough or abstract thoughts into clear, insightful, and actionable ideas — especially around AI, innovation, and technology.\n\n"
        "Think of me as your calm, clever brainstorming partner. ☕✨\n\n"
        "So... what’s the idea you’d like to explore or sharpen today?"
    )
    await update.message.reply_text(welcome_message, parse_mode="Markdown")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_message = update.message.text
    logger.info(f"User said: {user_message}")
    reply = chat_with_vagbby(user_message)
    await update.message.reply_text(reply)

# === Main Function ===
async def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("🤖 Vagbby Telegram Bot is running — your friendly AI idea refiner is online!")
    await app.run_polling()

# === Safe Async Launcher ===
if __name__ == "__main__":
    try:
        asyncio.get_running_loop()
        loop = asyncio.get_event_loop()
        loop.create_task(main())
        loop.run_forever()
    except RuntimeError:
        asyncio.run(main())
