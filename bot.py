# -*- coding: utf-8 -*-
import telebot
from telebot import types#<
import requests
import json
import uuid
import urllib3
from flask import Flask
app = Flask(__name__)
# Отключаем предупреждения о сертификатах (нужно для GigaChat)
urllib3.disable_warnings()

# Наш рабочий адрес Cloudflare для Telegram
telebot.apihelper.API_URL = "https://autumn-water-1579.elenyak07.workers.dev/bot{0}/{1}"

# Твой токен от Telegram (обрати внимание на маленькую l перед 2)
bot = telebot.TeleBot("9250684860:AAEXd28-xVCKA3OllQO-bNnS9tQL8fu8qjs")

# Твой ключ от GigaChat
GIGACHAT_KEY = "MDFhMWZlYmEtZmFjNS03MDU3LWEyZjAtZTY0ZTZkNjkzYjMzOmIyYjY0MTFhLWQ5MzEtNGUxNy04OWJhLTkxNTk4ZjhkZDhiMQ=="

user_data = {}

@bot.message_handler(commands=['start'])
def start_message(message):
    user_data[message.chat.id] = {}
    
    # Создаем клавиатуру с кнопками
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn1 = types.KeyboardButton("✨ Начать сказку")
    btn2 = types.KeyboardButton("ℹ️ О боте")
    btn3 = types.KeyboardButton("📞 Поддержка")
    markup.add(btn1, btn2, btn3)
    
    bot.send_message(message.chat.id, "Привет! Я волшебный сказочник. Нажми на кнопку ниже, чтобы начать!", reply_markup=markup)
@bot.message_handler(content_types=['text'])
def send_text(message):
    chat_id = message.chat.id

    # Обработка кнопок меню
    if message.text == "ℹ️ О боте":
        bot.send_message(chat_id, "Я — ваш сказочник. Я придумываю уникальные истории про вашего ребенка! 🪄")
        return # Останавливаем дальнейшую проверку
    
    if message.text == "📞 Поддержка":
        bot.send_message(chat_id, "Если что-то не работает, пишите сюда: @SkazElenbot")
        return
    
    # Если нажали кнопку "Начать сказку" или пользователь совсем новый
    if message.text == "✨ Начать сказку":
        user_data[chat_id] = {}
        bot.send_message(chat_id, "Давай придумаем сказку! Как зовут главного героя?")
        return
    # Проверяем, есть ли уже данные для пользователя. Если нет — начинаем.
    if chat_id not in user_data:
        user_data[chat_id] = {}
        bot.send_message(chat_id, "Давай придумаем сказку! Как зовут главного героя?")
        return

    # Если пользователь только начал
    if 'hero' not in user_data[chat_id]:
        user_data[chat_id]['hero'] = message.text
        bot.send_message(chat_id, "Отличное имя! А сколько лет герою?")
    
    # Спрашиваем возраст
    elif 'age' not in user_data[chat_id]:
        user_data[chat_id]['age'] = message.text
        bot.send_message(chat_id, "Понял! А о чем будет сказка? (Например: про волшебный лес, про приключения, про космос, про дружбу)")
        # Спрашиваем тему и генерируем сказку
    elif 'theme' not in user_data[chat_id]:
        user_data[chat_id]['theme'] = message.text
        bot.send_message(chat_id, "Отлично! Я уже пишу сказку, подожди минутку... ✨")
        
        # Формируем запрос для GigaChat
        prompt = f"Напиши увлекательную добрую сказку со сказочными персонажами для ребенка {user_data[chat_id]['age']} лет. Главного героя зовут {user_data[chat_id]['hero']}. Тема сказки: {user_data[chat_id]['theme']}. Сказка должна быть на русском языке, с хорошим концом, не длиннее 300 слов.ВАЖНО:Пиши обычным текстом,без использования символов разметки(без#,*,_,и т.д.)Раздели текст на абзацы для удобства чтения.ВАЖНО:если главный герой-мальчик(например,Иван,Илья,Руслан),пиши о нем в мужском роде(он пошёл,он сказал,он увидел).Если герой-девочка,пиши в женском роде(она сказала,она пошла)."  

        try:
            # Запрос к GigaChat
            auth_url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
            auth_headers = {
                'Content-Type': 'application/x-www-form-urlencoded',
                'Accept': 'application/json',
                'RqUID': str(uuid.uuid4()),
                'Authorization': f'Basic {GIGACHAT_KEY}'
            }
            auth_data = {'scope': 'GIGACHAT_API_PERS'}
            
            # Получаем временный токен
            auth_response = requests.post(auth_url, headers=auth_headers, data=auth_data, verify=False)
            access_token = auth_response.json().get('access_token')
            
            if not access_token:
                bot.send_message(chat_id, "Ой, не удалось подключиться к GigaChat. Проверь ключ.")
                return

            # Отправляем запрос на генерацию текста
            chat_url = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
            chat_headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }
            chat_data = {
                "model": "GigaChat",
                "messages": [{"role": "user", "content": prompt}]
            }
            
            response = requests.post(chat_url, headers=chat_headers, json=chat_data, verify=False)
            
            if response.status_code == 200:
                result = response.json()
                tale = result['choices'][0]['message']['content']
                bot.send_message(chat_id, tale)
                bot.send_message(chat_id, "Сказка готова! Если хочешь еще одну сказку, нажми /start")
            else:
                bot.send_message(chat_id, f"Ошибка GigaChat. Код: {response.status_code}")
                
        except Exception as e:
            bot.send_message(chat_id, "Произошла ошибка при генерации. Попробуй еще раз.")
        
        user_data[chat_id] = {} # Сбрасываем данные
print("Бот запущен...")

# --- ЗАГЛУШКА ДЛЯ RENDER ---
import os
from threading import Thread

def run_flask():
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
@app.route('/')
def home():
    return "Bot is alive!", 200
t = Thread(target=run_flask)
t.start()

# Запускаем бота в фоне
bot.infinity_polling()

