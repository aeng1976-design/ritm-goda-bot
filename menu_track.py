"""Какое сообщение бот отправил последним в ответ человеку.

Пока бот обрабатывает нажатие или текст, сюда записывается последнее отправленное
каждому чату сообщение. В конце «Мой день» смотрит: если у последнего сообщения
нет кнопок и бот не ждёт ответа текстом, к нему добавляется кнопка меню.
"""
import contextvars

_HOLD = contextvars.ContextVar("menu_hold", default=None)


def start():
    hold = {}
    return _HOLD.set(hold), hold


def stop(token):
    _HOLD.reset(token)


def record(msg):
    hold = _HOLD.get()
    if hold is not None and getattr(msg, "message_id", None) is not None:
        hold[msg.chat_id] = msg
