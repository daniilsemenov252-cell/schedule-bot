# 📅 Schedule Bot — Telegram бот для расписания

## Установка

1. **Создай бота в Telegram:**
   - Открой [@BotFather](https://t.me/BotFather)
   - Напиши `/newbot`
   - Дай имя и username
   - Скопируй токен

2. **Получи свой Telegram ID:**
   - Открой [@userinfobot](https://t.me/userinfobot)
   - Напиши `/start`
   - Скопируй числовой ID

3. **Настрой проект:**
```bash
cd C:\schedule-bot
copy .env.example .env
# Открой .env и вставь токен и ID
```

4. **Установи зависимости:**
```bash
pip install -r requirements.txt
```

5. **Запусти бота:**
```bash
python main.py
```

## Возможности

- ✅ Добавление занятий с временем и местом
- ✅ Напоминания через Telegram push
- ✅ Повторяющиеся занятия (ежедневно, будни, выходные)
- ✅ Цветовая кодировка
- ✅ Просмотр на сегодня/неделю
- ✅ Редактирование и удаление

## Команды

- `/start` — начать
- `/today` — расписание на сегодня
- `/week` — расписание на неделю
- `/add` — добавить занятие
- `/settings` — настройки

## Деплой на PythonAnywhere (серверы США)

Серверы PythonAnywhere в США, поэтому нужен **прокси** для Telegram API.

### Где взять бесплатный прокси:
1. **FreeProxyLists** — [freeproxylists.net](https://www.freeproxylists.net)
2. **SSL Proxy** — [sslproxies.org](https://www.sslproxies.org)
3. **Провайдер** — если есть платный прокси, он надёжнее

### Настройка:
1. Найди рабочий прокси (http://ip:port)
2. Открой `main.py` в редакторе
3. Найди строку `PROXY_URL = None`
4. Замени на `PROXY_URL = "http://ip:port"`
5. Сохрани и запусти

### Деплой:
1. Загрузи архив проекта на PythonAnywhere
2. В **Bash** выполни:
```bash
cd ~
unzip schedule-bot.zip
cd schedule-bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```
3. Бот запустится и будет работать 24/7
