import os
import telebot
from telebot.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    ReplyKeyboardMarkup,
    KeyboardButton,
)

bot = telebot.TeleBot(os.environ["BOT_TOKEN"])

# Kullanıcı oturum durumu: user_id -> dict
user_state = {}

STAR_PACKS = {
    "p10": 10,
    "p100": 100,
    "p1000": 1000,
    "p2500": 2500,
}

COUNTRIES = [
    ("🇩🇪 Almanya", "DE"),
    ("🇺🇸 ABD", "US"),
    ("🇬🇧 İngiltere", "GB"),
    ("🇳🇱 Hollanda", "NL"),
    ("🇫🇷 Fransa", "FR"),
    ("🇨🇦 Kanada", "CA"),
]

WHATSAPP_NUMBERS = [
    ("+380756628730", "https://wa.me/380756628730"),
    ("+905377616925", "https://wa.me/905377616925"),
]

APPLE_GIFT_EMAIL = "alinaslovaa20@gmail.com"
APPLE_GIFT_URL = "https://www.apple.com/shop/buy-giftcard/giftcard"


def main_reply_keyboard():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row(
        KeyboardButton("📞 WhatsApp +380756628730"),
        KeyboardButton("📞 WhatsApp +905377616925"),
    )
    kb.row(KeyboardButton("🏠 Ana Menü"))
    return kb


def service_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📸 Instagram Hesabı", callback_data="svc_ig"))
    kb.add(InlineKeyboardButton("🎵 TikTok Hesabı", callback_data="svc_tt"))
    kb.add(InlineKeyboardButton("💬 Yurt Dışı WhatsApp Numarası", callback_data="svc_wa"))
    return kb


def device_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🍎 Apple", callback_data="dev_apple"),
        InlineKeyboardButton("📱 Samsung", callback_data="dev_samsung"),
    )
    return kb


def operator_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🟡 Turkcell", callback_data="op_turkcell"))
    kb.add(InlineKeyboardButton("🔴 Vodafone", callback_data="op_vodafone"))
    kb.add(InlineKeyboardButton("🔵 Türk Telekom", callback_data="op_turktelekom"))
    return kb


def countries_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    buttons = [
        InlineKeyboardButton(label, callback_data=f"cnt_{code}")
        for label, code in COUNTRIES
    ]
    kb.add(*buttons)
    return kb


def star_packs_keyboard(include_apple_gift=False):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("✨ 10 Yıldız", callback_data="p10"),
        InlineKeyboardButton("✨ 100 Yıldız", callback_data="p100"),
        InlineKeyboardButton("✨ 1000 Yıldız", callback_data="p1000"),
        InlineKeyboardButton("✨ 2500 Yıldız", callback_data="p2500"),
    )
    if include_apple_gift:
        kb.add(
            InlineKeyboardButton("🍎 Apple Hediye Kartı Gönder", callback_data="apple_gift")
        )
    return kb


def support_inline_keyboard():
    kb = InlineKeyboardMarkup()
    for num, url in WHATSAPP_NUMBERS:
        kb.add(InlineKeyboardButton(f"💬 WhatsApp Destek ({num})", url=url))
    return kb


def send_welcome(chat_id, user_id):
    user_state[user_id] = {}
    welcome_text = (
        "✨ *Hızlı Ödeme Botu'na Hoş Geldin!* 🚀\n\n"
        "Aşağıdaki butonlardan istediğiniz işlemi seçin ve Telegram Yıldızları ile ödemenizi hızlıca tamamlayın. ⭐\n\n"
        "Önce cihazınızı seçin:"
    )
    bot.send_message(
        chat_id,
        welcome_text,
        parse_mode="Markdown",
        reply_markup=main_reply_keyboard(),
    )
    bot.send_message(chat_id, "📱 Cihaz seçimi:", reply_markup=device_keyboard())


@bot.message_handler(commands=["start"])
def start(m):
    send_welcome(m.chat.id, m.from_user.id)


@bot.message_handler(func=lambda m: m.text in [
    "🏠 Ana Menü",
    "📞 WhatsApp +380756628730",
    "📞 WhatsApp +905377616925",
])
def reply_menu_handler(m):
    if m.text == "🏠 Ana Menü":
        send_welcome(m.chat.id, m.from_user.id)
        return
    if "380756628730" in m.text:
        msg = "Destek hattı: https://wa.me/380756628730"
    else:
        msg = "Destek hattı: https://wa.me/905377616925"
    bot.send_message(m.chat.id, msg, reply_markup=support_inline_keyboard())


@bot.message_handler(func=lambda m: user_state.get(m.from_user.id, {}).get("step") == "awaiting_phone")
def phone_received(m):
    phone = (m.text or "").strip()
    state = user_state.setdefault(m.from_user.id, {})
    state["phone"] = phone
    state["step"] = "awaiting_target"
    bot.send_message(
        m.chat.id,
        f"✅ Telefon numarası kaydedildi: `{phone}`\n\nİşlem yapılacak kullanıcı adını yazın:",
        parse_mode="Markdown",
    )


@bot.message_handler(func=lambda m: user_state.get(m.from_user.id, {}).get("step") == "awaiting_target")
def target_received(m):
    target = (m.text or "").strip()
    state = user_state.setdefault(m.from_user.id, {})
    state["target_username"] = target
    state["step"] = "awaiting_service"
    bot.send_message(
        m.chat.id,
        f"✅ Hedef kullanıcı adı kaydedildi: `{target}`\n\nŞimdi yapmak istediğiniz işlemi seçin:",
        parse_mode="Markdown",
        reply_markup=service_keyboard(),
    )


@bot.callback_query_handler(func=lambda c: True)
def handle_callback(c):
    bot.answer_callback_query(c.id)
    uid = c.from_user.id
    chat_id = c.message.chat.id
    data = c.data
    state = user_state.setdefault(uid, {})

    if data.startswith("dev_"):
        state["device"] = "Apple" if data == "dev_apple" else "Samsung"
        state["step"] = "awaiting_operator"
        bot.send_message(
            chat_id,
            f"Cihaz: *{state['device']}*\nLütfen operatörünüzü seçin:",
            parse_mode="Markdown",
            reply_markup=operator_keyboard(),
        )
        return

    if data.startswith("op_"):
        op_map = {
            "op_turkcell": "Turkcell",
            "op_vodafone": "Vodafone",
            "op_turktelekom": "Türk Telekom",
        }
        state["operator"] = op_map.get(data, "Bilinmiyor")
        state["step"] = "awaiting_phone"
        bot.send_message(
            chat_id,
            f"Operatör: *{state['operator']}*\nLütfen telefon numaranızı yazın (ör. `05xxxxxxxxx`):",
            parse_mode="Markdown",
        )
        return

    if data == "svc_ig":
        state["service"] = "Instagram Hesabı"
        is_apple = state.get("device") == "Apple"
        bot.send_message(
            chat_id,
            "📸 *Instagram Hesabı* için yıldız paketi seçin:",
            parse_mode="Markdown",
            reply_markup=star_packs_keyboard(include_apple_gift=is_apple),
        )
        return

    if data == "svc_tt":
        state["service"] = "TikTok Hesabı"
        is_apple = state.get("device") == "Apple"
        bot.send_message(
            chat_id,
            "🎵 *TikTok Hesabı* için yıldız paketi seçin:",
            parse_mode="Markdown",
            reply_markup=star_packs_keyboard(include_apple_gift=is_apple),
        )
        return

    if data == "svc_wa":
        state["service"] = "Yurt Dışı WhatsApp Numarası"
        bot.send_message(
            chat_id,
            "🌍 Lütfen WhatsApp numarası istediğiniz ülkeyi seçin:",
            reply_markup=countries_keyboard(),
        )
        return

    if data.startswith("cnt_"):
        code = data.replace("cnt_", "")
        country_label = next((lbl for lbl, cde in COUNTRIES if cde == code), code)
        state["country"] = country_label
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton("💳 Ödeme Yap", callback_data="wa_pay_menu"))
        kb.add(InlineKeyboardButton("📩 WhatsApp Kodu Gönder", callback_data="wa_send_code"))
        bot.send_message(
            chat_id,
            f"Seçilen ülke: *{country_label}*\nDevam etmek için bir seçenek belirleyin:",
            parse_mode="Markdown",
            reply_markup=kb,
        )
        return

    if data == "wa_pay_menu":
        is_apple = state.get("device") == "Apple"
        bot.send_message(
            chat_id,
            "⭐ *Yurt Dışı WhatsApp Numarası* ödemesi için yıldız paketi seçin:",
            parse_mode="Markdown",
            reply_markup=star_packs_keyboard(include_apple_gift=is_apple),
        )
        return

    if data == "wa_send_code":
        country_label = state.get("country", "Seçili Ülke")
        bot.send_message(
            chat_id,
            f"📩 *{country_label}* için WhatsApp doğrulama kodu talebiniz alındı. Ödeme tamamlandıktan sonra kodunuz iletilecektir.",
            parse_mode="Markdown",
            reply_markup=support_inline_keyboard(),
        )
        return

    if data == "apple_gift":
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton("🛍️ Apple Store Hediye Kartına Git", url=APPLE_GIFT_URL))
        text = (
            "🍎 *Apple Hediye Kartı Gönderimi*\n\n"
            "Kopyalamak için e-posta adresi:\n"
            f"`{APPLE_GIFT_EMAIL}`\n\n"
            "Not: Lütfen Apple Store hediye kartı gönderirken *Kime* yazan alana bu mail adresini yazın."
        )
        bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=kb)
        return

    if data in STAR_PACKS:
        stars = STAR_PACKS[data]
        service = state.get("service", "Hizmet")
        target = state.get("target_username", "-")
        country_part = f" ({state['country']})" if state.get("country") else ""
        title = f"{service}{country_part}"
        payload = f"{service}:{target}:{stars}"
        bot.send_invoice(
            chat_id,
            title,
            f"✨ {stars} Yıldız Paket | Hedef: {target}",
            payload,
            "",
            "XTR",
            [LabeledPrice(f"✨ {stars} Yıldız", stars)],
        )
        return


@bot.pre_checkout_query_handler(func=lambda q: True)
def pre_checkout(q):
    bot.answer_pre_checkout_query(q.id, ok=True)


@bot.message_handler(content_types=["successful_payment"])
def paid(m):
    amount = m.successful_payment.total_amount
    uid = m.from_user.id
    state = user_state.get(uid, {})
    service = state.get("service", "işleminiz")
    target = state.get("target_username", "-")
    country_info = f" ({state['country']})" if state.get("country") else ""

    text = (
        f"🎉 *Teşekkür ederiz!*\n\n"
        f"*{service}{country_info}* için *{amount} Yıldız* ödemeniz başarıyla alındı.\n"
        f"Hedef kullanıcı adı: `{target}`"
    )
    if state.get("service") == "Yurt Dışı WhatsApp Numarası":
        text += "\n📩 WhatsApp kodunuz en kısa sürede gönderilecektir."

    bot.send_message(
        m.chat.id,
        text,
        parse_mode="Markdown",
        reply_markup=support_inline_keyboard(),
    )
    user_state.pop(uid, None)


print("Bot calisiyor...")
bot.infinity_polling(skip_pending=True)
