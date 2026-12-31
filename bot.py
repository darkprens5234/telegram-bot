import os
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice

bot = telebot.TeleBot(os.environ["BOT_TOKEN"])
orders = {}

@bot.message_handler(commands=["start"])
def start(m):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Instagram hesabı al", callback_data="ig"))
    kb.add(InlineKeyboardButton("TikTok hesabı al", callback_data="tt"))
    bot.send_message(m.chat.id, "Almak istediğin hesabı seç:", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data in ("ig", "tt"))
def pick(c):
    orders[c.from_user.id] = c.data
    bot.answer_callback_query(c.id)
    bot.send_message(c.message.chat.id, "Kullanıcı adını yaz:")

@bot.message_handler(func=lambda m: m.from_user.id in orders)
def invoice(m):
    platform = orders.pop(m.from_user.id)
    title = "Instagram Hesabı" if platform == "ig" else "TikTok Hesabı"
    bot.send_invoice(
        m.chat.id,
        title,
        m.text.strip(),
        f"{platform}:{m.text.strip()}",
        "",
        "XTR",
        [LabeledPrice(title, 1)],
    )

@bot.pre_checkout_query_handler(func=lambda q: True)
def pre_checkout(q):
    bot.answer_pre_checkout_query(q.id, ok=True)

@bot.message_handler(content_types=["successful_payment"])
def paid(m):
    bot.send_message(m.chat.id, "Ödeme alındı: " + m.successful_payment.invoice_payload)

print("Bot çalışıyor...")
bot.infinity_polling(skip_pending=True)
