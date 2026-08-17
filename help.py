from telegram import Update
from telegram.ext import ContextTypes

from config import ALLOWED_USERS


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Display all available commands"""
    
    help_text = """
🤖 *Alyan Gamer Bot - Commands*

━━━━━━━━━━━━━━━━━━━━

*💰 Calculator Commands:*
/total - View current total
/paid - Mark as paid (reset to 0)
/undo - Undo last entry
/myid - View your user and chat ID

*💳 Payment Commands:*
/setpayment - Set payment details
/payment - View payment details
/removepayment - Remove payment details

*📋 Price List Commands:*
/setpricelist - Set price list
/price - View price list
/pricelist - View price list
/removepricelist - Remove price list

*📢 Broadcast Commands:*
/setbroadcast - Set broadcast message/image
/getbroadcast - View current broadcast message & image
/broadcast - Send broadcast to all tracked chats
/removebroadcast - Remove broadcast message & image

/help - Show this help message

━━━━━━━━━━━━━━━━━━━━

*📝 Usage Examples:*

*Calculator:*
Just send a number or expression to add it to the total.
Examples: `100`, `50.5`, `100+50`

*Payment Details:*
`/setpayment`
Account: John Doe
Bank: XYZ Bank
UPI: john@upi

*Price List:*
`/setpricelist`
Item 1: $10
Item 2: $20
Item 3: $30

*Broadcast (Text or Image):*
• Text only: `/setbroadcast Important announcement!`
• Image: Upload photo with caption `/setbroadcast Special offer!` or reply to a photo with `/setbroadcast`

━━━━━━━━━━━━━━━━━━━━

© Alyan Gamer Bot v1.5
"""
    
    await update.message.reply_text(
        help_text,
        parse_mode="Markdown"
    )