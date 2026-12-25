import aiosqlite
import json
from datetime import datetime, date

DB_PATH = "schedule.db"


async def get_connection():
    conn = await aiosqlite.connect(DB_PATH)
    conn.row_factory = aiosqlite.Row
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            place TEXT,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            reminder_minutes INTEGER DEFAULT 0,
            repeat_type TEXT DEFAULT 'once',
            color TEXT DEFAULT 'purple',
            date TEXT NOT NULL,
            original_date TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            event_id INTEGER NOT NULL,
            fired BOOLEAN DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (event_id) REFERENCES events(id)
        )
    """)
    await conn.commit()
    return conn


async def get_or_create_user(conn, user_id: int, username: str = None):
    cursor = await conn.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = await cursor.fetchone()
    if not user:
        await conn.execute(
            "INSERT INTO users (id, username) VALUES (?, ?)",
            (user_id, username),
        )
        await conn.commit()
    return user


async def add_event(conn, user_id: int, title: str, place: str, start_time: str,
                    end_time: str, reminder_minutes: int, repeat_type: str, color: str,
                    event_date: str, original_date: str = None) -> int:
    cursor = await conn.execute(
        """INSERT INTO events (user_id, title, place, start_time, end_time,
           reminder_minutes, repeat_type, color, date, original_date)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, title, place, start_time, end_time, reminder_minutes,
         repeat_type, color, event_date, original_date),
    )
    await conn.commit()
    return cursor.lastrowid


async def get_events_for_date(conn, user_id: int, event_date: str):
    cursor = await conn.execute(
        """SELECT * FROM events WHERE user_id = ? AND (date = ? OR repeat_type != 'once')
           ORDER BY start_time""",
        (user_id, event_date),
    )
    return await cursor.fetchall()


async def get_event(conn, event_id: int, user_id: int):
    cursor = await conn.execute(
        "SELECT * FROM events WHERE id = ? AND user_id = ?",
        (event_id, user_id),
    )
    return await cursor.fetchone()


async def update_event(conn, event_id: int, user_id: int, title: str, place: str,
                       start_time: str, end_time: str, reminder_minutes: int,
                       repeat_type: str, color: str):
    await conn.execute(
        """UPDATE events SET title=?, place=?, start_time=?, end_time=?,
           reminder_minutes=?, repeat_type=?, color=?
           WHERE id=? AND user_id=?""",
        (title, place, start_time, end_time, reminder_minutes, repeat_type,
         color, event_id, user_id),
    )
    await conn.commit()


async def delete_event(conn, event_id: int, user_id: int):
    await conn.execute(
        "DELETE FROM events WHERE id=? AND user_id=?",
        (event_id, user_id),
    )
    await conn.commit()


async def delete_all_events(conn, user_id: int):
    await conn.execute(
        "DELETE FROM events WHERE user_id=?",
        (user_id,),
    )
    await conn.commit()


async def mark_notification_fired(conn, event_id: int, user_id: int):
    await conn.execute(
        """INSERT OR REPLACE INTO notifications (user_id, event_id, fired)
           VALUES (?, ?, 1)""",
        (user_id, event_id),
    )
    await conn.commit()


async def get_fired_notifications(conn, user_id: int, event_date: str):
    cursor = await conn.execute(
        """SELECT n.event_id FROM notifications n
           JOIN events e ON n.event_id = e.id
           WHERE n.user_id = ? AND n.fired = 1
           AND (e.date = ? OR e.repeat_type != 'once')""",
        (user_id, event_date),
    )
    rows = await cursor.fetchall()
    return {row["event_id"] for row in rows}
