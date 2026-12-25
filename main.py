import asyncio
import logging
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.enums import ParseMode

from config import BOT_TOKEN
from database import get_connection, get_or_create_user, get_events_for_date, mark_notification_fired, get_fired_notifications
from handlers import (
    cmd_start, cmd_help, show_today, start_add_event,
    handle_event_title, handle_event_place, handle_event_start,
    handle_event_end, handle_callback, save_event,
)
from keyboards import get_main_keyboard, get_settings_keyboard
from aiogram.types import CallbackQuery

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Прокси для Telegram API (если нужен)
# Формат: http://login:pass@proxy:port
PROXY_URL = None  # Вставь сюда свой прокси или оставь None

# Создаём сессию с прокси если нужен
if PROXY_URL:
    from aiogram.client.session.aiohttp import AiohttpSession, Proxy
    session = AiohttpSession(proxy=Proxy(url=PROXY_URL))
    bot = Bot(token=BOT_TOKEN, session=session)
else:
    bot = Bot(token=BOT_TOKEN)

dp = Dispatcher()
dp.user_states = {}


@dp.message(Command("start"))
async def start_handler(message: types.Message):
    await cmd_start(message, message.from_user.id, message.from_user.username)


@dp.message(Command("help"))
async def help_handler(message: types.Message):
    await cmd_help(message)


@dp.message(Command("today"))
async def today_handler(message: types.Message):
    await show_today(message, message.from_user.id)


@dp.message(Command("week"))
async def week_handler(message: types.Message):
    conn = await get_connection()
    try:
        today = datetime.now()
        text = "📆 *Расписание на неделю:*\n\n"
        
        for i in range(7):
            day = today + timedelta(days=i)
            day_str = day.strftime("%Y-%m-%d")
            day_name = day.strftime("%A, %d.%m")
            
            events = await get_events_for_date(conn, message.from_user.id, day_str)
            
            text += f"__{day_name}__\n"
            if events:
                for event in events:
                    text += f"  {event['start_time']} - {event['title']}\n"
            else:
                text += "  Нет занятий\n"
            text += "\n"
        
        await message.answer(text, parse_mode="Markdown")
    finally:
        await conn.close()


@dp.message(Command("add"))
async def add_handler(message: types.Message):
    await start_add_event(message, message.from_user.id)


@dp.message(Command("settings"))
async def settings_handler(message: types.Message):
    await message.answer(
        "⚙️ *Настройки*\n\n"
        "🔔 Уведомления включены\n"
        "⏰ Напоминания приходят в Telegram\n\n"
        "Я буду напоминать о занятиях заранее!",
        parse_mode="Markdown",
        reply_markup=get_settings_keyboard(),
    )


@dp.message(Command("delete"))
async def delete_handler(message: types.Message):
    conn = await get_connection()
    try:
        today = datetime.now().strftime("%Y-%m-%d")
        events = await get_events_for_date(conn, message.from_user.id, today)
        
        if not events:
            await message.answer("Нет занятий для удаления")
            return
        
        text = "🗑 *Выберите занятие:*\n\n"
        for event in events:
            text += f"`{event['id']}` {event['start_time']} {event['title']}\n"
        
        await message.answer(text, parse_mode="Markdown")
    finally:
        await conn.close()


# Text handlers for adding event
@dp.message()
async def text_handler(message: types.Message):
    user_id = message.from_user.id
    text = message.text
    
    state = dp.user_states.get(user_id)
    if not state:
        # Check if it's a button press
        if text in ["📅 Сегодня", "📆 Неделя", "➕ Добавить занятие", "⚙️ Настройки", "🗑 Очистить всё", "❌ Закрыть"]:
            if text == "📅 Сегодня":
                await show_today(message, user_id)
            elif text == "📆 Неделя":
                await week_handler(message)
            elif text == "➕ Добавить занятие":
                await start_add_event(message, user_id)
            elif text == "⚙️ Настройки":
                await settings_handler(message)
            elif text == "❌ Закрыть":
                await message.answer("До свидания! 👋", reply_markup=get_main_keyboard())
            return
        return
    
    step = state["step"]
    
    if step == "title":
        await handle_event_title(message, user_id, text)
    elif step == "place":
        await handle_event_place(message, user_id, text)
    elif step == "start_time":
        await handle_event_start(message, user_id, text)
    elif step == "end_time":
        await handle_event_end(message, user_id, text)
    elif step == "reminder":
        await handle_event_repeat(message, user_id, state)
    elif step == "repeat":
        state["step"] = "save"
        dp.user_states[user_id] = state
        await save_event(message, user_id, state)


# Notification checker
async def notification_checker():
    logger.info("Notification checker started")
    while True:
        try:
            conn = await get_connection()
            try:
                # Get all users
                cursor = await conn.execute("SELECT id FROM users")
                users = await cursor.fetchall()
                
                now = datetime.now()
                current_time = now.strftime("%H:%M")
                current_date = now.strftime("%Y-%m-%d")
                
                for user in users:
                    user_id = user["id"]
                    events = await get_events_for_date(conn, user_id, current_date)
                    fired_ids = await get_fired_notifications(conn, user_id, current_date)
                    
                    for event in events:
                        if (event["start_time"] == current_time and
                            event["reminder_minutes"] and
                            event["reminder_minutes"] > 0 and
                            event["id"] not in fired_ids):
                            
                            # Send notification
                            try:
                                reminder_text = f"🔔 *Напоминание*\n\n"
                                reminder_text += f"{event['title']}\n"
                                reminder_text += f"⏰ Через {event['reminder_minutes']} мин\n"
                                if event["place"]:
                                    reminder_text += f"📍 {event['place']}"
                                
                                await bot.send_message(
                                    user_id,
                                    reminder_text,
                                    parse_mode="Markdown",
                                )
                                
                                await mark_notification_fired(conn, event["id"], user_id)
                                logger.info(f"Notification sent to user {user_id} for event {event['id']}")
                            except Exception as e:
                                logger.error(f"Failed to send notification to user {user_id}: {e}")
            finally:
                await conn.close()
        except Exception as e:
            logger.error(f"Notification checker error: {e}")
        
        await asyncio.sleep(30)  # Check every 30 seconds


@dp.errors()
async def errors_handler(error: types.Message, exception: Exception):
    logger.error(f"Error: {error}, Exception: {exception}")


@dp.callback_query()
async def callback_handler(callback: CallbackQuery):
    await handle_callback(callback, bot)


async def main():
    # Start notification checker in background
    notif_task = asyncio.create_task(notification_checker())
    
    # Start polling
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        notif_task.cancel()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
