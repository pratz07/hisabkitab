from telegram import Update
from telegram.ext import ContextTypes

from config import ALLOWED_USERS
from database import (
    set_pricelist,
    get_pricelist,
    remove_pricelist,
)


def _extract_command_arg(text: str) -> str:
    """Extract argument from command string, working for both newline and space separators."""
    if not text:
        return ""
    if "\n" in text:
        return text.partition("\n")[2].strip()
    parts = text.split(maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else ""


async def setpricelist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ALLOWED_USERS:
        return

    msg = _extract_command_arg(update.message.text)

    if not msg:
        await update.message.reply_text(
            "Usage:\n/setpricelist <Price List>\n\nor\n\n/setpricelist\n<Price List>"
        )
        return

    set_pricelist(update.effective_chat.id, msg)

    await update.message.reply_text(
        "✅ Price list saved."
    )


async def pricelist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = get_pricelist(update.effective_chat.id)

    if not data:
        await update.message.reply_text(
            "❌ Price list not set."
        )
        return

    await update.message.reply_text(data)


async def removepricelist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ALLOWED_USERS:
        return

    remove_pricelist(update.effective_chat.id)

    await update.message.reply_text(
        "✅ Price list removed."
    )