"""
Модуль планировщика напоминаний с использованием APScheduler
"""

from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.date import DateTrigger
from aiogram import Bot
from database import db
import config


class ReminderScheduler:
    """Класс для управления напоминаниями"""

    def __init__(self, bot: Bot):
        self.bot = bot
        self.scheduler = AsyncIOScheduler()

    def start(self):
        """Запускает планировщик"""
        self.scheduler.start()

    def shutdown(self):
        """Останавливает планировщик"""
        self.scheduler.shutdown()

    async def restore_reminders(self):
        """
        Восстанавливает напоминания из базы данных при перезапуске бота
        Вызывается при старте бота
        """
        appointments = db.get_future_appointments()
        now = datetime.now()

        for appointment in appointments:
            # Проверяем, что запись еще не прошла
            date_str = appointment['date']
            time_str = appointment['time']
            appointment_datetime = datetime.strptime(
                f"{date_str} {time_str}",
                "%Y-%m-%d %H:%M"
            )

            if appointment_datetime > now:
                await self.schedule_reminder(
                    appointment['user_id'],
                    appointment['time'],
                    appointment['id'],
                    date_str
                )

    @staticmethod
    def _build_dynamic_steps(remaining_minutes: int) -> list[int]:
        """Возвращает список шагов напоминаний в минутах"""
        if remaining_minutes <= 0:
            return []
        if remaining_minutes <= 180:  # до 3 часов
            return [20]
        if remaining_minutes <= 1440:  # до суток
            return [120]
        if remaining_minutes <= 2880:  # до 2 суток
            return [240]
        return [360]  # 6 часов для дальних записей

    async def schedule_reminder(
        self,
        user_id: int,
        time_str: str,
        appointment_id: int,
        date_str: str
    ) -> str:
        """
        Планирует напоминание за 24 часа до записи

        Returns:
            ID задачи планировщика
        """
        appointment_datetime = datetime.strptime(
            f"{date_str} {time_str}",
            "%Y-%m-%d %H:%M"
        )

        now = datetime.now()
        remaining_minutes = int((appointment_datetime - now).total_seconds() // 60)
        if remaining_minutes <= 0:
            return None

        # Снимаем старые задачи по записи
        self.cancel_reminder_by_appointment(appointment_id)

        interval_steps = self._build_dynamic_steps(remaining_minutes)
        if not interval_steps:
            return None

        run_times = []
        for step in interval_steps:
            t = now + timedelta(minutes=step)
            while t < appointment_datetime:
                run_times.append(t)
                t += timedelta(minutes=step)
        run_times = sorted({rt.replace(second=0, microsecond=0) for rt in run_times})

        if not run_times:
            return None

        for idx, run_time in enumerate(run_times, start=1):
            job_id = f"reminder_{appointment_id}_{idx}"
            self.scheduler.add_job(
                self._send_reminder,
                trigger=DateTrigger(run_date=run_time),
                id=job_id,
                args=[user_id, time_str, date_str],
                replace_existing=True
            )

        db.update_reminder_job(appointment_id, f"reminder_{appointment_id}_*")
        return f"reminder_{appointment_id}_*"

    async def _send_reminder(self, user_id: int, time_str: str, date_str: str):
        """Отправляет динамичное напоминание пользователю"""
        try:
            appointment_datetime = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
            minutes_left = int((appointment_datetime - datetime.now()).total_seconds() // 60)
            if minutes_left <= 0:
                return
            hours = minutes_left // 60
            mins = minutes_left % 60
            left_human = f"{hours} ч {mins} мин" if hours else f"{mins} мин"
            text = (
                f"⏰ <a href=\"tg://user?id={user_id}\">Клиент</a>, до вашего визита осталось <b>{left_human}</b>.\n"
                f"📅 Запись: {date_str} в {time_str}\n"
                f"Пожалуйста, выходите заранее, чтобы не опоздать ❤️"
            )
            await self.bot.send_message(user_id, text, parse_mode="HTML")
        except Exception as e:
            print(f"Ошибка отправки напоминания пользователю {user_id}: {e}")

    def cancel_reminder(self, job_id: str):
        """Отменяет напоминание по ID задачи"""
        if job_id:
            try:
                self.scheduler.remove_job(job_id)
            except Exception as e:
                print(f"Ошибка удаления задачи {job_id}: {e}")

    def cancel_reminder_by_appointment(self, appointment_id: int):
        """Отменяет напоминание по ID записи"""
        job_id = f"reminder_{appointment_id}_"
        for job in self.scheduler.get_jobs():
            if job.id.startswith(job_id):
                self.scheduler.remove_job(job.id)


# Глобальный экземпляр планировщика (инициализируется в bot.py)
scheduler: ReminderScheduler = None


def init_scheduler(bot: Bot) -> ReminderScheduler:
    """Инициализирует глобальный планировщик"""
    global scheduler
    scheduler = ReminderScheduler(bot)
    return scheduler
