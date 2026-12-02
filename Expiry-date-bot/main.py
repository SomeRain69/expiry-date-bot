import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from aiohttp import web

from config import config
from database.database import init_db
from handlers import admin, clear, items, start
from middlewares import AccessMiddleware
from scheduler import safe_check, start_scheduler

logging.basicConfig(level=logging.INFO)


# --- ВЕБ-СЕРВЕР ДЛЯ RENDER (проверка доступности и пинг, чтобы сервис не засыпал) ---
async def handle(request: web.Request) -> web.Response:
    return web.Response(text="Bot is running!")


async def web_server() -> None:
    app = web.Application()
    app.router.add_get("/", handle)
    runner = web.AppRunner(app)
    await runner.setup()

    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher()

    # Проверка доступа выполняется для каждого сообщения и нажатия кнопки
    access = AccessMiddleware()
    dp.message.outer_middleware(access)
    dp.callback_query.outer_middleware(access)

    dp.include_router(admin.router)
    dp.include_router(start.router)
    dp.include_router(items.router)
    dp.include_router(clear.router)
    return dp


async def main() -> None:
    bot = Bot(token=config.bot_token)
    dp = build_dispatcher()

    await init_db()
    start_scheduler(bot)
    await web_server()

    # Проверка сразу при старте, чтобы не ждать до утра (например, после перезапуска на Render)
    startup_check = asyncio.create_task(safe_check(bot))

    await bot.delete_webhook(drop_pending_updates=True)
    try:
        await dp.start_polling(bot)
    finally:
        startup_check.cancel()


if __name__ == "__main__":
    asyncio.run(main())
