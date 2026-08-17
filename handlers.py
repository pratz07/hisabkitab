import logging

from telegram import Update
from telegram.ext import ContextTypes

from database import deactivate_bot_chat, save_bot_chat


logger = logging.getLogger(__name__)
logger.info("HANDLERS FILE = %s", __file__)

TRACKED_CHAT_TYPES = {"group", "supergroup", "channel"}

# In-memory cache: safe in single-threaded asyncio; resets on process restart (no-op DB writes on next seen).
_remembered_chat_ids: set = set()


def _get_chat_title(chat):
    if chat.title:
        return chat.title

    if chat.full_name:
        return chat.full_name

    if chat.username:
        return chat.username

    return ""


async def remember_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    del context

    chat = update.effective_chat

    if not chat:
        return

    if chat.type not in TRACKED_CHAT_TYPES:
        return

    if chat.id in _remembered_chat_ids:
        return

    save_bot_chat(chat.id, chat.type, _get_chat_title(chat))
    _remembered_chat_ids.add(chat.id)


async def track_bot_chat_membership(update: Update, context: ContextTypes.DEFAULT_TYPE):
    del context

    membership = update.my_chat_member

    if not membership or not membership.chat:
        return

    chat = membership.chat
    new_status = membership.new_chat_member.status

    if chat.type not in TRACKED_CHAT_TYPES:
        return

    if new_status in {"member", "administrator", "restricted"}:
        save_bot_chat(chat.id, chat.type, _get_chat_title(chat))
        return

    if new_status in {"left", "kicked"}:
        deactivate_bot_chat(chat.id)