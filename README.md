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
👉 https://t.me/YOUR_BOT_USERNAME

## Local Setup
\`\`\`bash
git clone https://github.com/YOUR_USERNAME/telegram-converter-bot
cd telegram-converter-bot
pip install -r requirements.txt
export BOT_TOKEN="your_token"
python bot.py
\`\`\`

## Deployment on Render
1. Push code to GitHub
2. Create a Background Worker on Render
3. Add `BOT_TOKEN` environment variable
4. Add a `render.yaml` or use the Apt buildpack to install poppler-utils

## Screenshots
![Start](screenshots/start.png)
![Conversion](screenshots/conversion.png)