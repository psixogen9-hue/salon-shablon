"""
Crystal Lashes Web Admin
Простой сервер для управления ботом через веб-интерфейс
"""

import http.server
import socketserver
import json
import sqlite3
import os
import base64
import sys
import urllib.request
import threading
import time
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlparse

PORT = int(os.getenv("PORT", "8080"))
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'manicure_bot.db')
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
ROOT_DIR = os.path.dirname(os.path.dirname(__file__))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)
import config
EXTERNAL_ASSETS = [
    r"C:\Users\kiril\.cursor\projects\c-Users-kiril-manicure-bot\assets\c__Users_kiril_AppData_Roaming_Cursor_User_workspaceStorage_eb1ae0b6aaef154c7f986ec45a123760_images_________-cbeede38-9dc7-41a0-ad0a-62cb8d8e1f9a.png",
    r"C:\Users\kiril\.cursor\projects\c-Users-kiril-manicure-bot\assets\c__Users_kiril_AppData_Roaming_Cursor_User_workspaceStorage_eb1ae0b6aaef154c7f986ec45a123760_images_3_______-2676e791-0ee2-48df-93ea-7a192e56e505.png",
    r"C:\Users\kiril\.cursor\projects\c-Users-kiril-manicure-bot\assets\c__Users_kiril_AppData_Roaming_Cursor_User_workspaceStorage_eb1ae0b6aaef154c7f986ec45a123760_images_____________________-625d7bd1-742f-4acc-80b3-903ed6b6822d.png",
    r"C:\Users\kiril\.cursor\projects\c-Users-kiril-manicure-bot\assets\c__Users_kiril_AppData_Roaming_Cursor_User_workspaceStorage_eb1ae0b6aaef154c7f986ec45a123760_images_________________________-ca79c751-9a2e-4710-b7c0-24e46df1cf18.png",
    r"C:\Users\kiril\.cursor\projects\c-Users-kiril-manicure-bot\assets\c__Users_kiril_AppData_Roaming_Cursor_User_workspaceStorage_eb1ae0b6aaef154c7f986ec45a123760_images_2_______-9361c9e7-efa9-4c46-9fd6-96afcf7a1383.png",
    r"C:\Users\kiril\.cursor\projects\c-Users-kiril-manicure-bot\assets\c__Users_kiril_AppData_Roaming_Cursor_User_workspaceStorage_eb1ae0b6aaef154c7f986ec45a123760_images______________-805f35eb-9634-4836-8887-a75c9a74f838.png",
    r"C:\Users\kiril\.cursor\projects\c-Users-kiril-manicure-bot\assets\c__Users_kiril_AppData_Roaming_Cursor_User_workspaceStorage_eb1ae0b6aaef154c7f986ec45a123760_images______-0ce3cec5-ce09-42a2-9f85-f7e079426f4c.png",
    r"C:\Users\kiril\.cursor\projects\c-Users-kiril-manicure-bot\assets\c__Users_kiril_AppData_Roaming_Cursor_User_workspaceStorage_eb1ae0b6aaef154c7f986ec45a123760_images_94135b620d063c99bfa41ff8cc4b6b78-c7d6b8a4-082e-41cc-9ce7-ddba89c4fe58.png",
    r"C:\Users\kiril\.cursor\projects\c-Users-kiril-manicure-bot\assets\c__Users_kiril_AppData_Roaming_Cursor_User_workspaceStorage_eb1ae0b6aaef154c7f986ec45a123760_images_00a86498792cba1804f29f104b47ef95-bb70ddce-fd89-4e70-a14e-699a886190a0.png",
]


class CORSRequestHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP handler with CORS и API endpoints"""

    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def log_message(self, format, *args):
        """Кастомный лог"""
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {args[0]}")

    def get_db_connection(self):
        """Создает соединение с БД бота"""
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

    def ensure_payment_columns(self):
        conn = self.get_db_connection()
        cur = conn.cursor()
        cur.execute("PRAGMA table_info(payment_requests)")
        cols = {r["name"] for r in cur.fetchall()}
        if "order_items" not in cols:
            cur.execute("ALTER TABLE payment_requests ADD COLUMN order_items TEXT")
        if "client_username" not in cols:
            cur.execute("ALTER TABLE payment_requests ADD COLUMN client_username TEXT")
        if "client_name" not in cols:
            cur.execute("ALTER TABLE payment_requests ADD COLUMN client_name TEXT")
        conn.commit()
        conn.close()

    def do_GET(self):
        """Обработка GET запросов"""
        parsed = urlparse(self.path)
        path = parsed.path

        # API endpoints
        if path == '/api/stats':
            self.send_stats()
        elif path == '/api/appointments':
            self.send_appointments()
        elif path == '/api/working-days':
            self.send_working_days()
        elif path == '/api/services':
            self.send_services()
        elif path == '/api/products':
            self.send_products()
        elif path == '/api/gallery':
            self.send_gallery()
        elif path == '/api/orders':
            query = parse_qs(parsed.query)
            user_id = int(query.get('userId', [0])[0] or 0)
            self.send_orders(user_id)
        elif path == '/api/order-status':
            query = parse_qs(parsed.query)
            payment_id = str(query.get('paymentId', [''])[0] or '').strip()
            self.send_order_status(payment_id)
        elif path == '/api/slots':
            query = parse_qs(parsed.query)
            date = query.get('date', [None])[0]
            self.send_slots(date)
        elif path.startswith('/api/asset/'):
            try:
                asset_idx = int(path.split('/')[-1])
                self.send_external_asset(asset_idx)
            except ValueError:
                self.send_error(400, "Invalid asset id")
        # Static files
        elif path == '/':
            self.serve_file('index.html')
        elif path == '/client':
            self.serve_file('client-webapp.html')
        elif path.startswith('/uploads/'):
            self.serve_file(path.lstrip('/'))
        elif path.endswith(('.html', '.css', '.js', '.webp', '.png', '.jpg', '.jpeg', '.svg')):
            self.serve_file(path.lstrip('/'))
        else:
            self.send_error(404)

    def do_POST(self):
        """Обработка POST запросов"""
        parsed = urlparse(self.path)
        path = parsed.path

        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length) if content_length > 0 else b'{}'

        try:
            data = json.loads(body) if body else {}
        except json.JSONDecodeError:
            data = {}

        if path == '/api/working-days':
            self.create_working_day(data)
        elif path == '/api/appointments':
            self.create_appointment(data)
        elif path == '/api/cancel-appointment':
            self.cancel_appointment(data)
        elif path == '/api/upload-payment':
            self.upload_payment_screenshot(data)
        elif path == '/api/notify-payment':
            self.notify_payment(data)
        else:
            self.send_error(404)

    def do_DELETE(self):
        """Обработка DELETE запросов"""
        parsed = urlparse(self.path)
        path = parsed.path

        if path.startswith('/api/working-days/'):
            date = path.split('/')[-1]
            self.delete_working_day(date)
        elif path.startswith('/api/appointments/'):
            try:
                appt_id = int(path.split('/')[-1])
                self.delete_appointment(appt_id)
            except ValueError:
                self.send_error(400, "Invalid appointment ID")
        else:
            self.send_error(404)

    # ===== API Methods =====

    def send_stats(self):
        """Возвращает статистику"""
        conn = self.get_db_connection()
        cursor = conn.cursor()

        # Количество рабочих дней
        cursor.execute("SELECT COUNT(*) FROM working_days WHERE is_active = 1")
        total_days = cursor.fetchone()[0]

        # Количество записей
        cursor.execute("SELECT COUNT(*) FROM appointments")
        total_appointments = cursor.fetchone()[0]

        # Свободные слоты
        cursor.execute("""
            SELECT COUNT(*) FROM time_slots ts
            JOIN working_days wd ON ts.day_id = wd.id
            WHERE ts.is_booked = 0 AND wd.is_active = 1 AND wd.date >= date('now')
        """)
        available_slots = cursor.fetchone()[0]

        # Прогноз дохода (усредненно)
        avg_price = 2000
        estimated_revenue = total_appointments * avg_price

        conn.close()

        self.send_json({
            'totalDays': total_days,
            'totalAppointments': total_appointments,
            'availableSlots': available_slots,
            'estimatedRevenue': estimated_revenue
        })

    def send_appointments(self):
        """Возвращает все записи"""
        conn = self.get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT a.id, a.user_id, a.client_name, a.client_phone,
                   wd.date, ts.time
            FROM appointments a
            JOIN time_slots ts ON a.slot_id = ts.id
            JOIN working_days wd ON ts.day_id = wd.id
            WHERE wd.date >= date('now')
            ORDER BY wd.date, ts.time
        """)

        appointments = [dict(row) for row in cursor.fetchall()]
        conn.close()

        self.send_json(appointments)

    def send_working_days(self):
        """Возвращает рабочие дни"""
        conn = self.get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT wd.id, wd.date, wd.is_active,
                   COUNT(ts.id) as total_slots,
                   SUM(CASE WHEN ts.is_booked = 0 THEN 1 ELSE 0 END) as free_slots
            FROM working_days wd
            LEFT JOIN time_slots ts ON wd.id = ts.day_id
            WHERE wd.date >= date('now')
            GROUP BY wd.id
            ORDER BY wd.date
        """)

        days = [dict(row) for row in cursor.fetchall()]
        conn.close()

        self.send_json(days)

    def send_slots(self, date=None):
        """Возвращает слоты"""
        if not date:
            self.send_json([])
            return

        conn = self.get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT ts.id, ts.time, ts.is_booked,
                   a.client_name, a.client_phone
            FROM time_slots ts
            JOIN working_days wd ON ts.day_id = wd.id
            LEFT JOIN appointments a ON ts.id = a.slot_id
            WHERE wd.date = ?
            ORDER BY ts.time
        """, (date,))

        slots = [dict(row) for row in cursor.fetchall()]
        conn.close()

        self.send_json(slots)

    def send_services(self):
        """Возвращает услуги"""
        services = {
            'Классическое наращивание': {
                'price': 1500, 'duration': '2 часа',
                'description': 'Натуральный объём, идеально для первого раза',
                'emoji': '✨'
            },
            '2D объём (двойной)': {
                'price': 2000, 'duration': '2.5 часа',
                'description': 'Насыщенный взгляд, эффект подводки',
                'emoji': '💫'
            },
            '3D объём (тройной)': {
                'price': 2500, 'duration': '3 часа',
                'description': 'Максимальный объём, выразительный взгляд',
                'emoji': '🔥'
            },
            'Снятие ресниц': {
                'price': 300, 'duration': '30 минут',
                'description': 'Безопасное снятие с сохранением своих ресниц',
                'emoji': '🧼'
            },
            'Коррекция': {
                'price': 1200, 'duration': '1.5 часа',
                'description': 'Обновление наращенных ресниц',
                'emoji': '✏️'
            },
            'Ламинирование ресниц': {
                'price': 1800, 'duration': '1.5 часа',
                'description': 'Подкручивание и укрепление своих ресниц',
                'emoji': '🌟'
            }
        }
        self.send_json(services)

    def send_products(self):
        items = [
            ("Классическое наращивание", 1500, "lashes", "Натуральный объем, мягкий эффект на каждый день."),
            ("2D объём", 2000, "lashes", "Двойной объем для яркого, но аккуратного взгляда."),
            ("3D объём", 2500, "lashes", "Максимально выразительный эффект и плотность."),
            ("Ламинирование ресниц", 1800, "lashes", "Подкручивание, питание и блеск натуральных ресниц."),
            ("Коррекция", 1200, "lashes", "Обновление носки и восстановление аккуратной формы."),
            ("Снятие ресниц", 300, "lashes", "Безопасное снятие с бережным уходом."),
            ("Маникюр с дизайном", 1700, "nails", "Комбинированный маникюр с покрытием и дизайном."),
        ]
        products = []
        for idx, (name, price, category, description) in enumerate(items):
            products.append({
                "id": idx + 1,
                "name": name,
                "price": price,
                "image": f"/api/asset/{idx}",
                "category": category,
                "stock": 16,
                "description": description,
            })
        self.send_json(products)

    def send_gallery(self):
        self.send_json([{"id": i, "url": f"/api/asset/{i}"} for i in range(len(EXTERNAL_ASSETS))])

    def send_orders(self, user_id: int):
        if not user_id:
            self.send_json([])
            return
        self.ensure_payment_columns()
        conn = self.get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT payment_id, amount, status, created_at, note, order_items
            FROM payment_requests
            WHERE user_id = ?
            ORDER BY datetime(created_at) DESC
        """, (user_id,))
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        for row in rows:
            try:
                row["order_items"] = json.loads(row.get("order_items") or "[]")
            except Exception:
                row["order_items"] = []
        self.send_json(rows)

    def send_order_status(self, payment_id: str):
        if not payment_id:
            self.send_json({"ok": False, "error": "paymentId required"}, 400)
            return
        conn = self.get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT payment_id, status, created_at FROM payment_requests WHERE payment_id = ?",
            (payment_id,),
        )
        row = cur.fetchone()
        conn.close()
        if not row:
            self.send_json({"ok": False, "exists": False})
            return
        self.send_json({"ok": True, "exists": True, "payment_id": row["payment_id"], "status": row["status"], "created_at": row["created_at"]})

    def send_external_asset(self, idx: int):
        if idx < 0 or idx >= len(EXTERNAL_ASSETS):
            self.send_error(404, "Asset not found")
            return
        asset_path = EXTERNAL_ASSETS[idx]
        if not os.path.exists(asset_path):
            self.send_error(404, "Asset file missing")
            return
        self.send_response(200)
        self.send_header('Content-Type', 'image/png')
        self.send_header('Content-Length', os.path.getsize(asset_path))
        self.end_headers()
        with open(asset_path, 'rb') as f:
            self.wfile.write(f.read())

    def upload_payment_screenshot(self, data):
        image_data = data.get("imageData", "")
        user_id = int(data.get("userId", 0))
        if not image_data.startswith("data:image/"):
            self.send_json({"error": "Invalid image payload"}, 400)
            return
        try:
            if not os.path.exists(UPLOAD_DIR):
                os.makedirs(UPLOAD_DIR, exist_ok=True)
            ext = "png"
            if ";base64," in image_data:
                head, body = image_data.split(";base64,", 1)
                if "jpeg" in head or "jpg" in head:
                    ext = "jpg"
                raw = base64.b64decode(body)
            else:
                self.send_json({"error": "Unsupported encoding"}, 400)
                return
            name = f"payment_{user_id}_{int(datetime.now().timestamp())}.{ext}"
            file_path = os.path.join(UPLOAD_DIR, name)
            with open(file_path, "wb") as f:
                f.write(raw)
            self.send_json({"url": f"/uploads/{name}"})
        except Exception as e:
            self.send_json({"error": str(e)}, 500)

    def _tg_request(self, token: str, method: str, payload: dict):
        url = f"https://api.telegram.org/bot{token}/{method}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _tg_request_retry(self, token: str, method: str, payload: dict, retries: int = 4):
        last_error = None
        for attempt in range(retries):
            try:
                return self._tg_request(token, method, payload)
            except Exception as e:
                last_error = e
                time.sleep(0.8 + attempt * 0.5)
        raise last_error

    def _send_payment_notifications_async(self, payload: dict):
        payment_id = payload["payment_id"]
        user_id = payload["user_id"]
        amount = payload["amount"]
        phone = payload["phone"]
        note_full = payload["note_full"]
        screenshot_url = payload["screenshot_url"]
        username = (payload.get("username") or "").strip()
        username_text = f"@{username}" if username else "без username"
        created_at = payload.get("created_at") or datetime.now().strftime("%d.%m.%Y %H:%M")
        visit_date = payload.get("visit_date") or ""
        visit_time = payload.get("visit_time") or ""
        order_items = payload.get("order_items") or []

        admin_text = (
            "💳 <b>Новая заявка на оплату</b>\n\n"
            f"ID: <code>{payment_id}</code>\n"
            f"User ID: <code>{user_id}</code>\n"
            f"User: {username_text}\n"
            f"<a href=\"tg://user?id={user_id}\">Написать клиенту</a>\n"
            f"Сумма: <b>{amount} ₽</b>\n"
            f"Телефон: <code>{phone or '—'}</code>\n"
            f"Комментарий: {note_full or '—'}"
        )
        keyboard = {
            "inline_keyboard": [[
                {"text": "✅ Одобрить", "callback_data": f"adm_pay_approve_{payment_id}"},
                {"text": "❌ Отклонить", "callback_data": f"adm_pay_reject_{payment_id}"}
            ]]
        }

        try:
            if screenshot_url:
                self._tg_request_retry(config.ADMIN_BOT_TOKEN, "sendPhoto", {
                    "chat_id": config.ADMIN_BOT_OWNER_ID,
                    "photo": screenshot_url,
                    "caption": admin_text,
                    "parse_mode": "HTML",
                    "reply_markup": keyboard,
                })
            else:
                self._tg_request_retry(config.ADMIN_BOT_TOKEN, "sendMessage", {
                    "chat_id": config.ADMIN_BOT_OWNER_ID,
                    "text": admin_text + "\nСкрин: не приложен",
                    "parse_mode": "HTML",
                    "reply_markup": keyboard,
                })

            # Клиентское уведомление не блокирует общий успех отправки админу
            try:
                planned_time = f"{visit_date} {visit_time}".strip() or "Не указано"
                if isinstance(order_items, list) and order_items:
                    order_lines = "\n".join(
                        f"- {str(it.get('name', 'Товар')).strip()} x {int(it.get('qty', 1) or 1)} шт"
                        for it in order_items
                    )
                else:
                    order_lines = "- Не указано"
                client_text = (
                    f"Покупка №:  {payment_id}\n"
                    f"Время покупки:  {created_at}\n"
                    "Метод оплаты:  Перевод по СБП\n"
                    f"Сумма заказа:  {amount} RUB\n"
                    f"Оплачено:  {amount} ₽\n\n"
                    "Статус оплаты:  Ожидание 🕘\n"
                    f"Запланированное время :  {planned_time}\n\n"
                    "Состав заказа:\n"
                    f"{order_lines}"
                )
                self._tg_request_retry(config.BOT_TOKEN, "sendMessage", {
                    "chat_id": user_id,
                    "text": client_text,
                }, retries=3)
            except Exception as client_error:
                print(f"[notify] client message failed for {payment_id}: {client_error}")
        except Exception as e:
            print(f"[notify] admin send failed for {payment_id}: {e}")

    def notify_payment(self, data):
        self.ensure_payment_columns()
        payment_id = str(data.get("paymentId", int(datetime.now().timestamp())))
        user_id = int(data.get("userId", 0))
        amount = int(data.get("amount", 0))
        phone = data.get("phone", "")
        note = data.get("note", "")
        payer_name = data.get("payerName", "")
        username = data.get("username", "")
        order_items = data.get("orderItems", [])
        visit_date = data.get("visitDate", "")
        visit_time = data.get("visitTime", "")
        screenshot_url = data.get("screenshotUrl", "")
        if screenshot_url.startswith("/"):
            host = self.headers.get("Host", f"localhost:{PORT}")
            screenshot_url = f"https://{host}{screenshot_url}"

        note_full = note
        if payer_name:
            note_full += f" | Имя: {payer_name}"
        if visit_date and visit_time:
            note_full += f" | Визит: {visit_date} {visit_time}"

        # Save request in DB for admin bot callbacks
        conn = self.get_db_connection()
        cur = conn.cursor()
        try:
            cur.execute("SELECT id, status FROM payment_requests WHERE payment_id = ?", (payment_id,))
            exists = cur.fetchone()
            if exists:
                self.send_json({"ok": True, "paymentId": payment_id, "duplicate": True})
                return
            cur.execute("""
                INSERT OR IGNORE INTO payment_requests
                (payment_id, user_id, amount, phone, note, screenshot_url, status, created_at, order_items, client_username, client_name)
                VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?)
            """, (
                payment_id,
                user_id,
                amount,
                phone,
                note_full,
                screenshot_url,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                json.dumps(order_items, ensure_ascii=False),
                username,
                payer_name,
            ))
            conn.commit()
        finally:
            conn.close()

        threading.Thread(
            target=self._send_payment_notifications_async,
            args=({
                "payment_id": payment_id,
                "user_id": user_id,
                "amount": amount,
                "phone": phone,
                "note_full": note_full,
                "screenshot_url": screenshot_url,
                "username": username,
                "visit_date": visit_date,
                "visit_time": visit_time,
                "order_items": order_items,
                "created_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
            },),
            daemon=True
        ).start()

        self.send_json({"ok": True, "paymentId": payment_id, "queued": True})

    def create_working_day(self, data):
        """Создает рабочий день"""
        date = data.get('date')
        time_slots = data.get('timeSlots', [])

        if not date:
            self.send_json({'error': 'Date is required'}, 400)
            return

        conn = self.get_db_connection()
        cursor = conn.cursor()

        try:
            # Проверяем существование
            cursor.execute('SELECT id FROM working_days WHERE date = ?', (date,))
            existing = cursor.fetchone()

            if existing:
                self.send_json({'error': 'Day already exists'}, 400)
                return

            # Создаем рабочий день
            cursor.execute(
                'INSERT INTO working_days (date, is_active) VALUES (?, 1)',
                (date,)
            )
            day_id = cursor.lastrowid

            # Создаем слоты
            if not time_slots:
                time_slots = [f"{h:02d}:00" for h in range(10, 20)]

            for time_str in time_slots:
                cursor.execute(
                    'INSERT INTO time_slots (day_id, time) VALUES (?, ?)',
                    (day_id, time_str)
                )

            conn.commit()
            self.send_json({'id': day_id, 'date': date, 'message': 'Day created'})

        except Exception as e:
            conn.rollback()
            self.send_json({'error': str(e)}, 500)
        finally:
            conn.close()

    def create_appointment(self, data):
        """Создает запись"""
        conn = self.get_db_connection()
        cursor = conn.cursor()

        try:
            slot_id = data.get('slotId')
            user_id = data.get('userId', 0)
            client_name = data.get('clientName', '')
            client_phone = data.get('clientPhone', '')

            if not slot_id:
                self.send_json({'error': 'Slot ID is required'}, 400)
                return

            # Проверяем доступность слота
            cursor.execute(
                'SELECT is_booked FROM time_slots WHERE id = ?',
                (slot_id,)
            )
            slot = cursor.fetchone()

            if not slot or slot['is_booked']:
                self.send_json({'error': 'Slot is not available'}, 400)
                return

            # Бронируем слот
            cursor.execute(
                'UPDATE time_slots SET is_booked = 1 WHERE id = ?',
                (slot_id,)
            )

            # Создаем запись
            created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            cursor.execute('''
                INSERT INTO appointments (user_id, slot_id, client_name, client_phone, created_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, slot_id, client_name, client_phone, created_at))

            appointment_id = cursor.lastrowid
            conn.commit()

            self.send_json({
                'id': appointment_id,
                'message': 'Appointment created'
            })

        except Exception as e:
            conn.rollback()
            self.send_json({'error': str(e)}, 500)
        finally:
            conn.close()

    def cancel_appointment(self, data):
        """Отменяет запись"""
        appointment_id = data.get('appointmentId')

        if not appointment_id:
            self.send_json({'error': 'Appointment ID is required'}, 400)
            return

        conn = self.get_db_connection()
        cursor = conn.cursor()

        try:
            # Получаем slot_id
            cursor.execute(
                'SELECT slot_id FROM appointments WHERE id = ?',
                (appointment_id,)
            )
            row = cursor.fetchone()

            if not row:
                self.send_json({'error': 'Appointment not found'}, 404)
                return

            slot_id = row['slot_id']

            # Удаляем запись
            cursor.execute('DELETE FROM appointments WHERE id = ?', (appointment_id,))

            # Освобождаем слот
            cursor.execute(
                'UPDATE time_slots SET is_booked = 0 WHERE id = ?',
                (slot_id,)
            )

            conn.commit()
            self.send_json({'message': 'Appointment cancelled'})

        except Exception as e:
            conn.rollback()
            self.send_json({'error': str(e)}, 500)
        finally:
            conn.close()

    def delete_working_day(self, date):
        """Удаляет рабочий день"""
        conn = self.get_db_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('SELECT id FROM working_days WHERE date = ?', (date,))
            day = cursor.fetchone()

            if not day:
                self.send_json({'error': 'Day not found'}, 404)
                return

            day_id = day['id']

            # Проверяем есть ли записи
            cursor.execute('''
                SELECT COUNT(*) FROM appointments a
                JOIN time_slots ts ON a.slot_id = ts.id
                WHERE ts.day_id = ?
            ''', (day_id,))

            if cursor.fetchone()[0] > 0:
                self.send_json({'error': 'Day has appointments'}, 400)
                return

            # Удаляем слоты
            cursor.execute('DELETE FROM time_slots WHERE day_id = ?', (day_id,))

            # Удаляем день
            cursor.execute('DELETE FROM working_days WHERE id = ?', (day_id,))

            conn.commit()
            self.send_json({'message': 'Day deleted'})

        except Exception as e:
            conn.rollback()
            self.send_json({'error': str(e)}, 500)
        finally:
            conn.close()

    def delete_appointment(self, appointment_id):
        """Удаляет запись"""
        self.cancel_appointment({'appointmentId': appointment_id})

    # ===== Helper Methods =====

    def send_json(self, data, status=200):
        """Отправляет JSON ответ"""
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode())

    def serve_file(self, filename):
        """Отправляет статический файл"""
        if filename.startswith("uploads/"):
            filepath = os.path.join(os.path.dirname(__file__), filename)
            if not os.path.exists(filepath):
                self.send_error(404)
                return
            content_type = "image/png"
            if filepath.endswith(".jpg") or filepath.endswith(".jpeg"):
                content_type = "image/jpeg"
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', os.path.getsize(filepath))
            self.end_headers()
            with open(filepath, 'rb') as f:
                self.wfile.write(f.read())
            return
        filepath = os.path.join(os.path.dirname(__file__), filename)

        if not os.path.exists(filepath):
            self.send_error(404)
            return

        content_type = 'text/html'
        if filename.endswith('.css'):
            content_type = 'text/css'
        elif filename.endswith('.js'):
            content_type = 'application/javascript'
        elif filename.endswith('.webp'):
            content_type = 'image/webp'
        elif filename.endswith('.png'):
            content_type = 'image/png'
        elif filename.endswith('.jpg') or filename.endswith('.jpeg'):
            content_type = 'image/jpeg'
        elif filename.endswith('.svg'):
            content_type = 'image/svg+xml'

        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', os.path.getsize(filepath))
        self.end_headers()

        with open(filepath, 'rb') as f:
            self.wfile.write(f.read())


def run_server():
    """Запускает сервер"""
    print(f"""
============================================================

           Crystal Lashes - Web Admin Panel

============================================================

   Open in browser: http://localhost:{PORT}
   Database: {DB_PATH}

   Press Ctrl+C to stop

============================================================
""")

    with socketserver.ThreadingTCPServer(("", PORT), CORSRequestHandler) as httpd:
        httpd.daemon_threads = True
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n👋 Сервер остановлен")


if __name__ == '__main__':
    run_server()
