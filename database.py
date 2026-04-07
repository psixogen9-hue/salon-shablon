"""
Модуль работы с базой данных SQLite
"""

import sqlite3
from datetime import datetime, timedelta
from typing import List, Optional, Tuple
import config
import json


class Database:
    def __init__(self, db_name: str = config.DB_NAME):
        self.db_name = db_name

    def get_connection(self) -> sqlite3.Connection:
        """Создает соединение с БД"""
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        """Инициализация базы данных - создание таблиц"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Таблица рабочих дней
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS working_days (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT UNIQUE NOT NULL,
                is_active INTEGER DEFAULT 1
            )
        ''')

        # Таблица временных слотов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS time_slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day_id INTEGER NOT NULL,
                time TEXT NOT NULL,
                is_booked INTEGER DEFAULT 0,
                FOREIGN KEY (day_id) REFERENCES working_days (id),
                UNIQUE(day_id, time)
            )
        ''')

        # Таблица записей клиентов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                slot_id INTEGER NOT NULL,
                client_name TEXT NOT NULL,
                client_phone TEXT NOT NULL,
                created_at TEXT NOT NULL,
                reminder_job_id TEXT,
                FOREIGN KEY (slot_id) REFERENCES time_slots (id)
            )
        ''')

        # Таблица заявок для отдельного админ-бота
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS payment_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                payment_id TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                phone TEXT,
                note TEXT,
                screenshot_url TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL
            )
        ''')

        # Таблица пользователей (для профиля в боте)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                created_at TEXT NOT NULL,
                balance REAL NOT NULL DEFAULT 0,
                discount INTEGER NOT NULL DEFAULT 0
            )
        ''')

        # Мягкая миграция колонок для заказов (если таблица уже существовала)
        cursor.execute("PRAGMA table_info(payment_requests)")
        cols = {r["name"] for r in cursor.fetchall()}
        if "order_items" not in cols:
            cursor.execute("ALTER TABLE payment_requests ADD COLUMN order_items TEXT")
        if "client_username" not in cols:
            cursor.execute("ALTER TABLE payment_requests ADD COLUMN client_username TEXT")
        if "client_name" not in cols:
            cursor.execute("ALTER TABLE payment_requests ADD COLUMN client_name TEXT")

        conn.commit()
        conn.close()

    # ==================== ПРОФИЛЬ/ПОЛЬЗОВАТЕЛИ ====================

    def ensure_user(self, user_id: int) -> None:
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
        row = cur.fetchone()
        if not row:
            cur.execute(
                "INSERT INTO users (user_id, created_at, balance, discount) VALUES (?, ?, 0, 0)",
                (user_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
        conn.close()

    def get_user_profile(self, user_id: int) -> dict:
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("SELECT user_id, created_at, balance, discount FROM users WHERE user_id = ?", (user_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            self.ensure_user(user_id)
            return self.get_user_profile(user_id)
        cur.execute("SELECT COUNT(*) AS cnt FROM payment_requests WHERE user_id = ?", (user_id,))
        cnt = int(cur.fetchone()["cnt"])
        conn.close()
        return {
            "user_id": int(row["user_id"]),
            "created_at": row["created_at"],
            "balance": float(row["balance"]),
            "discount": int(row["discount"]),
            "purchases": cnt,
        }

    # ==================== ЗАКАЗЫ (ИСТОРИЯ) ====================

    def get_user_orders(self, user_id: int, limit: int = 25) -> List[dict]:
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, amount, status, created_at, order_items
            FROM payment_requests
            WHERE user_id = ?
            ORDER BY datetime(created_at) DESC
            LIMIT ?
            """,
            (user_id, limit),
        )
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        for r in rows:
            try:
                r["order_items"] = json.loads(r.get("order_items") or "[]")
            except Exception:
                r["order_items"] = []
        return rows

    def get_user_order_by_id(self, user_id: int, order_id: int) -> Optional[dict]:
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, payment_id, amount, status, created_at, order_items, note
            FROM payment_requests
            WHERE user_id = ? AND id = ?
            """,
            (user_id, order_id),
        )
        row = cur.fetchone()
        conn.close()
        if not row:
            return None
        d = dict(row)
        try:
            d["order_items"] = json.loads(d.get("order_items") or "[]")
        except Exception:
            d["order_items"] = []
        return d

    # ==================== РАБОЧИЕ ДНИ ====================

    def add_working_day(self, date_str: str) -> int:
        """Добавляет рабочий день"""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                'INSERT OR IGNORE INTO working_days (date) VALUES (?)',
                (date_str,)
            )
            conn.commit()
            cursor.execute(
                'SELECT id FROM working_days WHERE date = ?',
                (date_str,)
            )
            day_id = cursor.fetchone()[0]
            return day_id
        finally:
            conn.close()

    def get_working_day(self, date_str: str) -> Optional[dict]:
        """Получает рабочий день по дате"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM working_days WHERE date = ? AND is_active = 1',
            (date_str,)
        )
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_available_days(self, limit: int = 30) -> List[dict]:
        """Получает список доступных дней (с незанятыми слотами)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        today = datetime.now().strftime('%Y-%m-%d')

        cursor.execute('''
            SELECT DISTINCT wd.* FROM working_days wd
            JOIN time_slots ts ON wd.id = ts.day_id
            WHERE wd.date >= ?
            AND wd.is_active = 1
            AND ts.is_booked = 0
            ORDER BY wd.date
            LIMIT ?
        ''', (today, limit))

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def close_day(self, date_str: str) -> bool:
        """Закрывает день для записи"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE working_days SET is_active = 0 WHERE date = ?',
            (date_str,)
        )
        conn.commit()
        conn.close()
        return cursor.rowcount > 0

    # ==================== ВРЕМЕННЫЕ СЛОТЫ ====================

    def add_time_slot(self, day_id: int, time_str: str) -> bool:
        """Добавляет временной слот к рабочему дню"""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                'INSERT INTO time_slots (day_id, time) VALUES (?, ?)',
                (day_id, time_str)
            )
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    def delete_time_slot(self, slot_id: int) -> bool:
        """Удаляет временной слот"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'DELETE FROM time_slots WHERE id = ? AND is_booked = 0',
            (slot_id,)
        )
        conn.commit()
        conn.close()
        return cursor.rowcount > 0

    def get_available_slots(self, date_str: str) -> List[dict]:
        """Получает доступные слоты для даты"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT ts.* FROM time_slots ts
            JOIN working_days wd ON ts.day_id = wd.id
            WHERE wd.date = ?
            AND wd.is_active = 1
            AND ts.is_booked = 0
            ORDER BY ts.time
        ''', (date_str,))

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_all_slots_for_day(self, date_str: str) -> List[dict]:
        """Получает все слоты для даты (включая занятые)"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT ts.*, a.client_name, a.client_phone, a.user_id
            FROM time_slots ts
            JOIN working_days wd ON ts.day_id = wd.id
            LEFT JOIN appointments a ON ts.id = a.slot_id
            WHERE wd.date = ?
            AND wd.is_active = 1
            ORDER BY ts.time
        ''', (date_str,))

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def book_slot(self, slot_id: int) -> bool:
        """Помечает слот как занятый"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE time_slots SET is_booked = 1 WHERE id = ? AND is_booked = 0',
            (slot_id,)
        )
        conn.commit()
        conn.close()
        return cursor.rowcount > 0

    def unbook_slot(self, slot_id: int) -> bool:
        """Освобождает слот"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE time_slots SET is_booked = 0 WHERE id = ?',
            (slot_id,)
        )
        conn.commit()
        conn.close()
        return cursor.rowcount > 0

    # ==================== ЗАПИСИ ====================

    def create_appointment(
        self,
        user_id: int,
        slot_id: int,
        client_name: str,
        client_phone: str
    ) -> Optional[int]:
        """Создает запись клиента"""
        conn = self.get_connection()
        cursor = conn.cursor()
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        try:
            cursor.execute('''
                INSERT INTO appointments (user_id, slot_id, client_name, client_phone, created_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, slot_id, client_name, client_phone, created_at))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error:
            return None
        finally:
            conn.close()

    def get_user_appointment(self, user_id: int) -> Optional[dict]:
        """Получает активную запись пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT a.*, wd.date, ts.time
            FROM appointments a
            JOIN time_slots ts ON a.slot_id = ts.id
            JOIN working_days wd ON ts.day_id = wd.id
            WHERE a.user_id = ?
            AND wd.date >= date('now')
            ORDER BY wd.date, ts.time
            LIMIT 1
        ''', (user_id,))

        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_appointment_by_id(self, appointment_id: int) -> Optional[dict]:
        """Получает запись по ID"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT a.*, wd.date, ts.time
            FROM appointments a
            JOIN time_slots ts ON a.slot_id = ts.id
            JOIN working_days wd ON ts.day_id = wd.id
            WHERE a.id = ?
        ''', (appointment_id,))

        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def cancel_appointment(self, appointment_id: int) -> Optional[dict]:
        """Отменяет запись и возвращает информацию об отмененной записи"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Получаем slot_id перед удалением
        cursor.execute(
            'SELECT slot_id FROM appointments WHERE id = ?',
            (appointment_id,)
        )
        row = cursor.fetchone()

        if row:
            slot_id = row['slot_id']
            cursor.execute(
                'DELETE FROM appointments WHERE id = ?',
                (appointment_id,)
            )
            cursor.execute(
                'UPDATE time_slots SET is_booked = 0 WHERE id = ?',
                (slot_id,)
            )
            conn.commit()

        conn.close()
        return dict(row) if row else None

    def update_reminder_job(self, appointment_id: int, job_id: str):
        """Обновляет ID задачи напоминания"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE appointments SET reminder_job_id = ? WHERE id = ?',
            (job_id, appointment_id)
        )
        conn.commit()
        conn.close()

    def get_appointment_by_job_id(self, job_id: str) -> Optional[dict]:
        """Получает запись по ID задачи напоминания"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute(
            'SELECT * FROM appointments WHERE reminder_job_id = ?',
            (job_id,)
        )

        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_future_appointments(self) -> List[dict]:
        """Получает все будущие записи (для восстановления напоминаний)"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT a.*, wd.date, ts.time
            FROM appointments a
            JOIN time_slots ts ON a.slot_id = ts.id
            JOIN working_days wd ON ts.day_id = wd.id
            WHERE wd.date >= date('now')
            ORDER BY wd.date, ts.time
        ''')

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_all_appointments_for_date(self, date_str: str) -> List[dict]:
        """Получает все записи на конкретную дату"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT a.*, ts.time
            FROM appointments a
            JOIN time_slots ts ON a.slot_id = ts.id
            JOIN working_days wd ON ts.day_id = wd.id
            WHERE wd.date = ?
            ORDER BY ts.time
        ''', (date_str,))

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    # ==================== ЗАЯВКИ ДЛЯ АДМИН-БОТА ====================

    def create_payment_request(
        self,
        payment_id: str,
        user_id: int,
        amount: int,
        phone: str,
        note: str,
        screenshot_url: str
    ) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        try:
            cursor.execute('''
                INSERT INTO payment_requests (payment_id, user_id, amount, phone, note, screenshot_url, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
            ''', (payment_id, user_id, amount, phone, note, screenshot_url, created_at))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    def get_payment_request(self, payment_id: str) -> Optional[dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM payment_requests WHERE payment_id = ?', (payment_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def update_payment_request_status(self, payment_id: str, status: str) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE payment_requests SET status = ? WHERE payment_id = ?', (status, payment_id))
        conn.commit()
        affected = cursor.rowcount > 0
        conn.close()
        return affected


# Глобальный экземпляр базы данных
db = Database()
