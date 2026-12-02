import logging
from datetime import datetime, timedelta

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from config import TZ, config
from database.database import async_session_maker
from database.models import BotUser, ItemModel
from reminders import STAGE_EXPIRED, build_message, stage_to_send

logger = logging.getLogger(__name__)


async def check_expiring_items(bot: Bot) -> None:
    today = datetime.now(TZ).date()

    async with async_session_maker() as session:
        # Заблокированным пользователям напоминания не отправляем
        banned_result = await session.execute(select(BotUser.user_id).where(BotUser.is_banned.is_(True)))
        banned_ids = set(banned_result.scalars().all())

        # Берём только товары, до срока которых 14 дней или меньше (включая просроченные)
        result = await session.execute(
            select(ItemModel).where(ItemModel.expires_at <= today + timedelta(days=14))
        )
        candidates = result.scalars().all()

        for item in candidates:
            if item.user_id in banned_ids:
                continue

            delta = (item.expires_at - today).days
            stage = stage_to_send(delta, item.notify_stage)
            if stage is None:
                continue

            message = build_message(item.name, item.expires_at.strftime("%d.%m.%Y"), delta, stage)

            try:
                await bot.send_message(item.user_id, message, parse_mode="HTML")
            except TelegramForbiddenError:
                # Пользователь заблокировал бота: повторять отправку бессмысленно
                logger.warning("User %s blocked the bot, skipping notification", item.user_id)
            except Exception:
                logger.exception("Failed to notify user %s about item %s", item.user_id, item.id)
                continue  # ничего не меняем, попробуем при следующей проверке

            if stage == STAGE_EXPIRED:
                await session.delete(item)  # просрочка: удаляем из базы
            else:
                item.notify_stage = stage
            await session.commit()


async def safe_check(bot: Bot) -> None:
    """Обёртка, чтобы любая ошибка попадала в лог и не роняла планировщик."""
    try:
        await check_expiring_items(bot)
    except Exception:
        logger.exception("Expiry check failed")


def start_scheduler(bot: Bot) -> AsyncIOScheduler:
    """Ежедневная проверка в заданное время (TIMEZONE, NOTIFY_HOUR, NOTIFY_MINUTE)."""
    scheduler = AsyncIOScheduler(timezone=config.timezone)
    scheduler.add_job(safe_check, "cron", hour=config.notify_hour, minute=config.notify_minute, args=(bot,))
    scheduler.start()
    return scheduler
