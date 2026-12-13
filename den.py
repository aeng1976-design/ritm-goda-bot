# -*- coding: utf-8 -*-
"""«Мой день» на двух языках: выбирает модуль day (русский) или day_de (немецкий) по языку человека.
day_de.py и day_data_de.py собираются автоматически из day.py и day_data.py, вручную их не правим."""
import day
import day_de

db = None
_lang = {}
DEN_PAID = day.DEN_PAID
has_access = day.has_access


def setup(_db, pay_url, notify_admins):
    global db
    db = _db
    day.setup(_db, pay_url, notify_admins)
    day_de.setup(_db, pay_url, notify_admins)


async def lang_of(uid):
    if uid not in _lang:
        _lang[uid] = await db.get_lang(uid)
    return _lang[uid]


def mod_for(lang):
    return day_de if lang == "de" else day


async def mod(uid):
    return mod_for(await lang_of(uid))


async def set_lang(app, uid, lang):
    """Сменить язык: запомнить и перенести утренние и вечерние сообщения в модуль нужного языка."""
    await db.set_lang(uid, lang)
    _lang[uid] = lang
    du = await db.day_user(uid)
    if du:
        mod_for(lang).schedule(app, du)


def forget(uid):
    _lang.pop(uid, None)


async def schedule_all(app):
    await day.schedule_all(app)
    await day_de.schedule_all(app)


async def on_cb(update, ctx):
    return await (await mod(update.callback_query.from_user.id)).on_cb(update, ctx)


async def on_text(update, ctx):
    return await (await mod(update.effective_user.id)).on_text(update, ctx)


async def open_day(chat_id, uid, ctx):
    return await (await mod(uid)).open_day(chat_id, uid, ctx)


async def on_paid(chat_id, u, source, ctx):
    return await (await mod(u.id)).on_paid(chat_id, u, source, ctx)


async def grant_plan_year(chat_id, u, ctx, source):
    return await (await mod(u.id)).grant_plan_year(chat_id, u, ctx, source)


async def admin_access(update, ctx, is_admin):
    try:
        uid = int(ctx.args[0])
    except Exception:
        return await day.admin_access(update, ctx, is_admin)
    return await (await mod(uid)).admin_access(update, ctx, is_admin)


async def admin_stats(update, ctx, is_admin):
    return await day.admin_stats(update, ctx, is_admin)


async def admin_usage(update, ctx, is_admin):
    return await day.admin_usage(update, ctx, is_admin)


async def admin_fit(update, ctx, is_admin):
    return await day.admin_fit(update, ctx, is_admin)


async def admin_oldgoals(update, ctx, is_admin):
    return await day.admin_oldgoals(update, ctx, is_admin)


async def admin_people(update, ctx, is_admin):
    return await day.admin_people(update, ctx, is_admin)


async def admin_reset(update, ctx, is_admin):
    return await day.admin_reset(update, ctx, is_admin)
