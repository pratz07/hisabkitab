from telegram import Update
from telegram.ext import ContextTypes

from config import ALLOWED_USERS
from database import (
    set_payment,
    get_payment,
    remove_payment,
)


def _extract_command_arg(text: str) -> str:
    """Extract argument from command string, working for both newline and space separators."""
    if not text:
        return ""
    if "\n" in text:
        return text.partition("\n")[2].strip()
    parts = text.split(maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else ""


async def setpayment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ALLOWED_USERS:
        return

    msg = _extract_command_arg(update.message.text)

    if not msg:
        await update.message.reply_text(
            "Usage:\n/setpayment <Payment Details>\n\nor\n\n/setpayment\n<Payment Details>"
        )
        return

    set_payment(update.effective_chat.id, msg)

    await update.message.reply_text(
        "✅ Payment details saved."
    )


async def payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = get_payment(update.effective_chat.id)

    if not data:
        await update.message.reply_text(
            "❌ Payment details not set."
        )
        return

    await update.message.reply_text(data)


async def removepayment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ALLOWED_USERS:
        return

    remove_payment(update.effective_chat.id)

    await update.message.reply_text(
        "✅ Payment details removed."
    )