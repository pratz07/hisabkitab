import logging

import telegram
from telegram.error import Conflict
from telegram import BotCommand, MenuButtonCommands
from telegram.ext import (
    ApplicationBuilder,
    ChatMemberHandler,
    CommandHandler,
    MessageHandler,
    filters,
)

from config import TOKEN, ALLOWED_USERS
from database import init_db
from calculator import (
    calculate,
    paid,
    undo,
    total,
    myid,
)
from payment import (
    setpayment,
    payment,
    removepayment,
)
from pricelist import (
    setpricelist,
    pricelist,
    removepricelist,
)
from broadcast import (
    setbroadcast,
    broadcast,
    removebroadcast,
    getbroadcast,
)
from help import (
    help_command,
)
from handlers import (
    remember_chat,
    track_bot_chat_membership,
)

logging.basicConfig(
    format="%(message)s",
    level=logging.INFO
)

logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("telegram").setLevel(logging.WARNING)
logging.getLogger("apscheduler").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)


async def set_bot_commands(app):
    """Set bot commands that appear when user clicks /"""
    commands = [
        BotCommand("total", "View current total"),
        BotCommand("paid", "Mark as paid (reset to 0)"),
        BotCommand("undo", "Undo last entry"),
        BotCommand("myid", "View your user and chat ID"),
        BotCommand("payment", "View payment details"),
        BotCommand("setpayment", "Set payment details"),
        BotCommand("removepayment", "Remove payment details"),
        BotCommand("price", "View price list"),
        BotCommand("setpricelist", "Set price list"),
        BotCommand("removepricelist", "Remove price list"),
        BotCommand("broadcast", "Send broadcast to tracked chats"),
        BotCommand("setbroadcast", "Set broadcast message"),
        BotCommand("getbroadcast", "View broadcast message"),
        BotCommand("removebroadcast", "Remove broadcast message"),
        BotCommand("help", "Show all available commands"),
    ]

    await app.bot.set_my_commands(commands)

    await app.bot.set_chat_menu_button(
        chat_id=ALLOWED_USERS[0],
        menu_button=MenuButtonCommands()
    )

    logger.info("BOT USERNAME = %s", app.bot.username)
    logger.info("PYTHON-TELEGRAM-BOT VERSION = %s", telegram.__version__)
    logger.info("POLLING MODE ENABLED")
    logger.info("CALCULATOR MESSAGE HANDLER GROUP = 1")


def main():

    if not TOKEN:
        raise Exception("TOKEN not found!")

    init_db()

    app = ApplicationBuilder().token(TOKEN).build()

    async def _post_init(application):
        await application.bot.delete_webhook(drop_pending_updates=True)
        await set_bot_commands(application)

    app.post_init = _post_init

    app.add_handler(
        ChatMemberHandler(
            track_bot_chat_membership,
            ChatMemberHandler.MY_CHAT_MEMBER,
        ),
        group=-1,
    )

    app.add_handler(
        MessageHandler(
            filters.ALL,
            remember_chat,
        ),
        group=-1,
    )

    app.add_handler(CommandHandler("help", help_command))

    app.add_handler(CommandHandler("paid", paid))
    app.add_handler(CommandHandler("undo", undo))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("total", total))

    app.add_handler(CommandHandler("setpayment", setpayment))
    app.add_handler(CommandHandler("payment", payment))
    app.add_handler(CommandHandler("removepayment", removepayment))

    app.add_handler(CommandHandler("setpricelist", setpricelist))
    app.add_handler(CommandHandler("price", pricelist))
    app.add_handler(CommandHandler("pricelist", pricelist))
    app.add_handler(CommandHandler("removepricelist", removepricelist))

    app.add_handler(CommandHandler("setbroadcast", setbroadcast))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(CommandHandler("removebroadcast", removebroadcast))
    app.add_handler(CommandHandler("getbroadcast", getbroadcast))

    app.add_handler(
        MessageHandler(
            (filters.TEXT | filters.PHOTO | filters.VIDEO | filters.Document.ALL)
            & ~filters.COMMAND,
            calculate,
        ),
        group=1
    )

    logger.info("Bot is running...")

    try:
        app.run_polling()
    except Conflict:
        logger.error(
            "Another instance of this bot is already polling. Stop the other instance before starting this one."
        )
    except Exception:
        logger.exception("Unhandled exception while running polling loop.")


if __name__ == "__main__":
    main()