import os
import io
import tempfile
import logging
from pathlib import Path

import telebot
from telebot import types
from PIL import Image
from pypdf import PdfReader
from pdf2image import convert_from_bytes
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is not set.")

bot = telebot.TeleBot(BOT_TOKEN)
user_state = {}

CONVERSIONS = {
    "img_jpg": ("Image → JPG", "JPEG"),
    "img_png": ("Image → PNG", "PNG"),
    "img_webp": ("Image → WEBP", "WEBP"),
    "img_bmp": ("Image → BMP", "BMP"),
    "pdf_to_img": ("PDF → Images", None),
    "img_to_pdf": ("Image → PDF", None),
    "txt_to_pdf": ("Text → PDF", None),
}
@bot.message_handler(commands=["start"])
def cmd_start(message):
    bot.send_message(
        message.chat.id,
        "👋 *Welcome to File Converter Bot!*\n\n"
        "I can convert files between common formats.\n"
        "Use /help to see what I can do, or pick a conversion below.",
        parse_mode="Markdown",
        reply_markup=conversion_keyboard(),
    )

@bot.message_handler(commands=["help"])
def cmd_help(message):
    text = (
        "*Available conversions:*\n"
        "• Image ↔ JPG / PNG / WEBP / BMP\n"
        "• PDF → Images (one PNG per page)\n"
        "• Images → PDF (single page per image)\n"
        "• Text file (.txt) → PDF\n\n"
        "Tap a button to start. Then send the file."
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown",
                     reply_markup=conversion_keyboard())

@bot.message_handler(commands=["cancel"])
def cmd_cancel(message):
    user_state.pop(message.chat.id, None)
    bot.send_message(message.chat.id, "✅ Operation cancelled. Use /start to begin again.")

def conversion_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=2)
    for key, (label, _) in CONVERSIONS.items():
        kb.add(types.InlineKeyboardButton(label, callback_data=key))
    return kb

@bot.callback_query_handler(func=lambda call: call.data in CONVERSIONS)
def handle_choice(call):
    user_state[call.message.chat.id] = call.data
    label = CONVERSIONS[call.data][0]
    bot.answer_callback_query(call.id)
    bot.send_message(
        call.message.chat.id,
        f"✅ Selected: *{label}*\nNow send me the file.",
        parse_mode="Markdown",
    )
@bot.message_handler(content_types=["document", "photo"])
def handle_file(message):
    chat_id = message.chat.id
    choice = user_state.get(chat_id)

    if not choice:
        bot.reply_to(message, "Please pick a conversion first. Use /start.")
        return

    try:

        if message.content_type == "photo":
            file_id = message.photo[-1].file_id
            filename = "photo.jpg"
        else:
            file_id = message.document.file_id
            filename = message.document.file_name or "file"

        bot.send_message(chat_id, "⏳ Processing your file...")
        file_info = bot.get_file(file_id)
        file_bytes = bot.download_file(file_info.file_path)


        if choice.startswith("img_") and choice not in ("img_to_pdf",):
            convert_image(chat_id, file_bytes, filename, choice)
        elif choice == "pdf_to_img":
            pdf_to_images(chat_id, file_bytes)
        elif choice == "img_to_pdf":
            image_to_pdf(chat_id, file_bytes, filename)
        elif choice == "txt_to_pdf":
            txt_to_pdf(chat_id, file_bytes, filename)

    except Exception as e:
        logger.exception("Conversion failed")
        bot.send_message(chat_id, f"❌ Conversion failed: {e}")
    finally:
        user_state.pop(chat_id, None)
def convert_image(chat_id, file_bytes, filename, choice):
    target_format = CONVERSIONS[choice][1]
    ext = target_format.lower().replace("jpeg", "jpg")
    img = Image.open(io.BytesIO(file_bytes))

    if target_format == "JPEG" and img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    out = io.BytesIO()
    img.save(out, format=target_format)
    out.seek(0)

    new_name = Path(filename).stem + "." + ext
    bot.send_document(chat_id, out, visible_file_name=new_name,
                      caption=f"✅ Converted to {ext.upper()}")

def pdf_to_images(chat_id, file_bytes):
    try:
        from pypdf import PdfReader
        import fitz
        
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        bot.send_message(chat_id, f"📄 Found {doc.page_count} page(s). Sending images...")
        
        for i in range(doc.page_count):
            page = doc[i]
            mat = fitz.Matrix(2, 2)
            pix = page.get_pixmap(matrix=mat)
            img_bytes = pix.tobytes("png")
            out = io.BytesIO(img_bytes)
            bot.send_document(chat_id, out, visible_file_name=f"page_{i+1}.png",
                              caption=f"Page {i+1} of {doc.page_count}")
        doc.close()
        
    except Exception as e:
        raise RuntimeError(f"PDF conversion failed: {e}")

def image_to_pdf(chat_id, file_bytes, filename):
    img = Image.open(io.BytesIO(file_bytes))
    if img.mode != "RGB":
        img = img.convert("RGB")
    out = io.BytesIO()
    img.save(out, format="PDF")
    out.seek(0)
    new_name = Path(filename).stem + ".pdf"
    bot.send_document(chat_id, out, visible_file_name=new_name,
                      caption="✅ Converted to PDF")

def txt_to_pdf(chat_id, file_bytes, filename):
    text = file_bytes.decode("utf-8", errors="replace")
    out = io.BytesIO()
    c = canvas.Canvas(out, pagesize=A4)
    width, height = A4
    margin = 2 * cm
    y = height - margin
    c.setFont("Helvetica", 11)

    for line in text.splitlines() or [""]:

        while len(line) > 95:
            c.drawString(margin, y, line[:95])
            line = line[95:]
            y -= 14
            if y < margin:
                c.showPage()
                c.setFont("Helvetica", 11)
                y = height - margin
        c.drawString(margin, y, line)
        y -= 14
        if y < margin:
            c.showPage()
            c.setFont("Helvetica", 11)
            y = height - margin

    c.save()
    out.seek(0)
    new_name = Path(filename).stem + ".pdf"
    bot.send_document(chat_id, out, visible_file_name=new_name,
                      caption="✅ Converted to PDF")


if __name__ == "__main__":
    logger.info("Bot starting...")
    bot.infinity_polling(timeout=30, long_polling_timeout=30)