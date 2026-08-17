import asyncio
import logging
from telegram import Update
from telegram.error import BadRequest, Forbidden, ChatMigrated, RetryAfter
from telegram.ext import ContextTypes

from config import ALLOWED_USERS
from database import (
    deactivate_bot_chat,
    set_broadcast,
    get_broadcast,
    remove_broadcast,
    get_all_chat_ids,
    replace_bot_chat,
)

logger = logging.getLogger(__name__)


def _should_deactivate_chat(error):
    message = str(error).lower()

    return any(text in message for text in [
        "chat not found",
        "bot was kicked",
        "bot is not a member",
        "user is deactivated",
        "forbidden",
    ])


def _extract_command_arg(text: str) -> str:
    """Extract argument from command string, working for both newline and space separators."""
    if not text:
        return ""
    if "\n" in text:
        return text.partition("\n")[2].strip()
    parts = text.split(maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else ""


async def _send_broadcast_item(bot, chat_id, broadcast_msg, file_id, media_type):
    if media_type == "photo" and file_id:
        return await bot.send_photo(
            chat_id=chat_id,
            photo=file_id,
            caption=broadcast_msg if broadcast_msg else None,
        )
    else:
        return await bot.send_message(
            chat_id=chat_id,
            text=broadcast_msg if broadcast_msg else "",
        )


async def setbroadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set broadcast message (text or photo with caption)"""
    if update.effective_user.id not in ALLOWED_USERS:
        return

    msg = ""
    file_id = ""
    media_type = "text"

    message = update.message
    if not message:
        return

    if message.photo:
        file_id = message.photo[-1].file_id
        media_type = "photo"
        msg = _extract_command_arg(message.caption or "")
    elif message.reply_to_message and message.reply_to_message.photo:
        file_id = message.reply_to_message.photo[-1].file_id
        media_type = "photo"
        arg = _extract_command_arg(message.text or "")
        msg = arg if arg else (message.reply_to_message.caption or "")
    else:
        msg = _extract_command_arg(message.text or "")

    if not msg and not file_id:
        await message.reply_text(
            "Usage:\n"
            "/setbroadcast <Broadcast Message>\n\n"
            "Or send/reply to an image with:\n"
            "/setbroadcast <Optional Caption>"
        )
        return

    set_broadcast(msg, file_id=file_id, media_type=media_type)

    if media_type == "photo":
        await message.reply_text(
            "✅ Broadcast image & message saved."
        )
    else:
        await message.reply_text(
            "✅ Broadcast message saved."
        )


async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send broadcast message to all tracked chats and pin where possible"""
    if update.effective_user.id not in ALLOWED_USERS:
        return

    broadcast_msg, file_id, media_type = get_broadcast()

    if not broadcast_msg and not file_id:
        await update.message.reply_text(
            "❌ Broadcast message not set."
        )
        return

    chat_ids = get_all_chat_ids()

    if not chat_ids:
        await update.message.reply_text(
            "❌ No chats available for broadcast."
        )
        return

    success_count = 0
    failed_count = 0
    pinned_count = 0
    pin_failed_count = 0

    for chat_id in chat_ids:
        await asyncio.sleep(0.05)  # Rate limiting prevention

        try:
            sent_message = await _send_broadcast_item(
                context.bot, chat_id, broadcast_msg, file_id, media_type
            )
            success_count += 1

            try:
                await context.bot.pin_chat_message(
                    chat_id=chat_id,
                    message_id=sent_message.message_id,
                    disable_notification=True,
                )
                pinned_count += 1
            except Exception as e:
                pin_failed_count += 1
                logger.warning("Failed to pin broadcast in %s: %s", chat_id, e)

        except RetryAfter as e:
            logger.warning("Rate limited by Telegram. Waiting %s seconds...", e.retry_after)
            await asyncio.sleep(e.retry_after)
            try:
                sent_message = await _send_broadcast_item(
                    context.bot, chat_id, broadcast_msg, file_id, media_type
                )
                success_count += 1
            except Exception as retry_err:
                failed_count += 1
                logger.error("Failed to send broadcast to %s after RetryAfter wait: %s", chat_id, retry_err)

        except ChatMigrated as e:
            replace_bot_chat(chat_id, e.new_chat_id)

            try:
                sent_message = await _send_broadcast_item(
                    context.bot, e.new_chat_id, broadcast_msg, file_id, media_type
                )
                success_count += 1

                try:
                    await context.bot.pin_chat_message(
                        chat_id=e.new_chat_id,
                        message_id=sent_message.message_id,
                        disable_notification=True,
                    )
                    pinned_count += 1
                except Exception as pin_error:
                    pin_failed_count += 1
                    logger.warning("Failed to pin broadcast in migrated chat %s: %s", e.new_chat_id, pin_error)
            except Exception as retry_error:
                failed_count += 1
                logger.error("Failed to resend broadcast to migrated chat %s: %s", e.new_chat_id, retry_error)

        except (Forbidden, BadRequest) as e:
            failed_count += 1

            if _should_deactivate_chat(e):
                deactivate_bot_chat(chat_id)

            logger.warning("Failed to send broadcast to %s: %s", chat_id, e)

        except Exception as e:
            failed_count += 1
            logger.error("Failed to send broadcast to %s: %s", chat_id, e)

    await update.message.reply_text(
        f"📢 Broadcast Complete\n\n"
        f"✅ Sent to: {success_count} chats\n"
        f"📌 Pinned in: {pinned_count} chats\n"
        f"⚠️ Pin failed: {pin_failed_count} chats\n"
        f"❌ Send failed: {failed_count} chats"
    )


async def removebroadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Remove broadcast message"""
    if update.effective_user.id not in ALLOWED_USERS:
        return

    remove_broadcast()

    await update.message.reply_text(
        "✅ Broadcast message removed."
    )


async def getbroadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View current broadcast message"""
    broadcast_msg, file_id, media_type = get_broadcast()

    if not broadcast_msg and not file_id:
        await update.message.reply_text(
            "❌ Broadcast message not set."
        )
        return

    media_info = "🖼 Image Attached: Yes\n" if media_type == "photo" and file_id else "📝 Text Only Broadcast\n"
    content = broadcast_msg if broadcast_msg else "(No caption text)"

    if media_type == "photo" and file_id:
        try:
            await update.message.reply_photo(
                photo=file_id,
                caption=(
                    f"📢 Current Broadcast Message\n\n"
                    f"{media_info}"
                    f"━━━━━━━━━━━━━━━━━━━━\n\n"
                    f"{content}\n\n"
                    f"━━━━━━━━━━━━━━━━━━━━"
                )
            )
            return
        except Exception:
            pass

    await update.message.reply_text(
        f"📢 Current Broadcast Message\n\n"
        f"{media_info}"
        f"━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{content}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━"
    )