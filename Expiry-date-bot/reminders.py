"""Логика напоминаний о сроке годности.

Здесь нет обращений к базе данных и Telegram, поэтому модуль легко тестировать.
"""
import html

# Стадии напоминаний (в БД в notify_stage хранятся значения 0-3;
# STAGE_EXPIRED в БД не сохраняется, потому что просроченный товар удаляется)
STAGE_NONE = 0     # до срока больше 14 дней, напоминать рано
STAGE_14 = 1       # осталось 14 дней или меньше
STAGE_7 = 2        # осталось 7 дней или меньше
STAGE_DAY = 3      # срок истекает сегодня
STAGE_EXPIRED = 4  # срок уже вышел


def stage_for(delta: int) -> int:
    """Какая стадия напоминания соответствует количеству дней до срока."""
    if delta < 0:
        return STAGE_EXPIRED
    if delta == 0:
        return STAGE_DAY
    if delta <= 7:
        return STAGE_7
    if delta <= 14:
        return STAGE_14
    return STAGE_NONE


def stage_to_send(delta: int, last_sent_stage: int) -> int | None:
    """Стадия, по которой нужно отправить сообщение сейчас, либо None, если отправлять нечего.

    delta           - дней до срока годности (отрицательное, если срок прошёл)
    last_sent_stage - последняя уже отправленная стадия (ItemModel.notify_stage)
    """
    stage = stage_for(delta)

    if stage == STAGE_NONE:
        return None
    if stage == STAGE_EXPIRED:
        return stage  # просроченные обрабатываем всегда
    if stage <= last_sent_stage:
        return None   # эта стадия (или более поздняя) уже отправлялась
    return stage


def build_message(name: str, date_str: str, delta: int, stage: int) -> str:
    """Текст сообщения для стадии. Название экранируется здесь, передавать его нужно как есть."""
    safe_name = html.escape(name)

    if stage == STAGE_EXPIRED:
        return f"❌ <b>Просрочка удалена!</b> У товара <b>«{safe_name}»</b> истек срок ({date_str}). Он автоматически удален из системы."
    if stage == STAGE_DAY:
        return f"🚨 <b>Внимание!</b> У товара <b>«{safe_name}»</b> срок годности истекает <b>сегодня</b> ({date_str})!"
    if stage == STAGE_7:
        return f"⏰ <b>Скоро срок!</b> У товара <b>«{safe_name}»</b> осталось {delta} дн. (годен до {date_str})."
    if stage == STAGE_14:
        return f"⚠️ <b>Напоминание!</b> У товара <b>«{safe_name}»</b> осталось {delta} дн. (годен до {date_str})."

    raise ValueError(f"Для стадии {stage} сообщения нет")
