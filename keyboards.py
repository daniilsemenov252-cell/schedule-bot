from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder


def get_main_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.button(text="📅 Сегодня")
    builder.button(text="📆 Неделя")
    builder.button(text="➕ Добавить занятие")
    builder.button(text="⚙️ Настройки")
    builder.adjust(1, 1, 1, 1)
    return builder.as_markup(resize_keyboard=True)


def get_event_keyboard(event_id: int):
    builder = InlineKeyboardBuilder()
    builder.button(text="✏️ Редактировать", callback_data=f"edit:{event_id}")
    builder.button(text="🗑 Удалить", callback_data=f"delete:{event_id}")
    builder.button(text="❌ Отмена", callback_data="cancel")
    builder.adjust(1, 1, 1)
    return builder.as_markup()


def get_date_keyboard(current_date: str, direction: str = "day"):
    from datetime import datetime, timedelta
    builder = InlineKeyboardBuilder()
    
    if direction == "day":
        dt = datetime.strptime(current_date, "%Y-%m-%d")
        prev_day = dt - timedelta(days=1)
        next_day = dt + timedelta(days=1)
        today = datetime.now().strftime("%Y-%m-%d")
        
        builder.button(text="◀ Вчера", callback_data=f"date:{prev_day.strftime('%Y-%m-%d')}")
        builder.button(text="Сегодня", callback_data=f"date:{today}")
        builder.button(text="Завтра ▶", callback_data=f"date:{next_day.strftime('%Y-%m-%d')}")
    else:
        dt = datetime.strptime(current_date, "%Y-%m-%d")
        week_start = dt - timedelta(days=dt.weekday())
        week_end = week_start + timedelta(days=6)
        
        for i in range(7):
            day = week_start + timedelta(days=i)
            day_str = day.strftime("%Y-%m-%d")
            day_name = day.strftime("%d.%m")
            builder.button(text=day_name, callback_data=f"date:{day_str}")
    
    builder.button(text="🔙 Назад", callback_data="back")
    builder.adjust(3 if direction == "day" else 2, 2, 2, 2, 1)
    return builder.as_markup()


def get_repeat_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="Один раз", callback_data="repeat:once")
    builder.button(text="Каждый день", callback_data="repeat:daily")
    builder.button(text="Будни", callback_data="repeat:weekdays")
    builder.button(text="Выходные", callback_data="repeat:weekends")
    builder.button(text="Еженедельно", callback_data="repeat:weekly")
    builder.button(text="❌ Отмена", callback_data="cancel")
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()


def get_reminder_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="Без напоминания", callback_data="reminder:0")
    builder.button(text="5 мин", callback_data="reminder:5")
    builder.button(text="15 мин", callback_data="reminder:15")
    builder.button(text="30 мин", callback_data="reminder:30")
    builder.button(text="1 час", callback_data="reminder:60")
    builder.button(text="❌ Отмена", callback_data="cancel")
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()


def get_color_keyboard():
    builder = InlineKeyboardBuilder()
    colors = [
        ("purple", "🟣"),
        ("blue", "🔵"),
        ("green", "🟢"),
        ("orange", "🟠"),
        ("red", "🔴"),
        ("pink", "🌸"),
    ]
    for color, emoji in colors:
        builder.button(text=f"{emoji} {color.title()}", callback_data=f"color:{color}")
    builder.button(text="❌ Отмена", callback_data="cancel")
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()


def get_settings_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.button(text="📅 Сегодня")
    builder.button(text="📆 Неделя")
    builder.button(text="➕ Добавить занятие")
    builder.button(text="🗑 Очистить всё")
    builder.button(text="❌ Закрыть")
    builder.adjust(1, 1, 1, 1, 1)
    return builder.as_markup()
