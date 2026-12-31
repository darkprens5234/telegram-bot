import os
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice

bot = telebot.TeleBot(os.environ["BOT_TOKEN"])
orders = {}

STAR_PACKS = {
    "p10": 10,
    "p100": 100,
    "p1000": 1000,
    "p2500": 2500,
}

@bot.message_handler(commands=["start"])
def start(m):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Instagram Hesabı", callback_data="ig"))
    kb.add(InlineKeyboardButton("TikTok Hesabı", callback_data="tt"))
    bot.send_message(m.chat.id, "Almak istediğin platformu seç:", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: True)
def pick(c):
    bot.answer_callback_query(c.id)
    if c.data in STAR_PACKS:
        stars = STAR_PACKS[c.data]
        platform = orders.pop(c.from_user.id, "ig")
        title = "Instagram Hesabı" if platform == "ig" else "TikTok Hesabı"
        bot.send_invoice(
            c.message.chat.id,
            title,
            f"{stars} Yıldız",
            f"{platform}:{stars}",
            "",
            "XTR",
            [LabeledPrice(f"{stars} Yıldız", stars)],
        )
        return

    orders[c.from_user.id] = c.data
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("10 Yıldız", callback_data="p10"),
        InlineKeyboardButton("100 Yıldız", callback_data="p100"),
        InlineKeyboardButton("1000 Yıldız", callback_data="p1000"),
        InlineKeyboardButton("2500 Yıldız", callback_data="p2500"),
    )
    bot.send_message(c.message.chat.id, "Yıldız paketi seç:", reply_markup=kb)

@bot.pre_checkout_query_handler(func=lambda q: True)
def pre_checkout(q):
    bot.answer_pre_checkout_query(q.id, ok=True)

@bot.message_handler(content_types=["successful_payment"])
def paid(m):
    amount = m.successful_payment.total_amount
    bot.send_message(m.chat.id, f"Ödeme alındı: {amount} Yıldız.")

print("Bot calisiyor...")
bot.infinity_polling(skip_pending=True)
