# -*- coding: utf-8 -*-
"""Автоматический PDF-план после оплаты «Мой день + PDF» и «Только PDF».
Бот собирает план отдельным процессом (plan/build.py), присылает админам на проверку
с кнопками «Отправить покупателю» / «Не отправлять» и после подтверждения отправляет человеку."""
import asyncio
import json
import logging
import os
import sys
import tempfile
from datetime import date

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup as Kb

log = logging.getLogger("ritm.plan")
HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "plan", "build.py")
SEM = asyncio.Semaphore(1)  # по одному плану за раз: экономим память сервера
db = None
ADMIN_IDS = set()
ADMIN_CHAT_ID = None
TERM = {3: "3 месяца", 6: "полгода", 12: "год"}


def setup(_db, admin_ids, admin_chat=None):
    global db, ADMIN_IDS, ADMIN_CHAT_ID
    db = _db
    ADMIN_IDS = set(admin_ids)
    ADMIN_CHAT_ID = admin_chat


def targets():
    """Группа администраторов, если задана, иначе каждый админ лично."""
    return [ADMIN_CHAT_ID] if ADMIN_CHAT_ID else list(ADMIN_IDS)


async def render(spec):
    """Собирает PDF в отдельном процессе. Возвращает (путь, число страниц)."""
    fd, out = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    async with SEM:
        p = await asyncio.create_subprocess_exec(sys.executable, BUILD, json.dumps(spec, ensure_ascii=False), out,
                                                 stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        try:
            so, se = await asyncio.wait_for(p.communicate(), timeout=900)
        except asyncio.TimeoutError:
            p.kill()
            raise RuntimeError("сборка заняла больше 15 минут")
    if p.returncode != 0:
        err = [l for l in se.decode(errors="ignore").splitlines() if "WARNING" not in l]
        raise RuntimeError("\n".join(err[-6:])[:900] or f"код {p.returncode}")
    pages = json.loads(so.decode().strip().splitlines()[-1]).get("pages")
    return out, pages


def fname(name, bd, lang):
    safe = "".join(c for c in (name or "plan") if c.isalnum())[:30] or "plan"
    return f"{'Balance_im_Rhythmus' if lang == 'de' else 'Balans_v_ritme'}_{safe}_{bd:%d.%m.%Y}.pdf"


async def order(bot, uid, name, bd, lang, months, start, label):
    """Записать заказ PDF. Если дата рождения уже есть, сразу собрать."""
    oid = await db.plan_create(uid, name, bd, lang, months or 12, start, label, "queued" if bd else "wait_bd")
    if bd:
        asyncio.create_task(make(bot, oid))
    return oid


async def bd_ready(bot, uid, bd, name=None):
    """Дата рождения появилась: собрать все ждущие заказы этого человека."""
    if db is None:
        return
    for r in await db.plan_waiting(uid):
        await db.plan_set(r["id"], bd=bd, name=r["name"] or name, status="queued")
        asyncio.create_task(make(bot, r["id"]))


async def make(bot, oid):
    r = await db.plan_get(oid)
    if not r:
        return
    spec = dict(name=r["name"] or "—", bd=r["bd"].isoformat(), lang=r["lang"], start=r["start"].isoformat(), months=r["months"])
    head = (f"{r['name']} (ID {r['user_id']}) · {TERM.get(r['months'], r['months'])} · {r['start']:%d.%m.%Y}"
            f" · {'🇩🇪 немецкий' if r['lang'] == 'de' else 'русский'}")
    await db.plan_set(oid, status="making")
    try:
        path, pages = await render(spec)
    except Exception as e:
        log.exception("PDF %s", oid)
        await db.plan_set(oid, status="error")
        await _to_admins(bot, f"⚠️ PDF не собрался: {head}\n{e}\n\nПовторить: /pdf_make {r['user_id']} {r['months']}. "
                              "Или подготовьте вручную и отправьте файлом с подписью pdf " + str(r["user_id"]))
        return
    kb = Kb([[Btn("✅ Отправить покупателю", callback_data=f"pdfok:{oid}")], [Btn("⛔ Не отправлять", callback_data=f"pdfno:{oid}")]])
    cap = (f"📄 PDF готов на проверку: {head}, {pages} стр.\n"
           f"Дата рождения {r['bd']:%d.%m.%Y}. Посмотрите файл и нажмите «Отправить покупателю».")
    fid = None
    try:
        for a in targets():
            try:
                if fid:
                    await bot.send_document(a, fid, caption=cap, reply_markup=kb)
                else:
                    with open(path, "rb") as f:
                        m = await bot.send_document(a, f, filename=fname(r["name"], r["bd"], r["lang"]), caption=cap, reply_markup=kb)
                    fid = m.document.file_id
            except Exception as e:
                log.warning("PDF админу %s: %s", a, e)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    await db.plan_set(oid, status="ready" if fid else "error", file_id=fid, pages=pages)


async def _to_admins(bot, text):
    for a in targets():
        try:
            await bot.send_message(a, text)
        except Exception:
            pass


async def on_review(update, ctx, caption_ru, caption_de):
    """Кнопки под PDF у админа: pdfok:ID — отправить покупателю, pdfno:ID — не отправлять."""
    q = update.callback_query
    if q.from_user.id not in ADMIN_IDS:
        return await q.answer()
    act, oid = q.data.split(":")
    r = await db.plan_get(int(oid))
    if not r:
        return await q.answer("Заказ не найден", show_alert=True)
    who = q.from_user.first_name or ""
    if r["status"] in ("sent", "skipped"):
        await q.answer("Уже решено: " + ("отправлен" if r["status"] == "sent" else "не отправлять"), show_alert=True)
        return await _strip(q)
    if act == "pdfno":
        await db.plan_set(r["id"], status="skipped")
        await q.answer("Хорошо, не отправляю")
        await _strip(q, "\n\n⛔ Не отправлен (" + who + "). Свой файл можно отправить с подписью pdf " + str(r["user_id"]))
        return
    try:
        await ctx.bot.send_document(r["user_id"], r["file_id"], caption=caption_de if r["lang"] == "de" else caption_ru)
    except Exception as e:
        return await q.answer(f"Не получилось отправить: {e}"[:190], show_alert=True)
    await db.plan_set(r["id"], status="sent")
    await db.ev(r["user_id"], "pdf_sent", f"auto {r['months']}")
    await q.answer("Отправлено ✅")
    await _strip(q, f"\n\n✅ Отправлен покупателю ({who}, {date.today():%d.%m.%Y})")
    for a in targets():
        if a != q.from_user.id and a != q.message.chat_id:
            try:
                await ctx.bot.send_message(a, f"📄 PDF отправлен покупателю: {r['name']} (ID {r['user_id']}), отправила {who}")
            except Exception:
                pass


async def _strip(q, add=""):
    try:
        await q.edit_message_caption((q.message.caption or "") + add, reply_markup=None)
    except Exception:
        try:
            await q.edit_message_reply_markup(None)
        except Exception:
            pass
