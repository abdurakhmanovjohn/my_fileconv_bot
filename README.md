# Telegram File Converter Bot

A cloud-deployed Telegram bot that converts files between common formats.

## Features
- Image format conversion (JPG, PNG, WEBP, BMP)
- PDF to images
- Images to PDF
- Text files to PDF

## Tech Stack
- Python 3.11
- pyTelegramBotAPI
- Pillow, pypdf, pdf2image, reportlab
- Hosted on Render.com (Background Worker)

## Live Bot
👉 https://t.me/my_fileconv_bot

## Local Setup
\`\`\`bash
git clone https://github.com/YOUR_USERNAME/telegram-converter-bot
cd telegram-converter-bot
pip install -r requirements.txt
export BOT_TOKEN
python bot.py
\`\`\`
