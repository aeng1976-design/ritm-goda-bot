# -*- coding: utf-8 -*-
"""Бот-помощница канала «Ритм года» (@ritm_goda_bot).

Запуск:  python bot.py
Нужные переменные окружения: BOT_TOKEN, DATABASE_URL, ADMIN_IDS
Необязательные: CHANNEL_URL, DIRECT_URL, PRIVACY_URL
"""
import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup as Kb, Update, ReplyKeyboardRemove
from telegram.error import Forbidden, BadRequest, RetryAfter
from telegram.ext import (ExtBot, Application, CallbackQueryHandler, ChatMemberHandler, CommandHandler,
                          ContextTypes, MessageHandler, filters)

import texts as T
import texts_de as TD
import den as day  # «Мой день»: русский или немецкий модуль по языку человека
import report
import menu_track
import plan_pdf
from db import DB

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("ritm")

BERLIN = ZoneInfo("Europe/Berlin")
MOSCOW = ZoneInfo("Europe/Moscow")
FILES = Path(__file__).parent / "files"

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
DATABASE_URL = os.environ.get("DATABASE_URL", "")
ADMIN_IDS = {int(x) for x in os.environ.get("ADMIN_IDS", "").replace(" ", "").split(",") if x}
# Группа администраторов: если задана, все уведомления и отчёты идут туда, а не в личные чаты с ботом
ADMIN_CHAT_ID = int(os.environ["ADMIN_CHAT_ID"]) if os.environ.get("ADMIN_CHAT_ID", "").strip().lstrip("-").isdigit() else None


def admin_targets():
    """Куда слать админские сообщения: в группу администраторов или (если её нет) каждому админу лично."""
    return [ADMIN_CHAT_ID] if ADMIN_CHAT_ID else list(ADMIN_IDS)
CHANNEL_URL = os.environ.get("CHANNEL_URL", "https://t.me/ritm_goda")
DIRECT_URL = os.environ.get("DIRECT_URL", "https://t.me/ritm_goda?direct")
PRIVACY_URL = os.environ.get("PRIVACY_URL", "")
PAY_URL_KIT = os.environ.get("PAY_URL_KIT", "")    # Stripe Payment Link: только план
PAY_URL_FULL = os.environ.get("PAY_URL_FULL", "")  # Stripe Payment Link: план + консультация
PAY_URL_PLUS = os.environ.get("PAY_URL_PLUS", "")  # Stripe Payment Link: план + консультация + сопровождение
PAY_URL_KONS = os.environ.get("PAY_URL_KONS", "")  # Stripe Payment Link: консультация без плана
# Ссылки по цене эфира (69 / 168 / 303 €); в боте включаются командой /prices webinar
PAY_URL_KIT_WEB = os.environ.get("PAY_URL_KIT_WEB", "")
PAY_URL_DEN_YP = os.environ.get("PAY_URL_DEN_YP", "")  # «Мой день» на год + PDF: заменяет «только план»
PAY_URL_FULL_WEB = os.environ.get("PAY_URL_FULL_WEB", "")
PAY_URL_PLUS_WEB = os.environ.get("PAY_URL_PLUS_WEB", "")

db = DB(DATABASE_URL)


# ---------- помощники ----------
def is_admin(update: Update) -> bool:
    return update.effective_user is not None and update.effective_user.id in ADMIN_IDS


def fmt_times(starts_at):
    b = starts_at.astimezone(BERLIN)
    m = starts_at.astimezone(MOSCOW)
    date = f"{T.WEEKDAYS[b.weekday()].capitalize()}, {b.day} {T.MONTHS[b.month]}"
    return dict(date=date, time_berlin=b.strftime("%H:%M"), time_msk=m.strftime("%H:%M"))


def main_menu(lang="ru"):
    if lang == "de":  # немецкая версия: только «Mein Tag», без эфиров, гайдов и консультаций
        return Kb([
            [Btn(TD.BTN_DAY, callback_data="den:open")],
            [Btn(TD.BTN_QUESTION, url=DIRECT_URL)],
            [Btn(TD.BTN_LANG_RU, callback_data="lang:ru")],
        ])
    return Kb([
        [Btn(T.BTN_DAY, callback_data="den:open")],
        [Btn(T.BTN_GUIDE, callback_data="guide")],
        [Btn(T.BTN_WEBINAR, callback_data="webinar")],
        [Btn(T.BTN_REVIEW, callback_data="rvwrite")],
        [Btn(T.BTN_CHANNEL, url=CHANNEL_URL)],
        [Btn(T.BTN_QUESTION, url=DIRECT_URL)],
        [Btn(TD.BTN_LANG_DE, callback_data="lang:de")],
    ])


async def safe_send(bot, uid, coro_factory):
    """Отправка одному человеку с обработкой блокировок и лимитов."""
    for _ in range(3):
        try:
            await coro_factory()
            return True
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except Forbidden:
            await db.stop_user(uid)  # человек заблокировал бота
            return False
        except BadRequest as e:
            log.warning("BadRequest для %s: %s", uid, e)
            return False
    return False


async def mass_send(bot, uids, send_one, failed=None):
    ok = 0
    for uid in uids:
        if await safe_send(bot, uid, lambda u=uid: send_one(u)):
            ok += 1
        elif failed is not None:
            failed.append(uid)
        await asyncio.sleep(0.05)  # не больше ~20 сообщений в секунду
    return ok


def who(u):
    name = (u.first_name or "").strip() or "без имени"
    return f"{name} (@{u.username})" if u.username else name


async def notify_admins(ctx, text):
    """Сообщение администраторам о новом событии. Ошибки не мешают работе бота."""
    for a in admin_targets():
        try:
            await ctx.bot.send_message(a, text)
        except Exception as e:
            log.warning("Не удалось уведомить %s: %s", a, e)


# ---------- для всех ----------
PAID_SOURCES = {"plan": "план", "konsult": "план + консультация",
                "soprov": "план + консультация + сопровождение", "kons": "консультация без плана"}


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    source = ctx.args[0][:64] if ctx.args else None
    is_new = await db.get_user(u.id) is None
    await db.upsert_user(u.id, u.first_name, u.username, source)
    if is_new:
        await notify_admins(ctx, f"🆕 Новый пользователь: {who(u)}" + (f"\nИсточник: {source}" if source else ""))
    if source in PAID_SOURCES:  # сюда Stripe переадресует после оплаты
        await show_paid(update.effective_chat.id, u, source, ctx)
        return
    if source in day.DEN_PAID:  # оплата «Мой день»
        await day.on_paid(update.effective_chat.id, u, source, ctx)
        return
    if source and (source in ("ru", "den_ru") or source.startswith(("ru_", "den_ru_"))):
        # русские ссылки: ?start=den_ru (сразу «Мой день» по-русски, язык не спрашиваем); _alex/_luda — кто пригласил
        await day.set_lang(ctx.application, u.id, "ru")
        await show_start(update.effective_chat.id, u, "den" if source.startswith("den_ru") else None, is_new, ctx)
        return
    if source and (source in ("de", "den_de") or source.startswith(("de_", "den_de_"))):
        # немецкие ссылки: ?start=de (немецкое меню), ?start=den_de (сразу «Mein Tag»); _alex/_luda — кто пригласил
        await day.set_lang(ctx.application, u.id, "de")
        await show_start(update.effective_chat.id, u, "den" if source.startswith("den_de") else None, is_new, ctx)
        return
    if is_new and source in (None, "den"):  # новый человек без русской рекламной ссылки: сначала язык
        ctx.user_data["start_src"] = source
        await update.message.reply_text(TD.LANG_ASK, reply_markup=Kb([[
            Btn(TD.BTN_LANG_RU, callback_data="lang0:ru"), Btn(TD.BTN_LANG_DE, callback_data="lang0:de")]]))
        return
    await show_start(update.effective_chat.id, u, source, is_new, ctx)


async def show_start(chat_id, u, source, is_new, ctx):
    lang = await day.lang_of(u.id)
    if source == "den":  # ссылка t.me/ritm_goda_bot?start=den сразу открывает «Мой день»
        await day.open_day(chat_id, u.id, ctx)
        return
    if lang == "de":
        caption = (TD.WELCOME if is_new else TD.WELCOME_BACK).format(name=u.first_name or "")
        await ctx.bot.send_message(chat_id, caption, reply_markup=main_menu("de"))
        return
    if not is_new:
        caption = T.WELCOME_BACK.format(name=u.first_name or "")
        photo = None
    else:
        caption = T.WELCOME.format(name=u.first_name or "")
        photo = FILES / "welcome.jpg"
    if photo is not None and photo.exists():
        with photo.open("rb") as f:
            await ctx.bot.send_photo(chat_id, f, caption=caption, reply_markup=main_menu())
    else:
        await ctx.bot.send_message(chat_id, caption, reply_markup=main_menu())
    if source and (source == "kit" or source.startswith("kit_")):  # ссылка t.me/ritm_goda_bot?start=kit сразу ведёт к покупке
        await show_kit(chat_id, u.id, ctx)
    if source and (source == "webinar" or source.startswith("webinar_")):  # ссылка t.me/ritm_goda_bot?start=webinar сразу ведёт к записи
        await show_webinar(chat_id, ctx)
    if source in ("efir", "otzyv"):  # ссылка на отзыв (в чат Zoom после эфира или для остальных)
        if source == "efir":
            await db.mark_attended(u.id)
            schedule_review_check(ctx.job_queue)
        ctx.user_data["await_review"] = True
        await ctx.bot.send_message(chat_id, T.REVIEW_ASK)
    if source == "vopros":  # ссылка t.me/ritm_goda_bot?start=vopros сразу открывает вопрос
        await ctx.bot.send_message(chat_id, T.ASK_DIRECT,
                                   reply_markup=Kb([[Btn(T.BTN_QUESTION, url=DIRECT_URL)]]))


async def on_lang(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Выбор языка: lang0:xx при первом запуске, lang:xx из меню."""
    q = update.callback_query
    await q.answer()
    kind, lang = q.data.split(":")
    if lang not in ("ru", "de"):
        return
    u = q.from_user
    await db.upsert_user(u.id, u.first_name, u.username)
    await day.set_lang(ctx.application, u.id, lang)
    await db.ev(u.id, "lang", lang)
    try:
        await q.edit_message_reply_markup(None)
    except Exception:
        pass
    chat = q.message.chat_id
    if kind == "lang0":
        await show_start(chat, u, ctx.user_data.pop("start_src", None), True, ctx)
        return
    await ctx.bot.send_message(chat, TD.LANG_SET if lang == "de" else TD.LANG_SET_RU)
    du = await db.day_user(u.id)
    if du and du["bd"]:
        await day.open_day(chat, u.id, ctx)
    else:
        await show_start(chat, u, None, False, ctx)


async def send_guide12(chat_id, ctx):
    """Подарок после оплаты: гайд «12 дней». Файл хранится в Telegram (file_id), не в репозитории."""
    fid = await db.get_setting("guide12_file_id")
    if not fid:
        return False
    try:
        await ctx.bot.send_document(chat_id, fid, caption=T.GUIDE12_CAPTION)
        pid = await db.get_setting("guide12print_file_id")
        if pid:
            await ctx.bot.send_document(chat_id, pid, caption=T.PRINT_CAPTION)
        return True
    except Exception as e:
        log.warning("Не удалось отправить гайд 12 дней: %s", e)
        return False


async def show_paid(chat_id, u, source, ctx):
    await notify_admins(ctx, f"💳 После оплаты зашёл(зашла) в бота: {who(u)}\n"
                             f"Тариф: {PAID_SOURCES[source]} · Telegram ID: {u.id}\n"
                             f"(в Stripe это client_reference_id tg{u.id}; проверьте оплату)")
    if source == "kons":  # только консультация: без плана, без бота на год, без гайда
        await ctx.bot.send_message(chat_id, T.KONS_ASK, reply_markup=Kb([
            [Btn(T.BTN_CONS_ALEX, callback_data="cons:kons:alex"), Btn(T.BTN_CONS_LUDA, callback_data="cons:kons:luda")],
            [Btn(T.BTN_CONS_ANY, callback_data="cons:kons:any")]]))
        return
    if source == "plan":
        await ctx.bot.send_message(chat_id, T.PAID_PLAN.format(confirm=T.ORDER_CONFIRM))
    else:
        text = T.CONSULT_ASK.format(plus=T.CONSULT_PLUS if source == "soprov" else "", confirm=T.ORDER_CONFIRM)
        await ctx.bot.send_message(chat_id, text, reply_markup=Kb([
            [Btn(T.BTN_CONS_ALEX, callback_data=f"cons:{source}:alex"),
             Btn(T.BTN_CONS_LUDA, callback_data=f"cons:{source}:luda")],
            [Btn(T.BTN_CONS_ANY, callback_data=f"cons:{source}:any")]]))
    try:
        await day.grant_plan_year(chat_id, u, ctx, source)
    except Exception as e:
        log.warning("«Мой день» к плану: %s", e)
        await notify_admins(ctx, f"⚠️ Не удалось открыть «Мой день» на год для {who(u)}: дайте доступ /den_access {u.id} 365")
    if not await send_guide12(chat_id, ctx):
        await notify_admins(ctx, f"⚠️ Гайд «12 дней» не отправлен ({who(u)}): файл не загружен в бота. "
                                 "Отправьте боту PDF с подписью guide12 и перешлите покупателю вручную.")


async def on_document(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Администратор отправляет боту PDF с подписью guide12: бот запоминает файл."""
    if not is_admin(update):
        await on_private_message(update, ctx)  # обычный человек: подсказка про директ
        return
    m = update.effective_message
    cap = (m.caption or "").strip().lower()
    if m.document and cap == "guide12":
        await db.set_setting("guide12_file_id", m.document.file_id)
        await m.reply_text(T.GUIDE12_SAVED)
    elif m.document and cap == "guide12print":
        await db.set_setting("guide12print_file_id", m.document.file_id)
        await m.reply_text(T.GUIDE12P_SAVED)
    elif m.document and cap.startswith("pdf"):
        await send_pdf_to_client(m, cap, ctx)
    elif m.document:
        await m.reply_text("Чтобы отправить PDF покупателю, подпишите файл: pdf ID (например: pdf 701). ID есть в уведомлении об оплате.")


async def on_admin_group_doc(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Файл в группе администраторов: обрабатываем только файлы с подписью (pdf ID, guide12), остальное — обычная переписка."""
    m = update.effective_message
    cap = (m.caption or "").strip().lower()
    if is_admin(update) and (cap.startswith("pdf") or cap.startswith("guide12")):
        await on_document(update, ctx)


async def send_pdf_to_client(m, cap, ctx):
    """Админ отправляет боту PDF с подписью «pdf ID»: бот пересылает файл покупателю на его языке."""
    try:
        uid = int(cap.split()[1])
    except (IndexError, ValueError):
        await m.reply_text("Подпись должна быть такой: pdf ID (например: pdf 701)")
        return
    user = await db.get_user(uid)
    if not user:
        await m.reply_text(f"Человека с ID {uid} в боте нет. Проверьте ID в уведомлении об оплате.")
        return
    de = user["lang"] == "de"
    try:
        await ctx.bot.send_document(uid, m.document.file_id, caption=TD.PDF_CAPTION if de else T.PDF_CAPTION)
    except Exception as e:
        await m.reply_text(f"Не получилось отправить ({e}). Возможно, человек заблокировал бота.")
        return
    await db.ev(uid, "pdf_sent")
    await m.reply_text(f"✅ PDF отправлен: {user['first_name'] or ''} (ID {uid})" + (" · на немецком" if de else ""))
    for a in admin_targets():
        if a != m.chat_id:
            try:
                await ctx.bot.send_message(a, f"📄 PDF отправлен покупателю: {user['first_name'] or ''} (ID {uid})")
            except Exception:
                pass


async def on_consult_choice(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    _, source, choice = q.data.split(":")
    if choice == "help":  # старые сообщения с кнопкой «Помогите выбрать»
        choice = "any"
    if source not in PAID_SOURCES or choice not in ("alex", "luda", "any"):
        return
    u = q.from_user
    await db.upsert_user(u.id, u.first_name, u.username)
    await db.set_consult(u.id, source, choice)
    await q.edit_message_reply_markup(None)
    if choice == "any":
        await ctx.bot.send_message(q.message.chat_id, T.CONSULT_ANY_DONE)
        lab = "без разницы, к кому (решаете сами)"
    else:
        await ctx.bot.send_message(q.message.chat_id, T.CONSULT_DONE.format(name=T.CONSULT_NAMES[choice]))
        lab = "выбрал(а) " + {"alex": "Александру", "luda": "Людмилу"}[choice]
    await notify_admins(ctx, f"🗓 Консультация: {who(u)} {lab}\n"
                             f"Тариф: {PAID_SOURCES[source]} · Telegram ID: {u.id}")


async def consults_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    rows = await db.last_consults(20)
    if not rows:
        await update.message.reply_text("Пока никто не выбрал консультанта.")
        return
    lab = {"alex": "Александра", "luda": "Людмила", "any": "без разницы", "help": "без разницы"}
    out = [f"{r['created_at'].astimezone(BERLIN).strftime('%d.%m %H:%M')} · "
           f"{r['first_name'] or 'без имени'}{' @' + r['username'] if r['username'] else ''} · "
           f"{PAID_SOURCES.get(r['product'], r['product'])} → {lab.get(r['choice'], r['choice'])} "
           f"(tg{r['user_id']})" for r in rows]
    await update.message.reply_text("\n".join(out)[:4000])


async def on_guide(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await db.ev(q.from_user.id, "guide")
    with (FILES / "gayd_lichnyy_god_2027.pdf").open("rb") as f:
        await ctx.bot.send_document(q.message.chat_id, f, filename="Гайд Личный год 2027.pdf",
                                    caption=T.GUIDE_CAPTION)
    pr = FILES / "gayd_lichnyy_god_2027_pechat.pdf"
    if pr.exists():
        with pr.open("rb") as f:
            await ctx.bot.send_document(q.message.chat_id, f, filename="Гайд Личный год 2027 для печати.pdf",
                                        caption=T.PRINT_CAPTION)
    await ctx.bot.send_message(q.message.chat_id, T.CHANNEL_INVITE,
                               reply_markup=Kb([[Btn(T.BTN_CHANNEL_SUB, url=CHANNEL_URL)]]))
    user = await db.get_user(q.from_user.id)
    if user and user["news_consent"] is None:
        await ctx.bot.send_message(q.message.chat_id, T.ASK_CONSENT, reply_markup=Kb([[
            Btn(T.BTN_CONSENT_YES, callback_data="consent:1"),
            Btn(T.BTN_CONSENT_NO, callback_data="consent:0")]]))


async def on_consent(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    yes = q.data.endswith("1")
    await db.set_consent(q.from_user.id, yes)
    await q.edit_message_text(T.CONSENT_YES if yes else T.CONSENT_NO)


async def show_webinar(chat_id, ctx):
    ws = await db.upcoming_webinars()
    if not ws:
        await ctx.bot.send_message(chat_id, T.NO_WEBINAR,
                                   reply_markup=Kb([[Btn(T.BTN_CHANNEL, url=CHANNEL_URL)]]))
        return
    lines, rows = [], []
    for w in ws:
        b = w["starts_at"].astimezone(BERLIN)
        t = fmt_times(w["starts_at"])
        extra = "" if w["title"] == T.DEFAULT_TITLE else f" · «{w['title']}»"
        lines.append(T.WEBINAR_LINE.format(wd=T.WEEKDAYS[b.weekday()], day=b.day, month=T.MONTHS[b.month],
                                           title=extra, **{k: t[k] for k in ("time_berlin", "time_msk")}))
        rows.append([Btn(T.WEBINAR_BTN.format(wd_short=T.WD_SHORT[b.weekday()], dm=b.strftime("%d.%m"),
                                              time_berlin=t["time_berlin"]), callback_data=f"reg:{w['id']}")])
    await ctx.bot.send_message(chat_id, T.WEBINAR_INFO.format(dates="\n".join(lines)),
                               reply_markup=Kb(rows))


def pay_url(base, uid):
    """Добавляет Telegram ID к ссылке Stripe, чтобы в оплате было видно, кто купил."""
    sep = "&" if "?" in base else "?"
    return f"{base}{sep}client_reference_id=tg{uid}"


async def show_kit(chat_id, uid, ctx):
    """Старый «Баланс в ритме» больше не продаётся: ссылка ?start=kit и старые кнопки ведут к тарифам «Мой день»."""
    await db.ev(uid, "kit_view")
    await ctx.bot.send_message(chat_id, T.KIT_NOW_DEN, reply_markup=Kb([
        [Btn(T.BTN_DEN_TARIFFS, callback_data="den:offer")],
        [Btn(T.BTN_DAY, callback_data="den:open")],
        [Btn(T.BTN_QUESTION, url=DIRECT_URL)]]))


async def on_kit(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    u = q.from_user
    await db.upsert_user(u.id, u.first_name, u.username)
    await show_kit(q.message.chat_id, u.id, ctx)


async def on_webinar(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await show_webinar(q.message.chat_id, ctx)


async def on_register(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    wid = int(q.data.split(":")[1])
    w = await db.get_webinar(wid)
    if not w:
        await ctx.bot.send_message(q.message.chat_id, T.NO_WEBINAR)
        return
    u = q.from_user
    await db.upsert_user(u.id, u.first_name, u.username)
    new = await db.register(u.id, wid)
    await q.edit_message_reply_markup(None)
    t = fmt_times(w["starts_at"])
    if new:
        await notify_admins(ctx, f"✅ Записалась(ся) на эфир: {who(u)}\n"
                                 f"{t['date']}, {t['time_berlin']} (Берлин) · «{w['title']}»")
    text = (T.REGISTERED if new else T.ALREADY_REGISTERED).format(title=w["title"], **t)
    await ctx.bot.send_message(q.message.chat_id, text,
                               reply_markup=Kb([[Btn(T.BTN_UNREGISTER, callback_data=f"unreg:{wid}")],
                                                [Btn(T.BTN_CHANNEL_SUB, url=CHANNEL_URL)],
                                                [Btn(T.BTN_WEBINAR, callback_data="webinar")]]))


async def on_unregister(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    wid = int(q.data.split(":")[1])
    await db.unregister(q.from_user.id, wid)
    await q.edit_message_text(T.UNREGISTERED)
    w = await db.get_webinar(wid)
    if w:
        t = fmt_times(w["starts_at"])
        await notify_admins(ctx, f"❌ Отменила(ся) запись на эфир: {who(q.from_user)}\n"
                                 f"{t['date']}, {t['time_berlin']} (Берлин)")


async def stop(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await db.stop_user(update.effective_user.id)
    de = await day.lang_of(update.effective_user.id) == "de"
    await update.message.reply_text(TD.STOPPED if de else T.STOPPED)


async def delete_me(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    de = await day.lang_of(update.effective_user.id) == "de"
    await db.delete_user(update.effective_user.id)
    day.forget(update.effective_user.id)
    await update.message.reply_text(TD.DELETED if de else T.DELETED, reply_markup=ReplyKeyboardRemove())


async def privacy(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    de = await day.lang_of(update.effective_user.id) == "de"
    await update.message.reply_text((TD.PRIVACY if de else T.PRIVACY).format(privacy_url=PRIVACY_URL), disable_web_page_preview=True)


async def status_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    user = await db.get_user(uid)
    if not user:
        await update.message.reply_text(T.STATUS_NONE)
        return
    if user["lang"] == "de":
        await update.message.reply_text(TD.STATUS.format(state=TD.STATUS_STOPPED if user["stopped"] else TD.STATUS_ON))
        return
    if user["stopped"]:
        news = T.STATUS_STOPPED
    elif user["news_consent"] is True:
        news = T.STATUS_NEWS_YES
    elif user["news_consent"] is False:
        news = T.STATUS_NEWS_NO
    else:
        news = T.STATUS_NEWS_UNKNOWN
    regs = await db.user_registrations(uid)
    if regs:
        lines = []
        for w in regs:
            b_ = w["starts_at"].astimezone(BERLIN)
            lines.append(f"• {T.WD_SHORT[b_.weekday()]} {b_.strftime('%d.%m')} в {b_.strftime('%H:%M')} (Берлин)")
        webs = T.STATUS_WEB_YES + "\n" + "\n".join(lines)
    else:
        webs = T.STATUS_WEB_NO
    if user["news_consent"] is True and not user["stopped"]:
        kb = Kb([[Btn(T.BTN_STATUS_NEWS_OFF, callback_data="consent:0")]])
    else:
        kb = Kb([[Btn(T.BTN_STATUS_NEWS_ON, callback_data="consent:1")]])
    rows = list(kb.inline_keyboard)
    if not regs:
        rows.append([Btn(T.BTN_BC_REGISTER, callback_data="webinar")])
    await update.message.reply_text(T.STATUS.format(news=news, webs=webs), reply_markup=Kb(rows))


async def myid(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Ваш Telegram ID: {update.effective_user.id}")


async def chatid_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """/chatid в группе администраторов: номер группы для переменной ADMIN_CHAT_ID в Render."""
    if not is_admin(update):
        return
    c = update.effective_chat
    if c.type == "private":
        await update.message.reply_text("Напишите /chatid в группе администраторов, а не здесь.")
        return
    now = "✅ Уже подключена: уведомления идут сюда." if ADMIN_CHAT_ID == c.id else \
        "Вставьте это число в Render в переменную ADMIN_CHAT_ID, и после перезапуска уведомления будут приходить сюда."
    await update.message.reply_text(f"Номер этой группы: {c.id}\n{now}")


# ---------- для администраторов ----------
PDF_TEST_HTML = """<html><head><style>@page{size:A4;margin:12mm}body{font-family:"Golos Text",Arial,sans-serif;color:#222}
h1{color:#56416C}.row{display:flex;gap:4mm}.box{flex:1;border:1px solid #bbb;border-radius:3mm;padding:3mm}</style></head>
<body><h1>Проверка PDF · PDF-Test</h1><div class="row"><div class="box">Русский текст: «Ритм года» ★ ● ○ → ↑ ↓</div>
<div class="box">Deutscher Text: „Mein Tag“ äöüß</div></div>
<svg width="300" height="80"><polyline points="0,70 50,40 100,10 150,10 200,60 250,70" fill="none" stroke="#3a9d5d" stroke-width="3"/></svg>
</body></html>"""


async def pdf_test(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """/pdf_test — проверить, может ли сервер собирать PDF (для автоматических планов)."""
    if not is_admin(update):
        return
    await update.message.reply_text("Проверяю сборку PDF…")
    import io, time

    def make():
        import weasyprint
        t = time.time()
        data = weasyprint.HTML(string=PDF_TEST_HTML).write_pdf()
        return weasyprint.__version__, time.time() - t, data
    def mem():
        out = []
        for p in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
            try:
                v = open(p).read().strip()
                out.append(f"лимит {int(v) // 1048576} MB" if v.isdigit() else f"лимит {v}")
                break
            except Exception:
                pass
        try:
            import resource
            out.append(f"бот занимает {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024} MB")
        except Exception:
            pass
        return ", ".join(out) or "память: нет данных"
    try:
        ver, sec, data = await asyncio.to_thread(make)
    except Exception as e:
        await update.message.reply_text(f"❌ PDF собрать не получилось:\n{type(e).__name__}: {str(e)[:700]}\n{mem()}")
        return
    await ctx.bot.send_document(update.effective_chat.id, io.BytesIO(data), filename="pdf_test.pdf",
                                caption=f"✅ PDF собирается: WeasyPrint {ver}, {sec:.1f} сек. {mem()}.\nПришлите этот ответ в чат с Claude.")


async def on_pdf_review(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await plan_pdf.on_review(update, ctx, T.PDF_CAPTION, TD.PDF_CAPTION)


async def pdf_make(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """/pdf_make ID [3|6|12] [дд.мм.гггг] — собрать PDF-план заново (придёт на проверку)."""
    if not is_admin(update):
        return
    try:
        uid = int(ctx.args[0])
        months = int(ctx.args[1]) if len(ctx.args) > 1 else 12
        assert months in (3, 6, 12)
        start = datetime.strptime(ctx.args[2], "%d.%m.%Y").date() if len(ctx.args) > 2 else None
    except Exception:
        await update.message.reply_text("Формат: /pdf_make ID 12 (или 3, 6). Можно добавить дату начала: /pdf_make ID 12 01.01.2027")
        return
    du = await db.day_user(uid)
    last = await db.plan_last(uid)
    bd = (du and du["bd"]) or (last and last["bd"])
    if not bd:
        await update.message.reply_text("У этого человека нет даты рождения в боте.")
        return
    name = (du and du["name"]) or (last and last["name"]) or str(uid)
    lang = await day.lang_of(uid)
    start = start or (du and du["paid_from"]) or datetime.now(BERLIN).date()
    await plan_pdf.order(ctx.bot, uid, name, bd, lang, months, start, "вручную")
    await update.message.reply_text(f"Собираю PDF для {name}: {months} мес. с {start:%d.%m.%Y}, "
                                    f"{'немецкий' if lang == 'de' else 'русский'}. Это 1–2 минуты, файл придёт сюда на проверку.")


async def admin_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if is_admin(update):
        await update.message.reply_text(T.ADMIN_HELP)


async def stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    s = await db.stats()
    src = await db.sources()
    x = await db.counts_extra()
    v = await db.voice_stats()
    lines = [f"Всего пользователей: {s['total']}", f"Согласились на рассылку: {s['subscribed']}",
             f"Отписались/заблокировали: {s['stopped']}", f"Новых за 7 дней: {s['week']}",
             f"Нажали «был на эфире»: {x['attended']}", f"Оставили отзыв: {x['reviews']}", "",
             f"🎙 Пытались отправить голосовое: {v['n']} раз ({v['users']} чел.), за 30 дней: {v['n30']}", "",
             "Откуда пришли:"] + [f"  {r['source']}: {r['n']}" for r in src]
    await update.message.reply_text("\n".join(lines))


async def webinars(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    rows = await db.webinars()
    if not rows:
        await update.message.reply_text("Эфиров пока нет. Добавьте: /webinar_add 2026-11-15 15:00 Название")
        return
    out = []
    for w in rows:
        t = fmt_times(w["starts_at"])
        out.append(f"№{w['id']} · {t['date']} {t['time_berlin']} · «{w['title']}»\n"
                   f"   записались: {w['regs']} · ссылка: {w['link'] or 'нет'}")
    await update.message.reply_text("\n\n".join(out), disable_web_page_preview=True)


def name_of(r):
    name = (r["first_name"] or "").strip() or "без имени"
    return f"{name} (@{r['username']})" if r["username"] else name


async def regs_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """/regs 3 — кто и когда записался на эфир №3. Без номера — по всем предстоящим эфирам."""
    if not is_admin(update):
        return
    if ctx.args:
        try:
            ids = [int(ctx.args[0])]
        except ValueError:
            await update.message.reply_text("Формат: /regs 3 (номер эфира) или просто /regs")
            return
    else:
        ids = [w["id"] for w in await db.upcoming_webinars(limit=100)]
        if not ids:
            await update.message.reply_text("Предстоящих эфиров нет. Список по прошедшему: /regs 2")
            return
    out = []
    for wid in ids:
        w = await db.get_webinar(wid)
        if not w:
            out.append(f"Эфира №{wid} нет.")
            continue
        t = fmt_times(w["starts_at"])
        rows = await db.registrants_full(wid)
        lines = [f"№{wid} · {t['date']} {t['time_berlin']} · записались: {len(rows)}"]
        for i, r in enumerate(rows, 1):
            when = r["created_at"].astimezone(BERLIN).strftime("%d.%m %H:%M")
            src = f" · {r['source']}" if r["source"] else ""
            stop = " · ⛔ заблокировал(а) бота" if r["stopped"] else ""
            lines.append(f"{i}. {name_of(r)} · {when}{src}{stop}")
        out.append("\n".join(lines))
    text = "\n\n".join(out)
    for i in range(0, len(text), 3800):
        await update.message.reply_text(text[i:i + 3800])


async def webinar_add(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    try:
        d, t, *title = ctx.args
        starts = datetime.strptime(f"{d} {t}", "%Y-%m-%d %H:%M").replace(tzinfo=BERLIN)
        title = " ".join(title).strip() or "Какой будет ваш 2027 год"
    except Exception:
        await update.message.reply_text("Формат: /webinar_add 2026-11-15 15:00 Какой будет ваш 2027 год")
        return
    wid = await db.add_webinar(starts, title)
    await schedule_reminders(ctx.application)
    await update.message.reply_text(f"Эфир №{wid} добавлен: {fmt_times(starts)['date']}, "
                                    f"{fmt_times(starts)['time_berlin']} по Берлину. "
                                    f"Ссылку добавьте командой /webinar_link {wid} https://...")


async def webinar_link(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    try:
        wid, link = int(ctx.args[0]), ctx.args[1]
    except Exception:
        await update.message.reply_text("Формат: /webinar_link 1 https://...")
        return
    ok = await db.set_link(wid, link)
    await update.message.reply_text("Ссылка сохранена ✅" if ok else "Эфир с таким номером не найден.")


async def webinar_del(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    try:
        ok = await db.delete_webinar(int(ctx.args[0]))
    except Exception:
        ok = False
    if ok:
        await schedule_reminders(ctx.application)
    await update.message.reply_text("Эфир удалён." if ok else "Формат: /webinar_del 1")


async def den_users(lang):
    """Участницы «Мой день» с идущим доступом и включёнными сообщениями, на нужном языке."""
    return [r["user_id"] for r in await db.day_active_users() if r["lang"] == lang and day.has_access(r)]


async def _broadcast_ask(update, ctx, mode):
    if not is_admin(update):
        return
    cmd = {"all": "/broadcast", "unreg": "/broadcast_unreg", "den": "/broadcast_den",
           "moj": "/broadcast_mojden", "mojde": "/broadcast_mojden de"}[mode]
    src = update.message.reply_to_message
    if not src:
        await update.message.reply_text(f"Ответьте командой {cmd} на сообщение, которое нужно разослать.")
        return
    if mode in ("moj", "mojde"):
        uids = await den_users("de" if mode == "mojde" else "ru")
    else:
        uids = await (db.news_unregistered() if mode == "unreg" else db.news_recipients())
    ctx.user_data["bc"] = (src.chat_id, src.message_id, mode)
    who = {"all": "подписчикам", "unreg": "подписчикам, которые ещё не записались на эфир (с кнопкой записи)",
           "den": "подписчикам (с кнопкой «🌿 Попробовать «Мой день»»)",
           "moj": "участницам «Мой день» с доступом, русский бот (с кнопкой «🌿 Открыть «Мой день»»)",
           "mojde": "участницам «Мой день» с доступом, немецкий бот (с кнопкой «🌿 „Mein Tag“ öffnen»)"}[mode]
    await update.message.reply_text(f"Разослать это сообщение {len(uids)} {who}?", reply_markup=Kb([[
        Btn("Да, отправить", callback_data="bc:yes"), Btn("Отмена", callback_data="bc:no")]]))


async def broadcast(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Ответьте /broadcast на любое сообщение — бот попросит подтверждение."""
    await _broadcast_ask(update, ctx, "all")


async def broadcast_den(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Рассылка подписчикам с кнопкой «Попробовать «Мой день»»."""
    await _broadcast_ask(update, ctx, "den")


async def broadcast_mojden(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Рассылка участницам «Мой день» с доступом: /broadcast_mojden (русский бот) или /broadcast_mojden de."""
    await _broadcast_ask(update, ctx, "mojde" if ctx.args and ctx.args[0].lower() == "de" else "moj")


async def broadcast_unreg(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Рассылка тем, кто согласился на новости, но не записан ни на один предстоящий эфир."""
    await _broadcast_ask(update, ctx, "unreg")


async def on_broadcast_confirm(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.from_user.id not in ADMIN_IDS:
        return
    data = ctx.user_data.pop("bc", None)
    if q.data == "bc:no" or not data:
        await q.edit_message_text("Рассылка отменена.")
        return
    chat_id, msg_id, mode = data
    if mode == "all":
        uids = await db.news_recipients()
        markup = None
    elif mode == "den":
        uids = await db.news_recipients()
        markup = Kb([[Btn("🌿 Попробовать «Мой день»", callback_data="den:open")]])
    elif mode in ("moj", "mojde"):
        uids = await den_users("de" if mode == "mojde" else "ru")
        markup = Kb([[Btn("🌿 „Mein Tag“ öffnen" if mode == "mojde" else "🌿 Открыть «Мой день»", callback_data="den:open")]])
    else:
        uids = await db.news_unregistered()
        markup = Kb([[Btn(T.BTN_BC_REGISTER, callback_data="webinar")]])
    await q.edit_message_text(f"Отправляю {len(uids)} подписчикам…")
    ok = await mass_send(ctx.bot, uids,
                         lambda uid: ctx.bot.copy_message(uid, chat_id, msg_id, reply_markup=markup))
    await ctx.bot.send_message(q.message.chat_id, f"Рассылка завершена: доставлено {ok} из {len(uids)}.")


async def send_registered(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    src = update.message.reply_to_message
    try:
        wid = int(ctx.args[0])
    except Exception:
        wid = None
    if not src or wid is None:
        await update.message.reply_text("Ответьте на сообщение командой /send_registered 1 (номер эфира).")
        return
    uids = await db.registrants(wid)
    ok = await mass_send(ctx.bot, uids, lambda uid: ctx.bot.copy_message(uid, src.chat_id, src.message_id))
    await update.message.reply_text(f"Отправлено записавшимся на эфир №{wid}: {ok} из {len(uids)}.")


async def prices_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    global PRICES_UNTIL
    if not is_admin(update):
        return
    mode = (ctx.args[0].lower() if ctx.args else "")
    if mode not in ("webinar", "regular"):
        cur = await db.get_setting("prices", "regular")
        until = await db.get_setting("prices_until", "")
        extra = ""
        if cur == "webinar" and until:
            extra = f" до {datetime.fromisoformat(until).astimezone(BERLIN):%d.%m в %H:%M}, потом бот сам вернёт обычные"
        await update.message.reply_text(
            f"Сейчас в боте: {'цены эфира' if cur == 'webinar' else 'обычные цены'}{extra}.\n"
            "Формат: /prices webinar (на 48 часов), /prices webinar 24 (на 24 часа) или /prices regular")
        return
    if mode == "webinar":
        await update.message.reply_text("Цены эфира отключены: в боте всегда обычные цены (89 / 213 / 402 €).")
        return
    await db.set_setting("prices", mode)
    PRICES_UNTIL = None
    if mode == "webinar":
        try:
            hours = int(ctx.args[1]) if len(ctx.args) > 1 else 48
        except ValueError:
            hours = 48
        until = datetime.now(BERLIN) + timedelta(hours=hours)
        await db.set_setting("prices_until", until.isoformat())
        PRICES_UNTIL = until
        await update.message.reply_text(
            "✅ В боте цены эфира: 69 / 168 / 303 €.\n"
            f"{until:%d.%m в %H:%M} бот сам вернёт обычные цены и напишет вам.\n"
            "Не забудьте включить три ссылки по цене эфира в Stripe.")
    else:
        await db.set_setting("prices_until", "")
        await update.message.reply_text(
            "✅ В боте обычные цены: 89 / 213 / 402 €.\n"
            "Ссылки по цене эфира в Stripe можно выключить.")


PRICES_UNTIL = None  # до какого времени цены эфира; хранится в памяти, чтобы не будить базу каждые 10 минут


async def load_prices_until():
    global PRICES_UNTIL
    try:
        until = await db.get_setting("prices_until", "")
        web = (await db.get_setting("prices", "regular")) == "webinar"
        PRICES_UNTIL = datetime.fromisoformat(until) if (web and until) else None
    except Exception:
        PRICES_UNTIL = None


async def prices_job(ctx: ContextTypes.DEFAULT_TYPE):
    """Каждые 10 минут: если время цен эфира прошло, вернуть обычные цены (база трогается только в этот момент)."""
    global PRICES_UNTIL
    if PRICES_UNTIL is None or datetime.now(BERLIN) < PRICES_UNTIL:
        return
    PRICES_UNTIL = None
    try:
        await db.set_setting("prices", "regular")
        await db.set_setting("prices_until", "")
        await notify_admins(ctx, "⏰ 48 часов прошли: в боте снова обычные цены 89 / 213 / 402 €.\n"
                                 "Выключите три ссылки по цене эфира в Stripe.")
    except Exception as e:
        log.warning("prices_job: %s", e)


async def reviews_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    rows = await db.last_reviews(10)
    if not rows:
        await update.message.reply_text("Отзывов пока нет.")
        return
    lab = {"name": "можно с именем", "anon": "можно анонимно", "no": "не публиковать", None: "ответ не получен"}
    out = [f"№{r['id']} · {r['first_name'] or 'без имени'}"
           f"{' @' + r['username'] if r['username'] else ''} · {lab.get(r['consent'], r['consent'])}\n{r['text']}"
           for r in rows]
    await update.message.reply_text("\n\n".join(out)[:4000])


async def on_review_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    text = (update.effective_message.text or "").strip()
    if not text:
        return
    ctx.user_data["await_review"] = False
    rid = await db.add_review(u.id, text[:3500])
    await update.effective_message.reply_text(T.REVIEW_PUBLISH, reply_markup=Kb([
        [Btn(T.BTN_RV_NAME, callback_data=f"rv:{rid}:name")],
        [Btn(T.BTN_RV_ANON, callback_data=f"rv:{rid}:anon")],
        [Btn(T.BTN_RV_NO, callback_data=f"rv:{rid}:no")]]))
    await notify_admins(ctx, f"⭐ Новый отзыв от {who(u)}:\n\n{text[:3500]}")


async def on_review_consent(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    _, rid, val = q.data.split(":")
    if await db.set_review_consent(int(rid), q.from_user.id, val):
        await q.edit_message_text(T.REVIEW_DONE)
        lab = {"name": "можно публиковать с именем", "anon": "можно публиковать анонимно",
               "no": "не публиковать"}[val]
        await notify_admins(ctx, f"Отзыв №{rid} ({who(q.from_user)}): {lab}.")


async def on_review_write(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    ctx.user_data["await_review"] = True
    await ctx.bot.send_message(q.message.chat_id, T.REVIEW_ASK)


async def on_my_chat_member(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    m = update.my_chat_member
    if m.chat.type != "private":
        return
    if m.new_chat_member.status == "kicked":
        await db.stop_user(m.from_user.id)
        await notify_admins(ctx, f"🚫 Заблокировала(ся) бота: {who(m.from_user)}")


REVIEW_LOCK = asyncio.Lock()
REM_LOCK = asyncio.Lock()


async def review_reminder_job(ctx: ContextTypes.DEFAULT_TYPE):
    async with REVIEW_LOCK:  # чтобы два задания не отправили одно напоминание дважды
        uids = await db.due_review_reminders()
        if not uids:
            return
        await db.mark_review_reminded(uids)  # сначала отмечаем, чтобы не отправить дважды
    kb = Kb([[Btn(T.BTN_RV_WRITE, callback_data="rvwrite")]])
    ok = await mass_send(ctx.bot, uids, lambda uid: ctx.bot.send_message(uid, T.REVIEW_REMIND, reply_markup=kb))
    log.info("Напоминание об отзыве: %s из %s", ok, len(uids))


def schedule_review_check(jq):
    """Проверка отзывов через ~20 часов после отметки «был на эфире».
    Все отметки в течение одного часа объединяются в одно задание."""
    when = datetime.now(timezone.utc) + timedelta(hours=20, minutes=5)
    when = when.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    name = "review:" + when.strftime("%Y%m%d%H")
    if not jq.get_jobs_by_name(name):
        jq.run_once(review_reminder_job, when=when, name=name)


# ---------- напоминания об эфирах ----------
# Раньше бот проверял базу каждую минуту, и база Neon никогда не «засыпала»
# (бесплатный лимит 100 CU-часов в месяц заканчивался к середине месяца).
# Теперь напоминания ставятся по расписанию: база нужна только в момент отправки.
REM_KINDS = (("sent_24h", timedelta(hours=24)), ("sent_1h", timedelta(hours=1)),
             ("sent_10m", timedelta(minutes=10)))


async def schedule_reminders(app: Application):
    """Пересчитать расписание напоминаний для всех будущих эфиров."""
    jq = app.job_queue
    for j in jq.jobs():
        if j.name and j.name.startswith("rem:"):
            j.schedule_removal()
    now = datetime.now(timezone.utc)
    n = 0
    for w in await db.upcoming_webinars(limit=100):
        overdue = None
        for kind, delta in REM_KINDS:
            if w[kind]:
                continue
            when = w["starts_at"] - delta
            if when > now:
                jq.run_once(reminder_job, when=when, data=(w["id"], kind), name=f"rem:{w['id']}:{kind}")
                n += 1
            else:
                overdue = kind  # пропущенное (бот был выключен): шлём только самое свежее
        if overdue:
            jq.run_once(reminder_job, when=2, data=(w["id"], overdue), name=f"rem:{w['id']}:{overdue}")
            n += 1
    log.info("Напоминаний в расписании: %s", n)


async def reminder_job(ctx: ContextTypes.DEFAULT_TYPE):
    wid, kind = ctx.job.data
    async with REM_LOCK:
        w = await db.get_webinar(wid)
        if not w or w[kind] or w["starts_at"] <= datetime.now(timezone.utc):
            return
        await db.mark_sent(wid, kind)  # сначала отмечаем, чтобы не отправить дважды
    t = fmt_times(w["starts_at"])
    if kind == "sent_24h":
        text = T.REMIND_24H.format(title=w["title"], **t)
    elif kind == "sent_1h":
        text = T.REMIND_1H.format(title=w["title"], **t)
    else:
        text = (T.REMIND_10M_LINK.format(link=w["link"]) if w["link"]
                else T.REMIND_10M_NOLINK.format(channel=CHANNEL_URL))
    uids = await db.registrants(wid)
    failed = []
    ok = await mass_send(ctx.bot, uids, lambda uid: ctx.bot.send_message(uid, text), failed)
    log.info("Напоминание %s по эфиру %s: %s из %s", kind, wid, ok, len(uids))
    report = f"Напоминание ({kind}) по эфиру №{wid} отправлено: {ok} из {len(uids)}."
    if failed:
        names = [name_of(r) for r in await db.users_by_ids(failed)]
        report += "\nНе дошло: " + ", ".join(names) + ". Лучше отправить им ссылку лично."
    for a in admin_targets():
        try:
            await ctx.bot.send_message(a, report)
        except Exception:
            pass


async def sync_job(ctx: ContextTypes.DEFAULT_TYPE):
    """Раз в 6 часов: сверить расписание с базой и проверить отзывы (на случай перезапуска бота)."""
    await schedule_reminders(ctx.application)
    await review_reminder_job(ctx)


async def on_error(update, ctx: ContextTypes.DEFAULT_TYPE):
    log.exception("Ошибка: %s", ctx.error)


# ---------- запуск ----------
async def setup_profile(bot):
    """Имя и описания бота. Основные (их берут превью ссылок в WhatsApp и др.) на двух языках,
    в Telegram русские видят русский текст, немцы немецкий. Меняем только то, что отличается."""
    async def get(fn, lang=None):
        r = await fn(language_code=lang) if lang else await fn()
        return getattr(r, "name", None) or getattr(r, "description", None) or getattr(r, "short_description", None) or ""

    async def put(fn, field, value, lang=None):
        kw = {field: value}
        if lang:
            kw["language_code"] = lang
        await fn(**kw)

    for getter, setter, field, both, de in (
            (bot.get_my_name, bot.set_my_name, "name", TD.NAME_BOTH, TD.NAME_DE),
            (bot.get_my_short_description, bot.set_my_short_description, "short_description", TD.SHORT_BOTH, TD.BOT_SHORT),
            (bot.get_my_description, bot.set_my_description, "description", None, TD.BOT_DESCRIPTION)):
        default = await get(getter)
        ru = await get(getter, "ru")
        if not ru and default and default != both:  # сохраняем нынешний русский текст для русского Telegram
            await put(setter, field, default, "ru")
            ru = default
        if both is None:  # длинное описание: русское + немецкое, в пределах 512 знаков
            base = ru or default
            both = TD.BOT_DESCRIPTION
            if base:
                both = next((x for x in (base + "\n\n" + TD.BOT_DESCRIPTION, base + "\n\n" + TD.BOT_SHORT) if len(x) <= 512), base[:512])
        if default != both:
            await put(setter, field, both)
        if await get(getter, "de") != de:
            await put(setter, field, de, "de")


async def post_init(app: Application):
    await db.connect()
    from telegram import BotCommand
    await app.bot.set_my_commands([
        BotCommand("start", "Главное меню"),
        BotCommand("status", "Мои подписки и записи на эфиры"),
        BotCommand("privacy", "Какие данные хранит бот"),
        BotCommand("stop", "Не получать сообщения"),
        BotCommand("delete_me", "Удалить мои данные"),
    ])
    try:  # немецкие описание и команды: их видят люди, у которых Telegram на немецком
        await app.bot.set_my_commands([
            BotCommand("start", "Hauptmenü"),
            BotCommand("status", "Meine Einstellungen"),
            BotCommand("privacy", "Welche Daten der Bot speichert"),
            BotCommand("stop", "Keine Nachrichten mehr bekommen"),
            BotCommand("delete_me", "Meine Daten löschen"),
        ], language_code="de")
        await setup_profile(app.bot)
    except Exception as e:
        log.warning("Описание бота: %s", e)
    await schedule_reminders(app)
    day.setup(db, pay_url, notify_admins)
    plan_pdf.setup(db, ADMIN_IDS, ADMIN_CHAT_ID)
    await day.schedule_all(app)
    await load_prices_until()
    app.job_queue.run_repeating(prices_job, interval=600, first=60, name="prices")
    log.info("Бот запущен. Администраторы: %s · группа: %s", ADMIN_IDS or "не заданы!", ADMIN_CHAT_ID or "нет")


async def post_shutdown(app: Application):
    await db.close()


# ---------- свободные сообщения ----------
async def on_private_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Бот не принимает вопросы: подсказываем написать в директ канала."""
    m = update.effective_message
    if (m.voice or m.audio or m.video_note) and update.effective_user.id not in ADMIN_IDS:
        # считаем попытки голосовых: решить потом, нужно ли распознавание речи
        await db.ev(update.effective_user.id, "voice", ctx.user_data.get("den_st") or "вне вопроса")
    if await day.on_text(update, ctx):
        return
    if ctx.user_data.get("await_review"):
        await on_review_text(update, ctx)
        return
    if update.effective_user.id in ADMIN_IDS:
        return
    if await day.lang_of(update.effective_user.id) == "de":
        await update.effective_message.reply_text(
            TD.ASK_DIRECT, reply_markup=Kb([[Btn(TD.BTN_QUESTION, url=DIRECT_URL)]]))
        return
    await update.effective_message.reply_text(
        T.ASK_DIRECT, reply_markup=Kb([[Btn(T.BTN_QUESTION, url=DIRECT_URL)]]))

class TrackBot(ExtBot):
    """Обычный бот, который запоминает последнее отправленное сообщение (для кнопки меню «Мой день»)."""
    async def send_message(self, *a, **k):
        m = await super().send_message(*a, **k)
        menu_track.record(m)
        return m

    async def edit_message_text(self, *a, **k):
        m = await super().edit_message_text(*a, **k)
        menu_track.record(m)
        return m


def build_app() -> Application:
    app = (Application.builder().bot(TrackBot(BOT_TOKEN))
           .post_init(post_init).post_shutdown(post_shutdown).build())
    for name, fn in [("start", start), ("stop", stop), ("delete_me", delete_me), ("privacy", privacy), ("status", status_cmd)]:
        app.add_handler(CommandHandler(name, fn, filters=filters.ChatType.PRIVATE))
    for name, fn in [("myid", myid), ("chatid", chatid_cmd), ("admin", admin_help), ("stats", stats), ("webinars", webinars),
                     ("webinar_add", webinar_add), ("webinar_link", webinar_link),
                     ("webinar_del", webinar_del), ("broadcast", broadcast), ("broadcast_unreg", broadcast_unreg), ("broadcast_den", broadcast_den), ("broadcast_mojden", broadcast_mojden),
                     ("send_registered", send_registered), ("regs", regs_cmd), ("prices", prices_cmd),
                     ("reviews", reviews_cmd), ("consults", consults_cmd), ("pdf_test", pdf_test), ("pdf_make", pdf_make),
                     ("den_access", lambda u, c: day.admin_access(u, c, is_admin)),
                     ("den_stats", lambda u, c: day.admin_stats(u, c, is_admin)),
                     ("den_usage", lambda u, c: day.admin_usage(u, c, is_admin)),
                     ("den_people", lambda u, c: day.admin_people(u, c, is_admin)),
                     ("den_fit", lambda u, c: day.admin_fit(u, c, is_admin)),
                     ("den_oldgoals", lambda u, c: day.admin_oldgoals(u, c, is_admin)),
                     ("den_reset", lambda u, c: day.admin_reset(u, c, is_admin)),
                     ("report", lambda u, c: report.report_cmd(u, c, db, is_admin)),
                     ("log", lambda u, c: report.log_cmd(u, c, db, is_admin)),
                     ("user", lambda u, c: report.user_cmd(u, c, db, is_admin)),
                     ("export", lambda u, c: report.export_cmd(u, c, db, is_admin))]:
        app.add_handler(CommandHandler(name, fn))
    app.add_handler(CallbackQueryHandler(on_guide, pattern="^guide$"))
    app.add_handler(CallbackQueryHandler(on_webinar, pattern="^webinar$"))
    app.add_handler(CallbackQueryHandler(on_kit, pattern="^kit$"))
    app.add_handler(CallbackQueryHandler(on_consent, pattern="^consent:"))
    app.add_handler(CallbackQueryHandler(on_register, pattern="^reg:"))
    app.add_handler(CallbackQueryHandler(on_unregister, pattern="^unreg:"))
    app.add_handler(CallbackQueryHandler(on_broadcast_confirm, pattern="^bc:"))
    app.add_handler(CallbackQueryHandler(on_review_consent, pattern="^rv:"))
    app.add_handler(CallbackQueryHandler(on_review_write, pattern="^rvwrite$"))
    app.add_handler(CallbackQueryHandler(on_consult_choice, pattern="^cons:"))
    app.add_handler(CallbackQueryHandler(day.on_cb, pattern="^den:"))
    app.add_handler(CallbackQueryHandler(on_lang, pattern="^lang0?:(ru|de)$"))
    app.add_handler(CallbackQueryHandler(on_pdf_review, pattern="^pdf(ok|no):[0-9]+$"))
    app.add_handler(ChatMemberHandler(on_my_chat_member, ChatMemberHandler.MY_CHAT_MEMBER))
    app.add_handler(MessageHandler(filters.ChatType.PRIVATE & filters.Document.ALL, on_document))
    if ADMIN_CHAT_ID:  # в группе администраторов: файлы с подписью pdf ID / guide12
        app.add_handler(MessageHandler(filters.Chat(ADMIN_CHAT_ID) & filters.Document.ALL, on_admin_group_doc))
    app.add_handler(MessageHandler(filters.ChatType.PRIVATE & ~filters.COMMAND, on_private_message))
    app.add_error_handler(on_error)
    app.job_queue.run_repeating(sync_job, interval=6 * 3600, first=6 * 3600)
    return app


if __name__ == "__main__":
    if not BOT_TOKEN or not DATABASE_URL:
        raise SystemExit("Не заданы BOT_TOKEN и/или DATABASE_URL")
    build_app().run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)
