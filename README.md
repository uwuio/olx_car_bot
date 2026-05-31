# 🚗 OLX Car Monitor Bot

Telegram-бот для моніторингу нових оголошень про авто на OLX.ua.

## Можливості

- 🔔 Сповіщення лише про **нові** оголошення (без дублів)
- 👥 **Мультикористувацький** — кожен зі своїми фільтрами
- 📍 Вибір міста через Telegram UI
- 💰 Фільтр по ціні, марці, паливу, КПП, року
- 🗄 SQLite база — переживає restart
- 🛡 Stealth Chrome — не виявляється OLX

## Структура

```
olx_car_bot/
├── main.py              # точка входу
├── config.py            # налаштування
├── database/db.py       # SQLite + schema
├── parsers/             # Selenium парсер (розширюваний)
├── services/            # scheduler, user, seen, notify
├── handlers/            # Telegram команди
├── keyboards/           # Inline keyboards
└── utils/               # logger, URL builder
```

## Встановлення

```bash
# 1. Клонувати / розпакувати проєкт
cd olx_car_bot

# 2. Створити virtualenv
python -m venv venv
source venv/bin/activate       # Linux/Mac
venv\Scripts\activate          # Windows

# 3. Встановити залежності
pip install -r requirements.txt

# 4. Налаштувати .env
cp .env.example .env
# відредагувати .env — вставити TELEGRAM_TOKEN

# 5. Запустити
python main.py
```

## Перший запуск

1. Відкрий бота у Telegram → надішли `/start`
2. Обери місто через кнопку **📍 Місто**
3. Встанови фільтри (ціна, марка тощо)
4. Натисни **🔔 Увімкнути сповіщення**
5. Бот перевіряє OLX кожні 2 хв і надсилає нові авто

## Конфігурація (.env)

| Змінна | За замовчуванням | Опис |
|---|---|---|
| `TELEGRAM_TOKEN` | — | Токен від @BotFather (обов'язково) |
| `CHECK_INTERVAL` | `120` | Інтервал перевірки (секунди) |
| `DB_PATH` | `data/olx_cars.db` | Шлях до бази даних |
| `LOG_LEVEL` | `INFO` | Рівень логування |
| `LOG_FILE` | `logs/olx_bot.log` | Файл логів |

## Додати нового парсера

Реалізуй `BaseParser` з `parsers/base.py` і передай у `OLXScheduler`:

```python
from parsers.my_parser import MyParser
scheduler = OLXScheduler(bot=bot, parser=MyParser())
```

## Вимоги

- Python 3.12+
- Google Chrome встановлений
- Windows 10 або Linux (Ubuntu/Debian)
