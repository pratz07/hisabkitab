from telegram import Update
from telegram.ext import ContextTypes
from sympy import sympify

from database import (
    get_total,
    save_total,
    save_history,
    get_last_history,
    delete_history,
)

from config import ALLOWED_USERS


async def undo(update: Update, context: ContextTypes.DEFAULT_TYPE):

    print("UNDO RECEIVED")

    if update.effective_user.id not in ALLOWED_USERS:
        return

    chat_id = update.effective_chat.id

    last = get_last_history(chat_id)

    if not last:
        await update.message.reply_text("❌ Nothing to undo.")
        return

    history_id, value = last

    current = get_total(chat_id)
    new_total = current - value

    save_total(chat_id, new_total)
    delete_history(history_id)

    await update.message.reply_text(
        f"↩️ Last Entry Removed\n\n"
        f"Removed: {value}\n"
        f"Before: {current}\n"
        f"Now: {new_total}"
    )


async def calculate(update: Update, context: ContextTypes.DEFAULT_TYPE):

    print("MESSAGE RECEIVED")

    if update.effective_user.id not in ALLOWED_USERS:
        return

    chat_id = update.effective_chat.id

    if update.message.text:
        content = update.message.text
    elif update.message.caption:
        content = update.message.caption
    else:
        return

    before = get_total(chat_id)

    if content.strip() == "0":
        await update.message.reply_text(
            f"💰 Remaining Amount: {before}"
        )
        return

    lines = content.splitlines()

    if len(lines) == 0:
        return

    first_line = lines[0].strip()

    try:
        now = float(sympify(first_line))
    except Exception:
        return

    if now == 0:
        return

    total = before + now

    save_history(chat_id, now)
    save_total(chat_id, total)

    await update.message.reply_text(
        f"Before: {before}\n"
        f"Now: {now}\n"
        f"Total: {total}"
    )


async def paid(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.effective_user.id not in ALLOWED_USERS:
        return

    chat_id = update.effective_chat.id

    previous = get_total(chat_id)

    save_total(chat_id, 0)

    await update.message.reply_text(
        f"✅ Payment Received\n\n"
        f"Paid Amount: {previous}\n"
        f"Remaining Amount: 0"
    )


async def total(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.effective_user.id not in ALLOWED_USERS:
        return

    chat_id = update.effective_chat.id

    current = get_total(chat_id)

    await update.message.reply_text(
        f"📊 Current Total\n\n"
        f"💰 Total: {current}"
    )


async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):

    print("MYID RECEIVED")

    await update.message.reply_text(
        f"👤 User ID: {update.effective_user.id}\n"
        f"💬 Chat ID: {update.effective_chat.id}"
    )