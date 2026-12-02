"""Форматирование текста для Telegram. Модуль не зависит от БД и Telegram."""
from __future__ import annotations

import html
from typing import TYPE_CHECKING, Sequence

if TYPE_CHECKING:
    from database.models import ItemModel

LIST_NAME_LEN = 40        # названия в списке обрезаются, чтобы он помещался в одно сообщение
TELEGRAM_SAFE_LEN = 3800  # лимит Telegram 4096 символов, оставляем запас


def shorten(text: str, limit: int) -> str:
    """Обрезает строку до limit символов, добавляя «…»."""
    return text if len(text) <= limit else text[:limit - 1] + "…"


def format_items_list(items: Sequence[ItemModel]) -> str:
    """Текст списка товаров. Если товаров очень много, список обрезается с пометкой «и ещё N»."""
    text = f"📋 <b>Ваши товары ({len(items)}):</b>\n\n"

    for index, item in enumerate(items):
        name = html.escape(shorten(item.name, LIST_NAME_LEN))
        line = f"▪️ <b>{name}</b> — годен до {item.expires_at.strftime('%d.%m.%Y')}\n"

        if len(text) + len(line) > TELEGRAM_SAFE_LEN:
            return text + f"\n… и ещё {len(items) - index}"
        text += line

    return text
