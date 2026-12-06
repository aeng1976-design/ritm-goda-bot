# -*- coding: utf-8 -*-
"""«Мой день»: пробная неделя, утро (энергия дня, аффирмация, дела), благодарности,
вечер (отметки и 3 дела на завтра), обзор и итог недели, план периода с даты покупки,
отзыв после пробной недели, разовая покупка на месяц, 3 месяца, полгода или год (с PDF или без)."""
import calendar
import html
import logging
import os
import re
from datetime import date, datetime, time as dtime, timedelta
from zoneinfo import ZoneInfo

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup as Kb, Update
from telegram.ext import ContextTypes

import day_calc as C
import plan_pdf as PP
import day_data as DD

log = logging.getLogger("ritm.day")
BERLIN = ZoneInfo("Europe/Berlin")
TRIAL_DAYS = 7
BOT_LINK = "t.me/ritm_goda_bot?start=den"
LANG = "ru"  # немецкая сборка day_de.py: "de"
LANG_BTN, LANG_CB = "🇩🇪 Deutsch", "lang:de"

# ---------- тарифы ----------
# ключ → (название, месяцев доступа, PDF, переменная ссылки Stripe, цена по умолчанию)
# месяцев = 0: только PDF, без бота
DEN_OPTIONS = [
    ("den_m", "Месяц", 1, False, "PAY_URL_DEN_M", "7,90"),
    ("den_3m", "3 месяца", 3, False, "PAY_URL_DEN_3M", "19,90"),
    ("den_3mp", "3 месяца + PDF", 3, True, "PAY_URL_DEN_3MP", "29,90"),
    ("den_6m", "Полгода", 6, False, "PAY_URL_DEN_6M", "34,90"),
    ("den_6mp", "Полгода + PDF", 6, True, "PAY_URL_DEN_6MP", "49,90"),
    ("den_y", "Год", 12, False, "PAY_URL_DEN_Y", "59"),
    ("den_yp", "Год + PDF", 12, True, "PAY_URL_DEN_YP", "89"),
    ("den_pdf", "Только личный план PDF на год, без бота", 0, True, "PAY_URL_DEN_PDF", "69"),
]
OPT = {k: dict(label=lab, months=mo, pdf=pdf, url=os.environ.get(u, ""),
               price=os.environ.get("PRICE_" + k.upper(), dflt)) for k, lab, mo, pdf, u, dflt in DEN_OPTIONS}
# Месяц с автоматическим продлением (подписка Stripe)
OPT["den_msub"] = dict(label="Месяц с автоматическим продлением", months=1, pdf=False,
                       url=os.environ.get("PAY_URL_DEN_MSUB", ""), price=os.environ.get("PRICE_DEN_MSUB", "7,90"))
# Другие ссылки оплаты (планы с консультацией), которые тоже идут через согласие перед оплатой
EXTRA_PAY = {"kit": ("PAY_URL_KIT", "89"), "full": ("PAY_URL_FULL", "213"), "plus": ("PAY_URL_PLUS", "402"),
             "kons": ("PAY_URL_KONS", "159")}


def pay_link(key):
    if key in OPT:
        return OPT[key]["url"], OPT[key]["price"]
    if key in EXTRA_PAY:
        return os.environ.get(EXTRA_PAY[key][0], ""), EXTRA_PAY[key][1]
    return "", ""


ORDER_LEGAL = "\n\n📄 Условия покупки: ritmgoda.de/agb · право на отказ: ritmgoda.de/widerruf"
CONSENT = ("📝 <b>Перед оплатой</b>\n\n"
           "Нажимая «Подтверждаю», вы:\n"
           "• принимаете AGB (ritmgoda.de/agb) и знаете об условиях отказа (ritmgoda.de/widerruf);\n"
           "• просите начать сразу после оплаты: открыть доступ к «Мой день», составить PDF-план "
           "и провести консультацию, если они входят в покупку;\n"
           "• знаете, что для PDF-плана право на отказ заканчивается с началом его составления, "
           "а при отказе от «Мой день» или консультации оплачивается уже полученная часть.")
STRIPE_KEY = os.environ.get("STRIPE_KEY", "")
SUB_ON = bool(OPT["den_msub"]["url"] and STRIPE_KEY)
DEN_PAID = set(OPT)
# срок → (без PDF, с PDF)
TERMS = [("m", "Месяц", "den_m", None), ("3m", "3 месяца", "den_3m", "den_3mp"),
         ("6m", "Полгода", "den_6m", "den_6mp"), ("y", "Год", "den_y", "den_yp")]
PDF_PAGES = {3: "около 60 страниц", 6: "около 90 страниц", 12: "около 160 страниц"}

# Простые названия задач (вместо названий Таро)
PLAIN = {1: "Я могу", 2: "Внутренний голос", 3: "Изобилие", 4: "Порядок", 5: "Знание", 6: "Выбор сердцем",
         7: "В путь", 8: "Честность", 9: "Тишина", 10: "Перемены", 11: "Сила", 12: "Пауза", 13: "Обновление",
         14: "Мера", 15: "Соблазн", 16: "Перестройка", 17: "Мечта", 18: "Интуиция", 19: "Радость",
         20: "Пробуждение", 21: "Целостность", 22: "Лёгкость"}
MORNING_TIMES = ["06:00", "06:30", "07:00", "07:30", "08:00", "09:00"]
EVENING_TIMES = ["19:00", "20:00", "21:00", "22:00"]
MN = ["", "январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь",
      "октябрь", "ноябрь", "декабрь"]
MNg = ["", "января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября",
       "октября", "ноября", "декабря"]
MNp = ["", "январе", "феврале", "марте", "апреле", "мае", "июне", "июле", "августе", "сентябре",
       "октябре", "ноябре", "декабре"]
WDs = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
WDl = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]

# Дни обнуления и благоприятные общие дни
ZERO = (10, 20, 30)
ZTXT = ("🔴 <b>Сегодня день обнуления</b> (10, 20 и 30 числа): ничего важного не планируйте. "
        "Хорошо завершать старое, наводить порядок и отдыхать.")
GOOD_USE = ("• подписание договоров и оформление документов\n• регистрацию брака\n"
            "• крупные покупки: машина, недвижимость\n• поездки: бронирование, оплату и сам выезд\n"
            "• операции и большие обследования здоровья")

# Личный день: на что быть осторожнее
PDC = {1: "не браться сразу за много дел и не давить на других своим решением",
       2: "не принимать всё близко к сердцу и не решать за других",
       3: "не распыляться на всё сразу",
       4: "не уходить в критику себя и других, не перерабатывать",
       5: "не обещать лишнего и не болтать о том, что ещё не готово",
       6: "не идти на поводу у соблазнов: еда, траты, лень",
       7: "без дисциплины день может пойти в кризис; важное не начинать, не спорить",
       8: "не давить и не контролировать всех; с деньгами без риска",
       9: "не начинать новое и не цепляться за то, что уходит"}
# Даты по делам (личный день)
CATS = [(1, "Начинать новое, ставить цели"), (2, "Важные встречи и разговоры по душам"),
        (3, "Учёба, новые знания, движение"), (4, "Работа, порядок, спорт"),
        (5, "Выходить к людям, рассказывать о себе"), (6, "Отдых, семья, удовольствие"),
        (7, "Тишина, практики, ничего важного не начинать"), (8, "Деньги, договоры, большие результаты"),
        (9, "Завершать дела, подводить итоги")]
# Луна и Солнце: что делать (по разнице Солнце − Луна)
MSDO = {0: "сохранять равновесие, пересмотреть планы, без резких шагов",
        1: "пробовать новое понемногу, принимать подарки судьбы, укреплять веру в себя",
        2: "просить о помощи коллег и друзей, браться за денежные дела",
        3: "начинать новое, творить, решать затянувшиеся вопросы",
        4: "знакомиться, заключать договоры, сходить на медосмотр",
        5: "учиться, путешествовать, проявлять себя в творчестве, время для любви",
        6: "время для себя и романтики, хорошо для денежных дел",
        7: "действовать смело во всех сферах, удача на вашей стороне",
        8: "сделки, рост дохода, расширение дела",
        9: "принимать важные решения о здоровье и карьере",
        10: "переезды, учёба, поездки, выход к большой аудитории",
        11: "быть открытой к важным семейным и рабочим событиям",
        12: "просить повышение, поднимать цены, расти в статусе",
        13: "крупные покупки, недвижимость, финансовые перемены",
        14: "действовать во всех сферах сразу"}
MSNO = {1: "без конфликтов, осторожно с публичными выступлениями, меньше обсуждать других",
        2: "беречь силы, больше отдыха, осторожно с травмами",
        3: "решать головой, а не импульсом, важное перепроверять",
        4: "без рисков: режим, здоровье, опора на близких",
        5: "не покупать дорогое, обходить конфликты дома и в отношениях",
        6: "не спорить о деньгах, слушать своё тело, больше отдыха",
        7: "без резких решений в семье, больше тепла и разговоров",
        8: "контролировать расходы, без крупных покупок и долгов",
        9: "внимательно выбирать, с кем делиться планами",
        10: "беречь здоровье и репутацию, без кредитов, переездов и рисков"}
LIKED = [("energy", "☀️ Энергия дня утром"), ("aff", "💛 Аффирмации"), ("grat", "🙏 Благодарности"),
         ("tasks", "📝 3 дела на день"), ("year", "📅 Обзор года")]
REC = {"yes": "Да, конечно", "maybe": "Возможно", "no": "Нет"}

db = None            # передаётся из bot.py
pay_url = None       # функция из bot.py: добавляет Telegram ID к ссылке Stripe
notify_admins = None


def setup(_db, _pay_url, _notify_admins):
    global db, pay_url, notify_admins
    db, pay_url, notify_admins = _db, _pay_url, _notify_admins


def today():
    return datetime.now(BERLIN).date()


# ---------- помощники ----------
def cap(t):
    return t[:1].upper() + t[1:]


def low(t):
    return t[:1].lower() + t[1:]


def first_sentence(t):
    return t.split(". ")[0].rstrip(".") + "."


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def is_paid(du, d=None):
    d = d or today()
    return bool(du) and bool(du["paid_until"]) and du["paid_until"] >= d and (not du["paid_from"] or du["paid_from"] <= d)


def has_access(du, d=None):
    """Доступ и сообщения включены (для утренних и вечерних рассылок)."""
    return bool(du) and du["active"] and has_term(du, d)


def has_term(du, d=None):
    """Срок доступа идёт (пауза сообщений кнопкам не мешает)."""
    d = d or today()
    return bool(du) and bool((du["trial_until"] and du["trial_until"] >= d) or (du["paid_until"] and du["paid_until"] >= d))


def access_text(du):
    d = today()
    if du["paid_until"] and du["paid_until"] >= d:
        return f"Доступ оплачен до {du['paid_until']:%d.%m.%Y}."
    if du["trial_until"] and du["trial_until"] >= d:
        return f"Пробная неделя до {du['trial_until']:%d.%m.%Y}."
    return "Пробная неделя закончилась."


def gen_num(d):
    """Общее число дня: сумма всех цифр даты до одной цифры."""
    return C.red(C.ds(f"{d:%d%m%Y}"))


def is_good(d):
    return d.day not in ZERO and gen_num(d) in (3, 6)


def kind(df):
    return "сильный месяц ★" if df >= 3 else ("месяц беречь силы ●" if df <= -3 else "ровный месяц ○")


def mark(df):
    return "★" if df >= 3 else ("●" if df <= -3 else "○")


def ms_advice(df):
    return MSDO[min(df, 14)] if df >= 0 else MSNO[min(-df, 10)]


def ms_rec(df, su=None, mo=None):
    extra = []
    if su in DD.SUN:
        extra.append(low(DD.SUN[su].split(": ", 1)[1]).replace(" – ", ", "))
    if mo in DD.MOON:
        extra.append(low(DD.MOON[mo].split(": ", 1)[1]).replace(" – ", ", "))
    return cap(ms_advice(df)) + "." + (" Также: " + "; ".join(extra) + "." if extra else "")


def energy_rec(e0, e1):
    t, a, b = DD.EG[e0]
    dr = ("Силы к следующему дню рождения идут на спад: не берите лишних обязательств, заранее планируйте отдых." if e1 < e0 else
          ("Силы к следующему дню рождения растут: хорошее время брать новые задачи и расширяться." if e1 > e0 else
           "Силы ровные: держите свой темп."))
    return f"<b>{t}</b> (уровень {e0} из 9)\n{a}\n{dr}\n<i>Что делать:</i> {low(b)}"


# Энергия по месяцам года жизни: у каждого из 12 месяцев своё описание (подъём, спад, ровные силы)
EN_STEP = {
    "up": (
        "Первый месяц нового года жизни. Подъём только начинается, сил пока немного: не торопите себя, присмотритесь, что хочется начать.",
        "Силы прибывают понемногу. Хорошо наметить 1–2 новых дела и сделать по ним первые шаги.",
        "Энергии становится больше, появляется желание действовать. Подходящее время закладывать основу того, что вырастет к концу года.",
        "Подъём набирает ход. Можно брать задачи посложнее и пробовать новое там, где раньше не хватало сил.",
        "Сил заметно больше, чем в начале года жизни. Хорошее время учиться, знакомиться, расширять круг дел.",
        "Середина года жизни, энергия уверенно растёт. Подведите промежуточный итог и добавьте то, что откладывали.",
        "Вторая половина подъёма. Подходящее время для крупных шагов в работе и в деньгах.",
        "Энергия близка к высокому уровню. Берите инициативу, договаривайтесь, предлагайте свои идеи.",
        "Сил много, и приходит отдача от сделанного раньше. Расширяйтесь, но оставляйте время на отдых, чтобы не перегореть.",
        "Энергия почти на пике. Хороший месяц для смелых решений и запусков.",
        "Пик подъёма приближается. Завершите самое важное из начатого в этом году жизни, пока сил больше всего.",
        "Последний месяц перед днём рождения, сил больше всего за год. Используйте их для главного и подумайте, с чем войдёте в новый год жизни."),
    "down": (
        "Первый месяц нового года жизни. Сил ещё достаточно, спад только намечается: хорошее время сделать главное.",
        "Энергии пока хватает. Доведите до конца важные дела и не набирайте новых больших обязательств.",
        "Силы начинают понемногу уходить. Выберите 2–3 главных направления, остальное отпустите.",
        "Спад становится заметнее. Планируйте дела с запасом времени и вовремя отдыхайте.",
        "Энергии меньше, чем в начале года жизни. Хорошо упростить быт и попросить помощи там, где можно.",
        "Середина года жизни, спад продолжается. Подведите промежуточный итог: что можно отпустить без сожаления.",
        "Вторая половина спада. Берегите сон и режим, без лишних рисков и спешки.",
        "Сил становится меньше. Время для спокойной работы, порядка в делах и заботы о здоровье.",
        "Энергия ниже, чем в начале года. Меньше обещаний, больше пауз; важные встречи ставьте на сильные дни.",
        "Спад близок к нижней точке. Хорошее время для тишины, практик, прогулок и подведения итогов.",
        "Одна из самых низких частей года жизни. Минимум новых обязательств, больше отдыха и поддержки близких.",
        "Последний месяц перед днём рождения, сил меньше всего. Отдыхайте, подводите итоги года жизни и не начинайте крупного: после дня рождения начнётся новый этап."),
    "flat": (
        "Первый месяц нового года жизни. Силы ровные: задайте себе спокойный темп, которого будет легко держаться.",
        "Энергия стабильная. Хорошее время выстроить режим и привычки на весь год.",
        "Сил столько же, сколько в начале года. Двигайтесь шаг за шагом, без рывков.",
        "Ровный месяц по энергии. Подходит для постоянной работы и регулярных дел.",
        "Силы держатся на одном уровне. Добавьте одно новое дело, не убирая старых.",
        "Середина года жизни, энергия ровная. Проверьте, что идёт хорошо, и укрепите это.",
        "Вторая половина года, силы стабильные. Хорошее время доводить начатое до результата.",
        "Энергия без перепадов. Можно спокойно планировать на несколько месяцев вперёд.",
        "Сил хватает на привычный объём. Не берите больше, чем обычно, и не сбавляйте темп.",
        "Ровная энергия. Хороший месяц для порядка в делах, документах и финансах.",
        "Силы прежние. Начинайте подводить итоги года жизни и намечать следующий.",
        "Последний месяц перед днём рождения, силы ровные. Подведите итоги и спокойно подготовьтесь к новому году жизни."),
}


def life_month(bd, s):
    """Какой по счёту месяц года жизни (0–11) идёт на дату s."""
    lb = C.last_birthday(bd, s)
    k = (s.year - lb.year) * 12 + s.month - lb.month - (1 if s.day < lb.day else 0)
    return max(0, min(11, k))


def energy_trend(bd, s):
    age = C.age_on(bd, s)
    e0, e1 = C.energy(bd, age), C.energy(bd, age + 1)
    return e0, e1, ("down" if e1 < e0 else ("up" if e1 > e0 else "flat"))


def energy_month(bd, s):
    """Энергия на месяц: уровень года жизни и описание именно этого месяца года жизни."""
    e0, e1, tr = energy_trend(bd, s)
    txt = f"Год жизни: <b>{DD.EG[e0][0]}</b>, уровень {e0} из 9"
    if tr != "flat":
        txt += f", к дню рождения {e1} из 9"
    return txt + ".\n" + EN_STEP[tr][life_month(bd, s)]


PM_ACTIVE, PM_INNER = {1, 3, 5, 8}, {7, 9}
PM_DO = {1: "начинать новое и ставить цели", 2: "договариваться и искать союзников", 3: "учиться, ездить и проявлять себя",
         4: "работать, наводить порядок и доводить дела до результата", 5: "знакомиться, расширять круг и пробовать новое",
         6: "заботиться о близких, о доме и о себе", 7: "слушать себя, учиться и восстанавливаться",
         8: "решать денежные вопросы и большие дела", 9: "завершать начатое и отпускать лишнее"}
SUM_TONE = {2: "Сильный месяц для действий.", 1: "Хороший месяц, чтобы двигаться вперёд.", 0: "Месяц равновесия.",
            -1: "Спокойный месяц.", -2: "Месяц бережного темпа."}
SUM_DO = {2: "Смело {d}: силы и обстоятельства на вашей стороне.",
          1: "Подходящее время {d}, шаг за шагом.",
          0: "Хорошо {d}, держа баланс между делами и отдыхом.",
          -1: "Хорошо {d}, но без спешки и крупных рисков.",
          -2: "Если нужно {d}, делайте это малыми шагами; больше отдыха, крупные решения лучше перенести."}


def month_summary(bd, s, x):
    """Итог месяца: все четыре метода вместе."""
    e0, e1, tr = energy_trend(bd, s)
    k = life_month(bd, s)
    sms = 1 if x["df"] >= 3 else (-1 if x["df"] <= -3 else 0)
    spm = 1 if x["pm"] in PM_ACTIVE else (-1 if x["pm"] in PM_INNER else 0)
    sen = (1 if tr == "up" and k >= 4 else -1 if tr == "down" and k >= 4 else 0)
    sc = max(-2, min(2, sms + spm + sen))
    lines = [f"<b>{SUM_TONE[sc]}</b> Личный месяц «{low(DD.PM[x['pm']][0])}», задача «{PLAIN[x['ma']]}». "
             + SUM_DO[sc].format(d=PM_DO[x["pm"]])]
    if spm == 1 and sms == -1:
        lines.append("Личный месяц зовёт к действию, а Луна и Солнце просят беречь силы: действуйте небольшими шагами и с паузами.")
    elif spm == -1 and sms == 1:
        lines.append("Луна и Солнце дают силы, а личный месяц про внутреннее: направьте энергию на учёбу, порядок и завершение дел, а не на громкие старты.")
    elif tr == "down" and k >= 8 and sms >= 0:
        lines.append("Энергия года жизни идёт к нижней точке: беритесь за важное, но без перегрузки.")
    elif tr == "up" and sms == -1:
        lines.append("Энергия года жизни растёт, а этот месяц просит паузы: копите силы, следующий месяц может быть активнее.")
    elif tr == "up" and k >= 6 and sms == 1:
        lines.append("Подъём энергии и сильный месяц совпали: один из лучших месяцев года для рывка.")
    lines.append("Важное ставьте на благоприятные дни из списка дат ниже, а 10, 20 и 30 число оставьте для отдыха.")
    return "\n".join(lines)


def month_info(bd, d):
    """Данные календарного месяца для даты d."""
    pm = C.personal_month(bd, d)
    ma = C.r22(C.year_task(bd, d.year) + d.month)
    _, (mo, su, df) = C.moon_sun(bd, d)
    return dict(pm=pm, ma=ma, mo=mo, su=su, df=df)


def day_energy(bd, d):
    return C.day_task(bd, d), C.personal_day(bd, d)


def tomorrow_hint(bd, d):
    if d.day in ZERO:
        return f"Завтра, {d.day}-е, <b>день обнуления</b> 🔴: ничего важного не планируйте, лучше лёгкие дела и отдых."
    n, p = day_energy(bd, d)
    t = f"Завтра день <b>«{PLAIN[n]}»</b>: {DD.PD[p][0]}."
    if is_good(d):
        t += "\n🖋 Удачный день для договоров, документов, крупных покупок, поездок и планирования операций."
    return t


def ddmm(d):
    return f"{d:%d.%m}"


# ---------- тексты года и периода ----------
def year_text(du, d=None):
    d = d or today()
    bd = du["bd"]
    py = C.personal_year(bd, d.year)
    lb = C.last_birthday(bd, d)
    yt = C.year_task(bd, lb.year)
    (mo, su, df), (mo2, su2, df2) = C.moon_sun(bd, d)
    age = C.age_on(bd, d)
    e0, e1 = C.energy(bd, age), C.energy(bd, age + 1)
    vt, va, vb = DD.VED[py]
    t, ta, tb = DD.YARC[yt]
    return (
        f"📅 <b>Ваш {d.year} год, {du['name']}</b>\n\n"
        f"<b>1. Личный год {py} · {vt}</b>\n{va}\n<i>Важно:</i> {vb}\n\n"
        f"<b>2. Задача года · «{PLAIN[yt]}»</b> (с {lb:%d.%m.%Y})\n{ta}\n<i>Важно:</i> {tb}\n\n"
        f"<b>3. Луна и Солнце</b>\nВ этом году жизни: {low(ms_rec(df))}\n"
        f"В {MNp[d.month]}, {kind(df2)}: {low(ms_rec(df2, su2, mo2))}\n\n"
        f"<b>4. Ваша энергия</b>\n{energy_rec(e0, e1)}\n\n"
        "Каждое утро я буду присылать энергию дня."
    )


def segments(start, end):
    """Разбивает период на части по календарным месяцам: [(начало, конец), …]."""
    out, s = [], start
    while s <= end:
        last = date(s.year, s.month, calendar.monthrange(s.year, s.month)[1])
        e = min(last, end)
        out.append((s, e))
        s = e + timedelta(days=1)
    return out


def seg_title(s, e):
    if s.month == e.month and s.day == 1 and e.day == calendar.monthrange(e.year, e.month)[1]:
        return f"{cap(MN[s.month])} {s.year}"
    if s == e:
        return f"{s.day} {MNg[s.month]}"
    if s.month == e.month:
        return f"{s.day}–{e.day} {MNg[s.month]}"
    return f"{s:%d.%m}–{e:%d.%m}"


def period_texts(du, start):
    """План периода с даты start на месяц вперёд. Возвращает список сообщений."""
    bd, name = du["bd"], du["name"]
    end = add_months(start, 1) - timedelta(days=1)
    segs = segments(start, end)
    # кусочек в 1–2 дня (например, 1 января в конце месяца) не делаем отдельной частью, а даём короткой заметкой
    short = [(s, e) for s, e in segs if (e - s).days < 2] if len(segs) > 1 else []
    segs = [x for x in segs if x not in short]
    notes = {}
    for s, e in short:
        x = month_info(bd, s)
        n = f"📌 <b>{seg_title(s, e)}</b>: личный месяц {x['pm']} · {DD.PM[x['pm']][0]}, задача «{PLAIN[x['ma']]}», {kind(x['df'])}."
        if s.month == 1 and s.day == 1:
            py = C.personal_year(bd, s.year)
            n += f"\n🎆 С 1 января начинается ваш <b>личный год {py} · {DD.VED[py][0]}</b>."
        notes[segs[0] if s < segs[0][0] else segs[-1]] = (s < segs[0][0], n)
    one = len(segs) == 1
    head = (f"🗓 <b>Ваш {MN[start.month]} {start.year}, {name}</b>" if one and start.day == 1 else
            f"🗓 <b>Ваш месяц с {start.day} {MNg[start.month]} по {end.day} {MNg[end.month]}, {name}</b>")
    msgs = []
    first_pm = None
    for i, (s, e) in enumerate(segs, 1):
        x = month_info(bd, s)
        first_pm = first_pm or x["pm"]
        pt, ptx = DD.PM[x["pm"]]
        title = DD.ME[x["pm"]][0]
        ya = DD.YARC[x["ma"]]
        part = (head + f"\n<b>{title}</b>\n\n") if one else (
            (head + "\n\n" if i == 1 else "") + f"<b>Часть {i} · {seg_title(s, e)}: {low(title)}</b>\n\n")
        if s.month == 1 and s.day == 1:
            py = C.personal_year(bd, s.year)
            part += f"🎆 С 1 января начинается ваш <b>личный год {py} · {DD.VED[py][0]}</b>.\n{DD.VED[py][1]}\n\n"
        part += (f"<b>Личный месяц {x['pm']} · {pt}</b>\n{ptx}\n\n"
                 f"<b>Задача месяца · «{PLAIN[x['ma']]}»</b>\n{first_sentence(ya[1])}\n<i>Важно:</i> {cap(ya[2].split(';')[0])}.\n\n"
                 f"<b>Луна и Солнце: {kind(x['df'])}</b>\n{ms_rec(x['df'], x['su'], x['mo'])}")
        if (s, e) in notes:
            before, n = notes[(s, e)]
            if before:
                hl = part.index("</b>\n\n", part.index(seg_title(s, e)) if not one else 0) + 6
                part = part[:hl] + n + "\n\n" + part[hl:]
            else:
                part += "\n\n" + n
        msgs.append(part)
    # энергия на период
    age = C.age_on(bd, start)
    e0, e1 = C.energy(bd, age), C.energy(bd, age + 1)
    en = f"⚡ <b>Ваша энергия в этом месяце</b>\n{energy_month(bd, start)}"
    bday = C.last_birthday(bd, end)
    if start < bday <= end:
        e2 = C.energy(bd, age + 2)
        en += (f"\n\n🎂 С {bday:%d.%m}, вашего дня рождения, начинается новый год жизни: задача года "
               f"«{PLAIN[C.year_task(bd, bday.year)]}», энергия: {low(DD.EG[e1][0])}"
               + (", силы растут." if e2 > e1 else (", силы идут на спад." if e2 < e1 else ".")))
    en += "\n\n🧭 <b>Итог месяца: все методы вместе</b>\n" + month_summary(bd, start, month_info(bd, start))
    t, goals, man = DD.ME[first_pm]
    en += "\n\n🎯 <b>Фокус месяца</b>\n" + "\n".join("▫️ " + g for g in goals)
    en += f"\n\n💛 <b>Манифест месяца</b>\n<i>«{man}»</i>"
    msgs.append(en)
    # даты
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    fmt = (lambda d: str(d.day)) if one else ddmm
    good = [fmt(d) for d in days if is_good(d)]
    groups = {k: [] for k, _ in CATS}
    for d in days:
        if d.day not in ZERO:
            groups[C.personal_day(bd, d)].append(fmt(d))
    zero = [fmt(d) for d in days if d.day in ZERO]
    dt = (f"📅 <b>Даты {MNg[start.month] if one else 'периода'}</b>\n\n"
          f"🖋 <b>Благоприятные общие дни:</b> {', '.join(good) or 'в этом периоде нет'}\n"
          f"Учитывайте их, когда планируете:\n{GOOD_USE}\n\n"
          "👤 <b>Ваши личные дни по делам:</b>\n"
          + "\n".join(f"• <b>{lab}:</b> {', '.join(groups[k])}" for k, lab in CATS if groups[k])
          + (f"\n🔴 <b>Дни обнуления, ничего важного не планировать:</b> {', '.join(zero)}" if zero else ""))
    msgs.append(dt)
    return msgs


def overview_text(du, start, end):
    """Обзор всех месяцев срока (для 3 месяцев, полугода, года)."""
    bd = du["bd"]
    rows, strong, care = [], [], []
    for s, e in segments(start, end):
        x = month_info(bd, s)
        nm = cap(MN[s.month]) + (f" {s.year}" if s.month == 1 or (s, e) == segments(start, end)[0] else "")
        part = "" if (s.day == 1 and e.day == calendar.monthrange(e.year, e.month)[1]) else f" ({s.day}–{e.day})"
        rows.append(f"{mark(x['df'])} <b>{nm}</b>{part}: {low(DD.PM[x['pm']][0])}. <i>Совет:</i> {ms_advice(x['df'])}.")
        (strong if x["df"] >= 3 else care if x["df"] <= -3 else []).append(MN[s.month])
    j = lambda l: ", ".join(dict.fromkeys(l)) if l else "нет"
    return (f"🗺 <b>Ваши месяцы с {start:%d.%m.%Y} по {end:%d.%m.%Y}, {du['name']}</b>\n\n" + "\n\n".join(rows) +
            "\n\n★ сильный месяц ○ ровный ● беречь силы\n\n"
            f"<b>Самые сильные:</b> {j(strong)}. Здесь начинать важное, вести переговоры, запускать.\n"
            f"<b>Беречь силы:</b> {j(care)}. Меньше рисков, больше заботы о здоровье и отдыха; важное лучше перенести на сильные месяцы.\n\n"
            f"План на каждый следующий месяц приходит {start.day}-го числа.")


def period_start(du, d=None):
    """Начало текущего оплаченного месяца (от даты покупки)."""
    d = d or today()
    if not is_paid(du, d) or not du["paid_from"]:
        return None
    k = 0
    while add_months(du["paid_from"], k + 1) <= d:
        k += 1
    return add_months(du["paid_from"], k)


def paid_months(du):
    """Начала всех оплаченных месяцев срока (от даты покупки)."""
    if not du or not du["paid_from"] or not du["paid_until"]:
        return []
    out, k = [], 0
    while add_months(du["paid_from"], k) <= du["paid_until"] and k < 36:
        out.append(add_months(du["paid_from"], k))
        k += 1
    return out


def month_label(s):
    e = add_months(s, 1) - timedelta(days=1)
    if s.day == 1:
        return f"{cap(MN[s.month])} {s.year}"
    return f"{s.day} {MNg[s.month]} – {e.day} {MNg[e.month]}"


SPHERES = ["💰 Деньги и дело", "📚 Развитие и обучение", "💪 Здоровье и энергия", "❤️ Отношения, семья, близкие"]
TERM_ALIASES = {"месяц": 1, "1": 1, "м": 1, "3м": 3, "3": 3, "3месяца": 3, "квартал": 3,
                "полгода": 6, "6м": 6, "6": 6, "год": 12, "12": 12, "г": 12}
KEY_BY_MONTHS = {1: "den_m", 3: "den_3m", 6: "den_6m", 12: "den_y"}


def tariff_months(du):
    """Сколько месяцев длится купленный срок (для кварталов и годового обзора)."""
    k = du["plan_key"] or ""
    if k.startswith("plan_"):
        return 12
    if k in OPT:
        return OPT[k]["months"] or 12
    if du["paid_from"] and du["paid_until"]:
        n = (du["paid_until"] - du["paid_from"]).days
        return 12 if n >= 330 else 6 if n >= 170 else 3 if n >= 85 else 1
    return 1


def month_index(du, d):
    """Номер месяца доступа (0, 1, 2…), если d — начало такого месяца, иначе None."""
    if not du["paid_from"]:
        return None
    for k in range(0, 40):
        x = add_months(du["paid_from"], k)
        if x == d:
            return k
        if x > d:
            return None
    return None


def quarter_start(du, d=None):
    d = d or today()
    if not du["paid_from"] or tariff_months(du) < 3:
        return None
    k = 0
    while add_months(du["paid_from"], 3 * (k + 1)) <= d:
        k += 1
    return add_months(du["paid_from"], 3 * k)


def year_overview_texts(du, start, end):
    """Годовой обзор для тарифа «Год»: 4 сообщения."""
    bd, name = du["bd"], du["name"]
    # 1. личный год, задача, Луна и Солнце, энергия по периодам
    L = [f"📅 <b>Ваш год с {start:%d.%m.%Y} по {end:%d.%m.%Y}, {name}</b>", ""]
    for y in range(start.year, end.year + 1):
        a, b = max(start, date(y, 1, 1)), min(end, date(y, 12, 31))
        py = C.personal_year(bd, y)
        vt, va, vb = DD.VED[py]
        L.append(f"<b>{y}: личный год {py} · {vt}</b> ({a:%d.%m}–{b:%d.%m})")
        if (b - a).days > 60:
            L.append(f"{va}\n<i>Важно:</i> {vb}")
        L.append("")
    cuts = [start] + [date(y, bd.month, bd.day) for y in range(start.year, end.year + 1)
                      if start < date(y, bd.month, bd.day) <= end] + [end + timedelta(days=1)]
    L.append("<b>Периоды года</b> (меняются в день рождения)")
    for a, b in zip(cuts, cuts[1:]):
        b = b - timedelta(days=1)
        lb = C.last_birthday(bd, a)
        yt = C.year_task(bd, lb.year)
        (_, _, df), _ = C.moon_sun(bd, a)
        age = C.age_on(bd, a)
        e0, e1 = C.energy(bd, age), C.energy(bd, age + 1)
        dr = "силы растут" if e1 > e0 else ("силы идут на спад, берегите себя" if e1 < e0 else "силы ровные")
        L.append(f"<b>{a:%d.%m.%Y} – {b:%d.%m.%Y}</b>\n• задача года «{PLAIN[yt]}»: {low(first_sentence(DD.YARC[yt][1]))}\n"
                 f"• Луна и Солнце: {low(ms_advice(df))}\n• энергия: {low(DD.EG[e0][0])}, {dr}")
    for y in range(start.year, end.year + 1):
        b = date(y, bd.month, bd.day)
        m0 = b - timedelta(days=31)
        if start <= m0 and b <= end + timedelta(days=1):
            L.append(f"\n<b>Период Марса {m0:%d.%m} – {b - timedelta(days=1):%d.%m}:</b> месяц до дня рождения. "
                     "Время подвести итоги и отдохнуть, без громких запусков.")
    msgs = ["\n".join(L), overview_text(du, start, end)]
    # 3. кварталы
    Q = ["🧭 <b>Ваши кварталы</b>", ""]
    for i in range(0, 12, 3):
        qa = add_months(start, i)
        if qa > end:
            break
        qb = min(add_months(start, i + 3) - timedelta(days=1), end)
        marks, strong, care = [], 0, 0
        for s_, e_ in segments(qa, qb):
            if (e_ - s_).days < 10:
                continue
            df = month_info(bd, s_)["df"]
            marks.append(f"{MN[s_.month][:3]} {mark(df)}")
            strong += df >= 3
            care += df <= -3
        head = ("сильный квартал, время для рывка" if strong >= 2 else "квартал беречь силы, без рисков" if care >= 2
                else "есть и сильные месяцы, и месяцы для отдыха" if strong and care else "ровный квартал")
        Q.append(f"<b>{i // 3 + 1}. {qa:%d.%m} – {qb:%d.%m}:</b> {head}\n   " + " · ".join(marks))
    Q += ["", "В начале каждого квартала я попрошу поставить цели в 4 сферах: деньги и дело, развитие, здоровье, отношения. "
              "В конце квартала подведём итоги."]
    msgs.append("\n".join(Q))
    msgs.append("📌 <b>Что будет приходить весь год</b>\n• каждый день: утро и вечер\n• по понедельникам: итог прошлой недели и обзор новой\n"
                f"• {start.day}-го числа каждого месяца: план месяца\n• раз в квартал: цели и итоги\n"
                f"• {bd.day} {MNg[bd.month]}: поздравление и ваш новый период года\n• в конце срока: итоги года\n\n"
                "Весь год всегда под кнопкой «📅 Мой год».")
    return msgs


def birthday_text(du, d):
    bd = du["bd"]
    yt = C.year_task(bd, d.year)
    age = C.age_on(bd, d)
    e0, e1 = C.energy(bd, age), C.energy(bd, age + 1)
    (_, _, df), _ = C.moon_sun(bd, d)
    return (f"🎂 <b>С днём рождения, {du['name']}!</b>\n\nСегодня начинается ваш новый год жизни.\n\n"
            f"<b>Задача года · «{PLAIN[yt]}»</b>\n{DD.YARC[yt][1]}\n<i>Важно:</i> {DD.YARC[yt][2]}\n\n"
            f"<b>Луна и Солнце на этот год жизни:</b> {kind(df).replace('месяц', 'год')}. {cap(ms_advice(df))}.\n\n"
            f"<b>Ваша энергия</b>\n{energy_rec(e0, e1)}\n\nПусть этот год будет щедрым к вам 💛")


def week_text(du, mon):
    lines = []
    for i in range(7):
        d = mon + timedelta(days=i)
        if d.day in ZERO:
            lines.append(f"<b>{WDs[i]} {d.day}</b> · 🔴 день обнуления, ничего важного")
            continue
        n, p = day_energy(du["bd"], d)
        lines.append(f"<b>{WDs[i]} {d.day}</b> «{PLAIN[n]}»: {low(dict(CATS)[p])}" + (" 🖋" if is_good(d) else ""))
    end = mon + timedelta(days=6)
    rng = f"{mon.day}–{end.day} {MNg[end.month]}" if mon.month == end.month else f"{mon.day} {MNg[mon.month]} – {end.day} {MNg[end.month]}"
    return (f"📆 <b>Ваша неделя {rng}</b>\nДля чего подходит каждый день:\n\n" + "\n".join(lines) +
            "\n\n🖋 удачный день для договоров, документов, крупных покупок, поездок и планирования операций\n\n"
            "Планируйте важное на подходящий день, тогда оно пойдёт легче.")


async def tasks_text(uid, d):
    rows = await db.day_tasks(uid, d)
    if not rows:
        return None
    return "\n".join(("✅ " if r["done"] else "▫️ ") + r["text"] for r in rows)


async def goals_text(uid, period):
    rows = await db.day_goals(uid, period)
    return "\n".join(("✅ " if r["done"] else "▫️ ") + r["text"] for r in rows) if rows else None


# ---------- оплата ----------
def offer_text():
    return ("Продолжим вместе? 🌿\n\n"
            "Выберите срок. 3 месяца, полгода и год: <b>разовая покупка</b>, без автоматических списаний, перед окончанием я напомню."
            + (" Месяц можно оплатить разово или с <b>автоматическим продлением</b>." if SUB_ON else "") + "\n\n"
            "Каждый день: энергия дня, аффирмация, благодарности, 3 дела. Каждый месяц: подробный план с датами.\n"
            "Для 3 месяцев, полугода и года можно добавить личный план в PDF для печати.")


def offer_kb(uid):
    rows = []
    for t, lab, k, kp in TERMS:
        if OPT[k]["url"] or (kp and OPT[kp]["url"]):
            rows.append([Btn(f"{lab} · {OPT[k]['price']} €", callback_data=f"den:term:{t}")])
    if OPT["den_pdf"]["url"]:
        rows.append([Btn(f"📄 Только PDF, без бота · {OPT['den_pdf']['price']} €", callback_data="den:pay:den_pdf")])
    return Kb(rows) if rows else None


def term_msg(t, uid):
    _, lab, k, kp = next(x for x in TERMS if x[0] == t)
    if not kp:
        rows = [[Btn(f"💳 Разово · {OPT[k]['price']} €", callback_data=f"den:pay:{k}")]]
        txt = f"<b>{lab}</b> · {OPT[k]['price']} €\n\n💳 <b>Разово</b>: платите один раз, без списаний. За 3 дня до конца я напомню."
        if SUB_ON:
            rows.append([Btn(f"🔄 Автоматически · {OPT['den_msub']['price']} € в месяц", callback_data="den:subinfo")])
            txt += "\n🔄 <b>Автоматически</b>: продлевается каждый месяц, за 3 дня до списания я предупрежу, отменить можно в любой момент."
        rows.append([Btn("◀️ Назад", callback_data="den:offer")])
        return (txt + "\n\nПосле оплаты вернитесь в бот, доступ откроется сразу.", Kb(rows))
    rows = []
    if OPT[k]["url"]:
        rows.append([Btn(f"Без PDF · {OPT[k]['price']} €", callback_data=f"den:pay:{k}")])
    if OPT[kp]["url"]:
        rows.append([Btn(f"С PDF · {OPT[kp]['price']} €", callback_data=f"den:pay:{kp}")])
    rows.append([Btn("◀️ Назад", callback_data="den:offer")])
    return (f"<b>{lab}</b>\n\nДобавить личный план в PDF для печати на этот срок? "
            f"{cap(PDF_PAGES[OPT[k]['months']])}: месяцы, недели, дни, аффирмации и дневник. "
            "Мы подготовим его и пришлём сюда в течение 3 рабочих дней.\n\n"
            "После оплаты вернитесь в бот, доступ откроется сразу.", Kb(rows))


SUB_INFO = ("🔄 <b>«Мой день» с автоматическим продлением</b>\n\n"
            "• {price} € в месяц\n"
            "• <b>продлевается автоматически</b> каждый месяц, пока вы его не отмените\n"
            "• за 3 дня до списания я напомню: когда и сколько спишется\n"
            "• отменить можно в любой момент: «Мой день» → «🔄 Моё продление». Оплаченный месяц остаётся до конца\n\n"
            "Нажимая «Оформить», вы соглашаетесь на ежемесячное списание.")


# ---------- Stripe: подписка на месяц ----------
async def stripe(method, path, data=None, params=None):
    import httpx
    async with httpx.AsyncClient(timeout=20) as c:
        r = await c.request(method, "https://api.stripe.com/v1/" + path, auth=(STRIPE_KEY, ""), data=data, params=params)
        r.raise_for_status()
        return r.json()


def _period_end(sub):
    pe = sub.get("current_period_end")
    if not pe:
        items = (sub.get("items") or {}).get("data") or []
        pe = items[0].get("current_period_end") if items else None
    return datetime.fromtimestamp(pe, BERLIN).date() if pe else None


async def find_sub(uid):
    """Ищет подписку человека по client_reference_id tg<ID> среди последних оплат."""
    res = await stripe("GET", "checkout/sessions", params={"limit": 100, "status": "complete"})
    for cs in res.get("data", []):
        if cs.get("client_reference_id") == f"tg{uid}" and cs.get("subscription"):
            return cs["subscription"]
    return None


async def stripe_job(ctx: ContextTypes.DEFAULT_TYPE):
    """Раз в час: продления, отмены, напоминание за 3 дня до списания."""
    if not STRIPE_KEY:
        return
    d = today()
    for du in await db.day_all_users():
        if du["lang"] != LANG:
            continue
        if du["plan_key"] != "den_msub" and not du["sub_id"]:
            continue
        uid = du["user_id"]
        try:
            sid = du["sub_id"] or await find_sub(uid)
            if not sid:
                continue
            if sid != du["sub_id"]:
                await db.day_set(uid, sub_id=sid)
            sub = await stripe("GET", f"subscriptions/{sid}")
        except Exception as e:
            log.warning("Stripe для %s: %s", uid, e)
            continue
        st, pe, canc = sub.get("status"), _period_end(sub), bool(sub.get("cancel_at_period_end"))
        if st in ("active", "trialing") and pe:
            if not du["paid_until"] or pe > du["paid_until"]:
                renewed = bool(du["paid_until"]) and du["paid_until"] < pe and du["sub_reminded"] is not None
                await db.day_set(uid, paid_until=pe, sub_cancel=canc, active=True)
                if renewed:
                    await db.ev(uid, "sub_renew", f"до {pe:%d.%m.%Y}")
                    await notify_admins(ctx, f"🔄 «Мой день»: продление {du['name']} (ID {uid}), {OPT['den_msub']['price']} €, до {pe:%d.%m.%Y}")
                    await _send(ctx, uid, f"🔄 Подписка продлена до {pe:%d.%m.%Y}. Спасибо, что вы с нами 💛")
            if canc != du["sub_cancel"]:
                await db.day_set(uid, sub_cancel=canc)
            if not canc and pe - d == timedelta(days=3) and du["sub_reminded"] != pe:
                await db.day_set(uid, sub_reminded=pe)
                await _send(ctx, uid, f"🔄 Через 3 дня, <b>{pe:%d.%m.%Y}</b>, подписка «Мой день» продлится на месяц, "
                                      f"спишется <b>{OPT['den_msub']['price']} €</b>.\n\nЕсли всё в порядке, ничего делать не нужно.",
                            Kb([[Btn("👍 Хорошо", callback_data="den:subok")], [Btn("Отменить продление", callback_data="den:subcancel")]]))
        elif st in ("canceled", "unpaid", "incomplete_expired"):
            await db.day_set(uid, sub_id=None, sub_cancel=False, plan_key="den_m")
            await notify_admins(ctx, f"❌ «Мой день»: подписка {du['name']} (ID {uid}) закончилась ({st})")
        elif st == "past_due":
            await notify_admins(ctx, f"⚠️ «Мой день»: не прошло списание у {du['name']} (ID {uid}), Stripe попробует ещё раз")


def sub_status_text(du):
    if not du["sub_id"]:
        return "🔄 Автоматическое продление ещё подключается, обычно это до часа. Загляните чуть позже."
    if du["sub_cancel"]:
        return f"🔄 Продление отменено. «Мой день» работает до {du['paid_until']:%d.%m.%Y}, дальше списаний не будет."
    return f"🔄 Подписка активна: {OPT['den_msub']['price']} € в месяц. Следующее списание {du['paid_until']:%d.%m.%Y}."


INTRO = (
    "🌿 <b>Мой день</b>\n\n"
    "Каждый день я помогаю жить в своём ритме, всего несколько минут:\n"
    "• <b>утром</b> энергия вашего дня по дате рождения и аффирмация;\n"
    "• <b>3 благодарности</b> утром или вечером, как удобно;\n"
    "• <b>вечером</b> отметить, что получилось, и запланировать до 3 дел на завтра с учётом энергии дня.\n\n"
    "Сразу после регистрации покажу ваш год по четырём методам: личный год, задача года, Луна и Солнце, энергия.\n\n"
    f"<b>Первые {TRIAL_DAYS} дней в подарок.</b> Потом можно продолжить на месяц, 3 месяца, полгода или год.\n\n"
    "Для расчётов я сохраню ваше имя, дату рождения, выбранное время, ваши дела, цели и заметки. Удалить всё можно в любой момент командой /delete_me."
)


def menu_kb(du):
    rows = [[Btn("☀️ Мой день сегодня", callback_data="den:day")],
            [Btn("📅 Мой год", callback_data="den:year"), Btn("📝 Дела на сегодня", callback_data="den:today")],
            [Btn("📋 Мои дела", callback_data="den:tasks:0"), Btn("🙏 Мои благодарности", callback_data="den:grats:0")]]
    if is_paid(du):
        rows.append([Btn("🗓 Мой месяц", callback_data="den:month"), Btn("📆 Эта неделя", callback_data="den:week")])
    rows.append([Btn("📒 Мои заметки", callback_data="den:notes"), Btn("🎯 Мои цели", callback_data="den:goalsmenu")])
    rows.append([Btn("⏰ Время сообщений", callback_data="den:time"),
                 Btn("🙏 Благодарности: " + ("утром" if du["grat"] == "am" else "вечером"), callback_data="den:grat")])
    if du["sub_id"] or du["plan_key"] == "den_msub":
        rows.append([Btn("🔄 Моё продление", callback_data="den:sub")])
    else:
        rows.append([Btn("💳 Продлить доступ", callback_data="den:offer")])
    rows.append([Btn("⏸ Поставить сообщения на паузу" if du["active"] else "▶️ Включить сообщения снова", callback_data="den:pause")])
    rows.append([Btn(LANG_BTN, callback_data=LANG_CB)])
    return Kb(rows)


MENU_BTN = Btn("🌿 Меню «Мой день»", callback_data="den:open")


async def send_menu(ctx, chat, du):
    """Меню после длинных сообщений, чтобы не листать наверх."""
    await ctx.bot.send_message(chat, "🌿 <b>Меню «Мой день»</b>", parse_mode="HTML", reply_markup=menu_kb(du))


# ---------- заметки ----------
NOTE_CATS = {
    "i": ("💡", "Мысли и идеи"),
    "t": ("📌", "Что нужно сделать"),
    "b": ("🛒", "Купить"),
    "c": ("📞", "Позвонить и написать"),
    "r": ("📚", "Посмотреть и прочитать"),
}
NOTES_INTRO = ("📒 <b>Мои заметки</b>\n\n"
               "Пришла мысль или идея, вспомнили, что нужно сделать, купить или кому-то позвонить? "
               "Запишите сюда за пару секунд, и ничего не потеряется.\n\nВыберите раздел:")


def note_name(c):
    return f"{NOTE_CATS[c][0]} {NOTE_CATS[c][1]}"


async def notes_menu(ctx, chat, uid):
    cnt = await db.notes_counts(uid)
    rows = [[Btn(note_name(c) + (f" ({cnt[c]})" if cnt.get(c) else ""), callback_data=f"den:nc:{c}")] for c in NOTE_CATS]
    rows.append([Btn("📊 Отчёт по заметкам", callback_data="den:nrep")])
    rows.append([MENU_BTN])
    await ctx.bot.send_message(chat, NOTES_INTRO, parse_mode="HTML", reply_markup=Kb(rows))


async def note_screen(ctx, chat, uid, c, edit=None):
    rows = await db.notes(uid, c)
    if not rows:
        txt = f"<b>{note_name(c)}</b>\n\nЗдесь пока пусто."
    else:
        L = [f"<b>{note_name(c)}</b>", ""]
        for i, r in enumerate(rows, 1):
            mark = "✅ " if r["done"] else ""
            L.append(f"{i}. {mark}{html.escape(r['text'])} <i>({r['created_at'].astimezone(BERLIN):%d.%m})</i>")
        L += ["", "Нажмите на заметку, чтобы отметить ✅ (сделано или уже не нужно). "
              "Отмеченные можно убрать из списка, в отчёте они останутся."]
        txt = "\n".join(L)
        if len(txt) > 4000:
            txt = txt[:3990] + "…"
    kb = [[Btn("✍️ Записать", callback_data=f"den:nw:{c}")]]
    for i, r in list(enumerate(rows, 1))[-30:]:
        kb.append([Btn(("✅ " if r["done"] else "▫️ ") + f"{i}. {r['text'][:40]}", callback_data=f"den:nt:{c}:{r['id']}")])
    if any(r["done"] for r in rows):
        kb.append([Btn("🧹 Убрать отмеченные", callback_data=f"den:nx:{c}")])
    kb.append([Btn("📒 Все заметки", callback_data="den:notes"), MENU_BTN])
    if edit:
        try:
            return await edit.edit_message_text(txt, parse_mode="HTML", reply_markup=Kb(kb))
        except Exception:
            pass
    await ctx.bot.send_message(chat, txt, parse_mode="HTML", reply_markup=Kb(kb))


def _days(n):
    return "день" if n % 10 == 1 and n % 100 != 11 else "дня" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "дней"


async def notes_report(uid):
    rows = await db.notes_all(uid)
    if not rows:
        return ("📊 <b>Отчёт по заметкам</b>\n\nЗаметок пока нет. Запишите первую мысль или дело, "
                "и здесь будет видно, как часто вы к ним возвращаетесь 🌿")
    now = datetime.now(BERLIN)
    d30 = now - timedelta(days=30)
    n, done = len(rows), sum(1 for r in rows if r["done"])
    open_ = [r for r in rows if not r["done"]]
    n30 = sum(1 for r in rows if r["created_at"] >= d30)
    done30 = sum(1 for r in rows if r["done"] and r["done_at"] and r["done_at"] >= d30)
    first = min(r["created_at"] for r in rows).astimezone(BERLIN)
    L = ["📊 <b>Отчёт по заметкам</b>", "",
         f"Всего записано <b>{n}</b> (с {first:%d.%m.%Y}), отмечено ✅ <b>{done}</b> ({_pct(done, n)}%), "
         f"ждут <b>{len(open_)}</b>.",
         f"За последние 30 дней: записано {n30}, отмечено ✅ {done30}."]
    waits = [(r["done_at"] - r["created_at"]).total_seconds() / 86400 for r in rows if r["done"] and r["done_at"]]
    if waits:
        avg = round(sum(waits) / len(waits))
        L.append("В среднем от записи до ✅: " + ("в тот же день" if avg == 0 else f"{avg} {_days(avg)}") + ".")
    v = await db.notes_views(uid, d30)
    vn = v["n"] if v else 0
    L.append(f"Открывали заметки за 30 дней: {vn} {_raz(vn)}" +
             (f", последний раз {v['last'].astimezone(BERLIN):%d.%m}." if vn else "."))
    L += ["", "<b>По разделам</b>"]
    for c in NOTE_CATS:
        rr = [r for r in rows if r["cat"] == c]
        if rr:
            dc = sum(1 for r in rr if r["done"])
            L.append(f"{note_name(c)}: записано {len(rr)}, ✅ {dc} ({_pct(dc, len(rr))}%)")
    old = sorted([r for r in open_ if (now - r["created_at"]).days >= 14], key=lambda r: r["created_at"])
    if old:
        L += ["", "<b>⏳ Давно ждут</b>"]
        for r in old[:5]:
            k = (now - r["created_at"]).days
            L.append(f"• {NOTE_CATS[r['cat']][0]} {html.escape(r['text'][:60])} · {k} {_days(k)}")
        if len(old) > 5:
            L.append(f"и ещё {len(old) - 5}")
    pct = _pct(done, n)
    if n < 3:
        tip = "Заметок пока мало для выводов. Записывайте всё, что приходит в голову, через неделю картина станет видна."
    elif pct >= 60:
        tip = "Вы не только записываете, но и возвращаетесь к заметкам и выполняете их 💪"
    elif vn < 4:
        tip = ("Вы чаще записываете, чем возвращаетесь. Попробуйте раз в неделю, например в воскресенье, "
               "открыть заметки и отметить сделанное или уже ненужное.")
    else:
        tip = "Вы заглядываете в заметки, но многое ждёт. Выберите одну заметку и перенесите её в дела на завтра."
    if len(old) >= 3:
        tip += " Несколько заметок ждут больше двух недель: решите, сделать их, перенести в дела дня или убрать."
    L += ["", f"💡 {tip}"]
    return "\n".join(L)[:4000]


# ---------- расписание ----------
def schedule(app, du):
    for k in ("m", "e"):
        for j in app.job_queue.get_jobs_by_name(f"den{k}{du['user_id']}"):
            j.schedule_removal()
    if not du["active"] or not du["bd"]:
        return
    for k, t, fn in (("m", du["morning"], morning_job), ("e", du["evening"], evening_job)):
        h, m = map(int, t.split(":"))
        app.job_queue.run_daily(fn, time=dtime(h, m, tzinfo=BERLIN), name=f"den{k}{du['user_id']}", data=du["user_id"])


async def schedule_all(app):
    rows = [r for r in await db.day_active_users() if r["lang"] == LANG]
    for du in rows:
        schedule(app, du)
    app.job_queue.run_daily(access_job, time=dtime(10, 0, tzinfo=BERLIN), name=f"den_access_{LANG}")
    if STRIPE_KEY:
        app.job_queue.run_repeating(stripe_job, interval=3600, first=120 if LANG == "ru" else 150, name=f"den_stripe_{LANG}")
    log.info("«Мой день»: запланировано %d участниц", len(rows))


async def _send(ctx, uid, text, kb=None):
    try:
        await ctx.bot.send_message(uid, text, parse_mode="HTML", reply_markup=kb, disable_web_page_preview=True)
        return True
    except Exception as e:
        log.warning("«Мой день»: не отправлено %s: %s", uid, e)
        if "blocked" in str(e).lower() or "deactivated" in str(e).lower():
            await db.day_set(uid, active=False)
        return False


def morning_text(du, d, tasks, greet=True):
    n, p = day_energy(du["bd"], d)
    aff = DD.A[n][d.toordinal() % 3]
    head = f"☀️ Доброе утро, {du['name']}! {cap(WDl[d.weekday()])}, {d.day} {MNg[d.month]}\n\n"
    if not greet:  # кнопка «Мой день сегодня» в любое время дня
        head = f"☀️ <b>Мой день</b> · {cap(WDl[d.weekday()])}, {d.day} {MNg[d.month]}\n\n"
    zero = (ZTXT + "\n\n") if d.day in ZERO else ""
    good = ("🖋 <b>Сегодня благоприятный общий день</b> для договоров, документов, крупных покупок, "
            "поездок и планирования операций.\n\n") if is_good(d) else ""
    if True:  # пробная неделя и платный доступ: одинаково подробно
        x = month_info(du["bd"], d)
        txt = (head + zero + good +
               f"🔮 <b>Задача дня · «{PLAIN[n]}»</b>\n{first_sentence(DD.YARC[n][1])}\n"
               f"<i>Осторожно:</i> {low(DD.YARC[n][2].split(';')[0])}.\n\n"
               f"🔢 <b>Личный день {p} · {DD.PD[p][0].split(':')[0]}</b>\n{DD.PD[p][1]}\n"
               f"<i>Осторожно:</i> {PDC[p]}.\n\n"
               f"🌗 <b>{cap(MN[d.month])} для вас:</b> {kind(x['df'])}. {cap(ms_advice(x['df']))}.\n\n"
               f"💛 <i>«{aff}»</i>\n\n💡 {DD.TIP[n]}")
    else:
        txt = (head + zero + good +
               f"Сегодня день <b>«{PLAIN[n]}»</b>\n{first_sentence(DD.YARC[n][1])}\n"
               f"<b>Что делать:</b> {DD.PD[p][0]}.\n\n💛 <i>«{aff}»</i>\n\n💡 {DD.TIP[n]}")
    txt += (f"\n\n📝 <b>Ваши дела на сегодня:</b>\n{tasks}" if tasks else
            "\n\n📝 Дел на сегодня пока нет. Нажмите «📝 Дела на сегодня», и я спрошу по одному.")
    return txt


async def send_period_plan(ctx, uid, du, start):
    for m in period_texts(du, start):
        await _send(ctx, uid, m)
    await db.day_set(uid, last_plan=start)
    await _send(ctx, uid, "🎯 Поставьте себе до 3 целей на этот месяц. Я буду напоминать о них по понедельникам, а в конце месяца подведём итоги.",
                goals_prompt_kb(start))


H_NAME = {"m": "на месяц", "q": "на 3 месяца", "h": "на полгода", "y": "на год"}
H_ICON = {"m": "🎯", "q": "🧭", "h": "🌗", "y": "🌟"}
H_EXPL = {
    "m": ("<b>Цели на месяц: краткосрочные.</b> Конкретные шаги, которые реально сделать за 4 недели: «провести 2 эфира», "
          "«йога 3 раза в неделю», «разобрать документы». Они связывают ваши дела на день с большими планами. Лучше 1–3 цели, чем 10."),
    "q": ("<b>Цели на 3 месяца: среднесрочные.</b> По одной цели в четырёх сферах: деньги и дело, развитие, здоровье, отношения. "
          "За 3 месяца можно получить заметный результат: новая привычка, запуск проекта, накопленная сумма. "
          "Четыре сферы держат баланс, чтобы одна область жизни не забирала все силы."),
    "h": ("<b>Цели на полгода: большой результат.</b> То, к чему ведут цели кварталов и месяцев: «запустить курс», "
          "«выйти на новый доход», «пробежать 10 км», «переехать». Полгода — достаточно, чтобы изменить что-то по-настоящему."),
    "y": ("<b>Цели на год: направление.</b> Что должно измениться в вашей жизни к концу года, какой вы хотите себя увидеть. "
          "Все остальные цели становятся ступеньками к ним. Хорошая годовая цель вдохновляет и немного пугает."),
}
GOALS_INTRO = (
    "🎯 <b>Мои цели</b>\n\n"
    "Цель превращает желание в направление. Когда цель записана, внимание само начинает замечать возможности, "
    "а дела на день перестают быть случайными.\n\n"
    "• <b>Краткосрочные</b> (месяц): конкретные шаги на ближайшие 4 недели.\n"
    "• <b>Среднесрочные</b> (3 месяца): заметный результат в четырёх сферах жизни.\n"
    "• <b>Долгосрочные</b> (полгода, год): направление и большие перемены.\n\n"
    "Хорошая цель конкретная, измеримая, ваша и со сроком. Я напоминаю о целях месяца по понедельникам "
    "и в конце каждого периода помогаю подвести итоги.\n\nВыберите, какие цели посмотреть или записать:")


def horizon_period(du, h, d=None):
    """Начало текущего периода для целей; None, если в тарифе такого горизонта нет."""
    d = d or today()
    if not is_paid(du, d) or not du["paid_from"]:
        return None
    tm = tariff_months(du)
    if h == "m":
        return period_start(du, d)
    if h == "q":
        return quarter_start(du, d)
    k = month_index_floor(du, d)
    if h == "h" and tm >= 6:
        return add_months(du["paid_from"], 6 * (k // 6))
    if h == "y" and tm >= 12:
        return add_months(du["paid_from"], 12 * (k // 12))
    return None


def month_index_floor(du, d):
    k = 0
    while add_months(du["paid_from"], k + 1) <= d:
        k += 1
    return k


def horizon_end(h, period):
    return add_months(period, {"m": 1, "q": 3, "h": 6, "y": 12}[h]) - timedelta(days=1)


async def fetch_goals(uid, h, period):
    if h == "m":
        return await db.day_goals(uid, period)
    if h == "q":
        return await db.day_qgoals(uid, period)
    return await db.day_lgoals(uid, h, period)


def goals_prompt_kb(start, h="m"):
    p = f"{h}:{start:%Y%m%d}"
    return Kb([[Btn("✍️ Записать сейчас", callback_data=f"den:gnow:{p}"),
                Btn("⏰ Напишу позже", callback_data=f"den:glat:{p}")],
               [Btn("Без целей" + (" в этом месяце" if h == "m" else ""), callback_data=f"den:gnone:{p}")]])


async def ask_horizon_goals(ctx, uid, h, period):
    """Приглашение поставить цели (полгода, год) в начале периода."""
    await _send(ctx, uid, f"{H_ICON[h]} <b>Цели {H_NAME[h]}</b> ({period:%d.%m.%Y} – {horizon_end(h, period):%d.%m.%Y})\n\n{H_EXPL[h]}\n\nЗапишем до 3 целей? Я спрошу по одной.",
                goals_prompt_kb(period, h))


GOAL_Q = {
    "m": {1: "что для вас самое важное в этом месяце?", 2: "что ещё хочется сделать в этом месяце?", 3: "что будет приятным бонусом, если получится?"},
    "h": {1: "какой главный результат вы хотите через полгода?", 2: "что ещё важно успеть за эти полгода?", 3: "о чём вы мечтаете, если всё сложится?"},
    "y": {1: "что самое важное должно измениться в вашей жизни за этот год?", 2: "какой результат вы хотите увидеть к концу года?",
          3: "что сделает этот год особенным для вас?"},
}


async def ask_goal(ctx, uid, period, i, h="m"):
    """Цели по одной (месяц, полгода, год): 1, 2, 3."""
    ud = ctx.application.user_data[uid]
    have = await fetch_goals(uid, h, period)
    if i > 3 or len(have) >= 3:
        ud.pop("den_st", None)
        if not have:
            return await _send(ctx, uid, "Хорошо 🌿 Цели можно добавить в любой момент: «🌿 Мой день» → «🎯 Мои цели».")
        await db.day_goal_skip(uid, h, period, on=False)
        tail = ("Напомню о них в понедельник, а в конце месяца подведём итоги." if h == "m"
                else f"В конце периода, {horizon_end(h, period):%d.%m.%Y}, подведём итоги.")
        return await _send(ctx, uid, f"Записала цели {H_NAME[h]} {H_ICON[h]}\n" + "\n".join(f"▫️ {r['text']}" for r in have) +
                           f"\n\n{tail} Все цели под кнопкой «🎯 Мои цели».")
    ud.update(den_st="goal1", den_goals=period.isoformat(), den_gi=i, den_gh=h)
    await _send(ctx, uid, f"{H_ICON[h]} <b>Цель {i}</b>: {GOAL_Q[h][i]}\nНапишите одну цель.",
                Kb([[Btn("Пропустить", callback_data="den:gskp"), Btn("Готово", callback_data="den:gdone")]]))


async def lgoals_kb(uid, h, period):
    rows = await db.day_lgoals(uid, h, period)
    b = [[Btn(("✅ " if r["done"] else "▫️ ") + r["text"][:40], callback_data=f"den:lgt:{h}:{period:%Y%m%d}:{r['idx']}")] for r in rows]
    b.append([Btn("Готово", callback_data=f"den:lgd:{h}:{period:%Y%m%d}")])
    return Kb(b)


async def send_lreview(ctx, uid, h, period):
    if await db.day_lgoals(uid, h, period):
        await _send(ctx, uid, f"{H_ICON[h]} <b>Итоги целей {H_NAME[h]}</b> ({period:%d.%m.%Y} – {horizon_end(h, period):%d.%m.%Y})\n\n"
                              "Отметьте цели, которые получились:", await lgoals_kb(uid, h, period))


async def goals_menu(ctx, chat, du):
    hs = [h for h in ("m", "q", "h", "y") if horizon_period(du, h)]
    if not hs:
        return await ctx.bot.send_message(chat, GOALS_INTRO.split("\n\nВыберите")[0] +
                                          "\n\nЦели на месяц и дольше появятся после пробной недели, в платной версии «Мой день».",
                                          parse_mode="HTML", reply_markup=offer_kb(du["user_id"]))
    rows = [[Btn(f"{H_ICON[h]} Цели {H_NAME[h]}", callback_data=f"den:gh:{h}")] for h in hs]
    rows.append([MENU_BTN])
    await ctx.bot.send_message(chat, GOALS_INTRO, parse_mode="HTML", reply_markup=Kb(rows))


async def horizon_screen(ctx, chat, uid, du, h):
    period = horizon_period(du, h)
    if not period:
        return await ctx.bot.send_message(chat, f"Цели {H_NAME[h]} есть в тарифах подлиннее 🌿", reply_markup=offer_kb(uid))
    end = horizon_end(h, period)
    head = f"{H_ICON[h]} <b>Цели {H_NAME[h]}</b> ({period:%d.%m.%Y} – {end:%d.%m.%Y})"
    goals = await fetch_goals(uid, h, period)
    p = f"{h}:{period:%Y%m%d}"
    if goals:
        kb = (await mgoals_kb(uid, period) if h == "m" else await qgoals_kb(uid, period) if h == "q" else await lgoals_kb(uid, h, period))
        extra = []
        if len(goals) < (4 if h == "q" else 3):
            extra.append(Btn("➕ Добавить", callback_data=f"den:gnow:{p}"))
        extra.append(Btn("✍️ Записать заново", callback_data=f"den:gredo:{p}"))
        kb = Kb(list(kb.inline_keyboard) + [extra])
        return await ctx.bot.send_message(chat, head + "\nНажмите на цель, чтобы отметить, что она получилась:", parse_mode="HTML", reply_markup=kb)
    await ctx.bot.send_message(chat, head + f"\n\n{H_EXPL[h]}\n\nЦелей пока нет. Запишем? Я спрошу по одной.",
                               parse_mode="HTML", reply_markup=goals_prompt_kb(period, h))


async def morning_job(ctx: ContextTypes.DEFAULT_TYPE):
    uid = ctx.job.data
    du = await db.day_user(uid)
    d = today()
    if not has_access(du, d):
        return
    rows = [[Btn("📝 Дела на сегодня", callback_data="den:today")] +
            ([Btn("🗓 Мой месяц", callback_data="den:month")] if is_paid(du, d) else [])]
    y = d - timedelta(days=1)
    if any(not r["done"] for r in await db.day_tasks(uid, y)):  # вчера остались неотмеченные дела
        rows.append([Btn("✅ Отметить вчерашние дела", callback_data=f"den:yday:{y:%Y%m%d}")])
    await _send(ctx, uid, morning_text(du, d, await tasks_text(uid, d)), Kb(rows))
    # новый оплаченный месяц: план периода
    ps = period_start(du, d)
    if ps == d and du["last_plan"] != d:
        k0 = month_index(du, d)
        if k0:
            await send_month_summary(ctx, uid, du, add_months(du["paid_from"], k0 - 1), d - timedelta(days=1))
        await send_period_plan(ctx, uid, du, d)
        k = month_index(du, d)
        if k and k % 3 == 0 and tariff_months(du) >= 6 and k < tariff_months(du):
            await send_quarter_summary(ctx, uid, du, add_months(du["paid_from"], k - 3), d - timedelta(days=1))
            if k == 6 and tariff_months(du) >= 12:
                await _send(ctx, uid, (await summary_text(uid, du, du["paid_from"], d - timedelta(days=1), "Итог первого полугодия", big=True))[:4000])
                await send_lreview(ctx, uid, "h", du["paid_from"])
                await ask_horizon_goals(ctx, uid, "h", d)
            await ask_qgoals(ctx, uid, d)
    if is_paid(du, d) and (d.month, d.day) == (du["bd"].month, du["bd"].day):
        await _send(ctx, uid, birthday_text(du, d))
    # «Напишу позже» про цели месяца: напоминаем один раз на следующее утро
    for gl in ctx.application.user_data[uid].pop("den_goals_later", []) or []:
        h, _, ds = gl.partition(":")
        gp = datetime.strptime(ds, "%Y%m%d").date()
        if horizon_period(du, h, d) == gp and not await fetch_goals(uid, h, gp) and not await db.day_goal_skipped(uid, h, gp):
            await _send(ctx, uid, f"{H_ICON[h]} Напоминаю про цели {H_NAME[h]}: запишем? Я спрошу по одной.", goals_prompt_kb(gp, h))
    # понедельник: итог прошлой недели по делам и обзор новой недели
    if d.weekday() == 0:
        await _send(ctx, uid, (await weekly_tasks_report(uid, d - timedelta(days=7)))[:4000],
                    Kb([[Btn("📋 Мои дела", callback_data="den:tasks:0"), Btn("🙏 Мои благодарности", callback_data="den:grats:0")]]))
        txt = week_text(du, d)
        ps = period_start(du, d)
        g = await goals_text(uid, ps) if ps else None
        if g:
            txt += f"\n\n🎯 <b>Ваши цели месяца:</b>\n{g}"
        await _send(ctx, uid, txt)
    if du["grat"] == "am":
        await ask_gratitude(ctx, uid)


async def ask_gratitude(ctx, uid, then_plan=False):
    ctx.application.user_data[uid]["den_st"] = "grat_then_plan" if then_plan else "grat"
    await _send(ctx, uid, "🙏 За что вы благодарны сегодня? Напишите 3 благодарности, можно одним сообщением.",
                Kb([[Btn("Пропустить сегодня", callback_data="den:gskip")]]))


async def final_summaries(ctx, uid, du, d):
    """Последний день оплаченного срока: итог месяца, квартала и всего срока."""
    if du["sub_id"] and not du["sub_cancel"]:
        return
    ps = period_start(du, d)
    if ps:
        await send_month_summary(ctx, uid, du, ps, d)
    tm = tariff_months(du)
    qs = quarter_start(du, d)
    if qs and tm >= 6:
        await send_quarter_summary(ctx, uid, du, qs, d)
    elif qs:
        await send_qreview(ctx, uid, qs)
    if tm >= 6:
        await send_lreview(ctx, uid, "h", add_months(du["paid_from"], 6 * ((tm - 1) // 6)))
    if tm >= 12:
        await send_lreview(ctx, uid, "y", du["paid_from"])
    if tm >= 3 and du["paid_from"]:
        await _send(ctx, uid, (await summary_text(uid, du, du["paid_from"], d, f"Итоги {SUM_TITLES.get(tm, 'срока')}", big=True))[:4000])


async def evening_job(ctx: ContextTypes.DEFAULT_TYPE):
    uid = ctx.job.data
    du = await db.day_user(uid)
    d = today()
    if not has_access(du, d):
        return
    if du["paid_until"] == d and is_paid(du, d):
        await final_summaries(ctx, uid, du, d)
    if await db.day_tasks(uid, d):
        await _send(ctx, uid, "🌙 Как прошёл день? Отметьте, что получилось:", await done_kb(uid, d))
    if du["grat"] == "pm":
        await ask_gratitude(ctx, uid, then_plan=True)
    else:
        await after_grat(ctx, uid, du)


async def after_grat(ctx, uid, du):
    """После благодарностей: в воскресенье итог недели, иначе план на завтра."""
    if today().weekday() == 6:
        return await ask_week(ctx, uid)
    await ask_plan(ctx, uid, du)


async def ask_week(ctx, uid):
    ctx.application.user_data[uid]["den_st"] = "wk_good"
    await _send(ctx, uid, "🌿 <b>Итог недели</b>, 3 коротких вопроса.\n\n<b>1. Что получилось на этой неделе?</b>",
                Kb([[Btn("Пропустить итог", callback_data="den:wkskip")]]))


async def ask_qgoals(ctx, uid, qstart):
    await _send(ctx, uid, f"🧭 <b>Начинается новый квартал</b> ({qstart:%d.%m} – {add_months(qstart, 3) - timedelta(days=1):%d.%m}).\n\n"
                          f"{H_EXPL['q']}\n\nПоставим цели? По одной фразе на сферу. Через 3 месяца подведём итоги.",
                goals_prompt_kb(qstart, "q"))


async def ask_qsphere(ctx, uid, qstart, i):
    ud = ctx.application.user_data[uid]
    if i >= len(SPHERES):
        ud.pop("den_st", None)
        g = await db.day_qgoals(uid, qstart)
        txt = "\n".join(f"{SPHERES[r['sphere']]}: {r['text']}" for r in g) or "Целей нет."
        if g:
            await db.day_goal_skip(uid, "q", qstart, on=False)
        return await _send(ctx, uid, f"Записала цели на 3 месяца 🧭\n\n{txt}\n\nОни всегда под кнопкой «🎯 Мои цели».")
    ud.update(den_st="qgoal", den_q=i, den_qs=qstart.isoformat())
    await _send(ctx, uid, f"<b>{i + 1}/4 · {SPHERES[i]}</b>\nКакая цель на этот квартал?",
                Kb([[Btn("Пропустить", callback_data="den:qskip")]]))


async def qgoals_kb(uid, qstart):
    rows = await db.day_qgoals(uid, qstart)
    b = [[Btn(("✅ " if r["done"] else "▫️ ") + f"{SPHERES[r['sphere']].split()[0]} {r['text'][:36]}",
              callback_data=f"den:qgt:{qstart:%Y%m%d}:{r['sphere']}")] for r in rows]
    b.append([Btn("Готово", callback_data=f"den:qgd:{qstart:%Y%m%d}")])
    return Kb(b)


async def send_qreview(ctx, uid, qstart):
    if not await db.day_qgoals(uid, qstart):
        return
    await _send(ctx, uid, f"🧭 <b>Итоги квартала {qstart:%d.%m} – {add_months(qstart, 3) - timedelta(days=1):%d.%m}</b>\n\n"
                          "Отметьте цели, которые получились:", await qgoals_kb(uid, qstart))


def _pct(done, n):
    return round(100 * done / n) if n else 0


def _tip(pr, pct, repeated):
    p1, p3 = pr.get(1, [0, 0]), pr.get(3, [0, 0])
    if repeated:
        return "Если дело откладывается снова и снова, разбейте его на маленький первый шаг на 10 минут или спросите себя, нужно ли оно вам на самом деле."
    if p1[0] and p1[1] / p1[0] < 0.6:
        return "Главные дела часто не доходят до конца. Попробуйте ставить одно главное дело и делать его в первой половине дня."
    if pct >= 80:
        return "Отличный результат! Вы хорошо чувствуете свои силы. Можно чуть смелее ставить главное дело."
    if p3[0] and p3[1] / p3[0] < 0.5 and p1[0] and p1[1] / p1[0] >= 0.6:
        return "Главное вы делаете, а третье дело часто остаётся. Это нормально: оно и есть «если хватит сил»."
    return "Посмотрите, в какие дни дела шли легче, и планируйте важное на похожие дни. В обзоре недели видно, для чего подходит каждый день."


def _raz(c):
    return "раза" if c % 10 in (2, 3, 4) and c % 100 not in (12, 13, 14) else "раз"


SUM_TITLES = {1: "месяца", 3: "трёх месяцев", 6: "полугода", 12: "года"}


async def summary_text(uid, du, d1, d2, title, big=False):
    """Подробный итог за период: месяц, квартал, полгода или год."""
    rows = await db.day_tasks_range(uid, d1, d2)
    grats = await db.day_grat_range(uid, d1, d2)
    L = [f"📊 <b>{title}</b>", f"{d1:%d.%m.%Y} – {d2:%d.%m.%Y}", ""]
    n, done = len(rows), sum(1 for r in rows if r["done"])
    pct = _pct(done, n)
    if not rows:
        L.append("Дел за этот период не записано.")
    else:
        L.append(f"📋 Запланировано <b>{n}</b>, сделано <b>{done}</b> ({pct}%)")
        pr = {}
        for r in rows:
            p = r["prio"] or r["idx"]
            a_ = pr.setdefault(p, [0, 0]); a_[0] += 1; a_[1] += r["done"]
        names = {1: "Главные дела", 2: "Дела в течение дня", 3: "«Если хватит сил»"}
        L += ["", "<b>По важности</b>"] + [f"{PRIO[p]} {names[p]}: {pr[p][1]} из {pr[p][0]} ({_pct(pr[p][1], pr[p][0])}%)"
                                            for p in sorted(pr) if p in names]
        # по неделям (месяц) или по месяцам (дольше)
        parts = []
        if not big:
            w = d1 - timedelta(days=d1.weekday())
            while w <= d2:
                a_, b_ = max(w, d1), min(w + timedelta(days=6), d2)
                rr = [r for r in rows if a_ <= r["day"] <= b_]
                if rr:
                    parts.append((f"{a_:%d.%m}–{b_:%d.%m}", sum(1 for r in rr if r["done"]), len(rr)))
                w += timedelta(days=7)
            label = "По неделям"
        else:
            for a_, b_ in segments(d1, d2):
                rr = [r for r in rows if a_ <= r["day"] <= b_]
                g = sum(1 for x in grats if a_ <= x["day"] <= b_)
                parts.append((f"{cap(MN[a_.month])[:3]} {a_.year % 100:02d}", sum(1 for r in rr if r["done"]), len(rr), g))
            label = "По месяцам"
        if parts:
            L += ["", f"<b>{label}</b>"]
            for p in parts:
                line = f"{p[0]}: {p[1]} из {p[2]}" + (f" ({_pct(p[1], p[2])}%)" if p[2] else "")
                if big:
                    line += f" · 🙏 {p[3]}"
                L.append(line)
            withn = [p for p in parts if p[2]]
            if len(withn) > 1:
                best = max(withn, key=lambda p: (p[1] / p[2], p[2]))
                worst = min(withn, key=lambda p: (p[1] / p[2], -p[2]))
                L.append(f"Лучше всего: {best[0]} ({_pct(best[1], best[2])}%)")
                if worst != best:
                    L.append(f"Труднее всего: {worst[0]} ({_pct(worst[1], worst[2])}%)")
            if big and len(withn) >= 4:
                h = len(withn) // 2
                p1 = _pct(sum(p[1] for p in withn[:h]), sum(p[2] for p in withn[:h]))
                p2 = _pct(sum(p[1] for p in withn[h:]), sum(p[2] for p in withn[h:]))
                L.append(f"Первая половина {p1}%, вторая {p2}%: " + ("вы набираете ритм ↑" if p2 > p1 else "к концу стало труднее ↓" if p2 < p1 else "ровно"))
        # сравнение с предыдущим таким же периодом
        if not big:
            prev = await db.day_tasks_range(uid, d1 - (d2 - d1) - timedelta(days=1), d1 - timedelta(days=1))
            if prev:
                pp = _pct(sum(1 for r in prev if r["done"]), len(prev))
                L.append(f"Прошлый месяц: {pp}%, сейчас {pct}% (" + ("↑ лучше" if pct > pp else "↓ меньше" if pct < pp else "так же") + ")")
        cnt = {}
        for r in rows:
            if not r["done"]:
                k = r["text"].strip().lower()
                cnt[k] = (cnt.get(k, (0, r["text"]))[0] + 1, r["text"])
        repeated = sorted([v for v in cnt.values() if v[0] >= 3], reverse=True)[:5]
        if repeated:
            L += ["", "<b>🔁 Чаще всего откладывалось</b>"] + [f"• {t}: {c} {_raz(c)}" for c, t in repeated]
        done_c = {}
        for r in rows:
            if r["done"]:
                k = r["text"].strip().lower()
                done_c[k] = (done_c.get(k, (0, r["text"]))[0] + 1, r["text"])
        habits = sorted([v for v in done_c.values() if v[0] >= 4], reverse=True)[:5]
        if habits:
            L += ["", "<b>💪 Ваши устойчивые дела</b>"] + [f"• {t}: сделано {c} {_raz(c)}" for c, t in habits]
        L += ["", f"💡 {_tip(pr, pct, repeated)}"]
    if grats:
        L.append(f"🙏 Благодарностей за период: {len(grats)}")
    nts = [r for r in await db.notes_all(uid) if d1 <= r["created_at"].astimezone(BERLIN).date() <= d2]
    if nts:
        L.append(f"📒 Заметок записано: {len(nts)}, отмечено ✅ {sum(1 for r in nts if r['done'])}")
    if big:
        qg = await db.day_qgoals_range(uid, d1, d2)
        if qg:
            L += ["", "<b>🧭 Цели кварталов</b>"] + [f"{'✅' if r['done'] else '▫️'} {r['qstart']:%d.%m} · {SPHERES[r['sphere']].split()[0]} {r['text']}" for r in qg]
            L.append(f"Достигнуто {sum(1 for r in qg if r['done'])} из {len(qg)}")
        L += ["", "Подумайте, что из этого периода вы хотите взять с собой дальше, а что оставить позади 💛"]
    return "\n".join(L)


async def mgoals_kb(uid, period):
    rows = await db.day_goals(uid, period)
    if not rows:
        return None
    b = [[Btn(("✅ " if r["done"] else "▫️ ") + r["text"][:40], callback_data=f"den:mgt:{period:%Y%m%d}:{r['idx']}")] for r in rows]
    b.append([Btn("Готово", callback_data=f"den:mgd:{period:%Y%m%d}")])
    return Kb(b)


async def send_month_summary(ctx, uid, du, ps, pe):
    await _send(ctx, uid, (await summary_text(uid, du, ps, pe, "Итог месяца"))[:4000])
    kb = await mgoals_kb(uid, ps)
    if kb:
        await _send(ctx, uid, "🎯 Отметьте цели месяца, которые получились:", kb)


async def send_quarter_summary(ctx, uid, du, qs, qe):
    await _send(ctx, uid, (await summary_text(uid, du, qs, qe, "Итог квартала", big=True))[:4000])
    await send_qreview(ctx, uid, qs)


TASK_Q = {1: "1️⃣ Какое дело нужно сделать <b>в первую очередь</b>?",
          2: "2️⃣ Какое дело нужно сделать <b>в течение дня</b>?",
          3: "3️⃣ Какое дело можно сделать, <b>если хватит сил</b>?"}


async def ask_task(ctx, uid, d, q):
    """Задаёт вопрос q (1–3) про дела на день d. Пропускает уже записанные."""
    ud = ctx.application.user_data[uid]
    have = await db.day_tasks(uid, d)
    if q > 3 or len(have) >= 3:
        ud.pop("den_st", None)
        return await task_summary(ctx, uid, d)
    ud.update(den_st="task", den_td=d.isoformat(), den_q=q)
    when = "сегодня" if d == today() else "завтра"
    await _send(ctx, uid, TASK_Q[q] + f"\nНапишите одно дело на {when}.",
                Kb([[Btn("Пропустить", callback_data="den:tskip"), Btn("Готово", callback_data="den:tdone")]]))


async def task_summary(ctx, uid, d):
    t = await tasks_text(uid, d)
    when = "сегодня" if d == today() else "завтра"
    if not t:
        return await _send(ctx, uid, f"Хорошо 🌿 Дел на {when} нет. Записать можно в любой момент: «🌿 Мой день» → «📝 Дела на сегодня»"
                                     + (" → «🗓 Записать дела на завтра»." if when == "завтра" else "."))
    await _send(ctx, uid, f"Записала на {when}:\n{t}\n\n" + ("Вечером отметим, что получилось 🌿" if when == "сегодня" else "Утром напомню 🌿"))


async def ask_plan(ctx, uid, du):
    d = today() + timedelta(days=1)
    if not has_access(du, d):
        ctx.application.user_data[uid].pop("den_st", None)
        return await _send(ctx, uid, "Завтра заканчивается ваш доступ. Если хотите продолжить, нажмите «Продлить доступ» в «Мой день» 🌿")
    ctx.application.user_data[uid].pop("den_st", None)
    await _send(ctx, uid, f"🗓 {tomorrow_hint(du['bd'], d)}\n\nЗапишем до 3 дел на завтра?",
                Kb([[Btn("✍️ Записать", callback_data="den:plan"), Btn("Без планов на завтра", callback_data="den:noplan")]]))


PRIO = {1: "1️⃣", 2: "2️⃣", 3: "3️⃣"}


def day_name(d):
    t = today()
    if d == t + timedelta(days=1):
        return "Завтра"
    if d == t:
        return "Сегодня"
    if d == t - timedelta(days=1):
        return "Вчера"
    return WDs[d.weekday()]


def task_line(r):
    p = r["prio"] if "prio" in r.keys() and r["prio"] else r["idx"]
    return ("✅ " if r["done"] else "▫️ ") + PRIO.get(p, "") + " " + r["text"]


async def tasks_week_text(uid, off=0):
    """Дела по 7 дней, от новых к старым; off — сдвиг назад в днях. Внизу итог за всё время."""
    t0 = today() - timedelta(days=off)
    d_hi = t0 + timedelta(days=1) if off == 0 else t0
    d_lo = t0 - timedelta(days=6)
    rows = await db.day_tasks_range(uid, d_lo, d_hi)
    by = {}
    for r in rows:
        by.setdefault(r["day"], []).append(r)
    blocks = [f"<b>{day_name(d)}, {d.day} {MNg[d.month]}</b>\n" + "\n".join(task_line(r) for r in by[d])
              for d in sorted(by, reverse=True)]
    past = [r for r in rows if r["day"] <= today()]
    head = f"📋 <b>Мои дела с {d_lo.day} {MNg[d_lo.month]} по {d_hi.day} {MNg[d_hi.month]}</b>"
    body = "\n\n".join(blocks) if blocks else "За эти дни дел не было."
    if past:
        body += f"\n\nЗа эти дни сделано {sum(1 for r in past if r['done'])} из {len(past)}"
    tot = await db.day_tasks_total(uid, today())
    if tot["n"]:
        body += f"\n📊 За всё время: сделано {tot['done']} из {tot['n']} ({round(100 * tot['done'] / tot['n'])}%)"
    return head + "\n\n" + body + "\n\n1️⃣ главное · 2️⃣ в течение дня · 3️⃣ если хватит сил"


async def grats_week_text(uid, off=0):
    t0 = today() - timedelta(days=off)
    d_lo = t0 - timedelta(days=6)
    rows = await db.day_grat_range(uid, d_lo, t0)
    by = {}
    for r in rows:
        by.setdefault(r["day"], []).append(r["text"])
    head = f"🙏 <b>Мои благодарности с {d_lo.day} {MNg[d_lo.month]} по {t0.day} {MNg[t0.month]}</b>"
    blocks = [f"<b>{day_name(d)}, {d.day} {MNg[d.month]}</b>\n" + "\n".join("• " + x for x in by[d]) for d in sorted(by, reverse=True)]
    body = "\n\n".join(blocks) if blocks else "За эти дни благодарностей не было."
    tot = await db.day_grat_total(uid)
    if tot:
        body += f"\n\n💛 Всего благодарностей: {tot}"
    return head + "\n\n" + body


async def history_nav(kind, uid, off):
    first = await (db.day_tasks_first(uid) if kind == "tasks" else db.day_grat_first(uid))
    nav = []
    if first and first < today() - timedelta(days=off + 6):
        nav.append(Btn("◀️ Раньше", callback_data=f"den:{kind}:{off + 7}"))
    if off > 0:
        nav.append(Btn("Позже ▶️", callback_data=f"den:{kind}:{max(off - 7, 0)}"))
    return Kb([nav, [MENU_BTN]] if nav else [[MENU_BTN]])


async def weekly_tasks_report(uid, mon):
    """Подробный итог недели по делам (понедельник–воскресенье, начиная с mon)."""
    sun = mon + timedelta(days=6)
    rows = await db.day_tasks_range(uid, mon, sun)
    rng = f"{mon.day} {MNg[mon.month]} – {sun.day} {MNg[sun.month]}"
    if not rows:
        return (f"📊 <b>Итог недели по делам · {rng}</b>\n\nНа прошлой неделе дел не было записано. "
                "Попробуйте начать с одного главного дела в день: так легче увидеть свой ритм 🌿")
    n, done = len(rows), sum(1 for r in rows if r["done"])
    pct = round(100 * done / n)
    L = [f"📊 <b>Итог недели по делам · {rng}</b>", "", f"Запланировано <b>{n}</b>, сделано <b>{done}</b> ({pct}%)."]
    # по важности
    pr = {}
    for r in rows:
        p = r["prio"] or r["idx"]
        a = pr.setdefault(p, [0, 0]); a[0] += 1; a[1] += r["done"]
    names = {1: "главные дела", 2: "дела в течение дня", 3: "«Если хватит сил»"}
    L += ["", "<b>По важности</b>"] + [f"{PRIO[p]} {cap(names[p])}: {pr[p][1]} из {pr[p][0]}" for p in sorted(pr) if p in names]
    # по дням
    days = {}
    for r in rows:
        a = days.setdefault(r["day"], [0, 0]); a[0] += 1; a[1] += r["done"]
    best = max(days.items(), key=lambda x: (x[1][1] / x[1][0], x[1][0]))
    worst = min(days.items(), key=lambda x: (x[1][1] / x[1][0], -x[1][0]))
    empty = [WDs[i] for i in range(7) if mon + timedelta(days=i) not in days]
    L += ["", "<b>По дням</b>", f"Лучший день: {WDl[best[0].weekday()]} ({best[1][1]} из {best[1][0]})"]
    if worst[0] != best[0] and worst[1][1] < worst[1][0]:
        L.append(f"Труднее всего: {WDl[worst[0].weekday()]} ({worst[1][1]} из {worst[1][0]})")
    if empty:
        L.append("Дни без плана: " + ", ".join(empty))
    # сравнение с прошлой неделей
    prev = await db.day_tasks_range(uid, mon - timedelta(days=7), mon - timedelta(days=1))
    if prev:
        pp = round(100 * sum(1 for r in prev if r["done"]) / len(prev))
        arrow = "↑ лучше" if pct > pp else ("↓ меньше" if pct < pp else "так же")
        L.append(f"Неделей раньше: {pp}%, сейчас {pct}% ({arrow})")
    # что откладывается
    month = await db.day_tasks_range(uid, sun - timedelta(days=27), sun)
    cnt = {}
    for r in month:
        if not r["done"]:
            k = r["text"].strip().lower()
            cnt[k] = (cnt.get(k, (0, r["text"]))[0] + 1, r["text"])
    this_undone = {r["text"].strip().lower() for r in rows if not r["done"]}
    rep_ = [(c, t) for k, (c, t) in cnt.items() if c >= 2 and k in this_undone]
    raz = lambda c: "раза" if c % 10 in (2, 3, 4) and c % 100 not in (12, 13, 14) else "раз"
    undone = [r for r in rows if not r["done"]]
    if undone:
        L += ["", "<b>Не сделано</b>"] + [f"▫️ {r['text']} ({WDs[r['day'].weekday()]})" for r in undone]
    if rep_:
        L += ["", "<b>🔁 Откладывается не первый раз</b>"] + [f"• {t}: не сделано {c} {raz(c)} за 4 недели" for c, t in sorted(rep_, reverse=True)[:5]]
    # вывод
    p1 = pr.get(1, [0, 0]); p3 = pr.get(3, [0, 0])
    if rep_:
        tip = "Если дело откладывается снова и снова, разбейте его на маленький первый шаг на 10 минут или спросите себя, нужно ли оно вам на самом деле."
    elif p1[0] and p1[1] / p1[0] < 0.6:
        tip = "Главные дела часто не доходят до конца. Попробуйте ставить одно главное дело и делать его в первой половине дня."
    elif pct >= 80:
        tip = "Отличная неделя! Вы хорошо чувствуете свои силы. Можно чуть смелее ставить главное дело."
    elif p3[0] and p3[1] / p3[0] < 0.5 and p1[0] and p1[1] / p1[0] >= 0.6:
        tip = "Главное вы делаете, а третье дело часто остаётся. Это нормально: оно и есть «если хватит сил», не ругайте себя за него."
    else:
        tip = "Посмотрите, в какие дни дела шли легче, и планируйте важное на похожие дни. В обзоре недели видно, для чего подходит каждый день."
    L += ["", f"💡 {tip}"]
    g = await db.day_grat_range(uid, mon, sun)
    if g:
        L.append(f"🙏 Благодарностей за неделю: {len(g)}")
    L += ["", "<b>Все дела недели</b>"]
    by = {}
    for r in rows:
        by.setdefault(r["day"], []).append(r)
    for d in sorted(by):
        L.append(f"<b>{WDs[d.weekday()]} {d.day}</b>: " + " · ".join(("✅ " if r["done"] else "▫️ ") + r["text"] for r in by[d]))
    return "\n".join(L)


async def done_kb(uid, d):
    rows = await db.day_tasks(uid, d)
    # в кнопке то, что человек видит (0/1): нажатие ставит противоположное, а не «переключает вслепую»
    btns = [[Btn(("✅ " if r["done"] else "▫️ ") + r["text"][:40], callback_data=f"den:done:{d:%Y%m%d}:{r['idx']}:{int(r['done'])}")] for r in rows]
    btns.append([Btn("Готово", callback_data=f"den:donefin:{d:%Y%m%d}")])
    return Kb(btns)


async def ask_feedback(ctx, uid):
    await _send(ctx, uid, "Пробная неделя закончилась 💛 Расскажите, пожалуйста, как она прошла: 3 коротких вопроса, "
                          "ответы помогут нам сделать «Мой день» лучше.\n\n<b>1. Что понравилось больше всего?</b>",
                Kb([[Btn(lab, callback_data=f"den:fb1:{k}")] for k, lab in LIKED]))


async def access_job(ctx: ContextTypes.DEFAULT_TYPE):
    """Раз в день: конец пробной недели, отзыв, напоминание о конце оплаченного срока."""
    d = today()
    for du in await db.day_all_users():
        if du["lang"] != LANG:
            continue
        uid = du["user_id"]
        paid = du["paid_until"]
        if paid and paid >= d - timedelta(days=1):
            if du["sub_id"] and not du["sub_cancel"]:
                continue  # подписка: напоминание присылает stripe_job
            if paid == d + timedelta(days=3):
                await _send(ctx, uid, f"⏳ Через 3 дня, {paid:%d.%m}, заканчивается ваш доступ к «Мой день».\n\n" + offer_text(), offer_kb(uid))
            elif paid == d - timedelta(days=1):
                await _send(ctx, uid, "Ваш доступ к «Мой день» закончился. Спасибо, что были с нами! 🌿\n\n" + offer_text(), offer_kb(uid))
            continue
        if not du["bd"]:
            continue
        if du["trial_until"] == d:
            await _send(ctx, uid, "Сегодня последний день пробной недели 🌿\n\n" + offer_text(), offer_kb(uid))
        elif du["trial_until"] == d - timedelta(days=1) and not paid:
            await db.ev(uid, "trial_end")
            await notify_admins(ctx, f"🌿 Пробная неделя закончилась: {du['name']} (ID {uid})")
            if not du["fb_done"]:
                await ask_feedback(ctx, uid)


# ---------- регистрация и меню ----------
async def open_day(chat_id, uid, ctx):
    du = await db.day_user(uid)
    if du and du["bd"]:
        await ctx.bot.send_message(chat_id, f"🌿 <b>Мой день</b>\n{access_text(du)}", parse_mode="HTML", reply_markup=menu_kb(du))
        return
    await ctx.bot.send_message(chat_id, INTRO, parse_mode="HTML",
                               reply_markup=Kb([[Btn("Согласна, начать пробную неделю", callback_data="den:agree")]]))


async def on_paid(chat_id, u, source, ctx):
    o = OPT[source]
    d = today()
    du = await db.day_user(u.id)
    if not du:
        await db.day_create(u.id)
        du = await db.day_user(u.id)
    if o["months"] == 0:  # только PDF
        await db.day_set(u.id, plan_pdf=True)
        await notify_admins(ctx, f"📄 «Мой день»: оплата «{o['label']}» ({o['price']} €) от {u.first_name} (ID {u.id}).\n"
                                 f"Проверьте оплату в Stripe (client_reference_id tg{u.id}). PDF на год бот соберёт сам и пришлёт вам на проверку."
                                 + ("\n🇩🇪 Язык: немецкий, PDF нужен на немецком." if LANG == "de" else "")
                                 + (f"\nИмя в боте: {du['name'] or '—'}, дата рождения: {du['bd']:%d.%m.%Y}" if du["bd"]
                                    else "\nДаты рождения в боте нет: бот сам спросит её у покупателя, потом соберёт PDF."))
        await ctx.bot.send_message(chat_id, "Спасибо! 💛 Ваш личный план «Баланс в ритме» в PDF мы подготовим "
                                            "и пришлём сюда в течение 3 рабочих дней." + ORDER_LEGAL,
                                   disable_web_page_preview=True)
        await PP.order(ctx.bot, u.id, du["name"] or u.first_name, du["bd"], LANG, 12, d, o["label"])
        if not du["bd"]:
            ctx.user_data["den_st"] = "pdf_bd"
            await ctx.bot.send_message(chat_id, "Для расчёта нужна ваша дата рождения. Напишите её, пожалуйста, "
                                                "в формате дд.мм.гггг")
        return
    # продление подряд: новый срок начинается на следующий день после старого
    cont = du["paid_until"] and du["paid_until"] >= d
    start = du["paid_until"] + timedelta(days=1) if cont else d
    until = add_months(start, o["months"]) - timedelta(days=1)
    paid_from = du["paid_from"] if (cont and du["paid_from"]) else start
    await db.day_set(u.id, paid_until=until, paid_from=paid_from, active=True, plan_key=source,
                     plan_pdf=(o["pdf"] or du["plan_pdf"]))
    await notify_admins(ctx, f"💳 «Мой день»: оплата «{o['label']}» ({o['price']} €) от {u.first_name} (ID {u.id}). "
                             f"Доступ до {until:%d.%m.%Y}.\nПроверьте оплату в Stripe (client_reference_id tg{u.id})."
                             + ("\n📄 Личный план PDF" + (" на немецком 🇩🇪" if LANG == "de" else "") + " бот соберёт сам и пришлёт вам на проверку." if o["pdf"] else "")
                             + (f"\nИмя в боте: {du['name'] or '—'}, дата рождения: {du['bd']:%d.%m.%Y}" if o["pdf"] and du["bd"] else "")
                             + ("\nДаты рождения в боте ещё нет: появится после регистрации, посмотреть: /user " + str(u.id)
                                if o["pdf"] and not du["bd"] else ""))
    txt = f"Спасибо! 💛 Тариф «{o['label']}» оплачен: доступ до {until:%d.%m.%Y}."
    if source == "den_msub":
        txt = (f"Спасибо! 💛 Подписка оформлена: {o['price']} € в месяц. Следующее списание примерно {until + timedelta(days=1):%d.%m.%Y}.\n"
               "За 3 дня до списания я напомню. Отменить можно в любой момент: «Мой день» → «🔄 Моё продление».")
    if o["pdf"]:
        txt += "\n\nВаш личный план в PDF мы подготовим и пришлём сюда в течение 3 рабочих дней."
    await ctx.bot.send_message(chat_id, txt + ORDER_LEGAL, disable_web_page_preview=True)
    if o["pdf"]:
        await PP.order(ctx.bot, u.id, du["name"] or u.first_name, du["bd"], LANG, o["months"], start, o["label"])
    du = await db.day_user(u.id)
    if not du["bd"]:
        return await open_day(chat_id, u.id, ctx)
    schedule(ctx.application, du)
    if cont:
        return await ctx.bot.send_message(chat_id, f"Новый срок начнётся {start:%d.%m.%Y}, план на него я пришлю в этот день 🌿")
    await open_period(ctx, u.id, du, start, until, o["months"])


async def open_period(ctx, uid, du, start, until, months):
    """Сообщения в начале оплаченного срока: обзор, план месяца, цели квартала."""
    if months >= 12:
        for m in year_overview_texts(du, start, until):
            await _send(ctx, uid, m)
    elif months > 1:
        await _send(ctx, uid, overview_text(du, start, until))
    await send_period_plan(ctx, uid, du, start)
    if months >= 3:
        await ask_qgoals(ctx, uid, start)
    if months >= 12:
        await ask_horizon_goals(ctx, uid, "y", start)
    elif months >= 6:
        await ask_horizon_goals(ctx, uid, "h", start)


async def grant_plan_year(chat_id, u, ctx, label):
    """Личный план (89 / 213 / 402 €) включает «Мой день» на год."""
    d = today()
    du = await db.day_user(u.id)
    if not du:
        await db.day_create(u.id)
        du = await db.day_user(u.id)
    cont = du["paid_until"] and du["paid_until"] >= d
    start = du["paid_until"] + timedelta(days=1) if cont else d
    until = add_months(start, 12) - timedelta(days=1)
    await db.day_set(u.id, paid_until=until, paid_from=(du["paid_from"] if cont and du["paid_from"] else start),
                     active=True, plan_key="plan_" + label)
    await ctx.bot.send_message(chat_id, f"🌿 В ваш тариф входит «Мой день» на год: доступ до {until:%d.%m.%Y}.\n"
                                        "Каждое утро и вечер я буду присылать энергию дня, а каждый месяц подробный план.")
    du = await db.day_user(u.id)
    if not du["bd"]:
        return await open_day(chat_id, u.id, ctx)
    schedule(ctx.application, du)
    if cont:
        return
    await open_period(ctx, u.id, du, start, until, 12)


KEEP_BTN = Btn("↩️ Оставить как есть", callback_data="den:open")


def time_kb(prefix, times, back=False):
    rows = [[Btn(t, callback_data=f"den:{prefix}:{t}") for t in times[i:i + 3]] for i in range(0, len(times), 3)]
    if back:
        rows.append([KEEP_BTN])
    return Kb(rows)


async def on_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    parts = q.data.split(":")
    act = parts[1]
    chat = q.message.chat_id
    du = await db.day_user(uid)

    if act == "open":
        ctx.user_data.pop("den_edit", None)
        ctx.user_data.pop("den_st", None)
        return await open_day(chat, uid, ctx)
    if act == "pay":  # сначала согласие, потом ссылка Stripe
        if not pay_link(parts[2])[0]:
            return
        return await ctx.bot.send_message(chat, CONSENT, parse_mode="HTML", disable_web_page_preview=True,
                                          reply_markup=Kb([[Btn("✅ Подтверждаю, перейти к оплате", callback_data=f"den:payok:{parts[2]}")]]))
    if act == "payok":
        url, price = pay_link(parts[2])
        if not url:
            return
        await db.ev(uid, "consent", parts[2])
        return await q.edit_message_text(CONSENT + "\n\n✅ Подтверждено. Ссылка на оплату 👇", parse_mode="HTML",
                                         disable_web_page_preview=True,
                                         reply_markup=Kb([[Btn(f"💳 Оплатить · {price} €", url=pay_url(url, uid))]]))
    if act == "agree":
        if not du:
            await db.day_create(uid)
        ctx.user_data["den_st"] = "name"
        return await ctx.bot.send_message(chat, "Как к вам обращаться?")
    if act in ("mt", "et"):
        t = parts[2] + ":" + parts[3]
        if act == "mt":
            await db.day_set(uid, morning=t)
            if ctx.user_data.get("den_edit"):
                return await ctx.bot.send_message(chat, "Время вечера:", reply_markup=time_kb("et", EVENING_TIMES, back=True))
            return await ctx.bot.send_message(chat, "Во сколько присылать вечернее сообщение (отметки и план на завтра)?",
                                              reply_markup=time_kb("et", EVENING_TIMES))
        await db.day_set(uid, evening=t)
        if ctx.user_data.pop("den_edit", None):
            du = await db.day_user(uid)
            schedule(ctx.application, du)
            await ctx.bot.send_message(chat, f"Готово: утро {du['morning']}, вечер {du['evening']} ✅")
            return await send_menu(ctx, chat, du)
        return await ctx.bot.send_message(chat, "Когда писать благодарности?",
                                          reply_markup=Kb([[Btn("Утром", callback_data="den:g:am"), Btn("Вечером", callback_data="den:g:pm")]]))
    if act == "g":
        await db.day_set(uid, grat=parts[2])
        du = await db.day_user(uid)
        if not du["trial_until"] and not du["paid_until"]:
            await db.day_set(uid, trial_until=today() + timedelta(days=TRIAL_DAYS - 1), active=True)
            du = await db.day_user(uid)
            schedule(ctx.application, du)
            await notify_admins(ctx, f"🌿 «Мой день»: новая участница {du['name']} (ID {uid}), пробная неделя до {du['trial_until']:%d.%m}" + (" · 🇩🇪 немецкий" if LANG == "de" else ""))
            await ctx.bot.send_message(chat, f"Готово! 🎉 Пробная неделя до {du['trial_until']:%d.%m.%Y}.\n"
                                             f"Утром в {du['morning']} энергия дня и аффирмация, вечером в {du['evening']} отметки и план на завтра.")
            await ctx.bot.send_message(chat, year_text(du), parse_mode="HTML")
            ctx.user_data.pop("den_st", None)
            n, p = day_energy(du["bd"], today())
            pre = (ZTXT + "\n\n") if today().day in ZERO else ""
            return await ctx.bot.send_message(chat, pre + f"Сегодня день <b>«{PLAIN[n]}»</b>: {DD.PD[p][0]}.\n\nХотите записать до 3 дел на сегодня? Я спрошу по одному.",
                                              parse_mode="HTML", reply_markup=Kb([[Btn("✍️ Записать сейчас", callback_data="den:now"),
                                                                                   Btn("⏰ Напишу позже", callback_data="den:later")]]))
        if du["paid_until"] and du["bd"] and not du["last_plan"] and is_paid(du):
            # оплатили до регистрации: после регистрации сразу план
            schedule(ctx.application, du)
            return await open_period(ctx, uid, du, du["paid_from"] or today(), du["paid_until"], tariff_months(du))
        schedule(ctx.application, du)
        await ctx.bot.send_message(chat, "Благодарности теперь " + ("утром" if parts[2] == "am" else "вечером") + " ✅")
        return await send_menu(ctx, chat, du)

    # отзыв (работает и без доступа)
    if act == "fb1":
        lab = dict(LIKED).get(parts[2], parts[2])
        await db.day_fb_set(uid, liked=lab)
        ctx.user_data["den_st"] = "fb2"
        await q.edit_message_text(f"<b>1. Что понравилось больше всего?</b>\n{lab}", parse_mode="HTML")
        return await ctx.bot.send_message(chat, "<b>2. Что было неудобно или лишним?</b> Напишите одной фразой.", parse_mode="HTML",
                                          reply_markup=Kb([[Btn("Всё удобно", callback_data="den:fb2ok")]]))
    if act == "fb2ok":
        ctx.user_data.pop("den_st", None)
        await db.day_fb_set(uid, inconvenient="всё удобно")
        await q.edit_message_text("<b>2. Что было неудобно или лишним?</b>\nВсё удобно", parse_mode="HTML")
        return await ask_fb3(ctx, chat)
    if act == "fb3":
        return await finish_fb(ctx, q, uid, parts[2])

    if act == "subinfo":
        return await ctx.bot.send_message(chat, SUB_INFO.format(price=OPT["den_msub"]["price"]), parse_mode="HTML",
                                          reply_markup=Kb([[Btn(f"Оформить · {OPT['den_msub']['price']} € в месяц", callback_data="den:pay:den_msub")],
                                                           [Btn("◀️ Назад", callback_data="den:term:m")]]))
    if act in ("sub", "subok", "subcancel", "subyes", "subresume") and du:
        if act == "subok":
            return await q.edit_message_reply_markup(None)
        if act == "sub":
            kb = None
            if du["sub_id"]:
                kb = Kb([[Btn("Возобновить продление", callback_data="den:subresume")]] if du["sub_cancel"]
                        else [[Btn("Отменить продление", callback_data="den:subcancel")]])
            return await ctx.bot.send_message(chat, sub_status_text(du), reply_markup=kb)
        if act == "subcancel":
            return await ctx.bot.send_message(chat, f"Точно отменить продление? «Мой день» останется до {du['paid_until']:%d.%m.%Y}, дальше списаний не будет.",
                                              reply_markup=Kb([[Btn("Да, отменить", callback_data="den:subyes"), Btn("Нет, оставить", callback_data="den:subok")]]))
        if not du["sub_id"]:
            return await ctx.bot.send_message(chat, sub_status_text(du))
        flag = "true" if act == "subyes" else "false"
        try:
            await stripe("POST", f"subscriptions/{du['sub_id']}", data={"cancel_at_period_end": flag})
        except Exception as e:
            log.warning("Stripe отмена %s: %s", uid, e)
            await notify_admins(ctx, f"⚠️ Не получилось изменить подписку {du['name']} (ID {uid}) в Stripe, проверьте вручную")
            return await ctx.bot.send_message(chat, "Не получилось связаться с оплатой. Мы уже получили сигнал и всё сделаем вручную 💛")
        await db.day_set(uid, sub_cancel=(act == "subyes"))
        if act == "subyes":
            await notify_admins(ctx, f"❌ «Мой день»: {du['name']} (ID {uid}) отменила продление, доступ до {du['paid_until']:%d.%m.%Y}")
            return await q.edit_message_text(f"Продление отменено ✅ Списаний больше не будет. «Мой день» работает до {du['paid_until']:%d.%m.%Y}. Вернуться можно в любой момент 🌿")
        await db.ev(uid, "sub_resume")
        await notify_admins(ctx, f"🔄 «Мой день»: {du['name']} (ID {uid}) возобновила продление")
        return await q.edit_message_text("Продление снова включено ✅")
    if not du or not du["bd"]:
        return await open_day(chat, uid, ctx)
    if act == "day":
        if not has_term(du):
            return await ctx.bot.send_message(chat, access_text(du) + "\n\n" + offer_text(), parse_mode="HTML", reply_markup=offer_kb(uid))
        await ctx.bot.send_message(chat, morning_text(du, today(), await tasks_text(uid, today()), greet=False), parse_mode="HTML")
        return await send_menu(ctx, chat, du)
    if act == "year":
        if is_paid(du) and tariff_months(du) >= 12 and du["paid_from"]:
            for m in year_overview_texts(du, du["paid_from"], du["paid_until"]):
                await ctx.bot.send_message(chat, m, parse_mode="HTML")
            return await send_menu(ctx, chat, du)
        await ctx.bot.send_message(chat, year_text(du), parse_mode="HTML")
        return await send_menu(ctx, chat, du)
    if act == "quarter":
        return await horizon_screen(ctx, chat, uid, du, "q")
    if act == "quarter_old":
        qs = quarter_start(du)
        if not qs:
            return await ctx.bot.send_message(chat, "Кварталы есть в тарифах «Полгода» и «Год» 🌿")
        g = await db.day_qgoals(uid, qs)
        if not g:
            return await ctx.bot.send_message(chat, f"🧭 Квартал {qs:%d.%m} – {add_months(qs, 3) - timedelta(days=1):%d.%m}: целей пока нет.",
                                              reply_markup=Kb([[Btn("✍️ Поставить цели", callback_data=f"den:qgo:{qs:%Y%m%d}")]]))
        return await ctx.bot.send_message(chat, f"🧭 <b>Квартал {qs:%d.%m} – {add_months(qs, 3) - timedelta(days=1):%d.%m}</b>\n"
                                                "Нажмите на цель, чтобы отметить:", parse_mode="HTML", reply_markup=await qgoals_kb(uid, qs))
    if act == "qgo":
        await q.edit_message_reply_markup(None)
        await db.day_goal_skip(uid, "q", datetime.strptime(parts[2], "%Y%m%d").date(), on=False)
        return await ask_qsphere(ctx, uid, datetime.strptime(parts[2], "%Y%m%d").date(), 0)
    if act == "qlater":
        await q.edit_message_reply_markup(None)
        return await ctx.bot.send_message(chat, "Хорошо 🌿 Поставить цели можно в любой момент: «🌿 Мой день» → «🧭 Мой квартал».")
    if act == "qskip":
        await q.edit_message_reply_markup(None)
        return await ask_qsphere(ctx, uid, date.fromisoformat(ctx.user_data.get("den_qs")), int(ctx.user_data.get("den_q", 0)) + 1)
    if act == "mgt":
        p = datetime.strptime(parts[2], "%Y%m%d").date()
        await db.day_goal_toggle(uid, p, int(parts[3]))
        return await q.edit_message_reply_markup(await mgoals_kb(uid, p))
    if act == "mgd":
        p = datetime.strptime(parts[2], "%Y%m%d").date()
        g = await db.day_goals(uid, p)
        await q.edit_message_reply_markup(None)
        return await ctx.bot.send_message(chat, f"Целей месяца достигнуто: {sum(1 for r in g if r['done'])} из {len(g)} 🌿")
    if act == "qgt":
        qs = datetime.strptime(parts[2], "%Y%m%d").date()
        await db.day_qgoal_toggle(uid, qs, int(parts[3]))
        return await q.edit_message_reply_markup(await qgoals_kb(uid, qs))
    if act == "qgd":
        qs = datetime.strptime(parts[2], "%Y%m%d").date()
        g = await db.day_qgoals(uid, qs)
        await q.edit_message_reply_markup(None)
        return await ctx.bot.send_message(chat, f"Целей квартала достигнуто: {sum(1 for r in g if r['done'])} из {len(g)} 🌿")
    if act == "offer":
        kb = offer_kb(uid)
        return await ctx.bot.send_message(chat, offer_text() if kb else "Оплата скоро будет доступна 🌿", parse_mode="HTML", reply_markup=kb)
    if act == "term":
        txt, kb = term_msg(parts[2], uid)
        return await ctx.bot.send_message(chat, txt, parse_mode="HTML", reply_markup=kb)
    if act in ("goals", "glater", "nogoals"):  # кнопки из старых сообщений
        ps = datetime.strptime(parts[2], "%Y%m%d").date() if len(parts) > 2 else (period_start(du) or today())
        act, parts = {"goals": "gnow", "glater": "glat", "nogoals": "gnone"}[act], ["den", "", "m", f"{ps:%Y%m%d}"]
        parts[1] = act
    if act in ("gnow", "glat", "gnone", "gredo"):
        h, p = parts[2], datetime.strptime(parts[3], "%Y%m%d").date()
        try:
            await q.edit_message_reply_markup(None)
        except Exception:
            pass
        if act == "gredo":
            await db.day_goals_clear(uid, h, p)
            act = "gnow"
        if act == "gnow":
            await db.day_goal_skip(uid, h, p, on=False)
            if h == "q":
                return await ask_qsphere(ctx, uid, p, 0)
            have = await fetch_goals(uid, h, p)
            return await ask_goal(ctx, uid, p, len(have) + 1, h)
        if act == "glat":
            ctx.user_data.pop("den_st", None)
            ctx.user_data.setdefault("den_goals_later", []).append(f"{h}:{p:%Y%m%d}")
            return await ctx.bot.send_message(chat, f"Хорошо 🌿 Завтра утром я напомню о целях {H_NAME[h]}. "
                                                    "А записать их можно в любой момент: «🌿 Мой день» → «🎯 Мои цели».")
        await db.day_goal_skip(uid, h, p, on=True)
        ctx.user_data.pop("den_st", None)
        return await ctx.bot.send_message(chat, f"Хорошо 🌿 Этот период без целей {H_NAME[h]}.\n\n"
                                                f"Если передумаете, записать цели можно в любой момент: «🌿 Мой день» → «🎯 Мои цели» → "
                                                f"«{H_ICON[h]} Цели {H_NAME[h]}» → «✍️ Записать сейчас».")
    if act in ("gskp", "gdone"):
        await q.edit_message_reply_markup(None)
        p = date.fromisoformat(ctx.user_data.get("den_goals") or today().isoformat())
        h = ctx.user_data.get("den_gh", "m")
        return await ask_goal(ctx, uid, p, 4 if act == "gdone" else int(ctx.user_data.get("den_gi", 1)) + 1, h)
    if act == "goalsmenu":
        return await goals_menu(ctx, chat, du)
    if act == "gh":
        return await horizon_screen(ctx, chat, uid, du, parts[2])
    if act == "lgt":
        h, p = parts[2], datetime.strptime(parts[3], "%Y%m%d").date()
        await db.day_lgoal_toggle(uid, h, p, int(parts[4]))
        return await q.edit_message_reply_markup(await lgoals_kb(uid, h, p))
    if act == "lgd":
        h, p = parts[2], datetime.strptime(parts[3], "%Y%m%d").date()
        g = await db.day_lgoals(uid, h, p)
        await q.edit_message_reply_markup(None)
        return await ctx.bot.send_message(chat, f"Целей {H_NAME[h]} достигнуто: {sum(1 for r in g if r['done'])} из {len(g)} 🌿")
    if act == "wkskip":
        await q.edit_message_text("Хорошо, итог в другой раз 🌿")
        return await ask_plan(ctx, uid, du)
    if act == "wken":
        wk = today() - timedelta(days=today().weekday())
        await db.day_week_set(uid, wk, energy=parts[2])
        await q.edit_message_text(f"<b>3. Как была энергия недели?</b>\n{parts[2]}", parse_mode="HTML")
        n, done, g = await db.day_week_stats(uid, wk, wk + timedelta(days=6))
        await ctx.bot.send_message(chat, f"Записала 💛 Сделано дел за неделю: {done} из {n}. Благодарностей: {g}.\n"
                                         "Завтра утром пришлю обзор новой недели.")
        return await ask_plan(ctx, uid, du)
    if act == "notes":
        ctx.user_data.pop("den_st", None)
        await db.ev(uid, "den_notes_view")
        return await notes_menu(ctx, chat, uid)
    if act == "nrep":
        return await ctx.bot.send_message(chat, await notes_report(uid), parse_mode="HTML",
                                          reply_markup=Kb([[Btn("📒 Все заметки", callback_data="den:notes"), MENU_BTN]]))
    if act == "nc":
        await db.ev(uid, "den_notes_view", parts[2])
        return await note_screen(ctx, chat, uid, parts[2])
    if act == "nt":
        await db.note_toggle(uid, int(parts[3]))
        return await note_screen(ctx, chat, uid, parts[2], edit=q)
    if act == "nx":
        await db.notes_clear_done(uid, parts[2])
        return await note_screen(ctx, chat, uid, parts[2], edit=q)
    if not has_term(du):
        return await ctx.bot.send_message(chat, "Доступ закончился.\n\n" + offer_text(), parse_mode="HTML", reply_markup=offer_kb(uid))
    if act == "month":
        ps = period_start(du)
        if not ps:
            return await ctx.bot.send_message(chat, "План месяца есть в оплаченном доступе 🌿", reply_markup=offer_kb(uid))
        months = paid_months(du)
        if len(months) > 1:  # несколько оплаченных месяцев: выбрать, какой открыть
            btns = [Btn(("👉 " if s == ps else "") + month_label(s), callback_data=f"den:mon:{s:%Y%m%d}") for s in months]
            return await ctx.bot.send_message(chat, "🗓 <b>Ваши оплаченные месяцы</b>\nВыберите месяц, чтобы прочитать его описание. "
                                                    "👉 текущий месяц.", parse_mode="HTML",
                                              reply_markup=Kb([btns[i:i + 2] for i in range(0, len(btns), 2)] + [[MENU_BTN]]))
        for m in period_texts(du, ps):
            await ctx.bot.send_message(chat, m, parse_mode="HTML")
        g = await goals_text(uid, ps)
        if g:
            await ctx.bot.send_message(chat, f"🎯 <b>Ваши цели месяца:</b>\n{g}", parse_mode="HTML")
            return await send_menu(ctx, chat, du)
        return await horizon_screen(ctx, chat, uid, du, "m")
    if act == "mon":  # описание выбранного оплаченного месяца
        s = datetime.strptime(parts[2], "%Y%m%d").date()
        if not du or s not in paid_months(du):
            return await ctx.bot.send_message(chat, "Этот месяц не входит в оплаченный срок 🌿")
        for m in period_texts(du, s):
            await ctx.bot.send_message(chat, m, parse_mode="HTML")
        if s == period_start(du):
            g = await goals_text(uid, s)
            if g:
                await ctx.bot.send_message(chat, f"🎯 <b>Ваши цели месяца:</b>\n{g}", parse_mode="HTML")
        return await ctx.bot.send_message(chat, "Посмотреть другой месяц или вернуться в меню:",
                                          reply_markup=Kb([[Btn("🗓 Другой месяц", callback_data="den:month")], [MENU_BTN]]))
    if act == "week":
        mon = today() - timedelta(days=today().weekday())
        await ctx.bot.send_message(chat, week_text(du, mon), parse_mode="HTML")
        return await send_menu(ctx, chat, du)
    if act in ("tasks", "grats"):
        off = int(parts[2]) if len(parts) > 2 else 0
        txt = await (tasks_week_text(uid, off) if act == "tasks" else grats_week_text(uid, off))
        return await ctx.bot.send_message(chat, txt[:4000], parse_mode="HTML", reply_markup=await history_nav(act, uid, off))
    if act == "today":
        ctx.user_data.pop("den_st", None)
        rows = await db.day_tasks(uid, today())
        if rows:
            await ctx.bot.send_message(chat, "📝 Дела на сегодня. Нажмите на дело, чтобы отметить:", reply_markup=await done_kb(uid, today()))
        kb = []
        if len(rows) < 3:
            kb.append([Btn("✍️ Записать сейчас", callback_data="den:now"), Btn("⏰ Напишу позже", callback_data="den:later")])
        tm = today() + timedelta(days=1)
        if du and has_access(du, tm) and len(await db.day_tasks(uid, tm)) < 3:  # дела на завтра можно записать в любой момент
            kb.append([Btn("🗓 Записать дела на завтра", callback_data="den:plan")])
        if not kb:
            return
        txt = ("Записать дела на сегодня? Я спрошу по одному." if not rows else "Можно добавить ещё дело.") if len(rows) < 3 \
            else "Дела на завтра можно записать здесь 👇"
        return await ctx.bot.send_message(chat, txt, reply_markup=Kb(kb))
    if act == "done":
        d = datetime.strptime(parts[2], "%Y%m%d").date()
        if len(parts) > 4:  # новая кнопка: ставим противоположное тому, что было видно
            await db.day_set_done(uid, d, int(parts[3]), parts[4] == "0")
        else:  # старые сообщения
            await db.day_toggle(uid, d, int(parts[3]))
        try:
            return await q.edit_message_reply_markup(await done_kb(uid, d))
        except Exception:  # отметка не изменилась (уже стояла)
            return await q.answer()
    if act == "yday":
        y = datetime.strptime(parts[2], "%Y%m%d").date()
        return await ctx.bot.send_message(chat, f"🗓 Дела за {y:%d.%m}. Отметьте, что получилось:",
                                          reply_markup=await done_kb(uid, y))
    if act == "donefin":
        d = datetime.strptime(parts[2], "%Y%m%d").date() if len(parts) > 2 else today()
        rows = await db.day_tasks(uid, d)
        n = sum(1 for r in rows if r["done"])
        when = "" if d == today() else (f"Вчера, {d:%d.%m}: " if d == today() - timedelta(days=1) else f"{d:%d.%m}: ")
        return await q.edit_message_text(when + f"Сделано {n} из {len(rows)}. " + ("Отлично! 🌟" if n == len(rows) else "Хорошо, что вы честно отметили 💛 Остальное можно перенести на завтра."))
    if act == "gskip":
        st = ctx.user_data.pop("den_st", None)
        await q.edit_message_text("Хорошо, в другой раз 🌿")
        if st == "grat_then_plan":
            return await after_grat(ctx, uid, du)
        return
    if act in ("now", "plan"):
        await q.edit_message_reply_markup(None)
        return await ask_task(ctx, uid, today() + timedelta(days=1 if act == "plan" else 0), 1)
    if act in ("tskip", "tdone"):
        ud = ctx.user_data
        d = date.fromisoformat(ud.get("den_td") or today().isoformat())
        await q.edit_message_reply_markup(None)
        if act == "tdone":
            ud.pop("den_st", None)
            return await task_summary(ctx, uid, d)
        return await ask_task(ctx, uid, d, int(ud.get("den_q", 1)) + 1)
    if act == "later":
        ctx.user_data.pop("den_st", None)
        await q.edit_message_reply_markup(None)
        await ctx.bot.send_message(chat, "Хорошо 🌿 Записать дела можно в любой момент: «🌿 Мой день» → «📝 Дела на сегодня».\n"
                                         "А вечером я сама спрошу про дела на завтра.")
        return await send_menu(ctx, chat, du)
    if act == "noplan":
        ctx.user_data.pop("den_st", None)
        await q.edit_message_text("Хорошо 🌿 Отдыхайте! Если передумаете, дела на завтра можно записать здесь "
                                  "или в «📝 Дела на сегодня».",
                                  reply_markup=Kb([[Btn("✍️ Всё-таки записать", callback_data="den:plan")]]))
        return await send_menu(ctx, chat, du)
    if act == "nw":
        c = parts[2]
        ctx.user_data["den_st"], ctx.user_data["den_nc"] = "note", c
        hint = ("Можно написать сразу несколько, каждую с новой строки." if c != "i"
                else "Пишите как удобно, можно несколько предложений.")
        return await ctx.bot.send_message(chat, f"{note_name(c)}\n\nНапишите заметку 🖊 {hint}")
    if act == "time":
        ctx.user_data["den_edit"] = True
        return await ctx.bot.send_message(chat, "Время утреннего сообщения:", reply_markup=time_kb("mt", MORNING_TIMES, back=True))
    if act == "grat":
        return await ctx.bot.send_message(chat, "Когда писать благодарности?",
                                          reply_markup=Kb([[Btn("Утром", callback_data="den:g:am"), Btn("Вечером", callback_data="den:g:pm")],
                                                           [KEEP_BTN]]))
    if act == "pause":
        await db.day_set(uid, active=not du["active"])
        await db.ev(uid, "den_pause" if du["active"] else "den_unpause")
        du = await db.day_user(uid)
        schedule(ctx.application, du)
        await ctx.bot.send_message(chat, "⏸ Сообщения на паузе: утром и вечером я ничего не присылаю. Включить снова можно в «🌿 Мой день» → «▶️ Включить сообщения снова»." if not du["active"] else "Сообщения снова включены ✅")
        return await send_menu(ctx, chat, du)


async def ask_fb3(ctx, chat):
    await ctx.bot.send_message(chat, "<b>3. Порекомендуете «Мой день» подруге?</b>", parse_mode="HTML",
                               reply_markup=Kb([[Btn(v, callback_data=f"den:fb3:{k}") for k, v in REC.items()]]))


async def finish_fb(ctx, q, uid, rec):
    await db.day_fb_set(uid, recommend=REC.get(rec, rec))
    await db.day_set(uid, fb_done=True)
    await q.edit_message_text(f"<b>3. Порекомендуете «Мой день» подруге?</b>\n{REC.get(rec, rec)}", parse_mode="HTML")
    chat = q.message.chat_id
    await ctx.bot.send_message(chat, f"Спасибо! 🌿 Если захотите, поделитесь ссылкой с подругой: у неё тоже будет неделя в подарок.\n{BOT_LINK}",
                               disable_web_page_preview=True)
    fb = await db.day_fb(uid)
    du = await db.day_user(uid)
    await notify_admins(ctx, f"⭐ Отзыв о пробной неделе: {du['name'] if du else ''} (ID {uid})\n"
                             f"Понравилось: {fb['liked']}\nНеудобно: {fb['inconvenient']}\nПорекомендует: {fb['recommend']}")
    if not is_paid(du):
        await ctx.bot.send_message(chat, offer_text(), parse_mode="HTML", reply_markup=offer_kb(uid))


BD_RE = re.compile(r"^\s*(\d{1,2})[./-](\d{1,2})[./-](\d{4})\s*$")


def split_items(text):
    return [l.strip(" -•–\t")[:80] for l in text.splitlines() if l.strip(" -•–\t")]


async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Возвращает True, если сообщение обработано «Мой день»."""
    st = ctx.user_data.get("den_st")
    if not st:
        return False
    uid = update.effective_user.id
    text = (update.effective_message.text or "").strip()
    msg = update.effective_message
    if not text and (msg.voice or msg.audio or msg.video_note):
        await msg.reply_text("🎙 Голосовые сообщения я пока не понимаю. Напишите, пожалуйста, текстом, можно совсем коротко 🌿")
        return True
    if not text:
        return False
    if st == "note":
        c = ctx.user_data.get("den_nc", "i")
        items = [text[:1000]] if c == "i" else split_items(text)
        await db.note_add(uid, c, items)
        ctx.user_data.pop("den_st", None)
        await msg.reply_text(f"Записала в «{note_name(c)}» ✅" if len(items) == 1 else
                             f"Записала в «{note_name(c)}»: {len(items)} ✅",
                             reply_markup=Kb([[Btn("✍️ Ещё заметку", callback_data=f"den:nw:{c}"),
                                               Btn("📒 Посмотреть", callback_data=f"den:nc:{c}")],
                                              [MENU_BTN]]))
        return True
    if st == "name":
        await db.day_set(uid, name=text[:40])
        ctx.user_data["den_st"] = "bd"
        await msg.reply_text("Ваша дата рождения? Напишите в формате дд.мм.гггг")
        return True
    if st == "bd":
        m = BD_RE.match(text)
        try:
            bd = date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None
        except ValueError:
            bd = None
        if not bd or not (1920 <= bd.year <= today().year - 14):
            await msg.reply_text("Не поняла дату. Напишите в формате дд.мм.гггг")
            return True
        await db.day_set(uid, bd=bd)
        ctx.user_data.pop("den_st")
        du0 = await db.day_user(uid)
        await PP.bd_ready(ctx.bot, uid, bd, du0["name"] if du0 else None)
        await msg.reply_text("Во сколько присылать утреннее сообщение (энергия дня и аффирмация)?", reply_markup=time_kb("mt", MORNING_TIMES))
        return True
    if st == "pdf_bd":
        m = BD_RE.match(text)
        try:
            bd = date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None
        except ValueError:
            bd = None
        if not bd:
            await msg.reply_text("Не поняла дату. Напишите в формате дд.мм.гггг")
            return True
        ctx.user_data.pop("den_st", None)
        await notify_admins(ctx, f"📄 Дата рождения для PDF: {update.effective_user.first_name} (ID {uid}): {bd:%d.%m.%Y}. Собираю PDF.")
        await PP.bd_ready(ctx.bot, uid, bd, update.effective_user.first_name)
        await msg.reply_text("Спасибо! Записала 💛 PDF пришлём сюда в течение 3 рабочих дней.")
        return True
    if st == "fb2":
        await db.day_fb_set(uid, inconvenient=text[:300])
        ctx.user_data.pop("den_st", None)
        await ask_fb3(ctx, msg.chat_id)
        return True
    du = await db.day_user(uid)
    if not has_term(du):
        ctx.user_data.pop("den_st", None)
        return False
    if st in ("grat", "grat_then_plan"):
        items = [l.strip(" -•–\t")[:300] for l in re.split(r"[\n;]+", text) if l.strip(" -•–\t")] or [text[:300]]
        await db.day_grat_add(uid, today(), items[:10])
        n = max(1, min(3, len(items)))
        await db.day_grat(uid, today(), n)
        await msg.reply_text("Спасибо 🙏 Благодарность меняет фокус на хорошее.")
        if st == "grat_then_plan":
            await after_grat(ctx, uid, du)
        else:
            ctx.user_data.pop("den_st", None)
        return True
    if st == "wk_good":
        wk = today() - timedelta(days=today().weekday())
        await db.day_week_set(uid, wk, good=text[:300])
        ctx.user_data["den_st"] = "wk_improve"
        await msg.reply_text("<b>2. Что улучшу на следующей неделе (одна вещь)?</b>", parse_mode="HTML")
        return True
    if st == "wk_improve":
        wk = today() - timedelta(days=today().weekday())
        await db.day_week_set(uid, wk, improve=text[:300])
        ctx.user_data.pop("den_st", None)
        await msg.reply_text("<b>3. Как была энергия недели?</b>", parse_mode="HTML",
                             reply_markup=Kb([[Btn(v, callback_data=f"den:wken:{v}") for v in ("1–3", "4–6", "7–8", "9–10")]]))
        return True
    if st == "goal1":
        period = date.fromisoformat(ctx.user_data.get("den_goals") or today().isoformat())
        h = ctx.user_data.get("den_gh", "m")
        have = await fetch_goals(uid, h, period)
        if len(have) < 3:
            if h == "m":
                await db.day_add_goal(uid, period, max([r["idx"] for r in have], default=0) + 1, text.strip()[:120])
            else:
                await db.day_lgoal_add(uid, h, period, max([r["idx"] for r in have], default=0) + 1, text.strip()[:120])
        await ask_goal(ctx, uid, period, int(ctx.user_data.get("den_gi", 1)) + 1, h)
        return True
    if st == "goals":
        period = date.fromisoformat(ctx.user_data.get("den_goals") or today().isoformat())
        have = await db.day_goals(uid, period)
        items = split_items(text)[:max(3 - len(have), 0)]
        for i, t in enumerate(items):
            await db.day_add_goal(uid, period, len(have) + i + 1, t)
        ctx.user_data.pop("den_st", None)
        if not items:
            await msg.reply_text("На этот месяц уже есть 3 цели 🙂")
            return True
        await msg.reply_text("Записала цели месяца 🎯\n" + "\n".join(f"▫️ {t}" for t in items) + "\n\nНапомню о них в понедельник.")
        return True
    if st == "qgoal":
        qs = date.fromisoformat(ctx.user_data.get("den_qs"))
        i = int(ctx.user_data.get("den_q", 0))
        await db.day_qgoal_set(uid, qs, i, text.strip()[:120])
        await ask_qsphere(ctx, uid, qs, i + 1)
        return True
    if st == "task":
        d = date.fromisoformat(ctx.user_data.get("den_td") or today().isoformat())
        q = int(ctx.user_data.get("den_q", 1))
        have = await db.day_tasks(uid, d)
        if len(have) < 3:
            await db.day_add_task(uid, d, len(have) + 1, text.strip()[:80], prio=q)
        await ask_task(ctx, uid, d, q + 1)
        return True
    if st in ("plan", "today_add"):
        d = today() + timedelta(days=1) if st == "plan" else today()
        items = split_items(text)
        have = await db.day_tasks(uid, d)
        items = items[:max(3 - len(have), 0)]
        for i, t in enumerate(items):
            await db.day_add_task(uid, d, len(have) + i + 1, t)
        ctx.user_data.pop("den_st", None)
        if not items:
            await msg.reply_text("На этот день уже есть 3 дела 🙂 Этого достаточно.")
            return True
        when = "завтра" if st == "plan" else "сегодня"
        lst = "\n".join(f"▫️ {t}" for t in items)
        await msg.reply_text(f"Записала на {when}:\n{lst}\n\n" + ("Утром напомню 🌿" if st == "plan" else "Вечером отметим, что получилось 🌿"))
        return True
    return False


# ---------- админ ----------
async def admin_access(update: Update, ctx: ContextTypes.DEFAULT_TYPE, is_admin):
    """/den_access ID год (или месяц, 3м, полгода) — как настоящая покупка: обзор, план месяца, кварталы.
    /den_access ID 31 — тихо продлить на число дней."""
    if not is_admin(update):
        return
    try:
        uid, arg = int(ctx.args[0]), ctx.args[1].lower().replace(" ", "")
    except Exception:
        return await update.message.reply_text("Формат: /den_access 123456789 год (месяц, 3м, полгода, год) или /den_access 123456789 31")
    du = await db.day_user(uid)
    if not du:
        try:
            await db.day_create(uid)
        except Exception:
            return await update.message.reply_text("Этот человек ещё не заходил в бот.")
        du = await db.day_user(uid)
    d = today()
    cont = du["paid_until"] and du["paid_until"] >= d
    months = TERM_ALIASES.get(arg)
    if months is None:
        try:
            days = int(arg)
        except ValueError:
            return await update.message.reply_text("Срок: месяц, 3м, полгода, год или число дней")
        base = du["paid_until"] if cont else d - timedelta(days=1)
        until = base + timedelta(days=days)
        await db.day_set(uid, paid_until=until, paid_from=(du["paid_from"] if cont and du["paid_from"] else d), active=True)
        du = await db.day_user(uid)
        if du["bd"]:
            schedule(ctx.application, du)
        await db.ev(uid, "den_access", f"до {until:%d.%m.%Y}")
        return await update.message.reply_text(f"Доступ для {uid} до {until:%d.%m.%Y} ✅")
    # как покупка: новый срок с сегодняшнего дня, если доступа нет; иначе с конца текущего
    start = du["paid_until"] + timedelta(days=1) if cont and du["plan_key"] else d
    until = add_months(start, months) - timedelta(days=1)
    paid_from = du["paid_from"] if (cont and du["plan_key"] and du["paid_from"]) else start
    await db.day_set(uid, paid_until=until, paid_from=paid_from, active=True, plan_key=KEY_BY_MONTHS[months], last_plan=None)
    await db.ev(uid, "den_access", f"{KEY_BY_MONTHS[months]} до {until:%d.%m.%Y}")
    du = await db.day_user(uid)
    await update.message.reply_text(f"Доступ для {uid}: {low(OPT[KEY_BY_MONTHS[months]]['label'])}, до {until:%d.%m.%Y} ✅"
                                    + ("" if du["bd"] else "\nЧеловек ещё не зарегистрирован в «Мой день»: обзор придёт после регистрации."))
    if not du["bd"]:
        return
    schedule(ctx.application, du)
    await access_granted(ctx, uid, du, start, until, months)


async def access_granted(ctx, uid, du, start, until, months):
    """Сообщение человеку после /den_access (на его языке)."""
    if start > today():
        return await _send(ctx, uid, f"🌿 Ваш доступ к «Мой день» продлён до {until:%d.%m.%Y}.")
    await _send(ctx, uid, f"🌿 Вам открыт «Мой день»: {low(OPT[KEY_BY_MONTHS[months]]['label'])}, до {until:%d.%m.%Y}.")
    await open_period(ctx, uid, du, start, until, months)


async def admin_reset(update: Update, ctx: ContextTypes.DEFAULT_TYPE, is_admin):
    """/den_reset — начать «Мой день» заново (себе), /den_reset ID — другому человеку. Только для админов."""
    if not is_admin(update):
        return
    try:
        uid = int(ctx.args[0]) if ctx.args else update.effective_user.id
    except ValueError:
        return await update.message.reply_text("Формат: /den_reset или /den_reset 123456789")
    for k in ("m", "e"):
        for j in ctx.application.job_queue.get_jobs_by_name(f"den{k}{uid}"):
            j.schedule_removal()
    await db.day_reset(uid)
    ctx.application.user_data.get(uid, {}).pop("den_st", None)
    await update.message.reply_text(f"«Мой день» для {uid} сброшен ✅ Можно заново: /start → «🌿 Мой день».")


async def admin_stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE, is_admin):
    if not is_admin(update):
        return
    rows = await db.day_all_users()
    d = today()
    reg = [r for r in rows if r["bd"]]
    trial = [r for r in reg if r["trial_until"] and r["trial_until"] >= d and not (r["paid_until"] and r["paid_until"] >= d)]
    paid = [r for r in reg if r["paid_until"] and r["paid_until"] >= d]
    lines = [f"🌿 «Мой день»: зарегистрированы {len(reg)} · на пробной неделе {len(trial)} · оплатили {len(paid)}"]
    for r in reg:
        if r in paid:
            st = f"{OPT[r['plan_key']]['label'] if r['plan_key'] in OPT else 'оплачено'} до {r['paid_until']:%d.%m.%Y}"
        elif r in trial:
            st = f"проба до {r['trial_until']:%d.%m}"
        else:
            st = "без доступа"
        reg_at = r["created_at"].astimezone(BERLIN).strftime("%d.%m %H:%M") if r["created_at"] else "?"
        lines.append(f"• {r['name']} (ID {r['user_id']}) · с {reg_at} · {st}" + (" · 📄 нужен PDF" if r["plan_pdf"] else ""))
    pdf_only = [r for r in rows if r["plan_pdf"] and not r["bd"]]
    for r in pdf_only:
        lines.append(f"• ID {r['user_id']} · 📄 только PDF (дата рождения в уведомлении)")
    fbs = await db.day_fb_all()
    if fbs:
        cnt = {v: sum(1 for f in fbs if f["recommend"] == v) for v in REC.values()}
        lines.append("\n⭐ Отзывы: " + " · ".join(f"{k.lower()} {v}" for k, v in cnt.items()))
        for f in fbs[-10:]:
            lines.append(f"• {f['name'] or f['user_id']}: понравилось {f['liked'] or '–'}; неудобно: {f['inconvenient'] or '–'}; "
                         f"порекомендует: {f['recommend'] or '–'}")
    await update.message.reply_text("\n".join(lines)[:4000])
