from datetime import datetime, timedelta
from database import (
    get_or_create_user, add_event, get_events_for_date, get_event,
    update_event, delete_event, delete_all_events, mark_notification_fired,
    get_fired_notifications
)
from keyboards import (
    get_main_keyboard, get_event_keyboard, get_date_keyboard,
    get_repeat_keyboard, get_reminder_keyboard, get_color_keyboard,
    get_settings_keyboard
)

COLOR_EMOJI = {
    "purple": "🟣",
    "blue": "🔵",
    "green": "🟢",
    "orange": "🟠",
    "red": "🔴",
    "pink": "🌸",
}

REPEAT_LABELS = {
    "once": "Один раз",
    "daily": "Каждый день",
    "weekdays": "Будни",
    "weekends": "Выходные",
    "weekly": "Еженедельно",
}


def format_time(time_str: str) -> str:
    return time_str.replace(":", ":")


async def cmd_start(message, user_id: int, username: str = None):
    conn = await get_connection()
    try:
        await get_or_create_user(conn, user_id, username)
        await message.answer(
            "📅 *Расписание*\n\n"
            "Добро пожаловать! Я помогу тебе управлять расписанием.\n\n"
            "➕ *Добавить* — новое занятие\n"
            "📅 *Сегодня* — расписание на сегодня\n"
            "📆 *Неделя* — расписание на неделю\n"
            "⚙️ *Настройки* — настройки уведомлений",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard(),
        )
    finally:
        await conn.close()


async def cmd_help(message):
    await message.answer(
        "📅 *Команды:*\n\n"
        "/start — начать\n"
        "/today — расписание на сегодня\n"
        "/week — расписание на неделю\n"
        "/add — добавить занятие\n"
        "/delete — удалить занятие\n"
        "/settings — настройки",
        parse_mode="Markdown",
    )


async def show_today(message, user_id: int):
    conn = await get_connection()
    try:
        today = datetime.now().strftime("%Y-%m-%d")
        await _show_events(message, conn, user_id, today)
    finally:
        await conn.close()


async def show_events_for_date(message, user_id: int, event_date: str):
    conn = await get_connection()
    try:
        await _show_events(message, conn, user_id, event_date)
    finally:
        await conn.close()


async def _show_events(message, conn, user_id: int, event_date: str):
    events = await get_events_for_date(conn, user_id, event_date)
    
    if not events:
        formatted_date = datetime.strptime(event_date, "%Y-%m-%d").strftime("%d.%m.%Y")
        await message.answer(
            f"📅 *{formatted_date}*\n\n"
            "Нет занятий на этот день 😊",
            parse_mode="Markdown",
        )
        return

    day_name = datetime.strptime(event_date, "%Y-%m-%d").strftime("%A, %d.%m")
    text = f"📅 *{day_name}*\n\n"
    
    fired_ids = await get_fired_notifications(conn, user_id, event_date)
    
    for event in events:
        emoji = COLOR_EMOJI.get(event["color"], "⚪")
        repeat = REPEAT_LABELS.get(event["repeat_type"], "Один раз")
        
        line = f"{emoji} *{event['title']}*\n"
        line += f"⏰ {format_time(event['start_time'])} - {format_time(event['end_time'])}\n"
        
        if event["place"]:
            line += f"📍 {event['place']}\n"
        
        if event["reminder_minutes"] and event["reminder_minutes"] > 0:
            line += f"🔔 Напоминание за {event['reminder_minutes']} мин\n"
        
        if event["repeat_type"] != "once":
            line += f"🔄 {repeat}\n"
        
        if event["id"] in fired_ids:
            line += "✅ Уведомлено\n"
        
        line += f"\n`{event['id']}`\n"
        text += line + "\n"

    await message.answer(text, parse_mode="Markdown")


async def start_add_event(message, user_id: int):
    state = {
        "step": "title",
        "data": {},
    }
    # Store in user state (simplified)
    message.bot.user_states[user_id] = state
    await message.answer(
        "✏️ Введите *название* занятия:\n\n"
        "Например: Математика",
        parse_mode="Markdown",
    )


async def handle_event_title(message, user_id: int, text: str):
    state = message.bot.user_states.get(user_id, {})
    state["data"]["title"] = text.strip()
    state["step"] = "place"
    message.bot.user_states[user_id] = state
    
    await message.answer(
        "📍 Введите *место* (необязательно):\n\n"
        "Например: Аудитория 305, онлайн",
        parse_mode="Markdown",
    )


async def handle_event_place(message, user_id: int, text: str):
    state = message.bot.user_states.get(user_id, {})
    state["data"]["place"] = text.strip() if text.strip() else ""
    state["step"] = "start_time"
    message.bot.user_states[user_id] = state
    
    await message.answer(
        "⏰ Введите *время начала*:\n\n"
        "Формат: ЧЧ:ММ\n"
        "Например: 09:00",
        parse_mode="Markdown",
    )


async def handle_event_start(message, user_id: int, text: str):
    state = message.bot.user_states.get(user_id, {})
    state["data"]["start_time"] = text.strip()
    state["step"] = "end_time"
    message.bot.user_states[user_id] = state
    
    await message.answer(
        "⏰ Введите *время окончания*:\n\n"
        "Например: 10:30",
        parse_mode="Markdown",
    )


async def handle_event_end(message, user_id: int, text: str):
    state = message.bot.user_states.get(user_id, {})
    state["data"]["end_time"] = text.strip()
    state["step"] = "reminder"
    message.bot.user_states[user_id] = state
    
    await message.answer(
        "🔔 *Напоминание:*\n\n"
        "Когда напомнить о занятии?",
        reply_markup=get_reminder_keyboard(),
    )


async def handle_event_repeat(message, user_id: int, state: dict):
    state["step"] = "repeat"
    message.bot.user_states[user_id] = state
    
    await message.answer(
        "🔄 *Повтор:*\n\n"
        "Как часто повторять занятие?",
        reply_markup=get_repeat_keyboard(),
    )


async def handle_event_color(message, user_id: int, state: dict):
    state["step"] = "color"
    message.bot.user_states[user_id] = state
    
    await message.answer(
        "🎨 *Выберите цвет:*\n\n"
        "Цвет будет отображаться в списке",
        reply_markup=get_color_keyboard(),
    )


async def save_event(message, user_id: int, state: dict):
    data = state["data"]
    conn = await get_connection()
    try:
        event_id = await add_event(
            conn,
            user_id=user_id,
            title=data["title"],
            place=data.get("place", ""),
            start_time=data["start_time"],
            end_time=data["end_time"],
            reminder_minutes=int(data.get("reminder_minutes", 0)),
            repeat_type=data.get("repeat_type", "once"),
            color=data.get("color", "purple"),
            event_date=datetime.now().strftime("%Y-%m-%d"),
            original_date=datetime.now().strftime("%Y-%m-%d"),
        )
        
        emoji = COLOR_EMOJI.get(data.get("color", "purple"), "⚪")
        repeat = REPEAT_LABELS.get(data.get("repeat_type", "once"), "Один раз")
        
        await message.answer(
            f"✅ *Занятие добавлено!*\n\n"
            f"{emoji} {data['title']}\n"
            f"⏰ {data['start_time']} - {data['end_time']}\n"
            f"📍 {data.get('place', '—')}\n"
            f"🔔 {'За ' + str(data.get('reminder_minutes', 0)) + ' мин' if data.get('reminder_minutes', '0') != '0' else 'Без напоминания'}\n"
            f"🔄 {repeat}",
            parse_mode="Markdown",
        )
    finally:
        await conn.close()
    
    if user_id in message.bot.user_states:
        del message.bot.user_states[user_id]


async def handle_callback(callback, bot):
    data = callback.data.split(":")
    action = data[0]
    
    user_id = callback.from_user.id
    conn = await get_connection()
    
    try:
        if action == "date":
            event_date = data[1]
            await show_events_for_date(callback.message, user_id, event_date)
            
            formatted_date = datetime.strptime(event_date, "%Y-%m-%d").strftime("%d.%m.%Y")
            kb = get_date_keyboard(event_date)
            await bot.edit_message_text(
                f"📅 *{formatted_date}*\n\nВыберите дату:",
                chat_id=callback.message.chat.id,
                message_id=callback.message.message_id,
                parse_mode="Markdown",
                reply_markup=kb,
            )
            
        elif action == "edit":
            event_id = int(data[1])
            event = await get_event(conn, event_id, user_id)
            if event:
                kb = get_event_keyboard(event_id)
                await bot.edit_message_text(
                    f"✏️ *Редактирование*\n\n"
                    f"📝 {event['title']}\n"
                    f"⏰ {event['start_time']} - {event['end_time']}\n"
                    f"📍 {event['place'] or '—'}",
                    chat_id=callback.message.chat.id,
                    message_id=callback.message.message_id,
                    parse_mode="Markdown",
                    reply_markup=kb,
                )
                
        elif action == "delete":
            event_id = int(data[1])
            event = await get_event(conn, event_id, user_id)
            if event:
                await delete_event(conn, event_id, user_id)
                await bot.edit_message_text(
                    f"🗑 *Занятие удалено:*\n{event['title']}",
                    chat_id=callback.message.chat.id,
                    message_id=callback.message.message_id,
                    parse_mode="Markdown",
                    reply_markup=None,
                )
                
        elif action == "repeat":
            repeat_type = data[1]
            state = bot.user_states.get(user_id, {})
            state["data"]["repeat_type"] = repeat_type
            state["step"] = "color"
            bot.user_states[user_id] = state
            
            await bot.edit_message_text(
                "🎨 *Выберите цвет:*\n\n"
                "Цвет будет отображаться в списке",
                chat_id=callback.message.chat.id,
                message_id=callback.message.message_id,
                parse_mode="Markdown",
                reply_markup=get_color_keyboard(),
            )
            
        elif action == "reminder":
            reminder_minutes = data[1]
            state = bot.user_states.get(user_id, {})
            state["data"]["reminder_minutes"] = reminder_minutes
            state["step"] = "repeat"
            bot.user_states[user_id] = state
            
            await bot.edit_message_text(
                "🔄 *Повтор:*\n\n"
                "Как часто повторять занятие?",
                chat_id=callback.message.chat.id,
                message_id=callback.message.message_id,
                parse_mode="Markdown",
                reply_markup=get_repeat_keyboard(),
            )
            
        elif action == "color":
            color = data[1]
            state = bot.user_states.get(user_id, {})
            state["data"]["color"] = color
            state["step"] = "save"
            bot.user_states[user_id] = state
            
            await bot.edit_message_text(
                "✅ *Готово!*\n\n"
                "Занятие будет добавлено.",
                chat_id=callback.message.chat.id,
                message_id=callback.message.message_id,
                parse_mode="Markdown",
                reply_markup=None,
            )
            
            # Actually save
            emoji = COLOR_EMOJI.get(color, "⚪")
            repeat = REPEAT_LABELS.get(state["data"].get("repeat_type", "once"), "Один раз")
            
            await save_event(callback.message, user_id, state)
            
        elif action == "cancel":
            if user_id in bot.user_states:
                del bot.user_states[user_id]
            await bot.edit_message_text(
                "❌ Отменено",
                chat_id=callback.message.chat.id,
                message_id=callback.message.message_id,
                reply_markup=None,
            )
            
        elif action == "back":
            await show_today(callback.message, user_id)
            
    finally:
        await conn.close()
