import json
import os
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
    CallbackQueryHandler,
    ConversationHandler,
)

# ==========================
# CONFIGURATION
# ==========================
BOT_TOKEN = "8536588796:AAF0vKywooBvpWb07sMWmYE2UbBuGidcB90"
CHANNEL_USERNAME = "@wkuventroomchannel"
ADMIN_IDS = [1044308364, 5895839913]  # Admins
DATA_FILE = "data.json"

# ==========================
# DATA SAVE / LOAD
# ==========================
if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "r") as f:
        DATA = json.load(f)
else:
    DATA = {"vents": [], "comments": []}

def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(DATA, f, indent=4)

# ==========================
# HELPERS
# ==========================
def build_menu(buttons, n_cols):
    return [buttons[i:i + n_cols] for i in range(0, len(buttons), n_cols)]

def is_admin(user_id):
    return user_id in ADMIN_IDS

# ==========================
# CONVERSATION STATES
# ==========================
VENT_TEXT, VENT_IDENTITY, VENT_ALLOW_COMMENTS, VENT_TAGS, VENT_THREAD, VENT_PREVIEW = range(6)
COMMENT_TEXT, COMMENT_IDENTITY = range(2)

TAGS = [
    "Adult","Agitation","Family","Friendship","HealthComplications",
    "Melancholy","MentalIllness","Relationship","School",
    "SexualAssault","Teen"
]

# ==========================
# START / MENU
# ==========================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    buttons = [
        [InlineKeyboardButton("Start Vent", callback_data="start_vent")],
        [InlineKeyboardButton("My Profile", callback_data="my_profile")],
        [InlineKeyboardButton("Feedback", callback_data="feedback")],
        [InlineKeyboardButton("Help", callback_data="help")],
        [InlineKeyboardButton("About Us", callback_data="about_us")],
    ]
    await update.message.reply_text(
        "Welcome to the Safe Vent Bot 🦄",
        reply_markup=InlineKeyboardMarkup(build_menu(buttons, 1))
    )
    return ConversationHandler.END

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Step by step guide:\n1. Click Start Vent\n2. Send your vent\n"
        "3. Choose anonymous or show identity\n4. Select tags, comments, etc.\n"
        "Your vents are safe and anonymous!"
    )

# ==========================
# VENT FLOW
# ==========================
async def start_vent(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.message.reply_text("Please send your vent text (text + emojis allowed):")
    return VENT_TEXT

async def vent_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['vent_text'] = update.message.text
    buttons = [
        [InlineKeyboardButton("Show my identity", callback_data="show")],
        [InlineKeyboardButton("Hide my identity", callback_data="hide")]
    ]
    await update.message.reply_text("Choose identity option:", reply_markup=InlineKeyboardMarkup(buttons))
    return VENT_IDENTITY

async def vent_identity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data['vent_identity'] = query.data

    buttons = [
        [InlineKeyboardButton("No comments", callback_data="no")],
        [InlineKeyboardButton("Allow comments", callback_data="yes")]
    ]
    await query.message.reply_text("Do you want to allow comments?", reply_markup=InlineKeyboardMarkup(buttons))
    return VENT_ALLOW_COMMENTS

async def vent_allow_comments(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data['allow_comments'] = query.data

    buttons = [InlineKeyboardButton(tag, callback_data=tag) for tag in TAGS]
    await query.message.reply_text(
        "Select tags for your vent (click one):",
        reply_markup=InlineKeyboardMarkup(build_menu(buttons, 2))
    )
    return VENT_TAGS

async def vent_tags(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data['vent_tag'] = query.data

    buttons = [
        [InlineKeyboardButton("Yes", callback_data="yes_thread")],
        [InlineKeyboardButton("No", callback_data="no_thread")]
    ]
    await query.message.reply_text("Do you want to refer to a past vent (thread)?", reply_markup=InlineKeyboardMarkup(buttons))
    return VENT_THREAD

async def vent_thread(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data['vent_thread'] = query.data

    text = f"Preview:\n{context.user_data['vent_text']}\n"
    text += f"Identity: {context.user_data['vent_identity']}\n"
    text += f"Tag: {context.user_data['vent_tag']}\n"
    text += f"Comments allowed: {context.user_data['allow_comments']}\n"
    text += f"Thread: {context.user_data['vent_thread']}"

    buttons = [
        [InlineKeyboardButton("Send my vent", callback_data="send_vent")],
        [InlineKeyboardButton("Cancel", callback_data="cancel_vent")]
    ]
    await query.message.reply_text(text, reply_markup=InlineKeyboardMarkup(buttons))
    return VENT_PREVIEW

async def vent_preview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "send_vent":
        vent_data = {
            "user_id": query.from_user.id,
            "text": context.user_data['vent_text'],
            "identity": context.user_data['vent_identity'],
            "allow_comments": context.user_data['allow_comments'],
            "tag": context.user_data['vent_tag'],
            "thread": context.user_data['vent_thread'],
            "comments": []
        }
        DATA['vents'].append(vent_data)
        save_data()
        await context.bot.send_message(chat_id=CHANNEL_USERNAME, text=f"🦄 Anonymous Vent:\n\n{vent_data['text']}")
        await query.message.reply_text("✅ Vent sent for moderation!")
    else:
        await query.message.reply_text("❌ Vent canceled.")
    return ConversationHandler.END

# ==========================
# PROFILE / FEEDBACK / HELP / ABOUT
# ==========================
async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.callback_query.from_user.id
    vents_count = sum(1 for v in DATA['vents'] if v['user_id'] == user_id)
    comments_count = sum(1 for c in DATA['comments'] if c['user_id'] == user_id)
    await update.callback_query.message.reply_text(
        f"🦄 Profile\nVents: {vents_count}\nComments: {comments_count}"
    )

async def feedback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.message.reply_text("Please send your feedback:")

async def about(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.message.reply_text(
        "This bot allows anonymous venting safely. All vents are posted anonymously to the channel."
    )

# ==========================
# APPLICATION
# ==========================
async def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_vent, pattern="start_vent")],
        states={
            VENT_TEXT: [MessageHandler(filters.TEXT & ~filters.COMMAND, vent_text)],
            VENT_IDENTITY: [CallbackQueryHandler(vent_identity)],
            VENT_ALLOW_COMMENTS: [CallbackQueryHandler(vent_allow_comments)],
            VENT_TAGS: [CallbackQueryHandler(vent_tags)],
            VENT_THREAD: [CallbackQueryHandler(vent_thread)],
            VENT_PREVIEW: [CallbackQueryHandler(vent_preview)]
        },
        fallbacks=[]
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(conv_handler)
    app.add_handler(CallbackQueryHandler(profile, pattern="my_profile"))
    app.add_handler(CallbackQueryHandler(feedback, pattern="feedback"))
    app.add_handler(CallbackQueryHandler(about, pattern="about_us"))

    print("Bot is running…")
    await app.run_polling()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
