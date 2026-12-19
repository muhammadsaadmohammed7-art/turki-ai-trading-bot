import os
from io import BytesIO
import telebot
from PIL import Image

BOT_TOKEN = os.environ.get("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN is missing in environment variables.")

bot = telebot.TeleBot(BOT_TOKEN)


def analyze_chart_trend(image_bytes: bytes) -> tuple[str, int, str]:
    img = Image.open(BytesIO(image_bytes)).convert("RGB")
    img = img.resize((360, 220))
    pixels = list(img.getdata())

    green_count = 0
    red_count = 0

    for r, g, b in pixels:
        if g - r > 28 and g - b > 20 and g > 70:
            green_count += 1
        elif r - g > 28 and r - b > 20 and r > 70:
            red_count += 1

    total = green_count + red_count
    if total < 40:
        return ("SIDEWAYS", 50, "لم تظهر ألوان شموع خضراء أو حمراء كافية.")

    green_ratio = green_count / total
    red_ratio = red_count / total
    diff = green_ratio - red_ratio
    confidence = min(85, max(53, int(55 + abs(diff) * 55)))

    if diff > 0.08:
        return ("UP", confidence, f"الأخضر {green_ratio * 100:.0f}% مقابل الأحمر {red_ratio * 100:.0f}%.")
    elif diff < -0.08:
        return ("DOWN", confidence, f"الأحمر {red_ratio * 100:.0f}% مقابل الأخضر {red_ratio * 100:.0f}%.")
    return ("SIDEWAYS", confidence, f"توازن بين الأخضر {green_ratio * 100:.0f}% والأحمر {red_ratio * 100:.0f}%.")


@bot.message_handler(commands=["start"])
def send_welcome(message):
    bot.reply_to(
        message,
        "أهلًا بك في TURKI AI TRADING 👋\nأرسل صورة الشارت وسأعطيك قراءة مبدئية (UP / DOWN).",
    )


@bot.message_handler(content_types=["photo"])
def handle_chart_photo(message):
    try:
        file_info = bot.get_file(message.photo[-1].file_id)
        downloaded_file = bot.download_file(file_info.file_path)

        with open("latest_chart.jpg", "wb") as f:
            f.write(downloaded_file)

        signal, confidence, reason = analyze_chart_trend(downloaded_file)

        reply = (
            f"📊 نتيجة التحليل المبدئي: *{signal}*\n"
            f"🎯 نسبة تقديرية: *{confidence}%*\n"
            f"📝 السبب: {reason}\n\n"
            "⚠️ تنبيه: هذا تحليل استرشادي مبدئي وليس توصية استثمارية أو مالية."
        )
        bot.reply_to(message, reply, parse_mode="Markdown")

    except Exception as e:
        bot.reply_to(message, f"حدث خطأ أثناء تحليل الصورة: {e}")


@bot.message_handler(func=lambda m: True)
def fallback(message):
    bot.reply_to(message, "من فضلك أرسل صورة شارت لتحليلها.")


print("TURKI AI TRADING bot is running...")
bot.infinity_polling(skip_pending=True)
