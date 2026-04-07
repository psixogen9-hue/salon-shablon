"""
Конфигурация бота
Все чувствительные данные должны быть в переменных окружения или здесь
"""

import os

# Токен бота от @BotFather
BOT_TOKEN = os.getenv('BOT_TOKEN', '8517156245:AAHRzCCA6C1JwWXh7xiWgAYZiLQFyz-U2EM')

# ID администратора (можно получить у @userinfobot)
ADMIN_ID = int(os.getenv('ADMIN_ID', '6915077397'))

# Токен отдельного админ-бота (для заявок/заказов)
ADMIN_BOT_TOKEN = os.getenv('ADMIN_BOT_TOKEN', '8257935196:AAGTzhgwm9WkM3GHgwPg2dG8KO4GDPfKyeA')

# Кто имеет права модерации в админ-боте
ADMIN_BOT_OWNER_ID = int(os.getenv('ADMIN_BOT_OWNER_ID', str(6915077397)))

# ID канала для напоминаний (начинается с -100)
CHANNEL_ID = os.getenv('CHANNEL_ID', '-1003704602239')

# Ссылка на канал для кнопки подписки
CHANNEL_LINK = os.getenv('CHANNEL_LINK', 'https://t.me/Iouhh_0')

# Номер для оплаты переводом
PAYMENT_PHONE = os.getenv('PAYMENT_PHONE', '+79999999999')

# HTTPS URL встроенного мини-приложения Telegram
# Для Railway лучше задать WEBAPP_URL в переменных окружения.
_railway_domain = os.getenv("RAILWAY_PUBLIC_DOMAIN", "").strip()
_railway_default = f"https://{_railway_domain}/client-webapp.html" if _railway_domain else "http://localhost:8080/client-webapp.html"
WEBAPP_URL = os.getenv("WEBAPP_URL", _railway_default)

# Картинка для стартового сообщения (локальный путь на ПК)
START_PHOTO_PATH = os.getenv("START_PHOTO_PATH", "assets/start-message.png")

# Название БД
DB_NAME = 'manicure_bot.db'

# Время работы мастера (часы)
WORKING_HOURS_START = 10  # 10:00
WORKING_HOURS_END = 20    # 20:00

# Длительность слота в минутах
SLOT_DURATION = 60

# Список услуг с подробными описаниями
SERVICES = {
    'Классическое наращивание': {
        'price': 1500,
        'duration': '2 часа',
        'description': 'Натуральный объём, идеально для первого раза',
        'emoji': '✨'
    },
    '2D объём (двойной)': {
        'price': 2000,
        'duration': '2.5 часа',
        'description': 'Насыщенный взгляд, эффект подводки',
        'emoji': '💫'
    },
    '3D объём (тройной)': {
        'price': 2500,
        'duration': '3 часа',
        'description': 'Максимальный объём, выразительный взгляд',
        'emoji': '🔥'
    },
    'Снятие ресниц': {
        'price': 300,
        'duration': '30 минут',
        'description': 'Безопасное снятие с сохранением своих ресниц',
        'emoji': '🧼'
    },
    'Коррекция': {
        'price': 1200,
        'duration': '1.5 часа',
        'description': 'Обновление наращенных ресниц',
        'emoji': '✏️'
    },
    'Ламинирование ресниц': {
        'price': 1800,
        'duration': '1.5 часа',
        'description': 'Подкручивание и укрепление своих ресниц',
        'emoji': '🌟'
    },
}

# Информация о студии
STUDIO_INFO = {
    'name': '✨ Crystal Lashes',
    'address': '📍 г. Москва, м. Таганская, ул. Большая Ордынка, 15',
    'instagram': '📸 Instagram: @crystal.lashes',
    'phone': '📞 Телефон: +7 (999) 888-77-66',
    'working_hours': '🕐 Ежедневно: 10:00 - 20:00',
}

# Ссылка на портфолио
PORTFOLIO_LINK = 'https://ru.pinterest.com/crystalwithluv/_created/'
