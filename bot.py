import os
import telebot
from telebot import types

TOKEN_RAW = os.environ.get("BOT_TOKEN", "")
TOKEN = TOKEN_RAW.strip()
if not TOKEN:
    raise RuntimeError("BOT_TOKEN ortam değişkeni tanımlı değil veya boş.")

bot = telebot.TeleBot(TOKEN)

user_state = {}
user_phone = {}
user_target = {}


@bot.message_handler(commands=["start"])
def cmd_start(m):
    chat_id = m.chat.id
    user_state[chat_id] = "WAIT_PHONE"
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add(types.KeyboardButton("📱 Telefon Numarasını Paylaş", request_contact=True))
    bot.send_message(
        chat_id,
        "Hoş geldiniz! Devam etmek için telefon numaranızı paylaşın veya yazın.",
        reply_markup=kb,
    )


@bot.message_handler(content_types=["contact"])
def handle_contact(m):
    chat_id = m.chat.id
    phone = m.contact.phone_number if m.contact else ""
    phone_received(chat_id, phone)


def phone_received(chat_id, phone):
    phone_clean = (phone or "").strip()
    user_phone[chat_id] = phone_clean
    user_state[chat_id] = "WAIT_TARGET"
    bot.send_message(
        chat_id,
        f"✅ Telefon numarası kaydedildi: `{phone_clean}`\n\nUlaşmak istediğiniz hesabın adını yazın:",
        parse_mode="Markdown",
        reply_markup=types.ReplyKeyboardRemove(),
    )


@bot.message_handler(func=lambda m: user_state.get(m.chat.id) == "WAIT_PHONE")
def handle_phone_text(m):
    phone_received(m.chat.id, m.text or "")


@bot.message_handler(func=lambda m: user_state.get(m.chat.id) == "WAIT_TARGET")
def handle_target(m):
    chat_id = m.chat.id
    target = (m.text or "").strip().lstrip("@")
    if not target:
        bot.send_message(chat_id, "Lütfen geçerli bir hesap adı yazın.")
        return

    user_target[chat_id] = target
    user_state[chat_id] = "READY_PAY"

    prices = [types.LabeledPrice(label="Hızlı İşlem (Stars)", amount=1)]
    try:
        bot.send_invoice(
            chat_id=chat_id,
            title="Hızlı Ödeme",
            description=f"Hedef hesap: @{target} için işlem ödemesi",
            invoice_payload=f"order:{chat_id}:{target}",
            provider_token="",
            currency="XTR",
            prices=prices,
        )
    except Exception as e:
        print("INVOICE_ERROR:", repr(e), flush=True)
        user_state[chat_id] = "WAIT_TARGET"
        bot.send_message(
            chat_id,
            "Ödeme ekranı şu an açılamadı. Lütfen hesap adını tekrar yazın.",
        )


@bot.pre_checkout_query_handler(func=lambda q: True)
def handle_pre_checkout(q):
    bot.answer_pre_checkout_query(q.id, ok=True)


@bot.message_handler(content_types=["successful_payment"])
def handle_successful_payment(m):
    chat_id = m.chat.id
    target = user_target.get(chat_id, "")
    user_state[chat_id] = "DONE"
    bot.send_message(
        chat_id,
        f"🎉 Ödeme alındı. @{target} için kaydınız tamamlandı.",
    )


if __name__ == "__main__":
    print("Bot calisiyor...", flush=True)
    bot.remove_webhook()
    bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=30)
