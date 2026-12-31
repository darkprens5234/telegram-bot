import logging
import os
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "9269168131:AAEnDemrGiz15s_bXhTuNdYl_qznqGNZsu0")
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "8768828779"))

DEVICES = ["Apple", "Samsung"]
OPERATORS = {
    "Apple": ["Turkcell", "Vodafone", "Türk Telekom"],
    "Samsung": ["Turkcell", "Vodafone", "Türk Telekom"],
}
SERVICES = ["Fatura Ödeme", "Bakiye Yükleme", "Paket İşlemi"]
COUNTRIES = [
    "Türkiye", "Almanya", "ABD", "Birleşik Krallık", "Fransa",
    "Hollanda", "Belçika", "Avusturya", "İsviçre", "İsveç",
    "Norveç", "Danimarka", "İtalya", "İspanya", "Kanada",
    "Avustralya", "Azerbaycan", "Katar", "BAE", "Suudi Arabistan",
]
PAYMENT_METHODS = ["Telegram Stars", "TRC20 USDT", "Apple Gift Card"]

STEP_DEVICE = "device"
STEP_OPERATOR = "operator"
STEP_PHONE = "phone"
STEP_SERVICE = "service"
STEP_TARGET_USERNAME = "target_username"
STEP_COUNTRY = "country"
STEP_PAYMENT = "payment"
STEP_DONE = "done"


def _init_session(context: ContextTypes.DEFAULT_TYPE) -> dict:
    session = {
        "step": STEP_DEVICE,
        "device": "-",
        "operator": "-",
        "phone": "-",
        "service": "-",
        "target_username": "-",
        "country": "-",
        "payment": "-",
    }
    context.user_data["session"] = session
    return session


def _format_summary(user, session: dict) -> str:
    username = f"@{user.username}" if user.username else "(yok)"
    return (
        f"Kullanıcı: {user.full_name} ({username}, ID: {user.id})\n"
        f"• Cihaz: {session['device']}\n"
        f"• Operatör: {session['operator']}\n"
        f"• Telefon: {session['phone']}\n"
        f"• Hizmet: {session['service']}\n"
        f"• Hedef Kullanıcı Adı: {session['target_username']}\n"
        f"• Ülke: {session['country']}\n"
        f"• Ödeme Tercihi: {session['payment']}"
    )


async def _notify_admin(context: ContextTypes.DEFAULT_TYPE, header: str, user, session: dict) -> None:
    try:
        text = f"{header}\n{_format_summary(user, session)}"
        await context.bot.send_message(chat_id=ADMIN_CHAT_ID, text=text)
    except Exception as exc:
        logger.warning("Admin log gönderilemedi: %s", exc)


def _device_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🍎 Apple", callback_data="dev:Apple"),
            InlineKeyboardButton("📱 Samsung", callback_data="dev:Samsung"),
        ]
    ])


def _operator_keyboard(device: str) -> InlineKeyboardMarkup:
    ops = OPERATORS.get(device, ["Turkcell", "Vodafone", "Türk Telekom"])
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(op, callback_data=f"op:{op}")] for op in ops
    ])


def _service_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(srv, callback_data=f"srv:{srv}")] for srv in SERVICES
    ])


def _country_keyboard() -> InlineKeyboardMarkup:
    rows = []
    for i in range(0, len(COUNTRIES), 2):
        chunk = COUNTRIES[i : i + 2]
        rows.append([InlineKeyboardButton(c, callback_data=f"cnt:{c}") for c in chunk])
    return InlineKeyboardMarkup(rows)


def _payment_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(pm, callback_data=f"pay:{pm}")] for pm in PAYMENT_METHODS
    ])


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    session = _init_session(context)
    await _notify_admin(context, "📩 Yeni /start", user, session)
    await update.message.reply_text(
        "Cihazınızı seçin:",
        reply_markup=_device_keyboard(),
    )


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    user = update.effective_user
    data = query.data or ""

    session = context.user_data.get("session")
    if not session:
        session = _init_session(context)

    if data.startswith("dev:"):
        device = data.split(":", 1)[1]
        session["device"] = device
        session["step"] = STEP_OPERATOR
        await query.edit_message_text(
            f"Cihaz: {device}\nOperatör seçin:",
            reply_markup=_operator_keyboard(device),
        )

    elif data.startswith("op:"):
        operator = data.split(":", 1)[1]
        session["operator"] = operator
        session["step"] = STEP_PHONE
        await query.edit_message_text(
            f"Operatör: {operator}\nTelefon numaranızı yazın:"
        )

    elif data.startswith("srv:"):
        service = data.split(":", 1)[1]
        session["service"] = service
        session["step"] = STEP_TARGET_USERNAME
        await query.edit_message_text("Hedef kullanıcı adını yazın:")

    elif data.startswith("cnt:"):
        country = data.split(":", 1)[1]
        session["country"] = country
        session["step"] = STEP_PAYMENT
        await query.edit_message_text(
            "Ödeme yöntemini seçin:",
            reply_markup=_payment_keyboard(),
        )

    elif data.startswith("pay:"):
        payment = data.split(":", 1)[1]
        session["payment"] = payment
        session["step"] = STEP_DONE

        extra = ""
        if payment == "Telegram Stars":
            extra = "\nTelegram Stars ödemesi sonrası WhatsApp üzerinden iletişime geçin."

        await query.edit_message_text(
            f"Ödeme tercihi: {payment}{extra}\n\n"
            f"Kayıt alındı:\n{_format_summary(user, session)}"
        )
        await _notify_admin(context, "✅ Talep Tamamlandı", user, session)


async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return

    user = update.effective_user
    text = update.message.text.strip()
    session = context.user_data.get("session")

    if not session:
        session = _init_session(context)

    step = session.get("step")

    if step == STEP_PHONE:
        session["phone"] = text
        session["step"] = STEP_SERVICE
        await update.message.reply_text(
            "Hizmet seçin:",
            reply_markup=_service_keyboard(),
        )
        await _notify_admin(context, "📞 Telefon Girildi", user, session)

    elif step == STEP_TARGET_USERNAME:
        session["target_username"] = text
        session["step"] = STEP_COUNTRY
        await update.message.reply_text(
            "Ülke seçin:",
            reply_markup=_country_keyboard(),
        )

    else:
        session["phone"] = text
        session["step"] = STEP_SERVICE
        await update.message.reply_text(
            "Hizmet seçin:",
            reply_markup=_service_keyboard(),
        )
        await _notify_admin(context, "📞 Telefon Girildi", user, session)


def main() -> None:
    logger.info("Bot başlatılıyor...")
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
