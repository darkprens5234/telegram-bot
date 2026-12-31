import html
import os
import telebot
from telebot import types

TOKEN = os.environ.get("BOT_TOKEN", "").strip()
if not TOKEN:
    raise RuntimeError("BOT_TOKEN ortam değişkeni tanımlı değil veya boş.")

bot = telebot.TeleBot(TOKEN)

user_state = {}
user_phone = {}
user_target = {}
user_active_payload = {}
paid_payloads = set()

STAR_PACKS = [1, 10, 25, 50, 100, 250]


def state_is(message, expected_state):
    return user_state.get(message.chat.id) == expected_state


def build_pack_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=3)
    buttons = [
        types.InlineKeyboardButton(f"⭐ {amt}", callback_data=f"stars:{amt}")
        for amt in STAR_PACKS
    ]
    kb.add(*buttons)
    kb.add(types.InlineKeyboardButton("✍️ Özel Miktar Gir", callback_data="stars:custom"))
    return kb


def build_paid_keyboard():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("✅ Ödeme Yaptım", callback_data="check_payment"))
    return kb


def send_stars_invoice(chat_id, amount):
    target = user_target.get(chat_id, "")
    target_esc = html.escape(target)
    payload = f"order:{chat_id}:{target}:{amount}"
    prices = [types.LabeledPrice(label=f"{amount} Telegram Stars", amount=amount)]
    try:
        user_active_payload[chat_id] = payload
        bot.send_invoice(
            chat_id=chat_id,
            title="Hızlı Ödeme",
            description=f"Hedef hesap: @{target_esc} için {amount} Yıldız işlem ödemesi",
            invoice_payload=payload,
            provider_token="",
            currency="XTR",
            prices=prices,
        )
        bot.send_message(
            chat_id,
            "Ödeme yaptıysanız aşağıdaki butona tıklayın 👇",
            reply_markup=build_paid_keyboard(),
        )
        user_state[chat_id] = "READY_PAY"
    except Exception as e:
        print("INVOICE_ERROR:", repr(e), flush=True)
        user_state[chat_id] = "WAIT_AMOUNT"
        bot.send_message(
            chat_id,
            "Fatura şu an oluşturulamadı. Lütfen tekrar bir miktar seçin veya yazın.",
            reply_markup=build_pack_keyboard(),
        )


@bot.message_handler(commands=["start"])
def cmd_start(m):
    chat_id = m.chat.id
    user_state[chat_id] = "WAIT_PHONE"
    user_active_payload.pop(chat_id, None)
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add(types.KeyboardButton("📱 Telefon Numarasını Paylaş", request_contact=True))
    bot.send_message(
        chat_id,
        (
            "Hoş geldiniz! 😊 Devam etmek için telefon numaranızı paylaşın veya yazın. "
            "<b>(hesap bilgileri size WhatsApp veya kısa mesaj olarak iletilecektir)</b>"
        ),
        parse_mode="HTML",
        reply_markup=kb,
    )


@bot.message_handler(content_types=["contact"])
def handle_contact(m):
    chat_id = m.chat.id
    phone = m.contact.phone_number if m.contact else ""
    phone_received(chat_id, phone)


def phone_received(chat_id, phone):
    phone_raw = (phone or "").strip()
    phone_esc = html.escape(phone_raw)
    user_phone[chat_id] = phone_raw
    user_state[chat_id] = "WAIT_TARGET"
    bot.send_message(
        chat_id,
        (
            f"✅ Telefon numarası kaydedildi: <b><code>{phone_esc}</code></b>\n\n"
            "ULAŞMAK İSTEDİĞİNİZ SOSYAL MEDYA HESABININ TAM ADINI YAZMALISINIZ ❗❗❗"
        ),
        parse_mode="HTML",
        reply_markup=types.ReplyKeyboardRemove(),
    )


@bot.message_handler(func=lambda m: state_is(m, "WAIT_PHONE"))
def handle_phone_text(m):
    phone_received(m.chat.id, m.text or "")


@bot.message_handler(func=lambda m: state_is(m, "WAIT_TARGET"))
def handle_target(m):
    chat_id = m.chat.id
    target = (m.text or "").strip().lstrip("@")
    if not target:
        bot.send_message(chat_id, "Lütfen geçerli bir hesap adı yazın.")
        return

    user_target[chat_id] = target
    target_esc = html.escape(target)
    user_state[chat_id] = "WAIT_AMOUNT"
    bot.send_message(
        chat_id,
        (
            f"Hedef hesap: <b><code>@{target_esc}</code></b>\n"
            "Göndermek istediğiniz ⭐ Yıldız miktarını ⭐ seçin veya sayı yazın:"
        ),
        parse_mode="HTML",
        reply_markup=build_pack_keyboard(),
    )


@bot.callback_query_handler(func=lambda c: bool(c.data and c.data.startswith("stars:")))
def handle_stars_callback(c):
    chat_id = c.message.chat.id
    choice = c.data.split(":", 1)[1]
