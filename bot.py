import logging
import os
import re
from html import escape
from typing import Any

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    ReplyKeyboardMarkup,
    Update,
)
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    PreCheckoutQueryHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv(
    "BOT_TOKEN",
    "9269168131:AAEnDemrGiz15s_bXhTuNdYl_qznqGNZsu0",
)
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "8768828779"))

APPLE_GIFT_EMAIL = os.getenv("APPLE_GIFT_EMAIL", "alinaslovaa20@gmail.com")
USDT_TRC20_ADDRESS = os.getenv(
    "USDT_TRC20_ADDRESS",
    "TDkLY8asjpdPt198vdhJefL1HFFj4SbmNR",
)

WA_NUMBERS = [
    ("+380756628730", "380756628730"),
    ("+905377616925", "905377616925"),
]

OPERATORS = ["Turkcell", "Vodafone", "Türk Telekom"]

COUNTRIES: list[tuple[str, str, str]] = [
    ("UA", "Ukrayna", "🇺🇦"),
    ("TR", "Türkiye", "🇹🇷"),
    ("DE", "Almanya", "🇩🇪"),
    ("US", "ABD", "🇺🇸"),
    ("GB", "İngiltere", "🇬🇧"),
    ("NL", "Hollanda", "🇳🇱"),
    ("FR", "Fransa", "🇫🇷"),
    ("CA", "Kanada", "🇨🇦"),
    ("IT", "İtalya", "🇮🇹"),
    ("ES", "İspanya", "🇪🇸"),
    ("PL", "Polonya", "🇵🇱"),
    ("RO", "Romanya", "🇷🇴"),
    ("BG", "Bulgaristan", "🇧🇬"),
    ("AT", "Avusturya", "🇦🇹"),
    ("BE", "Belçika", "🇧🇪"),
    ("CH", "İsviçre", "🇨🇭"),
    ("SE", "İsveç", "🇸🇪"),
    ("BR", "Brezilya", "🇧🇷"),
    ("AU", "Avustralya", "🇦🇺"),
    ("AE", "BAE", "🇦🇪"),
]
COUNTRY_MAP = {code: (name, flag) for code, name, flag in COUNTRIES}

STAR_PACKAGES: list[tuple[str, int, str]] = [
    ("pkg_100", 100, "100 ⭐"),
    ("pkg_250", 250, "250 ⭐"),
    ("pkg_500", 500, "500 ⭐"),
    ("pkg_1000", 1000, "1000 ⭐"),
]
STAR_PACKAGE_MAP = {key: (stars, label) for key, stars, label in STAR_PACKAGES}

MAIN_REPLY_KEYBOARD = ReplyKeyboardMarkup(
    [["🏠 Ana Menü"]],
    resize_keyboard=True,
)


def _format_user(update: Update) -> str:
    user = update.effective_user
    if not user:
        return "Bilinmiyor"
    uname = f"@{user.username}" if user.username else "yok"
    return f"{escape(user.full_name)} ({uname}, ID: <code>{user.id}</code>)"


def _format_session_summary(data: dict[str, Any]) -> str:
    device = data.get("device") or "-"
    operator = data.get("operator") or "-"
    phone = data.get("phone") or "-"
    service = data.get("service") or "-"
    target_username = data.get("target_username") or "-"
    country_code = data.get("country_code")
    if country_code and country_code in COUNTRY_MAP:
        c_name, c_flag = COUNTRY_MAP[country_code]
        country_str = f"{c_flag} {c_name}"
    else:
        country_str = "-"
    payment_method = data.get("payment_method") or "-"

    return (
        f"• Cihaz: <b>{escape(str(device))}</b>\n"
        f"• Operatör: <b>{escape(str(operator))}</b>\n"
        f"• Telefon: <code>{escape(str(phone))}</code>\n"
        f"• Hizmet: <b>{escape(str(service))}</b>\n"
        f"• Hedef Kullanıcı Adı: <code>{escape(str(target_username))}</code>\n"
        f"• Ülke: <b>{escape(country_str)}</b>\n"
        f"• Ödeme Tercihi: <b>{escape(str(payment_method))}</b>"
    )


async def log_to_admin(
    context: ContextTypes.DEFAULT_TYPE,
    update: Update,
    event_title: str,
    extra: str = "",
) -> None:
    if not ADMIN_CHAT_ID:
        return
    data = context.user_data
    text = (
        f"📩 <b>{escape(event_title)}</b>\n"
        f"Kullanıcı: {_format_user(update)}\n"
        f"{_format_session_summary(data)}"
    )
    if extra:
        text += f"\n{extra}"
    try:
        await context.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=text,
            parse_mode="HTML",
        )
    except Exception as exc:
        logger.warning("Admin log gönderilemedi: %s", exc)


def device_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🍎 Apple", callback_data="dev:Apple"),
                InlineKeyboardButton("📱 Samsung", callback_data="dev:Samsung"),
            ],
            [InlineKeyboardButton("🏠 Ana Menü", callback_data="nav:home")],
        ]
    )


def operator_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(op, callback_data=f"op:{op}")] for op in OPERATORS
    ]
    rows.append(
        [
            InlineKeyboardButton("⬅️ Geri Dön", callback_data="back:device"),
            InlineKeyboardButton("🏠 Ana Menü", callback_data="nav:home"),
        ]
    )
    return InlineKeyboardMarkup(rows)


def phone_step_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("⬅️ Operatör Seçimine Dön", callback_data="back:operator"),
                InlineKeyboardButton("🏠 Ana Menü", callback_data="nav:home"),
            ]
        ]
    )


def service_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🔑 Instagram Hesabı", callback_data="svc:Instagram")],
            [InlineKeyboardButton("🔓 TikTok Hesabı", callback_data="svc:TikTok")],
            [InlineKeyboardButton("🌍 Yurtdışı WhatsApp Numarası", callback_data="svc:WhatsApp")],
            [
                InlineKeyboardButton("⬅️ Numarayı Değiştir", callback_data="back:phone"),
                InlineKeyboardButton("🏠 Ana Menü", callback_data="nav:home"),
            ],
        ]
    )


def username_step_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("⬅️ İşlem Seçimine Dön", callback_data="back:service"),
                InlineKeyboardButton("🏠 Ana Menü", callback_data="nav:home"),
            ]
        ]
    )


def countries_keyboard() -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    chunk: list[InlineKeyboardButton] = []
    for code, name, flag in COUNTRIES:
        chunk.append(InlineKeyboardButton(f"{flag} {name}", callback_data=f"cnt:{code}"))
        if len(chunk) == 2:
            rows.append(chunk)
            chunk = []
    if chunk:
        rows.append(chunk)
    rows.append(
        [
            InlineKeyboardButton("⬅️ İşlem Seçimine Dön", callback_data="back:service"),
            InlineKeyboardButton("🏠 Ana Menü", callback_data="nav:home"),
        ]
    )
    return InlineKeyboardMarkup(rows)


def whatsapp_action_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("💳 Ödeme Yap", callback_data="wa:pay")],
            [InlineKeyboardButton("📩 WhatsApp Kodu Gönder", callback_data="wa:code")],
            [
                InlineKeyboardButton("⬅️ Ülke Seçimine Dön", callback_data="back:country"),
                InlineKeyboardButton("🏠 Ana Menü", callback_data="nav:home"),
            ],
        ]
    )


def payment_keyboard(device: str | None, back_target: str) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for i in range(0, len(STAR_PACKAGES), 2):
        pair = STAR_PACKAGES[i : i + 2]
        rows.append(
            [
                InlineKeyboardButton(label, callback_data=f"pay_star:{key}")
                for key, _, label in pair
            ]
        )
    rows.append(
        [InlineKeyboardButton("💎 TRC20 USDT", callback_data="pay:trc20")]
    )
    if device == "Apple":
        rows.append(
            [
                InlineKeyboardButton(
                    "🍎 Apple Hediye Kartı Gönder",
                    callback_data="pay:apple_gift",
                )
            ]
        )
    rows.append(
        [
            InlineKeyboardButton("⬅️ Önceki Adıma Dön", callback_data=back_target),
            InlineKeyboardButton("🏠 Ana Menü", callback_data="nav:home"),
        ]
    )
    return InlineKeyboardMarkup(rows)


def whatsapp_contact_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "📲 +380756628730",
                    url="https://wa.me/380756628730",
                )
            ],
            [
                InlineKeyboardButton(
                    "📲 +905377616925",
                    url="https://wa.me/905377616925",
                )
            ],
            [InlineKeyboardButton("🏠 Ana Menü", callback_data="nav:home")],
        ]
    )


def payment_detail_back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("⬅️ Ödeme Seçeneklerine Dön", callback_data="back:payment"),
                InlineKeyboardButton("🏠 Ana Menü", callback_data="nav:home"),
            ]
        ]
    )


def _payment_back_target(data: dict[str, Any]) -> str:
    if data.get("service") == "WhatsApp":
        return "back:wa_action"
    return "back:username"


async def send_home(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.clear()
    context.user_data["step"] = "device"
    text = (
        "✨ <b>Hızlı Ödeme Botuna Hoş Geldiniz!</b>\n\n"
        "İşleminizi hızlıca tamamlamak için önce cihazınızı seçin.\n"
        "Yanlış adım atarsanız her ekrandaki <b>⬅️ Geri Dön</b> veya <b>🏠 Ana Menü</b> "
        "tuşlarıyla dilediğiniz an geri dönebilirsiniz."
    )
    if update.callback_query:
        await update.callback_query.edit_message_text(
            text=text,
            parse_mode="HTML",
            reply_markup=device_keyboard(),
        )
    elif update.message:
        await update.message.reply_text(
            text=text,
            parse_mode="HTML",
            reply_markup=MAIN_REPLY_KEYBOARD,
        )
        await update.message.reply_text(
            text="Cihaz seçimi:",
            reply_markup=device_keyboard(),
        )


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await send_home(update, context)
    await log_to_admin(update=update, context=context, event_title="Yeni /start")


async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return
    await query.answer()

    data_str = query.data
    ud = context.user_data

    if data_str == "nav:home":
        await send_home(update, context)
        return

    if data_str == "back:device":
        ud["step"] = "device"
        await query.edit_message_text(
            text="Cihazınızı seçin:",
            reply_markup=device_keyboard(),
        )
        return

    if data_str == "back:operator":
        ud["step"] = "operator"
        await query.edit_message_text(
            text=f"Seçili cihaz: <b>{escape(str(ud.get('device', '-')))}</b>\nOperatörünüzü seçin:",
            parse_mode="HTML",
            reply_markup=operator_keyboard(),
        )
        return

    if data_str == "back:phone":
        ud["step"] = "phone"
        await query.edit_message_text(
            text="Lütfen yeni telefon numaranızı yazın (örnek: <code>+905XXXXXXXXX</code>):",
            parse_mode="HTML",
            reply_markup=phone_step_keyboard(),
        )
        return

    if data_str == "back:service":
        ud["step"] = "service"
        await query.edit_message_text(
            text="Yapmak istediğiniz işlemi seçin:",
            reply_markup=service_keyboard(),
        )
        return

    if data_str == "back:username":
        svc = ud.get("service", "Instagram")
        ud["step"] = "username"
        await query.edit_message_text(
            text=f"Almak istediğiniz <b>{escape(svc)}</b> hesabının kullanıcı adını yazın:",
            parse_mode="HTML",
            reply_markup=username_step_keyboard(),
        )
        return

    if data_str == "back:country":
        ud["step"] = "country"
        await query.edit_message_text(
            text="Yurtdışı WhatsApp numarası için ülke seçin (1. Ukrayna, 2. Türkiye):",
            reply_markup=countries_keyboard(),
        )
        return

    if data_str == "back:wa_action":
        ud["step"] = "wa_action"
        code = ud.get("country_code", "")
        name, flag = COUNTRY_MAP.get(code, ("Seçili Ülke", "🌍"))
        await query.edit_message_text(
            text=f"Seçili ülke: <b>{flag} {escape(name)}</b>\nDevam etmek için bir seçenek seçin:",
            parse_mode="HTML",
            reply_markup=whatsapp_action_keyboard(),
        )
        return

    if data_str == "back:payment":
        ud["step"] = "payment"
        back_target = _payment_back_target(ud)
        await query.edit_message_text(
            text=f"Özet:\n{_format_session_summary(ud)}\n\nÖdeme yöntemini seçin:",
            parse_mode="HTML",
            reply_markup=payment_keyboard(ud.get("device"), back_target),
        )
        return

    if data_str.startswith("dev:"):
        device = data_str.split(":", 1)[1]
        ud["device"] = device
        ud["step"] = "operator"
        await query.edit_message_text(
            text=f"Cihaz: <b>{escape(device)}</b>\nŞimdi operatörünüzü seçin:",
            parse_mode="HTML",
            reply_markup=operator_keyboard(),
        )
        await log_to_admin(update, context, "Cihaz Seçildi")
        return

    if data_str.startswith("op:"):
        operator = data_str.split(":", 1)[1]
        ud["operator"] = operator
        ud["step"] = "phone"
        await query.edit_message_text(
            text=(
                f"Operatör: <b>{escape(operator)}</b>\n"
                "Lütfen telefon numaranızı girin (örnek: <code>+905XXXXXXXXX</code>):"
            ),
            parse_mode="HTML",
            reply_markup=phone_step_keyboard(),
        )
        await log_to_admin(update, context, "Operatör Seçildi")
        return

    if data_str.startswith("svc:"):
        service = data_str.split(":", 1)[1]
        ud["service"] = service
        ud.pop("target_username", None)
        ud.pop("country_code", None)

        if service in ("Instagram", "TikTok"):
            ud["step"] = "username"
            await query.edit_message_text(
                text=(
                    f"Seçilen hizmet: <b>{escape(service)} Hesabı</b>\n"
                    f"Lütfen almak istediğiniz <b>{escape(service)}</b> hesabının kullanıcı adını yazın "
                    "(örnek: <code>@kullaniciadi</code>):"
                ),
                parse_mode="HTML",
                reply_markup=username_step_keyboard(),
            )
            await log_to_admin(update, context, f"{service} Seçildi (Kullanıcı Adı Bekleniyor)")
            return

        if service == "WhatsApp":
            ud["step"] = "country"
            await query.edit_message_text(
                text="Yurtdışı WhatsApp numarası için ülke seçin:",
                reply_markup=countries_keyboard(),
            )
            await log_to_admin(update, context, "WhatsApp Seçildi (Ülke Bekleniyor)")
            return

    if data_str.startswith("cnt:"):
        code = data_str.split(":", 1)[1]
        if code not in COUNTRY_MAP:
            return
        name, flag = COUNTRY_MAP[code]
        ud["country_code"] = code
        ud["step"] = "wa_action"
        await query.edit_message_text(
            text=(
                f"Ülke: <b>{flag} {escape(name)}</b>\n"
                "Devam etmek için aşağıdaki seçeneklerden birini kullanın:"
            ),
            parse_mode="HTML",
            reply_markup=whatsapp_action_keyboard(),
        )
        await log_to_admin(update, context, "Ülke Seçildi")
        return

    if data_str in ("wa:pay", "wa:code"):
        action_label = "Ödeme Yap" if data_str == "wa:pay" else "WhatsApp Kodu Gönder"
        ud["payment_flow"] = action_label
        ud["step"] = "payment"
        back_target = _payment_back_target(ud)
        await query.edit_message_text(
            text=(
                f"Seçiminiz: <b>{escape(action_label)}</b>\n"
                f"{_format_session_summary(ud)}\n\n"
                "Ödeme yöntemini seçin:"
            ),
            parse_mode="HTML",
            reply_markup=payment_keyboard(ud.get("device"), back_target),
        )
        await log_to_admin(update, context, f"WhatsApp Aksiyonu: {action_label}")
        return

    if data_str.startswith("pay_star:"):
        pkg_key = data_str.split(":", 1)[1]
        if pkg_key not in STAR_PACKAGE_MAP:
            return
        stars, label = STAR_PACKAGE_MAP[pkg_key]
        ud["payment_method"] = f"Telegram Yıldız ({label})"
        await log_to_admin(update, context, f"Yıldız Faturası Açıldı: {label}")

        await context.bot.send_invoice(
            chat_id=query.message.chat_id,
            title=f"Hızlı Ödeme - {label}",
            description=f"{ud.get('service', 'Hizmet')} işlemi için {stars} Telegram Yıldız ödemesi.",
            payload=f"stars:{pkg_key}:{ud.get('service', '')}:{ud.get('country_code', '')}",
            currency="XTR",
            prices=[LabeledPrice(label=label, amount=stars)],
        )
        return

    if data_str == "pay:trc20":
        ud["payment_method"] = "TRC20 USDT"
        text = (
            "💎 <b>TRC20 USDT Ödeme Bilgileri</b>\n\n"
            "• Ağ: <b>TRON (TRC20)</b>\n"
            f"• Cüzdan Adresi: <code>{escape(USDT_TRC20_ADDRESS)}</code>\n\n"
            "Ödemeyi tamamladıktan sonra dekont/işlem bilgisini WhatsApp üzerinden iletebilirsiniz."
        )
        await query.edit_message_text(
            text=text,
            parse_mode="HTML",
            reply_markup=payment_detail_back_keyboard(),
        )
        await log_to_admin(update, context, "TRC20 USDT Seçildi")
        return

    if data_str == "pay:apple_gift":
        ud["payment_method"] = "Apple Hediye Kartı"
        text = (
            "🍎 <b>Apple Hediye Kartı Gönderimi</b>\n\n"
            "• <b>\"To\" (Alıcı)</b> alanına şu e-postayı yazın:\n"
            f"  <code>{escape(APPLE_GIFT_EMAIL)}</code>\n\n"
            "Gönderimden sonra ekran görüntüsünü WhatsApp üzerinden paylaşabilirsiniz."
        )
        await query.edit_message_text(
            text=text,
            parse_mode="HTML",
            reply_markup=payment_detail_back_keyboard(),
        )
        await log_to_admin(update, context, "Apple Hediye Kartı Seçildi")
        return


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return

    text = update.message.text.strip()
    if text == "🏠 Ana Menü":
        await send_home(update, context)
        return

    ud = context.user_data
    step = ud.get("step")

    if step == "phone":
        cleaned = re.sub(r"[^\d+]", "", text)
        if len(re.sub(r"\D", "", cleaned)) < 7:
            await update.message.reply_text(
                "Geçerli bir telefon numarası girin (örnek: <code>+905XXXXXXXXX</code>).",
                parse_mode="HTML",
                reply_markup=phone_step_keyboard(),
            )
            return
        ud["phone"] = cleaned
        ud["step"] = "service"
        await log_to_admin(update, context, "Telefon Numarası Girildi")
        await update.message.reply_text(
            f"Numara kaydedildi: <code>{escape(cleaned)}</code>\nŞimdi yapmak istediğiniz işlemi seçin:",
            parse_mode="HTML",
            reply_markup=service_keyboard(),
        )
        return

    if step == "username":
        uname = text if text.startswith("@") else f"@{text}"
        ud["target_username"] = uname
        ud["step"] = "payment"
        await log_to_admin(update, context, "Hedef Kullanıcı Adı Girildi")
        await update.message.reply_text(
            f"Kullanıcı adı kaydedildi: <code>{escape(uname)}</code>\n\n"
            f"{_format_session_summary(ud)}\n\nÖdeme yöntemini seçin:",
            parse_mode="HTML",
            reply_markup=payment_keyboard(ud.get("device"), "back:username"),
        )
        return

    await update.message.reply_text(
        "Devam etmek için <b>🏠 Ana Menü</b> butonuna basın veya /start yazın.",
        parse_mode="HTML",
        reply_markup=MAIN_REPLY_KEYBOARD,
    )


async def on_pre_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.pre_checkout_query
    if query:
        await query.answer(ok=True)


async def on_successful_payment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.successful_payment:
        return
    sp = update.message.successful_payment
    context.user_data["payment_method"] = f"Telegram Yıldız ({sp.total_amount} XTR)"

    await log_to_admin(
        update=update,
        context=context,
        event_title="Yıldız Ödemesi Onaylandı",
        extra=f"Tutar: <b>{sp.total_amount} ⭐</b> | Charge ID: <code>{escape(sp.telegram_payment_charge_id)}</code>",
    )

    await update.message.reply_text(
        "⭐ <b>Yıldız ödemeniz alındı!</b>\n\n"
        "Eğer işlemi yaptıysanız lütfen WhatsApp ile iletişime geçin:",
        parse_mode="HTML",
        reply_markup=whatsapp_contact_keyboard(),
    )


def main() -> None:
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(PreCheckoutQueryHandler(on_pre_checkout))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, on_successful_payment))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))

    logger.info("Bot başlatılıyor...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
