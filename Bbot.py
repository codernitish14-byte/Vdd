import yt_dlp
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from telegram.error import TimedOut, NetworkError

TOKEN = "8242502520:AAFGkVdfF6Gd4BbID_n5WHo85BhBjGdy7r8"

# Folder
DOWNLOAD_PATH = "downloads"
os.makedirs(DOWNLOAD_PATH, exist_ok=True)

# Temp user links
user_links = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🚀 **Welcome to TellInfo Bot!**\n\n"
        "🎬 Send me any *YouTube link* and I’ll download it for you!",
        parse_mode="Markdown"
    )

async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text

    if "youtube.com" in url or "youtu.be" in url:
        user_id = update.message.from_user.id
        user_links[user_id] = url

        keyboard = [
            [InlineKeyboardButton("🎥 360p", callback_data="360")],
            [InlineKeyboardButton("🎬 480p", callback_data="480")],
            [InlineKeyboardButton("📺 720p", callback_data="720")],
            [InlineKeyboardButton("🖥️ 1080p", callback_data="1080")]
        ]

        await update.message.reply_text(
            "✨ **Choose the video quality:**",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
    else:
        await update.message.reply_text("❌ Please send a valid YouTube link.")

def progress_hook(d):
    if d['status'] == 'downloading':
        print("Downloading:", d.get('_percent_str'))

async def quality_chosen(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    quality = query.data
    user_id = query.from_user.id
    url = user_links.get(user_id)

    await query.edit_message_text(
        f"📥 **Quality Selected:** `{quality}p`\n"
        "⏳ Downloading…",
        parse_mode="Markdown"
    )

    ydl_opts = {
        "format": f"bestvideo[height<={quality}]+bestaudio/best",
        "merge_output_format": "mp4",
        "progress_hooks": [progress_hook],
        "outtmpl": f"{DOWNLOAD_PATH}/%(title)s.%(ext)s"
    }

    file_path = None

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            file_path = ydl.prepare_filename(info)

        await query.message.reply_text("📤 Uploading video…")

        try:
            await context.bot.send_video(
                chat_id=query.message.chat_id,
                video=open(file_path, "rb"),
                supports_streaming=True,
                write_timeout=40,
                connect_timeout=40,
                pool_timeout=40
            )
        except (TimedOut, NetworkError):
            # TimedOut को suppress कर दिया — user को message नहीं जाएगा
            pass

        await query.message.reply_text("✅ **Download Complete! Enjoy!**", parse_mode="Markdown")

    except Exception as e:
        await query.message.reply_text(f"❌ Error: `{e}`", parse_mode="Markdown")

    try:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
    except:
        pass


app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT, handle_link))
app.add_handler(CallbackQueryHandler(quality_chosen))

app.run_polling()
