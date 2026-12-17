
import os
import sqlite3
import telebot
from telebot import types

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

bot = telebot.TeleBot(TOKEN)

db = sqlite3.connect("shop.db", check_same_thread=False)
db.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    username TEXT,
    stars INTEGER,
    price INTEGER,
    status TEXT DEFAULT 'Новый'
)
""")
db.commit()

PACKAGES = {
    50: 99,
    100: 189,
    250: 449,
    500: 899,
    1000: 1790
}

@bot.message_handler(commands=["start"])
def start(message):
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add("⭐ Купить звёзды", "📦 Мои заказы")
    keyboard.add("🆘 Поддержка")
    bot.send_message(
        message.chat.id,
        "⭐ Добро пожаловать в AiMyStarsShop!\n\nВыбери действие:",
        reply_markup=keyboard
    )

@bot.message_handler(func=lambda m: m.text == "⭐ Купить звёзды")
def catalog(message):
    keyboard = types.InlineKeyboardMarkup()
    for stars, price in PACKAGES.items():
        keyboard.add(types.InlineKeyboardButton(
            f"{stars} ⭐ — {price} ₽",
            callback_data=f"buy_{stars}"
        ))
    bot.send_message(message.chat.id, "Выбери пакет:", reply_markup=keyboard)

@bot.callback_query_handler(func=lambda c: c.data.startswith("buy_"))
def buy(call):
    stars = int(call.data.split("_")[1])
    price = PACKAGES[stars]

    db.execute(
        "INSERT INTO orders (user_id, username, stars, price) VALUES (?, ?, ?, ?)",
        (call.from_user.id, call.from_user.username or "", stars, price)
    )
    db.commit()
    order_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]

    bot.answer_callback_query(call.id)
    bot.send_message(
        call.message.chat.id,
        f"Заказ №{order_id}\n"
        f"Количество: {stars} ⭐\n"
        f"Стоимость: {price} ₽\n\n"
        "Заказ создан. Оплата пока не подключена."
    )

    if ADMIN_ID:
        bot.send_message(
            ADMIN_ID,
            f"Новый заказ №{order_id}\n"
            f"Покупатель: @{call.from_user.username or 'без username'}\n"
            f"Пакет: {stars} ⭐\nСумма: {price} ₽"
        )

@bot.message_handler(func=lambda m: m.text == "📦 Мои заказы")
def my_orders(message):
    rows = db.execute(
        "SELECT id, stars, price, status FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 10",
        (message.from_user.id,)
    ).fetchall()

    if not rows:
        bot.send_message(message.chat.id, "У тебя пока нет заказов.")
        return

    text = "📦 Твои заказы:\n\n"
    for row in rows:
        text += f"№{row[0]} — {row[1]} ⭐ — {row[2]} ₽ — {row[3]}\n"
    bot.send_message(message.chat.id, text)

@bot.message_handler(commands=["admin"])
def admin(message):
    if message.from_user.id != ADMIN_ID or not ADMIN_ID:
        return

    total = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    bot.send_message(
        message.chat.id,
        f"⚙️ Админ-панель AiMyStarsShop\n\nВсего заказов: {total}"
    )

@bot.message_handler(func=lambda m: m.text == "🆘 Поддержка")
def support(message):
    bot.send_message(message.chat.id, "По вопросам заказов напиши администратору.")

print("AiMyStarsShop запущен")
bot.infinity_polling()
