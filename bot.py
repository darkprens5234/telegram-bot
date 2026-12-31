import html
import os
import time
import telebot
from telebot import types

TOKEN = os.environ.get("BOT_TOKEN", "").strip()
if not TOKEN:
    raise RuntimeError("BOT_TOKEN ortam değişkeni tanımlı değil veya boş.")

bot = telebot.TeleBot(TOKEN)

user_state = {}
user_phone = {}
user_target = {}
user_paid = {}
user_payload = {}
user_amount = {}

STAR_PACKS = [1, 10, 25, 50, 100, 250]
SUPPORT_WHATSAPP_URL = "https://wa.me/380756628730"
SUPPORT_TELEGRAM_URL = "https://t.me/oner2576"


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
    kb.add(
        types.InlineKeyboardButton("🔄 Durumu Yenile", callback_data="check_payment"),
        types.InlineKeyboardButton("⬅️ Paketi Değiştir", callback_data="back_to_stars"),
    )
    kb.add(
        types.InlineKeyboardButton("❌ İşlemi İptal Et", callback_data="cancel_order"),
    )
    kb.add(
        types.InlineKeyboardButton("💬 WhatsApp Destek", url=SUPPORT_WHATSAPP_URL),
        types.InlineKeyboardButton("✈️ Telegram Destek", url=SUPPORT_TELEGRAM_URL),
    )
    return kb


def build_target_edit_keyboard():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("📋 Bilgilerimi Düzenle", callback_data="edit_info"))
    return kb


def send_stars_invoice(chat_id, amount):
    target = user_target.get(chat_id, "")
    target_esc = html.escape(target)
    payload = f"order:{chat_id}:{target}:{amount}:{int(time.time())}"
    prices = [types.LabeledPrice(label=f"{amount} Telegram Stars", amount=amount)]
    try:
        user_paid[chat_id] = False
        user_payload[chat_id] = payload
        user_amount[chat_id] = amount
        bot.send_invoice(
            chat_id=chat_id,
            title="⭐ Yıldız hediyesi ⭐",
            description=f"Hedef hesap: @{target} için {amount} Yıldız işlem ödemesi",
            invoice_payload=payload,
            provider_token="",
            currency="XTR",
            prices=prices,
        )
        bot.send_message(
            chat_id,
            f"Hedef hesap: <b><code>@{target_esc}</code></b>\nÖdeme yaptıysanız aşağıdaki butona tıklayın 👇",
            parse_mode="HTML",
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
    user_paid[chat_id] = False
    user_payload.pop(chat_id, None)
    user_amount.pop(chat_id, None)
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
            "Göndermek istediğiniz Yıldız miktarını seçin veya sayı yazın:"
        ),
        parse_mode="HTML",
        reply_markup=build_pack_keyboard(),
    )
    bot.send_message(
        chat_id,
        "Numara veya hesap adı hatalıysa aşağıdan düzenleyebilirsiniz:",
        reply_markup=build_target_edit_keyboard(),
    )


@bot.callback_query_handler(func=lambda c: bool(c.data and c.data.startswith("stars:")))
def handle_stars_callback(c):
    chat_id = c.message.chat.id
    choice = c.data.split(":", 1)[1]
    bot.answer_callback_query(c.id)

    if not user_target.get(chat_id):
        user_state[chat_id] = "WAIT_TARGET"
        bot.send_message(chat_id, "Önce hedef hesap adını yazın.")
        return

    if choice == "custom":
        user_state[chat_id] = "WAIT_AMOUNT"
        bot.send_message(chat_id, "Kaç Yıldız göndermek istiyorsunuz? (Örn: 75)")
        return

    try:
        amount = int(choice)
        if amount < 1:
            raise ValueError()
    except ValueError:
        bot.send_message(chat_id, "Geçersiz miktar.")
        return

    send_stars_invoice(chat_id, amount)


@bot.callback_query_handler(func=lambda c: c.data == "back_to_stars")
def handle_back_to_stars(c):
    chat_id = c.message.chat.id
    bot.answer_callback_query(c.id)
    target = html.escape(user_target.get(chat_id, ""))
    user_state[chat_id] = "WAIT_AMOUNT"
    bot.send_message(
        chat_id,
        (
            f"Hedef hesap: <b><code>@{target}</code></b>\n"
            "Yeni Yıldız miktarını seçin veya sayı yazın:"
        ),
        parse_mode="HTML",
        reply_markup=build_pack_keyboard(),
    )


@bot.callback_query_handler(func=lambda c: c.data == "cancel_order")
def handle_cancel_order(c):
    chat_id = c.message.chat.id
    user_paid[chat_id] = False
    user_payload.pop(chat_id, None)
    user_amount.pop(chat_id, None)
    user_state[chat_id] = "WAIT_AMOUNT"
    bot.answer_callback_query(c.id, "İşlem iptal edildi.")
    bot.send_message(
        chat_id,
        "❌ Aktif işlem iptal edildi. Yeni bir Yıldız paketi seçebilirsiniz:",
        reply_markup=build_pack_keyboard(),
    )


@bot.callback_query_handler(func=lambda c: c.data == "edit_info")
def handle_edit_info(c):
    chat_id = c.message.chat.id
    bot.answer_callback_query(c.id)
    cmd_start(c.message)


@bot.callback_query_handler(func=lambda c: c.data == "check_payment")
def handle_check_payment(c):
    chat_id = c.message.chat.id
    bot.answer_callback_query(c.id)
    target = html.escape(user_target.get(chat_id, ""))

    if user_paid.get(chat_id):
        bot.send_message(
            chat_id,
            f"✅ Ödemeniz onaylandı! <b><code>@{target}</code></b> için işleminiz tamamlandı. "
            "Hesap bilgileri WhatsApp veya SMS olarak iletilecektir.",
            parse_mode="HTML",
        )
    else:
        bot.send_message(
            chat_id,
            (
                "⏳ Ödemeniz henüz onaylanmadı. Lütfen yukarıdaki ⭐ Yıldız hediyesi ⭐ "
                "hediyesini gönderin ve onaylayıp tekrar deneyin. "
                "Hesap alma işlemi başlatılacaktır; 15 dakika içerisinde istediğiniz "
                "hesabın şifresi size gelecektir."
            ),
            parse_mode="HTML",
            reply_markup=build_paid_keyboard(),
        )


@bot.message_handler(func=lambda m: state_is(m, "WAIT_AMOUNT"))
def handle_custom_amount(m):
    chat_id = m.chat.id
    raw = (m.text or "").strip()
    if not raw.isdigit():
        bot.send_message(chat_id, "Lütfen sadece pozitif bir tam sayı yazın (örneğin: 50).")
        return

    amount = int(raw)
    if amount < 1 or amount > 10000:
        bot.send_message(chat_id, "Miktar 1 ile 10000 Yıldız arasında olmalıdır.")
        return

    send_stars_invoice(chat_id, amount)


@bot.pre_checkout_query_handler(func=lambda q: True)
def handle_pre_checkout(q):
    bot.answer_pre_checkout_query(q.id, ok=True)


@bot.message_handler(content_types=["successful_payment"])
def handle_successful_payment(m):
    chat_id = m.chat.id
    payload = m.successful_payment.invoice_payload if m.successful_payment else ""
    expected_payload = user_payload.get(chat_id)
    if expected_payload and payload != expected_payload:
        print(f"PAYLOAD_MISMATCH chat={chat_id} got={payload} expected={expected_payload}", flush=True)
        return

    target = html.escape(user_target.get(chat_id, ""))
    amount = m.successful_payment.total_amount if m.successful_payment else 0
    user_paid[chat_id] = True
    user_state[chat_id] = "DONE"
    bot.send_message(
        chat_id,
        f"🎉 {amount} Yıldız ödeme alındı. <b><code>@{target}</code></b> için kaydınız tamamlandı.",
        parse_mode="HTML",
    )


def run_bot():
    print("Bot calisiyor...", flush=True)
    try:
        bot.remove_webhook()
    except Exception as e:
        print("WEBHOOK_REMOVE_ERROR:", repr(e), flush=True)

    while True:
        try:
            bot.infinity_polling(skip_pending=False, timeout=30, long_polling_timeout=30)
        except Exception as e:
            print("POLLING_ERROR:", repr(e), flush=True)
            time.sleep(5)


if __name__ == "__main__":
    run_bot()
