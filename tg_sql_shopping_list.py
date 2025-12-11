import telebot
import sqlite3

TOKEN = ""
bot = telebot.TeleBot(TOKEN)

user_state = {}
temp_data = {}

conn = sqlite3.connect("shopping_list.db")
cursor = conn.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        telegram_id TEXT
)
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        item_name TEXT
)
""")

conn.commit()
conn.close()

@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(message.chat.id,
                     "Команды:\n"
                     "/register - регистрация\n"
                     "/login - вход\n"
                     "/add_item - добавить товар\n"
                     "/list_items - показать список\n"
                     "/delete_item - удалить товар по названию\n"
                     "/delete_all - удалить весь список")

@bot.message_handler(commands=['register'])
def register(message):
    bot.send_message(message.chat.id, "Введите желаемый логин: ")
    user_state[message.chat.id] = "wait_username"

@bot.message_handler(commands=['login'])
def login(message):
    bot.send_message(message.chat.id, "Введите ваш логин: ")
    user_state[message.chat.id] = "wait_login"

@bot.message_handler(commands=['add_item'])
def add_item(message):
    bot.send_message(message.chat.id, "Введите название товара: ")
    user_state[message.chat.id] = "wait_add_item"

@bot.message_handler(commands=['list_items'])
def list_items(message):
    telegram_id = message.chat.id
    conn = sqlite3.connect("shopping_list.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE telegram_id = ?", (telegram_id,))
    user = cursor.fetchone()

    if not user:
        bot.send_message(message.chat.id, "Вы не зарегистрированы! /register.")
        conn.close()
        return

    user_id = user[0]
    cursor.execute("SELECT item_name FROM items WHERE user_id = ?", (user_id,))
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        bot.send_message(message.chat.id, "Список товаров пуст!")
        return

    text = "Список товаров:\n"
    for row in rows:
        text += f"- {row[0]}\n"

    bot.send_message(message.chat.id, text)

@bot.message_handler(commands=['delete_item'])
def delete_item(message):
    bot.send_message(message.chat.id, "Введите название товара: ")
    user_state[message.chat.id] = "wait_delete_item"

@bot.message_handler(commands=['delete_all'])
def delete_all(message):
    telegram_id = message.chat.id
    conn = sqlite3.connect("shopping_list.db")
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM users WHERE telegram_id = ?", (telegram_id,))
    user = cursor.fetchone()

    if not user:
        bot.send_message(message.chat.id, "Сначала войдите /login.")
        conn.close()
        return

    user_id = user[0]
    cursor.execute("DELETE FROM items WHERE user_id = ?", (user_id,))
    deleted_rows = cursor.rowcount
    conn.commit()
    conn.close()

    if deleted_rows > 0:
        bot.send_message(message.chat.id, "Все товары удалены!")
    else:
        bot.send_message(message.chat.id, "Список товаров уже пуст!")


@bot.message_handler(func=lambda m: True)
def main(message):
    text = message.text


    if user_state.get(message.chat.id) == "wait_username":
        temp_data[message.chat.id] = {"username": text}
        bot.send_message(message.chat.id, "Введите пароль:")
        user_state[message.chat.id] = "wait_password_register"
        return

    elif user_state.get(message.chat.id) == "wait_password_register":
        username = temp_data[message.chat.id]["username"]
        password = text
        telegram_id = message.chat.id

        conn = sqlite3.connect("shopping_list.db")
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users (username, password, telegram_id) VALUES (?, ?, ?)",(username, password, telegram_id))
        conn.commit()
        conn.close()

        bot.send_message(message.chat.id, "Пользователь зарегистрирован!")

        temp_data.pop(message.chat.id)
        user_state.pop(message.chat.id)
        return


    if user_state.get(message.chat.id) == "wait_login":
        temp_data[message.chat.id] = {"username": text}
        bot.send_message(message.chat.id, "Введите пароль:")
        user_state[message.chat.id] = "wait_password_login"
        return

    elif user_state.get(message.chat.id) == "wait_password_login":
        username = temp_data[message.chat.id]["username"]
        password = text
        telegram_id = message.chat.id

        conn = sqlite3.connect("shopping_list.db")
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username = ? AND password = ?", (username, password))
        user = cursor.fetchone()

        if user:
            cursor.execute("UPDATE users SET telegram_id = ? WHERE id = ?", (telegram_id, user[0]))
            conn.commit()
            bot.send_message(message.chat.id, f"Вы успешно вошли, {username}!")
        else:
            bot.send_message(message.chat.id, "Неверный логин или пароль!")

        conn.close()
        temp_data.pop(message.chat.id)
        user_state.pop(message.chat.id)
        return


    if user_state.get(message.chat.id) == "wait_add_item":
        telegram_id = message.chat.id
        conn = sqlite3.connect("shopping_list.db")
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE telegram_id = ?", (telegram_id,))
        user = cursor.fetchone()

        if not user:
            bot.send_message(message.chat.id, "Сначала войдите /login.")
            conn.close()
            return

        user_id = user[0]
        cursor.execute("INSERT INTO items (user_id, item_name) VALUES (?, ?)", (user_id, text))
        conn.commit()
        conn.close()

        bot.send_message(message.chat.id, "Товар добавлен!")
        user_state.pop(message.chat.id)
        return


    if user_state.get(message.chat.id) == "wait_delete_item":
        telegram_id = message.chat.id
        conn = sqlite3.connect("shopping_list.db")
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE telegram_id = ?", (telegram_id,))
        user = cursor.fetchone()

        if not user:
            bot.send_message(message.chat.id, "Сначала войдите /login.")
            conn.close()
            return

        user_id = user[0]
        cursor.execute("DELETE FROM items WHERE user_id = ? AND item_name = ?", (user_id, text))
        if cursor.rowcount > 0:
            bot.send_message(message.chat.id, "Товар удалён!")
        else:
            bot.send_message(message.chat.id, "Такого товара нет в списке!")
        conn.commit()
        conn.close()

        user_state.pop(message.chat.id)
        return


bot.polling()



