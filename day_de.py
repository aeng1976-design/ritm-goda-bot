# АВТОМАТИЧЕСКИ СОБРАНО из day.py, не редактировать вручную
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

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup as Kb, Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ContextTypes

import menu_track
import day_calc as C
import plan_pdf as PP
import day_data_de as DD

log = logging.getLogger("ritm.day_de")
BERLIN = ZoneInfo("Europe/Berlin")
TRIAL_DAYS = 7
BOT_LINK = "t.me/ritm_goda_bot?start=den_de"
LANG = "de"  # немецкая сборка day_de.py: "de"
LANG_BTN, LANG_CB = "🇷🇺 Русский", "lang:ru"

# ---------- тарифы ----------
# ключ → (название, месяцев доступа, PDF, переменная ссылки Stripe, цена по умолчанию)
# месяцев = 0: только PDF, без бота
DEN_OPTIONS = [
    ("den_m", "Monat", 1, False, "PAY_URL_DEN_M", "7,90"),
    ("den_3m", "3 Monate", 3, False, "PAY_URL_DEN_3M", "19,90"),
    ("den_3mp", "3 Monate + PDF", 3, True, "PAY_URL_DEN_3MP", "29,90"),
    ("den_6m", "Halbes Jahr", 6, False, "PAY_URL_DEN_6M", "34,90"),
    ("den_6mp", "Halbes Jahr + PDF", 6, True, "PAY_URL_DEN_6MP", "49,90"),
    ("den_y", "Jahr", 12, False, "PAY_URL_DEN_Y", "59"),
    ("den_yp", "Jahr + PDF", 12, True, "PAY_URL_DEN_YP", "89"),
    ("den_pdf", "Nur persönlicher Jahresplan als PDF, ohne Bot", 0, True, "PAY_URL_DEN_PDF", "69"),
]
OPT = {k: dict(label=lab, months=mo, pdf=pdf, url=os.environ.get(u, ""),
               price=os.environ.get("PRICE_" + k.upper(), dflt)) for k, lab, mo, pdf, u, dflt in DEN_OPTIONS}
# Месяц с автоматическим продлением (подписка Stripe)
OPT["den_msub"] = dict(label="Monat mit automatischer Verlängerung", months=1, pdf=False,
                       url=os.environ.get("PAY_URL_DEN_MSUB", ""), price=os.environ.get("PRICE_DEN_MSUB", "7,90"))
# Старый формат «Баланс в ритме» (план, план + консультация, + сопровождение, консультация) больше не продаётся (12.2026).
# Кнопки из старых сообщений ведут к тарифам «Мой день».
OLD_OFFER_KEYS = ("kit",)
# Тарифы с консультацией: показываются внутри тарифов «Мой день» (кнопка «✨ С консультацией»), только по-русски
EXTRA_PAY = {"full": ("PAY_URL_FULL", "213"), "plus": ("PAY_URL_PLUS", "402"), "kons": ("PAY_URL_KONS", "159")}


def pay_link(key):
    if key in OPT:
        return OPT[key]["url"], OPT[key]["price"]
    if key in EXTRA_PAY:
        return os.environ.get(EXTRA_PAY[key][0], ""), EXTRA_PAY[key][1]
    return "", ""


OLD_OFFER = ("Dieses Angebot gibt es nicht mehr 🌿\n\nDer persönliche Plan ist jetzt Teil von „Mein Tag“: Jeden Tag zeigt Ihnen der Bot die Energie des Tages, und wer alles gern auf Papier hat, wählt einen Tarif mit PDF-Plan, zum Beispiel „Mein Tag“ für ein Jahr + persönlicher Plan als PDF.")
ORDER_LEGAL = "\n\n📄 Kaufbedingungen: ritmgoda.de/agb · Widerrufsbelehrung: ritmgoda.de/widerruf"
CONSENT = ("📝 <b>Vor der Zahlung</b>\n\nMit „Ich stimme zu“ bestätigen Sie:\n• Sie akzeptieren die AGB (ritmgoda.de/agb) und haben die Widerrufsbelehrung gelesen (ritmgoda.de/widerruf);\n• Sie verlangen ausdrücklich, dass wir vor Ablauf der Widerrufsfrist beginnen: Zugang zu „Mein Tag“ und Erstellung des PDF-Plans, falls im Kauf enthalten;\n• Ihnen ist bekannt, dass Sie beim PDF-Plan mit Beginn der Ausführung Ihr Widerrufsrecht verlieren und bei einem Widerruf von „Mein Tag“ Wertersatz für den bereits erbrachten Teil leisten.")
STRIPE_KEY = os.environ.get("STRIPE_KEY", "")
SUB_ON = bool(OPT["den_msub"]["url"] and STRIPE_KEY)
DEN_PAID = set(OPT)
# срок → (без PDF, с PDF)
TERMS = [("m", "Monat", "den_m", None), ("3m", "3 Monate", "den_3m", "den_3mp"),
         ("6m", "Halbes Jahr", "den_6m", "den_6mp"), ("y", "Jahr", "den_y", "den_yp")]
PDF_PAGES = {3: "etwa 60 Seiten", 6: "etwa 90 Seiten", 12: "etwa 160 Seiten"}

# Простые названия задач (вместо названий Таро)
PLAIN = {1: "Ich kann", 2: "Innere Stimme", 3: "Fülle", 4: "Ordnung", 5: "Wissen", 6: "Wahl des Herzens",
         7: "Auf den Weg", 8: "Ehrlichkeit", 9: "Stille", 10: "Wandel", 11: "Kraft", 12: "Pause", 13: "Erneuerung",
         14: "Maß", 15: "Versuchung", 16: "Umbau", 17: "Traum", 18: "Intuition", 19: "Freude",
         20: "Erwachen", 21: "Ganzheit", 22: "Leichtigkeit"}
MORNING_TIMES = ["06:00", "06:30", "07:00", "07:30", "08:00", "09:00"]
EVENING_TIMES = ["19:00", "20:00", "21:00", "22:00"]
MN = ["", "Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September",
      "Oktober", "November", "Dezember"]
MNg = ["", "Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September",
       "Oktober", "November", "Dezember"]
MNp = ["", "Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September",
       "Oktober", "November", "Dezember"]
WDs = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
WDl = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]

# Дни обнуления и благоприятные общие дни
ZERO = (10, 20, 30)
ZTXT = ("🔴 <b>Heute ist ein Ruhetag</b> (das ist immer der 10., 20. und 30. eines Monats): Wichtiges lieber verschieben. Gut für Liegengebliebenes, Aufräumen und Erholung.")
GOOD_USE = ("• Verträge unterschreiben und Dokumente erledigen\n• Heirat und Standesamt\n• große Anschaffungen: Auto, Immobilie\n• Reisen: Buchung, Bezahlung und Abreise\n• Operationen und größere Untersuchungen")

# Личный день: на что быть осторожнее
PDC = {1: "zu viel auf einmal anfangen oder anderen die eigene Entscheidung aufdrängen",
       2: "alles persönlich nehmen oder für andere entscheiden",
       3: "sich in tausend Dinge verzetteln",
       4: "an sich und anderen herumkritisieren oder bis spät in den Abend arbeiten",
       5: "zu viel versprechen oder über ungelegte Eier reden",
       6: "Versuchungen nachgeben: Naschen, Spontankäufe, Sofa statt Vorhaben",
       7: "Wichtiges anfangen oder sich auf Streit einlassen (etwas Struktur tut heute gut)",
       8: "Druck machen, alles kontrollieren wollen oder mit Geld etwas riskieren",
       9: "Neues anfangen oder an dem festhalten, was gehen will"}
# Даты по делам (личный день)
CATS = [(1, "Neues beginnen, Ziele setzen"), (2, "Wichtige Treffen und offene Gespräche"),
        (3, "Lernen, neues Wissen, Bewegung"), (4, "Arbeit, Ordnung, Sport"),
        (5, "Unter Menschen gehen, von sich erzählen"), (6, "Erholung, Familie, Genuss"),
        (7, "Stille, Übungen, nichts Wichtiges beginnen"), (8, "Geld, Verträge, große Ergebnisse"),
        (9, "Dinge abschließen, Bilanz ziehen")]
# Луна и Солнце: что делать (по разнице Солнце − Луна)
MSDO = {0: "Es ist gut, das Gleichgewicht zu halten und Pläne in Ruhe zu überdenken, ohne überstürzte Schritte",
        1: "Es lohnt sich, Neues in kleinen Schritten auszuprobieren, Geschenke des Lebens anzunehmen und das Selbstvertrauen zu stärken",
        2: "Eine gute Zeit, Kollegen und Freunde um Hilfe zu bitten und Geldangelegenheiten anzugehen",
        3: "Eine gute Zeit, Neues zu beginnen, kreativ zu sein und offene Fragen zu klären",
        4: "Günstig, um neue Menschen kennenzulernen und Verträge abzuschließen; auch ein guter Zeitpunkt für einen Gesundheitscheck",
        5: "Günstig für Lernen, Reisen, kreativen Ausdruck und die Liebe",
        6: "Eine gute Zeit für sich selbst und für Romantik, auch für Geldangelegenheiten",
        7: "Eine gute Zeit, in allen Bereichen mutig zu handeln: Das Glück kann auf Ihrer Seite sein",
        8: "Günstig für Geschäfte, mehr Einkommen und den Ausbau des eigenen Projekts",
        9: "Eine gute Zeit für wichtige Entscheidungen zu Gesundheit und Karriere",
        10: "Günstig für Umzüge, Lernen, Reisen und Auftritte vor großem Publikum",
        11: "Es lohnt sich, offen zu sein für wichtige Ereignisse in Familie und Beruf",
        12: "Eine gute Zeit, um eine Beförderung zu bitten, Preise zu erhöhen und im Ansehen zu wachsen",
        13: "Günstig für große Anschaffungen, Immobilien und finanzielle Veränderungen",
        14: "Eine gute Zeit, in allen Bereichen gleichzeitig zu handeln"}
MSNO = {1: "Es ist ratsam, Konflikte zu meiden, mit öffentlichen Auftritten vorsichtig zu sein und weniger über andere zu reden",
        2: "Es ist ratsam, die Kräfte zu schonen, sich mehr zu erholen und auf Verletzungen zu achten",
        3: "Es ist ratsam, mit dem Kopf statt aus dem Impuls zu entscheiden und Wichtiges doppelt zu prüfen",
        4: "Es ist ratsam, Risiken zu meiden und auf feste Abläufe, Gesundheit und den Halt der Liebsten zu setzen",
        5: "Es ist ratsam, nichts Teures zu kaufen und Konflikten zu Hause und in Beziehungen auszuweichen",
        6: "Es ist ratsam, nicht über Geld zu streiten, auf den eigenen Körper zu hören und sich mehr zu erholen",
        7: "Es ist ratsam, in der Familie nichts zu überstürzen und mehr auf Wärme und Gespräche zu setzen",
        8: "Es ist ratsam, die Ausgaben im Blick zu behalten und auf große Anschaffungen und Schulden zu verzichten",
        9: "Es ist ratsam, genau zu überlegen, mit wem Sie Ihre Pläne teilen",
        10: "Es ist ratsam, Gesundheit und Ruf zu schützen und auf Kredite, Umzüge und Risiken zu verzichten"}
LIKED = [("energy", "☀️ Der Tagesimpuls am Morgen"), ("aff", "💛 Affirmationen"), ("grat", "🙏 Dankbarkeit"),
         ("tasks", "📝 3 Aufgaben für den Tag"), ("year", "📅 Jahresüberblick")]
REC = {"yes": "Ja, natürlich", "maybe": "Vielleicht", "no": "Nein"}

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
    return t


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
        return f"Zugang bezahlt bis {du['paid_until']:%d.%m.%Y}."
    if du["trial_until"] and du["trial_until"] >= d:
        return f"Testwoche bis {du['trial_until']:%d.%m.%Y}."
    return "Die Testwoche ist vorbei."


def gen_num(d):
    """Общее число дня: сумма всех цифр даты до одной цифры."""
    return C.red(C.ds(f"{d:%d%m%Y}"))


def is_good(d):
    return d.day not in ZERO and gen_num(d) in (3, 6)


def kind(df):
    return "starker Monat ★" if df >= 3 else ("Monat zum Kräfteschonen ●" if df <= -3 else "ausgeglichener Monat ○")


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
    return cap(ms_advice(df)) + "." + (" Außerdem: " + "; ".join(extra) + "." if extra else "")


def next_birthday(bd, d):
    """Ближайший день рождения после даты d (если d и есть день рождения — следующий через год)."""
    y = C.last_birthday(bd, d).year + 1
    try:
        return date(y, bd.month, bd.day)
    except ValueError:  # 29.02
        return date(y, 3, 1)


def energy_rec(e0, e1, bd, d):
    """Энергия года жизни с точными датами: от дня рождения до дня рождения."""
    t, a, b = DD.EG[e0]
    lb, nb = C.last_birthday(bd, d), next_birthday(bd, d)
    per = (f"<i>Die Kraftkurve wird nach Lebensjahren berechnet, von Geburtstag zu Geburtstag. Ihr jetziges Lebensjahr: vom {lb:%d.%m.%Y} bis {nb - timedelta(days=1):%d.%m.%Y}.</i>")
    dr = (f"Bis zum Geburtstag am {nb:%d.%m.%Y} nimmt die Kraft allmählich ab: Übernehmen Sie keine zusätzlichen Verpflichtungen und planen Sie Erholung rechtzeitig ein." if e1 < e0 else
          (f"Bis zum Geburtstag am {nb:%d.%m.%Y} wächst die Kraft allmählich: eine gute Zeit, neue Aufgaben anzunehmen und sich zu entfalten." if e1 > e0 else
           "Die Kraft bleibt das ganze Lebensjahr über gleichmäßig: Bleiben Sie in Ihrem Tempo."))
    return f"<b>{t}</b>\n{per}\n{a}\n{dr}\n<i>Was Ihnen hilft:</i> {low(b)}"


# Энергия по месяцам года жизни: у каждого из 12 месяцев своё описание (подъём, спад, ровные силы)
EN_STEP = {
    "up": (
        "Erster Monat des neuen Lebensjahres. Der Aufschwung beginnt gerade erst, noch ist wenig Kraft da: Drängen Sie sich nicht, schauen Sie, was Sie beginnen möchten.",
        "Die Kraft kommt nach und nach. Gut, sich 1–2 neue Vorhaben vorzunehmen und die ersten Schritte zu gehen.",
        "Die Energie wächst, die Lust auf Handeln kommt. Eine gute Zeit, den Grundstein für das zu legen, was bis zum Ende des Lebensjahres wachsen soll.",
        "Der Aufschwung nimmt Fahrt auf. Sie können schwierigere Aufgaben übernehmen und Neues dort ausprobieren, wo früher die Kraft fehlte.",
        "Spürbar mehr Kraft als zu Beginn des Lebensjahres. Eine gute Zeit zum Lernen, für neue Bekanntschaften und mehr Aufgaben.",
        "Mitte des Lebensjahres, die Energie wächst stetig. Ziehen Sie eine Zwischenbilanz und nehmen Sie auf, was Sie aufgeschoben haben.",
        "Zweite Hälfte des Aufschwungs. Eine passende Zeit für große Schritte im Beruf und bei den Finanzen.",
        "Die Energie ist fast auf hohem Niveau. Ergreifen Sie die Initiative, verhandeln Sie, bringen Sie Ihre Ideen ein.",
        "Viel Kraft, und frühere Mühe zahlt sich aus. Erweitern Sie sich, aber planen Sie Erholung ein, um nicht auszubrennen.",
        "Die Energie ist fast auf dem Höhepunkt. Ein guter Monat für mutige Entscheidungen und Starts.",
        "Der Höhepunkt rückt näher. Schließen Sie das Wichtigste ab, was Sie in diesem Lebensjahr begonnen haben, solange die Kraft am größten ist.",
        "Letzter Monat vor dem Geburtstag, die meiste Kraft des Jahres. Nutzen Sie sie für das Wichtigste und überlegen Sie, womit Sie ins neue Lebensjahr gehen."),
    "down": (
        "Erster Monat des neuen Lebensjahres. Noch ist genug Kraft da, der Abschwung deutet sich erst an: eine gute Zeit für das Wichtigste.",
        "Die Energie reicht noch. Bringen Sie wichtige Dinge zu Ende und gehen Sie keine neuen großen Verpflichtungen ein.",
        "Die Kraft lässt langsam nach. Wählen Sie 2–3 Hauptrichtungen, den Rest lassen Sie los.",
        "Der Abschwung wird spürbarer. Planen Sie mit Zeitpuffer und erholen Sie sich rechtzeitig.",
        "Weniger Energie als zu Beginn des Lebensjahres. Gut, den Alltag zu vereinfachen und um Hilfe zu bitten, wo es geht.",
        "Mitte des Lebensjahres, der Abschwung geht weiter. Ziehen Sie eine Zwischenbilanz: Was können Sie ohne Bedauern loslassen?",
        "Zweite Hälfte des Abschwungs. Achten Sie auf Schlaf und Rhythmus, ohne unnötige Risiken und Eile.",
        "Die Kraft nimmt ab. Zeit für ruhige Arbeit, Ordnung und die Sorge um die Gesundheit.",
        "Die Energie ist niedriger als zu Beginn des Lebensjahres. Weniger Versprechen, mehr Pausen; wichtige Termine auf starke Tage legen.",
        "Der Abschwung nähert sich dem Tiefpunkt. Eine gute Zeit für Stille, Übungen, Spaziergänge und Bilanz.",
        "Einer der tiefsten Abschnitte des Lebensjahres. So wenig neue Verpflichtungen wie möglich, mehr Erholung und Unterstützung durch Ihre Liebsten.",
        "Letzter Monat vor dem Geburtstag, die wenigste Kraft. Erholen Sie sich, ziehen Sie Bilanz und beginnen Sie nichts Großes: Nach dem Geburtstag beginnt ein neuer Abschnitt."),
    "flat": (
        "Erster Monat des neuen Lebensjahres. Die Kraft ist gleichmäßig: Finden Sie ein ruhiges Tempo, das sich leicht halten lässt.",
        "Die Energie ist stabil. Eine gute Zeit, Rhythmus und Gewohnheiten für das ganze Lebensjahr aufzubauen.",
        "So viel Kraft wie zu Beginn des Lebensjahres. Gehen Sie Schritt für Schritt, ohne Sprünge.",
        "Ein gleichmäßiger Monat bei der Energie. Gut für beständige Arbeit und regelmäßige Aufgaben.",
        "Die Kraft bleibt auf einem Niveau. Nehmen Sie eine neue Aufgabe hinzu, ohne alte aufzugeben.",
        "Mitte des Lebensjahres, die Energie ist gleichmäßig. Prüfen Sie, was gut läuft, und stärken Sie es.",
        "Zweite Hälfte des Lebensjahres, die Kraft ist stabil. Eine gute Zeit, Begonnenes zum Ergebnis zu bringen.",
        "Energie ohne Schwankungen. Sie können ruhig mehrere Monate im Voraus planen.",
        "Die Kraft reicht für das gewohnte Maß. Nehmen Sie nicht mehr als sonst und drosseln Sie das Tempo nicht.",
        "Gleichmäßige Energie. Ein guter Monat für Ordnung bei Aufgaben, Unterlagen und Finanzen.",
        "Die Kraft bleibt gleich. Beginnen Sie, Bilanz des Lebensjahres zu ziehen und das nächste zu planen.",
        "Letzter Monat vor dem Geburtstag, die Kraft ist gleichmäßig. Ziehen Sie Bilanz und bereiten Sie sich ruhig auf das neue Lebensjahr vor."),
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
    nb = next_birthday(bd, s)
    tw = {"up": f"die Kraft wächst bis zum Geburtstag am {nb:%d.%m.%Y}", "down": f"die Kraft nimmt bis zum Geburtstag am {nb:%d.%m.%Y} ab",
          "flat": "die Kraft bleibt das ganze Lebensjahr gleichmäßig"}[tr]
    return f"Lebensjahr (bis {nb - timedelta(days=1):%d.%m.%Y}): <b>{DD.EG[e0][0]}</b>, {tw}.\n" + EN_STEP[tr][life_month(bd, s)]


PM_ACTIVE, PM_INNER = {1, 3, 5, 8}, {7, 9}
ARC_M = {
    1: ("Ein Monat des Willens und der eigenen Initiative. Vieles hängt davon ab, ob Sie den Anfang wagen: ein neues Projekt, eine Weiterbildung, ein lange aufgeschobenes Gespräch. Die Umstände antworten auf Ihren ersten Schritt, nicht auf das Warten.",
        "ein klares Ziel für den Monat, ein kleiner erster Schritt schon in den ersten Tagen, Vertrauen in die eigene Kraft",
        "sich in viele Anfänge zu verzetteln und Dinge vor dem ersten Ergebnis abzubrechen",
        "Was kann ich selbst beginnen, ohne auf Erlaubnis zu warten?",
        "die Initiative ergreifen und Begonnenes bis zum ersten Ergebnis bringen"),
    2: ("Ein Monat der Intuition und des inneren Wissens. Antworten kommen von innen: in der Stille, in Träumen, im ersten Eindruck. Gut zum Beobachten, Lernen und Arbeiten mit Wissen, ohne vorschnelle Schlüsse.",
        "Zeit in Stille, Tagebuch, Lesen, Aufmerksamkeit für die eigenen Empfindungen",
        "sich zu verschließen und alles in sich zu behalten, nur nach Logik gegen das eigene Gefühl zu entscheiden",
        "Was weiß ich innerlich schon, traue mich aber nicht zuzugeben?",
        "auf sich hören und Ahnungen durch Taten prüfen"),
    3: ("Ein Monat der Fülle, der Schönheit und der Fürsorge. Gut für Zuhause, Familie, Kreativität und alles, was das Leben angenehmer macht. Geld und Möglichkeiten kommen leichter über das, was Freude bereitet.",
        "Schönheit um sich herum, Kreativität, Pflege des Körpers, herzliche Treffen mit Ihren Liebsten",
        "Übermaß und unnötige Ausgaben, Fürsorge für andere auf eigene Kosten",
        "Was macht diesen Monat für mich wirklich schön?",
        "Gemütlichkeit und Schönheit schaffen und sich erlauben zu empfangen"),
    4: ("Ein Monat der Ordnung und Verantwortung. Zeit, das eigene Leben in die Hand zu nehmen: ein System aufbauen, Ordnung in Aufgaben, Finanzen und Unterlagen schaffen, selbst entscheiden.",
        "Plan und Zeiteinteilung, Ordnung bei Papieren und Finanzen, klare Regeln für sich selbst",
        "Härte und dem Versuch, alles zu kontrollieren; als Frau diese Energie mit Kreativität und Selbstfürsorge ausgleichen",
        "Wo fehlt in meinem Leben Ordnung, und wer außer mir schafft sie?",
        "ein System aufbauen und selbst entscheiden"),
    5: ("Ein Monat des Wissens und der Begleitung. Gut zum Lernen und Lehren: Kurse, Bücher, den eigenen Erfahrungsschatz ordnen, Gespräche mit Älteren und mit Menschen, von denen man lernen kann. Traditionen und Familie sind wichtig.",
        "Weiterbildung, eine Mentorin oder Gemeinschaft, Zeit mit den Älteren in der Familie",
        "andere zu belehren und ihnen die eigene Meinung aufzudrängen, Kurse mittendrin abzubrechen",
        "Was möchte ich lernen, und was kann ich anderen beibringen?",
        "von denen lernen, die mehr wissen, und die eigene Erfahrung teilen"),
    6: ("Ein Monat der Wahl mit dem Herzen. Beziehungen, Partnerschaft und Entweder-oder-Entscheidungen stehen im Vordergrund. Wichtig ist, wirklich das Eigene zu wählen, aber bewusst, nicht aus Angst und nicht für Anerkennung.",
        "ein ehrliches Gespräch mit sich selbst, Zeit zu zweit mit einem nahen Menschen, eine Liste mit Für und Wider",
        "die Wahl aufzuschieben, sie anderen zu überlassen, sich für fremde Anerkennung aufzuopfern",
        "Was würde ich wählen, wenn ich keine Angst vor der Meinung anderer hätte?",
        "mit dem Herzen wählen und offen zu der eigenen Wahl stehen"),
    7: ("Ein Monat der Bewegung und des Ziels. Wichtig ist zu wissen, wohin man geht, und selbst loszugehen, statt zu warten. Gut für Reisen, Lernen, aktive Schritte im Beruf und alles, was Tempo braucht.",
        "ein Hauptziel für den Monat, Reisen, Sport, ein klarer Weg zum Ergebnis",
        "zu hetzen und sich zu überlasten, sich in viele Ziele zu verzetteln, jede Woche den Kurs zu ändern",
        "Wo möchte ich am Ende des Monats wirklich ankommen?",
        "Kurs auf ein Hauptziel halten und ohne Pause vorangehen"),
    8: ("Ein Monat der Ehrlichkeit und der Vereinbarungen. Vieles kommt gerecht zurück: Was man sät, das erntet man. Gut für Unterlagen, Verträge, Geldfragen und Ordnung bei Verpflichtungen.",
        "klare Vereinbarungen, gehaltene Versprechen, Ordnung in den Unterlagen",
        "Geld zu verleihen oder zu leihen, sich selbst oder andere zu täuschen, um Gerechtigkeit zu kämpfen, wo es nur Kraft kostet",
        "Welche Versprechen habe ich gegeben, und welche sollte ich jetzt halten oder ehrlich zurücknehmen?",
        "ehrlich zu sich und anderen sein und Versprechen halten"),
    9: ("Ein Monat der Tiefe und der Bilanz. Wichtig ist, innezuhalten, auf sich zu hören und die eigene Erfahrung zu ordnen: Was ist gelungen, was habe ich gelernt, was möchte ich mit anderen teilen? Gut für Lernen, tiefe Arbeit, Übungen und Begleitung anderer.",
        "Zeit allein, Tagebuch, Bücher, Spaziergänge ohne Handy, ein Gespräch mit einem weisen Menschen",
        "völlige Abschottung, die Retterrolle, Hilfe gegen die eigenen Kräfte",
        "Welche meiner Erfahrungen bin ich bereit zu teilen?",
        "langsamer werden, auf sich hören und nach der Stille wieder auf Menschen zugehen"),
    10: ("Ein Monat der Veränderungen und neuen Wendungen. Die Ereignisse können sich beschleunigen, vieles kann sich von selbst ändern, unerwartete Möglichkeiten können auftauchen. Gut, flexibel zu sein und Chancen zu ergreifen.",
         "Offenheit für Neues, Bereitschaft, Ja zu einer guten Gelegenheit zu sagen, Zeitpuffer in den Plänen",
         "am Alten festzuhalten, nur weil es gewohnt ist, sich nur auf das Glück zu verlassen",
         "Welche Chance liegt gerade vor mir, und ich sehe sie nicht?",
         "Chancen ergreifen und nicht am Überholten festhalten"),
    11: ("Ein Monat des Mutes und der inneren Stärke. Es kann genug Kraft für große Aufgaben da sein, wenn man sie ruhig und mit Liebe lenkt, ohne Druck auf sich und andere. Gut, sich an das zu wagen, was zu schwer schien, und das Eigene sanft, aber bestimmt zu vertreten.",
         "Sport und Bewegung, klare Vereinbarungen, ein ruhiger Ton auch im Streit",
         "Überanstrengung, dem Versuch, alles allein zu stemmen, Härte, wo Sanftheit gebraucht wird",
         "Wo kann ich Stärke zeigen, ohne zu kämpfen?",
         "Stärke ruhig zeigen und Bestimmtheit mit Sanftheit verbinden"),
    12: ("Ein Monat der Pause und des neuen Blicks. Die Ereignisse können sich verlangsamen, damit Sie das Leben anders sehen und alte Ansichten loslassen. Was wie Stillstand wirkt, ist in Wahrheit die Vorbereitung auf den nächsten Schritt.",
         "Zeit zum Nachdenken, ein Ortswechsel, ein Gespräch mit jemandem, der die Dinge anders sieht",
         "die Ereignisse zu drängen, sich aufzuopfern, die Pause für verlorene Zeit zu halten",
         "Worauf in meinem Leben sollte ich neu schauen?",
         "die Pause nutzen, um neu zu denken und Altes loszulassen"),
    13: ("Ein Monat der Erneuerung. Etwas kann zu Ende gehen und Platz für Neues machen: Gewohnheiten, Beziehungen, Aufgaben, die sich überlebt haben. Je leichter das Loslassen, desto schneller kommt das Neue.",
         "Ausmisten bei Dingen und Aufgaben, neue gute Gewohnheiten, Sorge um die Gesundheit",
         "sich an Vergangenes zu klammern und Angst vor Veränderungen zu haben",
         "Was in meinem Leben ist schon vorbei, und ich halte es noch fest?",
         "Überholtes loslassen und Gewohnheiten erneuern"),
    14: ("Ein Monat des Maßes und der Harmonie. Wichtig ist Balance in allem: in Arbeit und Erholung, in Gefühlen, bei Ausgaben. Ein ruhiger, gleichmäßiger Rhythmus bringt jetzt mehr als große Sprünge.",
         "ein Rhythmus bei Schlaf und Essen, ruhiges Tempo, Maß bei Ausgaben und Versprechen",
         "Extreme nach dem Motto alles oder nichts, Überstunden, emotionales Auf und Ab",
         "Wo fehlt mir das Maß, und wo gehe ich ins Extrem?",
         "Balance und einen ruhigen Rhythmus halten"),
    15: ("Ein Monat des Geldes und der Versuchungen. Große Möglichkeiten in der materiellen Welt gehen mit einer Prüfung auf Abhängigkeiten und Ängste einher. Gut für Geldangelegenheiten, wenn man einen klaren Kopf behält.",
         "ein ehrlicher Blick auf die eigenen Ausgaben und Gewohnheiten, klare Bedingungen bei Geldfragen",
         "Versuchungen und Manipulation nachzugeben, Abenteuer mit Geld, Entscheidungen aus Angst",
         "Was hält mich stärker fest, als mir lieb ist?",
         "Möglichkeiten nutzen und dabei einen klaren Kopf und die eigene Freiheit behalten"),
    16: ("Ein Monat des Umbaus. Was auf schwachem Fundament stand, kann wegbrechen, damit etwas Stabileres entstehen kann. Veränderungen können unerwartet kommen, aber sie schaffen Platz für Neues.",
         "ein Plan B, Flexibilität, Sorge um Sicherheit und Gesundheit",
         "sich gegen Veränderungen zu stemmen, die schon begonnen haben, riskante Investitionen, Eile im Straßenverkehr",
         "Was in meinem Leben steht auf schwachem Fundament?",
         "Veränderungen nicht bekämpfen und stabiler neu aufbauen"),
    17: ("Ein Monat des Traums und des Talents. Gut, die eigenen Fähigkeiten zu zeigen, zu träumen und sich anderen zu zeigen. Hoffnung und Inspiration helfen, das zu tun, wofür bisher der Mut fehlte.",
         "Zeit für Kreativität, Veröffentlichungen und Auftritte, Kontakt zu Menschen, die inspirieren",
         "in den Wolken zu schweben und den Traum auf später zu verschieben",
         "Welchen Traum kann ich in diesem Monat in einen ersten konkreten Schritt verwandeln?",
         "träumen und Träume in konkrete Schritte verwandeln"),
    18: ("Ein Monat der Gefühle, der Intuition und innerer Entdeckungen. Vieles ist jetzt verborgen oder nicht ganz klar: Menschen sagen nicht alles, Informationen können unvollständig sein. Dafür funktionieren Bauchgefühl, Träume und der erste Eindruck gut.",
         "auf sich hören, Gedanken und Träume aufschreiben, Fakten prüfen, mehr Schlaf und Ruhe",
         "Entscheidungen aus Angst oder Kränkung, Vermutungen, sich selbst verrückt zu machen",
         "Was sagt mir meine Intuition, wenn ich die Angst beiseitelasse?",
         "sich selbst vertrauen und Fakten prüfen, bevor man entscheidet"),
    19: ("Ein Monat der Freude und des Erfolgs. Zeit, sich zu zeigen, die eigenen Talente sichtbar zu machen und andere zu inspirieren. Gut für Projekte, Familie, Freundschaften und alles, was mit Freude getan wird.",
         "Treffen mit Freunden, Kreativität, Sonne und Bewegung, Dankbarkeit für Erfolge",
         "Ausbrennen und dem Wunsch, ständig im Mittelpunkt zu stehen",
         "Was kann ich aus Freude mit anderen teilen, statt etwas beweisen zu wollen?",
         "sich zeigen und Freude teilen"),
    20: ("Ein Monat des Erwachens und einer neuen Stufe. Wichtig ist zu verstehen, was wirklich das Eigene ist und was fremde Erwartungen sind. Themen von Familie und Herkunft treten in den Vordergrund: Gespräche mit Älteren, Versöhnung mit der Vergangenheit.",
         "ein Gespräch mit den Eltern oder Älteren, Familiengeschichten, ein ehrlicher Blick auf die eigenen Wünsche",
         "nach fremden Erwartungen zu leben, die Vergangenheit zu verurteilen, statt sich mit ihr zu versöhnen",
         "Was von dem, was ich tue, ist wirklich meins, und was habe ich von anderen übernommen?",
         "klären, was wirklich das Eigene ist, und sich mit der Vergangenheit versöhnen"),
    21: ("Ein Monat der Ganzheit und der Erweiterung. Ein großer Abschnitt geht zu Ende, und der Weg auf eine neue Stufe öffnet sich: Reisen, neue Menschen, weite Pläne. Gut, über das Gewohnte hinauszuschauen.",
         "abgeschlossene Aufgaben, neue Bekanntschaften, Reisen, Pläne für die Zukunft",
         "sich zu verzetteln und Neues zu beginnen, ohne Begonnenes abzuschließen",
         "Welchen Abschnitt schließe ich ab, und wohin möchte ich als Nächstes?",
         "Begonnenes abschließen und den Horizont erweitern"),
    22: ("Ein Monat der Leichtigkeit und eines neuen Weges. Man möchte neu anfangen, Neues ausprobieren und leichter leben. Gut für spontane Entscheidungen, Spiel und alles, was Freiheit zurückgibt.",
         "neue Erfahrungen, Spontaneität, Humor, weniger unnötige Verpflichtungen",
         "Verantwortungslosigkeit und Entscheidungen ohne Blick auf die Folgen",
         "Was würde ich tun, wenn ich mir erlauben würde, leichter zu leben?",
         "Neues leicht, aber bewusst ausprobieren"),
}

# Луна и Солнце: вводная фраза (что ведёт в этом месяце), по 3 варианта; выбирается по номеру месяца
MS_LEAD = {
    "strong": ("Die äußeren Umstände sind in diesem Monat stärker als innere Zweifel: Die Welt kommt Ihnen eher entgegen, wenn Sie handeln.",
               "Ein Monat, in dem innerer Zustand und äußere Aufgaben sich gegenseitig stützen und vieles leichter gelingt als sonst.",
               "Dieser Monat gibt Kraft und Rückenwind von außen: gut, auf Menschen zuzugehen und Aufgaben anzupacken."),
    "mild": ("Ein eher ruhiger Monat mit einem leichten Übergewicht bei äußeren Aufgaben.",
             "Ein gleichmäßiger Monat: Kraft ist da, aber ohne große Reserve, deshalb ist es wichtig, sich nicht zu verzetteln.",
             "Ein Monat ohne starke Schwankungen: gut, das Geplante im gewohnten Tempo zu erledigen."),
    "zero": ("Ein Monat des vollkommenen Gleichgewichts zwischen innen und außen.",
             "Ein Monat, in dem Inneres und Äußeres im Gleichgewicht sind: Gut gelingt, was ruhig getan wird.",
             "Ein gleichmäßiger und ruhiger Monat, gut, um Pläne zu überdenken."),
    "low": ("Ein Monat mit einem leichten Übergewicht beim inneren Leben: Gefühle und Familie sind wichtiger als äußere Aufgaben.",
            "Ein ruhiger Monat mit etwas weniger Kraft als sonst: lieber nichts Zusätzliches übernehmen.",
            "Ein Monat, in dem die Aufmerksamkeit nach innen geht: gut, auf sich und die Liebsten zu hören."),
    "care": ("Das innere Leben ist in diesem Monat wichtiger als das äußere: Gefühle und Familienthemen stehen im Vordergrund, äußere Aufgaben gehen langsamer voran.",
             "Ein Monat mit weniger Kraft als sonst, in dem es wichtig ist, sich zu schonen: Äußere Aufgaben können warten.",
             "Dieser Monat bittet ums Langsamerwerden: mehr Selbstfürsorge und weniger neue Verpflichtungen."),
}
MS_TAIL = {
    "strong": ("Sie können sich gönnen, was Sie sich schon lange wünschen.", "Eine gute Zeit für mutige Schritte.",
               "Nutzen Sie den Rückenwind des Monats für Wichtiges."),
    "mild": ("Legen Sie Wichtiges auf die starken Tage des Monats.", "Halten Sie Ihr gewohntes Tempo.", "Gut, Begonnenes zu Ende zu bringen."),
    "zero": ("Ohne abrupte Schritte fügt sich alles besser.", "Gut, die Pläne für die nächsten Monate zu überdenken.",
             "Ruhe ist jetzt der beste Helfer."),
    "low": ("Mehr Erholung und Zeit mit Ihren Liebsten.", "Große Entscheidungen lieber noch einmal überdenken.", "Überlasten Sie sich nicht."),
    "care": ("Verhandlungen und große Anschaffungen besser auf einen starken Monat verschieben.", "Gut für Zuhause, Erholung und Regeneration.",
             "Schonen Sie Kraft und Gesundheit, Wichtiges kann warten."),
}

# Месяц в вашем году
PM_LINK = {1: "als neue Seite: eine gute Zeit, das zu beginnen, was schon lange wartet",
           2: "über Beziehungen und Vereinbarungen",
           3: "über Wissen, Reisen und die Chance, sich zu zeigen",
           4: "über Arbeit und Ordnung: Jetzt legen Sie den Grundstein für Ergebnisse",
           5: "über neue Menschen und Veränderungen",
           6: "über Liebe, Fürsorge und das Zuhause",
           7: "eher nach innen: ein Monat, um auf sich zu hören",
           8: "über Geld, Entscheidungen und Ergebnisse",
           9: "über das Abschließen: Zeit, Überholtes zu beenden"}
EN_MS = {
    ("up", 1): ("Die Energie beginnt gerade zu wachsen, und der Monat ist stark: Nutzen Sie den Rückenwind für erste Schritte, ohne sich zu überlasten.",
                "Die Energie wächst, und der Monat ist stark: eine gute Zeit, Großes anzupacken.",
                "Der Aufschwung ist auf seiner Höhe, und der Monat ist stark: einer der besten Monate des Jahres für einen großen Schritt."),
    ("up", 0): ("Die Energie wächst langsam, der Monat ist ruhig: Gehen Sie gelassen Schritt für Schritt.",
                "Die Energie wächst, der Monat ist ruhig: Sie können nach und nach neue Aufgaben hinzunehmen.",
                "Viel Kraft, ein ruhiger Monat: eine gute Zeit, das in diesem Jahr Begonnene zum Ergebnis zu bringen."),
    ("up", -1): ("Die Energie beginnt gerade zu wachsen, doch der Monat bittet ums Kräfteschonen: Haben Sie Geduld und sammeln Sie Kraft.",
                 "Nach der Energiekurve ist mehr Kraft da, doch der Monat bittet, sie zu schonen: Lenken Sie die wachsende Energie auf Lernen und innere Arbeit statt auf äußere Aufgaben.",
                 "Viel Kraft, doch der Monat bittet um eine Pause: Bringen Sie Begonnenes zu Ende, Neues hat bis zum nächsten Monat Zeit."),
    ("down", 1): ("Noch ist genug Kraft da, und der Monat ist stark: genau die richtige Zeit für das Wichtigste.",
                  "Die Energie nimmt ab, doch der Monat ist stark und unterstützt Sie: Nutzen Sie ihn für wichtige Aufgaben.",
                  "Die Energie des Lebensjahres ist am Tiefpunkt, doch der Monat ist stark: Packen Sie Wichtiges an, aber ohne Überlastung."),
    ("down", 0): ("Noch ist genug Kraft da, der Monat ist ruhig: Erledigen Sie Wichtiges im gewohnten Tempo.",
                  "Die Energie nimmt langsam ab, der Monat ist ruhig: Wählen Sie das Wichtigste und verzetteln Sie sich nicht.",
                  "Die Energie ist im Abschwung, der Monat ist ruhig: ein gelassenes Tempo und mehr Pausen."),
    ("down", -1): ("Noch reicht die Kraft, doch der Monat bittet, sie zu schonen: Gehen Sie keine neuen Verpflichtungen ein.",
                   "Die Energie nimmt ab, und der Monat bittet ums Kräfteschonen: Zeit, langsamer zu werden und gut für sich zu sorgen.",
                   "Der Tiefpunkt der Energie und ein Monat, der ums Kräfteschonen bittet: mehr Erholung, Großes verschieben."),
    ("flat", 1): ("Die Kraft ist gleichmäßig, und der Monat ist stark: Sie können etwas mehr als sonst übernehmen.",) * 3,
    ("flat", 0): ("Die Kraft ist gleichmäßig, und der Monat ist ruhig: Halten Sie Ihr gewohntes Tempo.",) * 3,
    ("flat", -1): ("Die Kraft ist gleichmäßig, doch der Monat bittet, sie zu schonen: Gehen Sie es langsamer an und ruhen Sie mehr.",) * 3,
}
CLOSE = ("Legen Sie Wichtiges auf die günstigen Tage aus der Liste unten, den 10., 20. und 30. lassen Sie für Erholung.",
         "Wählen Sie für wichtige Aufgaben die günstigen Tage aus der Liste unten; am 10., 20. und 30. besser keine großen Entscheidungen.",
         "Gleichen Sie Ihre Pläne mit der Datumsliste unten ab: günstige Tage für Wichtiges, Ruhetage für Erholung.")


SUM_TONE = {2: "Ein starker Monat zum Handeln.", 1: "Ein guter Monat, um voranzukommen.", 0: "Ein Monat des Gleichgewichts.",
            -1: "Ein ruhiger Monat.", -2: "Ein Monat für ein schonendes Tempo."}


def task_month(ma):
    t, h, a, q, _ = ARC_M[ma]
    return (f"<b>Monatsthema: „{PLAIN[ma]}“</b>\n{t}\n<i>Was hilft:</i> {h}.\n<i>Lieber vermeiden:</i> {a}.\n<i>Frage des Monats:</i> {q}")


def ms_month(x, s):
    """Луна и Солнце для месяца: вводная, советы по числам, вывод. Варианты чередуются по месяцам."""
    df = x["df"]
    cat = "strong" if df >= 3 else "care" if df <= -3 else "mild" if df > 0 else "low" if df < 0 else "zero"
    return (f"<b>Mond und Sonne: {kind(df)}</b>\n" + MS_LEAD[cat][s.month % 3] + " "
            + ms_rec(df, x["su"], x["mo"]) + " " + MS_TAIL[cat][(s.month + 1) % 3])


def month_year(bd, s, x):
    """Месяц в вашем году: личный год, задача года и все методы месяца вместе."""
    e0, e1, tr = energy_trend(bd, s)
    k = life_month(bd, s)
    py = C.personal_year(bd, s.year)
    yt = C.year_task(bd, C.last_birthday(bd, s).year)
    sms = 1 if x["df"] >= 3 else (-1 if x["df"] <= -3 else 0)
    spm = 1 if x["pm"] in PM_ACTIVE else (-1 if x["pm"] in PM_INNER else 0)
    sen = (1 if tr == "up" and k >= 4 else -1 if tr == "down" and k >= 4 else 0)
    sc = max(-2, min(2, sms + spm + sen))
    L = [f"<b>{SUM_TONE[sc]}</b> Ihr persönliches Jahr {py} „{low(DD.VED[py][0])}“ und Ihr Jahresthema „{PLAIN[yt]}“ zeigen sich in diesem Monat {PM_LINK[x['pm']]}. Das Monatsthema „{PLAIN[x['ma']]}“ zeigt, wie: {ARC_M[x['ma']][4]}.",
         EN_MS[(tr, sms)][min(2, k // 4)]]
    if spm == 1 and sms == -1:
        L.append("Der persönliche Monat ruft zum Handeln, Mond und Sonne bitten ums Kräfteschonen: Handeln Sie in kleinen Schritten und mit Pausen.")
    elif spm == -1 and sms == 1:
        L.append("Mond und Sonne geben Kraft, der persönliche Monat ist nach innen gerichtet: Nutzen Sie die Energie für Lernen, Ordnung und Abschlüsse statt für große Starts.")
    L.append(CLOSE[s.month % 3])
    return "\n".join(L)


def month_info(bd, d):
    """Данные календарного месяца для даты d."""
    pm = C.personal_month(bd, d)
    ma = C.r22(C.year_task(bd, d.year) + d.month)
    _, (mo, su, df) = C.moon_sun(bd, d)
    return dict(pm=pm, ma=ma, mo=mo, su=su, df=df)


def day_energy(bd, d):
    return C.day_task(bd, d), C.personal_day(bd, d)


# Завтрашний день для вопроса о планах: понятное описание для каждого личного дня
TMR_GOOD = {
    1: "Ein günstiger Tag für Neuanfänge: gut, um Neues anzupacken, Menschen kennenzulernen und Ideen aufzuschreiben. Nehmen Sie sich auch etwas Zeit für sich.",
    2: "Ein günstiger Tag für Begegnungen mit Ihren Liebsten und Kollegen: Treffen, offene Gespräche, gemeinsame Vorhaben. Ein guter Tag, um sich selbst und andere besser zu verstehen.",
    3: "Ein günstiger Tag für Lernen und Bewegung: Neues erfahren, unterwegs sein, Menschen treffen, Ungewohntes ausprobieren. Gut, um etwas voranzubringen, das lange stillstand.",
    4: "Ein günstiger Tag für ruhige Arbeit und Ordnung: Aufgeschobenes erledigen, Aufgaben und Unterlagen sortieren, sich bewegen oder Sport treiben. Alles, was Schritt für Schritt getan wird, gelingt besser.",
    5: "Ein günstiger Tag für Austausch und neue Kontakte: Anrufe, Treffen, Gespräche, das eigene Vorhaben weiterbringen. Wichtige Fragen lassen sich im Gespräch leichter klären.",
    6: "Ein günstiger Tag für Freude und Ihre Liebsten: Erholung, Zeit mit der Familie, Schönes und Genuss. Gut, um für sich zu sorgen und denen, die Sie lieben, eine Freude zu machen.",
    7: "Ein günstiger Tag für Ruhe und Zeit mit sich selbst: Spaziergang, Lesen, Übungen, ruhige Arbeit ohne Hektik. An solchen Tagen kommen oft gute Ideen.",
    8: "Ein günstiger Tag, um Ergebnisse zu erreichen: gut, eine wichtige Aufgabe abzuschließen, sich um Arbeit oder Geldfragen zu kümmern. Wer ruhig und beständig vorgeht, schafft sogar, was schwierig schien.",
    9: "Ein günstiger Tag für Abschlüsse: Bilanz ziehen, Begonnenes beenden, Überflüssiges loslassen. Gut, jemandem zu helfen oder einfach Danke zu sagen.",
}


def tomorrow_hint(bd, d):
    if d.day in ZERO:
        return (f"Morgen, {WDl[d.weekday()]}, {d.day}. {MNg[d.month]}, ist ein <b>Ruhetag</b> 🔴: Planen Sie nichts Wichtiges, lieber leichte Aufgaben und Erholung.")
    n, p = day_energy(bd, d)
    t = f"Morgen, {WDl[d.weekday()]}, {d.day}. {MNg[d.month]}: <b>{DAYN[p]}</b>.\n{TMR_GOOD[p]}"
    if is_good(d):
        t += "\n🖋 Günstiger Tag für Verträge, Dokumente, große Anschaffungen, Reisen und die Planung von Operationen."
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
    nb = next_birthday(bd, d)
    vt, va, vb = DD.VED[py]
    t, ta, tb = DD.YARC[yt]
    return (
        f"📅 <b>Ihr Jahr {d.year}, {du['name']}</b>\n<i>Berechnet aus Ihrem Geburtsdatum, auf vier verschiedenen Wegen. Merken müssen Sie sich nichts davon: An das Wichtige erinnere ich Sie jeden Tag.</i>\n<i>Das persönliche Jahr läuft nach dem Kalender, von Januar bis Dezember. Jahresthema, Mond und Sonne und Kraftkurve laufen nach dem Lebensjahr: vom Geburtstag am {lb:%d.%m.%Y} bis zum nächsten am {nb:%d.%m.%Y}.</i>\n\n<b>1. Ihr persönliches Jahr ({py}): {vt}</b>\n{va}\n<i>Darauf kommt es an:</i> {vb}\n\n<b>2. Ihr Jahresthema: „{PLAIN[yt]}“</b> (seit Ihrem Geburtstag am {lb:%d.%m.%Y})\n{ta}\n<i>Darauf kommt es an:</i> {tb}\n\n<b>3. Mond und Sonne</b>\nIn Ihrem jetzigen Lebensjahr (bis {nb - timedelta(days=1):%d.%m.%Y}): {low(ms_rec(df))}\nIm {MNp[d.month]} ({kind(df2)}): {low(ms_rec(df2, su2, mo2))}\n\n<b>4. Ihre Kraftkurve</b>\n{energy_rec(e0, e1, bd, d)}\n\n"
        + ("Ab jetzt bekommen Sie jeden Abend eine kurze Nachricht: wie Ihr morgiger Tag gestimmt ist und was ihm guttut." if du.get("day_when") == "pm"
           else "Ab jetzt bekommen Sie jeden Morgen eine kurze Nachricht: wie Ihr Tag gestimmt ist und was ihm guttut.")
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
        return f"{s.day}. {MNg[s.month]}"
    if s.month == e.month:
        return f"{s.day}.–{e.day}. {MNg[s.month]}"
    return f"{s:%d.%m}–{e:%d.%m}"


def pm_second(du, s, pm):
    """Второй вариант текста личного месяца: на полгода и год, когда это число уже было за срок (чередуем 1 и 2)."""
    if not du["paid_from"] or tariff_months(du) < 6:
        return False
    m, n = date(du["paid_from"].year, du["paid_from"].month, 1), 0
    while m < date(s.year, s.month, 1):
        if C.personal_month(du["bd"], m) == pm:
            n += 1
        m = add_months(m, 1)
    return n % 2 == 1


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
        n = f"📌 <b>{seg_title(s, e)}</b>: persönlicher Monat {x['pm']} · {DD.PM[x['pm']][0]}, Monatsaufgabe „{PLAIN[x['ma']]}“, {kind(x['df'])}."
        if s.month == 1 and s.day == 1:
            py = C.personal_year(bd, s.year)
            n += f"\n🎆 Am 1. Januar beginnt Ihr <b>persönliches Jahr {py} · {DD.VED[py][0]}</b>."
        notes[segs[0] if s < segs[0][0] else segs[-1]] = (s < segs[0][0], n)
    one = len(segs) == 1
    head = (f"🗓 <b>Ihr {MN[start.month]} {start.year}, {name}</b>" if one and start.day == 1 else
            f"🗓 <b>Ihr Monat vom {start.day}. {MNg[start.month]} bis {end.day}. {MNg[end.month]}, {name}</b>")
    msgs = []
    first_pm = None
    for i, (s, e) in enumerate(segs, 1):
        x = month_info(bd, s)
        first_pm = first_pm or x["pm"]
        pt, ptx = DD.PM[x["pm"]]
        v2 = pm_second(du, s, x["pm"])
        if v2:
            ptx = DD.PM2[x["pm"]]
        title = (DD.ME2 if v2 else DD.ME)[x["pm"]][0]
        ya = DD.YARC[x["ma"]]
        part = (head + f"\n<b>{title}</b>\n\n") if one else (
            (head + "\n\n" if i == 1 else "") + f"<b>Teil {i} · {seg_title(s, e)}: {low(title)}</b>\n\n")
        if s.month == 1 and s.day == 1:
            py = C.personal_year(bd, s.year)
            part += f"🎆 Am 1. Januar beginnt Ihr <b>persönliches Jahr {py} · {DD.VED[py][0]}</b>.\n{DD.VED[py][1]}\n\n"
        part += (f"<b>Ihr persönlicher Monat ({x['pm']}): {pt}</b>\n{ptx}\n\n"
                 + task_month(x["ma"]) + "\n\n" + ms_month(x, s))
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
    en = f"⚡ <b>Ihre Energie in diesem Monat</b>\n{energy_month(bd, start)}"
    bday = C.last_birthday(bd, end)
    if start < bday <= end:
        e2 = C.energy(bd, age + 2)
        en += (f"\n\n🎂 Ab dem {bday:%d.%m}, Ihrem Geburtstag, beginnt ein neues Lebensjahr: Jahresthema „{PLAIN[C.year_task(bd, bday.year)]}“, Energie: {low(DD.EG[e1][0])}"
               + (", die Kräfte wachsen." if e2 > e1 else (", die Kräfte nehmen ab." if e2 < e1 else ".")))
    en += "\n\n🔗 <b>Der Monat in Ihrem Jahr</b>\n" + month_year(bd, start, month_info(bd, start))
    t, goals, man = (DD.ME2 if pm_second(du, start, first_pm) else DD.ME)[first_pm]
    en += "\n\n🎯 <b>Fokus des Monats</b>\n" + "\n".join("▫️ " + g for g in goals)
    en += f"\n\n💛 <b>Leitsatz des Monats</b>\n<i>„{man}“</i>"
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
    dt = (f"📅 <b>Termine {('im ' + MNg[start.month]) if one else 'im Zeitraum'}</b>\n\n🖋 <b>Allgemein günstige Tage:</b> {', '.join(good) or 'in diesem Zeitraum keine'}\nGut geeignet für:\n{GOOD_USE}\n\n👤 <b>An diesen Tagen wird empfohlen:</b>\n"
          + "\n".join(f"• <b>{lab}:</b> {', '.join(groups[k])}" for k, lab in CATS if groups[k])
          + (f"\n🔴 <b>Ruhetage, nichts Wichtiges planen:</b> {', '.join(zero)}" if zero else ""))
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
        rows.append(f"{mark(x['df'])} <b>{nm}</b>{part}: {low(DD.PM[x['pm']][0])}. <i>Tipp:</i> {ms_advice(x['df'])}.")
        (strong if x["df"] >= 3 else care if x["df"] <= -3 else []).append(MN[s.month])
    j = lambda l: ", ".join(dict.fromkeys(l)) if l else "keine"
    return (f"🗺 <b>Ihre Monate vom {start:%d.%m.%Y} bis {end:%d.%m.%Y}, {du['name']}</b>\n\n" + "\n\n".join(rows) +
            f"\n\n★ starker Monat ○ ausgeglichen ● Kräfte schonen\n\n<b>Am stärksten:</b> {j(strong)}. Hier Wichtiges beginnen, verhandeln, starten.\n<b>Kräfte schonen:</b> {j(care)}. Weniger Risiken, mehr Fürsorge für Gesundheit und Erholung; Wichtiges besser in die starken Monate legen.\n\nDen Plan für jeden nächsten Monat bekommen Sie am {start.day}. des Monats.")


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
    return f"{s.day}. {MNg[s.month]} – {e.day}. {MNg[e.month]}"


SPHERES = ["💰 Geld und Beruf", "📚 Entwicklung und Lernen", "💪 Gesundheit und Energie", "❤️ Beziehungen, Familie, Liebste"]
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
    L = [f"📅 <b>Ihr Jahr vom {start:%d.%m.%Y} bis {end:%d.%m.%Y}, {name}</b>", ""]
    for y in range(start.year, end.year + 1):
        a, b = max(start, date(y, 1, 1)), min(end, date(y, 12, 31))
        py = C.personal_year(bd, y)
        vt, va, vb = DD.VED[py]
        L.append(f"<b>{y}: persönliches Jahr {py} · {vt}</b> ({a:%d.%m}–{b:%d.%m})")
        if (b - a).days > 60:
            L.append(f"{va}\n<i>Wichtig:</i> {vb}")
        L.append("")
    cuts = [start] + [date(y, bd.month, bd.day) for y in range(start.year, end.year + 1)
                      if start < date(y, bd.month, bd.day) <= end] + [end + timedelta(days=1)]
    L.append("<b>Abschnitte des Jahres</b> (sie wechseln am Geburtstag)")
    for a, b in zip(cuts, cuts[1:]):
        b = b - timedelta(days=1)
        lb = C.last_birthday(bd, a)
        yt = C.year_task(bd, lb.year)
        (_, _, df), _ = C.moon_sun(bd, a)
        age = C.age_on(bd, a)
        e0, e1 = C.energy(bd, age), C.energy(bd, age + 1)
        dr = "die Kräfte wachsen" if e1 > e0 else ("die Kräfte nehmen ab, achten Sie auf sich" if e1 < e0 else "die Kräfte sind ausgeglichen")
        L.append(f"<b>{a:%d.%m.%Y} – {b:%d.%m.%Y}</b>\n• Jahresthema „{PLAIN[yt]}“: {low(first_sentence(DD.YARC[yt][1]))}\n• Mond und Sonne: {low(ms_advice(df))}\n• Energie: {low(DD.EG[e0][0])}, {dr}")
    for y in range(start.year, end.year + 1):
        b = date(y, bd.month, bd.day)
        m0 = b - timedelta(days=31)
        if start <= m0 and b <= end + timedelta(days=1):
            L.append(f"\n<b>Der Monat vor Ihrem Geburtstag ({m0:%d.%m} – {b - timedelta(days=1):%d.%m}):</b> Zeit, Bilanz zu ziehen und Kraft zu sammeln, große Starts lieber danach.")
    msgs = ["\n".join(L), overview_text(du, start, end)]
    # 3. кварталы
    Q = ["🧭 <b>Ihre Quartale</b>", ""]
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
        head = ("starkes Quartal, Zeit für einen Sprung nach vorn" if strong >= 2 else "Quartal zum Kräfteschonen, ohne Risiken" if care >= 2
                else "starke Monate und Monate zur Erholung" if strong and care else "ausgeglichenes Quartal")
        Q.append(f"<b>{i // 3 + 1}. {qa:%d.%m} – {qb:%d.%m}:</b> {head}\n   " + " · ".join(marks))
    Q += ["", "Ein Ziel für die ganze Laufzeit können Sie unter „🎯 Meine Ziele“ setzen: Ich helfe Ihnen, es in Etappen nach Monaten, in Wochen und Schritte nach der Energie der Tage zu teilen. Am Ende jeder Woche und jedes Monats ziehen wir Bilanz."]
    msgs.append("\n".join(Q))
    msgs.append(f"📌 <b>Was Sie das ganze Jahr bekommen</b>\n• jeden Tag: Morgen und Abend\n• montags: Bilanz der letzten Woche und Überblick über die neue\n• am {start.day}. jedes Monats: der Monatsplan\n• am Wochenende: Wochenbilanz und Plan der Schritte zu Ihrem Ziel\n• am {bd.day}. {MNg[bd.month]}: Glückwunsch und Ihr neuer Jahresabschnitt\n• am Ende der Laufzeit: Bilanz des Jahres\n\nDas ganze Jahr finden Sie immer unter „📅 Mein Jahr“.")
    return msgs


def birthday_text(du, d):
    bd = du["bd"]
    yt = C.year_task(bd, d.year)
    age = C.age_on(bd, d)
    e0, e1 = C.energy(bd, age), C.energy(bd, age + 1)
    (_, _, df), _ = C.moon_sun(bd, d)
    return (f"🎂 <b>Alles Gute zum Geburtstag, {du['name']}!</b>\n\nHeute beginnt Ihr neues Lebensjahr.\n\n<b>Ihr Jahresthema: „{PLAIN[yt]}“</b>\n{DD.YARC[yt][1]}\n<i>Wichtig:</i> {DD.YARC[yt][2]}\n\n<b>Mond und Sonne in diesem Lebensjahr:</b> {kind(df).replace('starker Monat', 'starkes Jahr').replace('ausgeglichener Monat', 'ausgeglichenes Jahr').replace('Monat', 'Jahr')}. {cap(ms_advice(df))}.\n\n<b>Ihre Energie</b>\n{energy_rec(e0, e1, bd, d)}\n\nMöge dieses Jahr großzügig zu Ihnen sein 💛")


def week_text(du, mon):
    lines = []
    for i in range(7):
        d = mon + timedelta(days=i)
        if d.day in ZERO:
            lines.append(f"<b>{WDs[i]} {d.day}.</b> · 🔴 Ruhetag, nichts Wichtiges")
            continue
        n, p = day_energy(du["bd"], d)
        lines.append(f"<b>{WDs[i]} {d.day}.</b> · {DAYN[p]}: {low(dict(CATS)[p])}" + (" 🖋" if is_good(d) else ""))
    end = mon + timedelta(days=6)
    rng = f"{mon.day}.–{end.day}. {MNg[end.month]}" if mon.month == end.month else f"{mon.day}. {MNg[mon.month]} – {end.day}. {MNg[end.month]}"
    return (f"📆 <b>Ihre Woche {rng}</b>\nWofür sich jeder Tag eignet:\n\n" + "\n".join(lines) +
            "\n\n🖋 günstiger Tag für Verträge, Dokumente, große Anschaffungen, Reisen und die Planung von Operationen\n\nPlanen Sie Wichtiges auf den passenden Tag, dann geht es leichter.")


async def tasks_text(uid, d):
    rows = await db.day_tasks(uid, d)
    if not rows:
        return None
    return "\n".join(("✅ " if r["done"] else "▫️ ") + r["text"] for r in rows)


async def goals_text(uid, period):
    du = await db.day_user(uid)
    if not du or du["old_goals"] != "old":
        return None
    rows = await db.day_goals(uid, period)
    return "\n".join(("✅ " if r["done"] else "▫️ ") + r["text"] for r in rows) if rows else None


# ---------- оплата ----------
def offer_text():
    """Экран тарифов: что есть во всех тарифах «Мой день», ценность и возможный результат."""
    return ("🌿 <b>„Mein Tag“: Ihr Rhythmus an jedem Tag</b>\n\n<b>In jedem Tarif enthalten:</b>\n☀️ jeden Tag die Energie des Tages nach Ihrem Geburtsdatum und eine Affirmation: morgens oder schon am Vorabend, wie es Ihnen besser passt\n📝 bis zu drei Aufgaben pro Tag, passend zur Energie des Tages, und abhaken, was geklappt hat\n🙏 abends drei Dankbarkeiten\n🗓 eine ausführliche Beschreibung jedes bezahlten Monats: Thema, Aufgabe, starke und ruhige Tage, Termine für Wichtiges\n🎯 ein Ziel für Ihre Laufzeit, aufgeteilt in Etappen, Wochen und Schritte an passenden Tagen\n📒 Notizen, 📆 Wochen- und Monatsbilanzen\n\n<b>Der Wert:</b> 10–15 Minuten am Tag für sich selbst. Sie leben nicht mehr „auf Autopilot“ und merken, wie Ihr Tag ist und was Sie selbst wirklich wollen.\n\n<b>Wenn Sie es täglich nutzen,</b> landen Aufgaben öfter auf passenden Tagen und fallen leichter, und nach einigen Wochen wird Ihr eigener Rhythmus sichtbar: wann handeln, wann ausruhen.\n\n3 Monate, ein halbes Jahr und ein Jahr: Einmalkauf, ohne automatische Abbuchungen."
            + (" Einen Monat können Sie einmalig oder mit automatischer Verlängerung bezahlen." if SUB_ON else "") + "\n\nWählen Sie die Laufzeit 👇")


def _eur(p):
    try:
        return float(str(p).replace(",", "."))
    except ValueError:
        return 0


def term_desc(t):
    """Чем отличается выбранный срок: коротко, без повторения общего списка."""
    if t == "m":
        return ("Ein guter Einstieg, um Ihren Rhythmus zu spüren. In einem Monat kann die Gewohnheit entstehen, den Tag mit dem Wissen zu beginnen, wie er ist, und es wird sichtbar, an welchen Tagen Aufgaben leichter gehen.")
    if t == "3m":
        return ("Drei Monate reichen meist, damit eine neue Gewohnheit zur eigenen wird. Ein Ziel für drei Monate mit Etappen nach Monaten: Sie können den ganzen Weg zu einem spürbaren Ziel gehen.\n📄 Mit PDF: persönlicher Plan für drei Monate zum Ausdrucken.")
    if t == "6m":
        return ("Dazu Quartals- und Halbjahresbilanzen und Ihre Kraftkurve nach Lebensjahr. Starke Monate nutzen Sie für den großen Schritt, in ruhigen schonen Sie Ihre Kräfte. Es können spürbar mehr Dinge zu Ende gebracht werden.\n📄 Mit PDF: persönlicher Plan für ein halbes Jahr.")
    c = round(_eur(OPT["den_y"]["price"]) * 100 / 365)
    return (f"Weniger als {c + 1} Cent am Tag. Das ganze Jahr nach vier Methoden, alle 12 Monate, Bilanzen für Quartale, Halbjahr und Jahr, zum Geburtstag die Aufgabe des neuen Lebensjahres. Ein großes Ziel kann Schritt für Schritt erreicht werden, und unter „📖 Mein Weg“ sehen Sie Ihr ganzes Jahr.\n📄 Jahr + persönlicher Plan als PDF: {OPT['den_yp']['price']} €. Der Bot erinnert Sie täglich, der Plan gibt Tiefe und Platz, um von Hand zu schreiben.")


PDF_ONLY = ("📄 <b>Nur PDF, ohne Bot · {price} €</b>\n\nPersönlicher Jahresplan zum Ausdrucken: Ihr Jahr nach vier Methoden, 12 Monate, Kraftkurve, Affirmationen, Seiten für Dankbarkeiten. Ohne tägliche Nachrichten.\n\nWenn ein Plan ohne Erinnerungen bei Ihnen eher in der Schublade landet, wählen Sie lieber „Jahr + PDF“: Dann erinnert Sie der Bot jeden Tag.\n\nWir erstellen den Plan und schicken ihn innerhalb von 3 Werktagen hierher.")


def offer_kb(uid):
    rows = []
    for t, lab, k, kp in TERMS:
        if OPT[k]["url"] or (kp and OPT[kp]["url"]):
            rows.append([Btn(f"{lab} · {OPT[k]['price']} €", callback_data=f"den:term:{t}")])
    if OPT["den_pdf"]["url"]:
        rows.append([Btn(f"📄 Nur PDF, ohne Bot · {OPT['den_pdf']['price']} €", callback_data="den:pdfonly")])
    if LANG == "ru" and any(pay_link(k)[0] for k in EXTRA_PAY):  # консультации только по-русски
        rows.append([Btn("✨ Mit persönlicher Beratung", callback_data="den:cons")])
    return Kb(rows) if rows else None


def cons_msg():
    """Тарифы с консультацией внутри тарифов «Мой день»."""
    txt = ("✨ <b>Mit persönlicher Beratung</b>\n\n(Beratungen gibt es nur auf Russisch.)")
    labels = {"full": "Plan + Beratung · 213 €", "plus": "Plan + Beratung + Begleitung · 402 €",
              "kons": "Beratung ohne Plan · 159 €"}
    rows = [[Btn(labels[k], callback_data=f"den:pay:{k}")] for k in EXTRA_PAY if pay_link(k)[0]]
    rows.append([Btn("◀️ Zurück", callback_data="den:offer")])
    return txt, Kb(rows)


def term_msg(t, uid):
    _, lab, k, kp = next(x for x in TERMS if x[0] == t)
    if not kp:
        rows = [[Btn(f"💳 Einmalig · {OPT[k]['price']} €", callback_data=f"den:pay:{k}")]]
        txt = f"<b>{lab}</b> · {OPT[k]['price']} €\n\n{term_desc(t)}\n\n💳 <b>Einmalig</b>: Sie zahlen einmal, ohne Abbuchungen. 3 Tage vor dem Ende erinnere ich Sie."
        if SUB_ON:
            rows.append([Btn(f"🔄 Automatisch · {OPT['den_msub']['price']} € im Monat", callback_data="den:subinfo")])
            txt += "\n🔄 <b>Automatisch</b>: verlängert sich jeden Monat, 3 Tage vor der Abbuchung sage ich Bescheid, kündigen können Sie jederzeit."
        rows.append([Btn("◀️ Zurück", callback_data="den:offer")])
        return (txt + "\n\nKehren Sie nach der Zahlung in den Bot zurück, der Zugang öffnet sich sofort.", Kb(rows))
    rows = []
    if OPT[k]["url"]:
        rows.append([Btn(f"Ohne PDF · {OPT[k]['price']} €", callback_data=f"den:pay:{k}")])
    if OPT[kp]["url"]:
        rows.append([Btn(f"Mit PDF · {OPT[kp]['price']} €", callback_data=f"den:pay:{kp}")])
    rows.append([Btn("◀️ Zurück", callback_data="den:offer")])
    return (f"<b>{lab}</b> · {OPT[k]['price']} €\n\n{term_desc(t)}\n\nMöchten Sie für diese Laufzeit einen persönlichen Plan als PDF zum Ausdrucken dazunehmen? {cap(PDF_PAGES[OPT[k]['months']])}: Monate, Wochen, Tage, Affirmationen und Tagebuch. Wir erstellen ihn und schicken ihn innerhalb von 3 Werktagen hierher.\n\nKehren Sie nach der Zahlung in den Bot zurück, der Zugang öffnet sich sofort.", Kb(rows))


SUB_INFO = ("🔄 <b>„Mein Tag“ mit automatischer Verlängerung</b>\n\n• {price} € im Monat\n• <b>verlängert sich automatisch</b> jeden Monat, bis Sie kündigen\n• 3 Tage vor der Abbuchung erinnere ich Sie: wann und wie viel abgebucht wird\n• kündigen können Sie jederzeit: „Mein Tag“ → „🔄 Meine Verlängerung“. Der bezahlte Monat bleibt bis zum Ende\n\nMit „Abschließen“ stimmen Sie der monatlichen Abbuchung zu.")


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
                    await _send(ctx, uid, f"🔄 Ihr Abo wurde bis {pe:%d.%m.%Y} verlängert. Danke, dass Sie dabei sind 💛")
            if canc != du["sub_cancel"]:
                await db.day_set(uid, sub_cancel=canc)
            if not canc and pe - d == timedelta(days=3) and du["sub_reminded"] != pe:
                await db.day_set(uid, sub_reminded=pe)
                await _send(ctx, uid, f"🔄 In 3 Tagen, am <b>{pe:%d.%m.%Y}</b>, verlängert sich Ihr Abo „Mein Tag“ um einen Monat, abgebucht werden <b>{OPT['den_msub']['price']} €</b>.\n\nWenn alles passt, müssen Sie nichts tun.",
                            Kb([[Btn("👍 Gut", callback_data="den:subok")], [Btn("Verlängerung kündigen", callback_data="den:subcancel")]]))
        elif st in ("canceled", "unpaid", "incomplete_expired"):
            await db.day_set(uid, sub_id=None, sub_cancel=False, plan_key="den_m")
            await notify_admins(ctx, f"❌ «Мой день»: подписка {du['name']} (ID {uid}) закончилась ({st})")
        elif st == "past_due":
            await notify_admins(ctx, f"⚠️ «Мой день»: не прошло списание у {du['name']} (ID {uid}), Stripe попробует ещё раз")


def sub_status_text(du):
    if not du["sub_id"]:
        return "🔄 Die automatische Verlängerung wird noch eingerichtet, das dauert meist bis zu einer Stunde. Schauen Sie bitte etwas später noch einmal."
    if du["sub_cancel"]:
        return f"🔄 Die Verlängerung ist gekündigt. „Mein Tag“ läuft bis {du['paid_until']:%d.%m.%Y}, danach wird nichts mehr abgebucht."
    return f"🔄 Abo aktiv: {OPT['den_msub']['price']} € im Monat. Nächste Abbuchung am {du['paid_until']:%d.%m.%Y}."


ABOUT = (
    "🌿 <b>„Mein Tag“: 10–15 Minuten am Tag nur für Sie</b>\n\n<b>Kennen Sie das?</b>\nIm Januar ist der Kalender voller guter Vorsätze, im Februar liegt er in der Schublade. Das hat nichts mit Faulheit zu tun: Ein Plan auf Papier meldet sich einfach nicht von selbst. „Mein Tag“ schon. Er kommt morgens und abends zu Ihnen aufs Handy und holt Sie freundlich zu dem zurück, was Ihnen wirklich wichtig ist.\n\n<b>Was steckt dahinter?</b>\nNicht jeder Tag ist gleich. An manchen Tagen geht alles leicht von der Hand, an anderen fehlt die Kraft. Aus Ihrem Geburtsdatum lässt sich ablesen, wie Ihre Tage, Monate und Jahre gestimmt sind. Wer das weiß, kann klüger planen: Wichtiges an starken Tagen, Ruhe an ruhigen.\n\n<b>Was Sie bekommen</b>\n☀️ <b>Morgens:</b> wie Ihr Tag gestimmt ist, wofür er sich eignet und womit Sie lieber warten.\n🙏 <b>Dankbarkeit:</b> drei Dinge, für die Sie dankbar sind. Klingt einfach, verändert aber mit der Zeit den Blick auf den Alltag.\n📝 <b>Abends:</b> kurz abhaken, was geklappt hat, und höchstens 3 Dinge für morgen vornehmen, passend zur Stimmung des nächsten Tages. Keine endlosen Listen.\n🗓 <b>Ihr Monat und Ihr Jahr:</b> welche Zeiten gut für Neues sind und wann Sie sich schonen sollten.\n🎯 <b>Ziele und 📒 Notizen:</b> Ideen und Vorhaben an einem Ort, mit Erinnerung, damit nichts verloren geht.\n\n<b>Was sich für Sie ändern kann</b>\n• Sie kennen Ihren eigenen Rhythmus und machen sich an schwachen Tagen keine Vorwürfe mehr.\n• Wichtige Dinge fallen leichter, weil Sie sie auf passende Tage legen.\n• Jeden Tag ist etwas erledigt, und nach einem Monat sehen Sie schwarz auf weiß, wie viel Sie geschafft haben.\n• Sie bleiben dran, nicht mit eiserner Disziplin, sondern weil der Bot Sie freundlich erinnert.\n\n<b>Für wen?</b>\nFür alle, die nicht mehr nur hinterherhetzen wollen, die schon oft mit Plänen angefangen und wieder aufgehört haben und die sich selbst besser verstehen möchten."
)
INTRO = (
    "🎁 <b>Lust, es auszuprobieren? Eine Woche gratis.</b>\n\nGleich nach der Anmeldung zeige ich Ihnen, wie Ihr Jahr gestimmt ist. Danach bekommen Sie eine Woche lang jeden Tag Ihre Nachrichten, ganz unverbindlich. Wenn es Ihnen gefällt, können Sie für einen Monat, 3 Monate, ein halbes Jahr oder ein ganzes Jahr weitermachen. Abgebucht wird nichts automatisch.\n\nDamit ich rechnen kann, speichere ich Ihren Vornamen, Ihr Geburtsdatum, Ihre Wunschuhrzeit sowie Ihre Aufgaben, Ziele und Notizen. Mit /delete_me löschen Sie jederzeit alles."
)


def menu_kb(du):
    """Главное меню: то, чем пользуются каждый день. Остальное в «Мои записи» и «Настройки»."""
    rows = [[Btn("☀️ Mein Tag heute", callback_data="den:day")],
            [Btn("📝 Aufgaben für heute", callback_data="den:today"), Btn("🎯 Meine Ziele", callback_data="den:goalsmenu")],
            [Btn("🗓 Mein Monat", callback_data="den:month") if is_paid(du) else Btn("📆 Diese Woche", callback_data="den:week"),
             Btn("📅 Mein Jahr", callback_data="den:year")],
            [Btn("📒 Notizen", callback_data="den:notes")],
            [Btn("📚 Meine Einträge", callback_data="den:recs"), Btn("⚙️ Einstellungen", callback_data="den:set")]]
    return Kb(rows)


BACK_BTN = Btn("‹ Zurück zum Menü", callback_data="den:open")
RECS_TXT = "📚 <b>Meine Einträge</b>\n\nAlles, was Sie notiert haben: Aufgaben, Dankbarkeiten, Wochenbilanzen und Ihr Weg zum Ziel."
SET_TXT = "⚙️ <b>Einstellungen</b>\n\nUhrzeit der Nachrichten, wie viele Nachrichten Sie bekommen, Dankbarkeit, Zugang und Sprache."


def recs_kb(du):
    rows = [[Btn("📋 Meine Aufgaben", callback_data="den:tasks:0"), Btn("🙏 Wofür ich dankbar bin", callback_data="den:grats:0")],
            [Btn("📆 Diese Woche", callback_data="den:week"), Btn("📖 Mein Weg", callback_data="den:zpath")],
            [Btn("📊 Bericht zu den Notizen", callback_data="den:nrep")]]
    if du["old_goals"] == "old":
        rows.append([Btn("📋 Meine früheren Ziele", callback_data="den:oldg")])
    rows.append([BACK_BTN])
    return Kb(rows)


OLD_GOALS_MSG = ("🎯 <b>Neu: „Meine Ziele“ sind jetzt einfacher</b>\n\nWas sich geändert hat:\n• Ein Hauptziel für Ihre ganze Laufzeit statt einzelner Ziele in 4 Bereichen für Monat, Quartal und Halbjahr.\n• Das Ziel wird automatisch in Monatsetappen, Wochen und Schritte aufgeteilt.\n• Jeden Schritt lege ich auf einen Tag mit passender Energie und erinnere Sie am Vorabend und am Morgen daran.\n• Bilanzen für Woche, Monat und die ganze Laufzeit, „📖 Mein Weg“.\n\nIhre früheren Ziele sind gespeichert. Sie können zur neuen Version wechseln oder die früheren behalten.")


async def old_goals_screen(ctx, chat, uid, du, edit=None):
    ps = period_start(du) or today().replace(day=1)
    rows = await db.day_goals(uid, ps)
    if not rows:
        txt = "📋 <b>Meine früheren Ziele</b>\n\nFür diesen Zeitraum gibt es keine früheren Ziele. Ein neues Ziel können Sie unter „🎯 Meine Ziele“ setzen."
        kb = Kb([[Btn("🎯 Meine Ziele", callback_data="den:goalsmenu")], [BACK_BTN]])
    else:
        txt = "📋 <b>Meine früheren Ziele</b>\n\nTippen Sie auf ein Ziel, um es abzuhaken ✅ oder die Markierung zu entfernen."
        kb = Kb([[Btn(("✅ " if r["done"] else "▫️ ") + short(r["text"], 40), callback_data=f"den:oldt:{r['idx']}")] for r in rows]
                + [[Btn("🎯 Zu den neuen Zielen wechseln", callback_data="den:oldc:new")], [BACK_BTN]])
    if edit:
        try:
            return await edit.edit_message_reply_markup(kb)
        except Exception:
            return
    await ctx.bot.send_message(chat, txt, parse_mode="HTML", reply_markup=kb)


def set_kb(du):
    rows = [[Btn("⏰ Uhrzeit ändern", callback_data="den:time")],
            [Btn("🔔 Wie viele Nachrichten: " + mode_name(du), callback_data="den:mode")],
            [Btn("🙏 Dankbarkeit: " + ("morgens" if du["grat"] == "am" else "abends"), callback_data="den:grat")]]
    if du["sub_id"] or du["plan_key"] == "den_msub":
        rows.append([Btn("🔄 Meine Verlängerung", callback_data="den:sub")])
    else:
        rows.append([Btn("💳 Zugang verlängern", callback_data="den:offer")])
    rows.append([Btn("⏸ Nachrichten pausieren" if du["active"] else "▶️ Nachrichten wieder einschalten", callback_data="den:pause")])
    rows.append([Btn(LANG_BTN, callback_data=LANG_CB)])
    rows.append([BACK_BTN])
    return Kb(rows)


MENU_BTN = Btn("🌿 Menü „Mein Tag“", callback_data="den:open")
# Постоянная кнопка внизу экрана (над полем ввода): открывает меню из любого места
RKB_LABEL = "🌿 Mein Tag"
RKB_WORDS = (RKB_LABEL, "🌿 " + "".join(map(chr, (1052, 1086, 1081, 32, 1076, 1077, 1085, 1100))), "🌿 Mein " + "Tag")  # оба языка: кнопка могла остаться от другого языка
RKB_TEXT = "Die Schaltfläche «🌿 Mein Tag» ist jetzt immer unten auf dem Bildschirm: Tippen Sie darauf, um das Menü von überall aus zu öffnen."


def rkb():
    return ReplyKeyboardMarkup([[KeyboardButton(RKB_LABEL)]], resize_keyboard=True, is_persistent=True)


async def ensure_rkb(ctx, uid, du):
    """Один раз показать постоянную кнопку меню (Telegram помнит её и дальше)."""
    if du and du["bd"] and not du["rkb"]:
        await db.day_set(uid, rkb=True)
        await _send(ctx, uid, RKB_TEXT, rkb())


async def send_menu(ctx, chat, du):
    """Меню после длинных сообщений, чтобы не листать наверх."""
    await ctx.bot.send_message(chat, "🌿 <b>Menü „Mein Tag“</b>", parse_mode="HTML", reply_markup=menu_kb(du))


# ---------- заметки ----------
NOTE_CATS = {
    "i": ("💡", "Gedanken und Ideen"),
    "t": ("📌", "Zu erledigen"),
    "b": ("🛒", "Einkaufen"),
    "c": ("📞", "Anrufen und schreiben"),
    "r": ("📚", "Ansehen und lesen"),
}
NOTES_INTRO = ("📒 <b>Meine Notizen</b>\n\nEin Gedanke oder eine Idee kommt Ihnen, Ihnen fällt ein, dass Sie etwas erledigen, kaufen oder jemanden anrufen wollten? Schreiben Sie es hier in ein paar Sekunden auf, dann geht nichts verloren.\n\nWählen Sie einen Bereich:")


def note_name(c):
    return f"{NOTE_CATS[c][0]} {NOTE_CATS[c][1]}"


async def notes_menu(ctx, chat, uid):
    cnt = await db.notes_counts(uid)
    rows = [[Btn(note_name(c) + (f" ({cnt[c]})" if cnt.get(c) else ""), callback_data=f"den:nc:{c}")] for c in NOTE_CATS]
    rows.append([Btn("📊 Bericht zu den Notizen", callback_data="den:nrep")])
    rows.append([MENU_BTN])
    await ctx.bot.send_message(chat, NOTES_INTRO, parse_mode="HTML", reply_markup=Kb(rows))


async def note_screen(ctx, chat, uid, c, edit=None):
    rows = await db.notes(uid, c)
    if not rows:
        txt = f"<b>{note_name(c)}</b>\n\nHier ist noch nichts."
    else:
        L = [f"<b>{note_name(c)}</b>", ""]
        for i, r in enumerate(rows, 1):
            mark = "✅ " if r["done"] else ""
            L.append(f"{i}. {mark}{html.escape(r['text'])} <i>({r['created_at'].astimezone(BERLIN):%d.%m})</i>")
        L += ["", "Tippen Sie auf eine Notiz, um sie mit ✅ zu markieren (erledigt oder nicht mehr nötig). Markierte können Sie aus der Liste entfernen, im Bericht bleiben sie erhalten."]
        txt = "\n".join(L)
        if len(txt) > 4000:
            txt = txt[:3990] + "…"
    kb = [[Btn("✍️ Aufschreiben", callback_data=f"den:nw:{c}")]]
    for i, r in list(enumerate(rows, 1))[-30:]:
        kb.append([Btn(("✅ " if r["done"] else "▫️ ") + f"{i}. {r['text'][:40]}", callback_data=f"den:nt:{c}:{r['id']}")])
    if any(r["done"] for r in rows):
        kb.append([Btn("🧹 Markierte entfernen", callback_data=f"den:nx:{c}")])
    kb.append([Btn("📒 Alle Notizen", callback_data="den:notes"), MENU_BTN])
    if edit:
        try:
            return await edit.edit_message_text(txt, parse_mode="HTML", reply_markup=Kb(kb))
        except Exception:
            pass
    await ctx.bot.send_message(chat, txt, parse_mode="HTML", reply_markup=Kb(kb))


def _days(n):
    return "Tag" if n % 10 == 1 and n % 100 != 11 else "Tage" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "Tage"


async def notes_report(uid):
    rows = await db.notes_all(uid)
    if not rows:
        return ("📊 <b>Bericht zu den Notizen</b>\n\nNoch keine Notizen. Schreiben Sie den ersten Gedanken oder die erste Aufgabe auf, dann sehen Sie hier, wie oft Sie darauf zurückkommen 🌿")
    now = datetime.now(BERLIN)
    d30 = now - timedelta(days=30)
    n, done = len(rows), sum(1 for r in rows if r["done"])
    open_ = [r for r in rows if not r["done"]]
    n30 = sum(1 for r in rows if r["created_at"] >= d30)
    done30 = sum(1 for r in rows if r["done"] and r["done_at"] and r["done_at"] >= d30)
    first = min(r["created_at"] for r in rows).astimezone(BERLIN)
    L = ["📊 <b>Bericht zu den Notizen</b>", "",
         f"Insgesamt notiert: <b>{n}</b> (seit {first:%d.%m.%Y}), mit ✅ markiert: <b>{done}</b> ({_pct(done, n)} %), offen: <b>{len(open_)}</b>.",
         f"In den letzten 30 Tagen: notiert {n30}, mit ✅ markiert {done30}."]
    waits = [(r["done_at"] - r["created_at"]).total_seconds() / 86400 for r in rows if r["done"] and r["done_at"]]
    if waits:
        avg = round(sum(waits) / len(waits))
        L.append("Im Durchschnitt von der Notiz bis zum ✅: " + ("am selben Tag" if avg == 0 else f"{avg} {_days(avg)}") + ".")
    v = await db.notes_views(uid, d30)
    vn = v["n"] if v else 0
    L.append(f"Notizen geöffnet in 30 Tagen: {vn} {_raz(vn)}" +
             (f", zuletzt am {v['last'].astimezone(BERLIN):%d.%m}." if vn else "."))
    L += ["", "<b>Nach Bereichen</b>"]
    for c in NOTE_CATS:
        rr = [r for r in rows if r["cat"] == c]
        if rr:
            dc = sum(1 for r in rr if r["done"])
            L.append(f"{note_name(c)}: notiert {len(rr)}, ✅ {dc} ({_pct(dc, len(rr))} %)")
    old = sorted([r for r in open_ if (now - r["created_at"]).days >= 14], key=lambda r: r["created_at"])
    if old:
        L += ["", "<b>⏳ Warten schon lange</b>"]
        for r in old[:5]:
            k = (now - r["created_at"]).days
            L.append(f"• {NOTE_CATS[r['cat']][0]} {html.escape(r['text'][:60])} · {k} {_days(k)}")
        if len(old) > 5:
            L.append(f"und noch {len(old) - 5}")
    pct = _pct(done, n)
    if n < 3:
        tip = "Für Schlüsse gibt es noch zu wenige Notizen. Schreiben Sie alles auf, was Ihnen in den Sinn kommt, nach einer Woche wird das Bild sichtbar."
    elif pct >= 60:
        tip = "Sie schreiben nicht nur auf, sondern kommen auch auf Ihre Notizen zurück und erledigen sie 💪"
    elif vn < 4:
        tip = ("Sie schreiben öfter auf, als Sie zurückkommen. Versuchen Sie, einmal pro Woche, zum Beispiel am Sonntag, Ihre Notizen zu öffnen und Erledigtes oder nicht mehr Nötiges zu markieren.")
    else:
        tip = "Sie schauen in Ihre Notizen, aber vieles wartet noch. Wählen Sie eine Notiz aus und nehmen Sie sie in die Aufgaben für morgen."
    if len(old) >= 3:
        tip += " Einige Notizen warten schon über zwei Wochen: Entscheiden Sie, ob Sie sie erledigen, in die Tagesaufgaben übernehmen oder entfernen."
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
        app.job_queue.run_daily(menu_job(fn), time=dtime(h, m, tzinfo=BERLIN), name=f"den{k}{du['user_id']}", data=du["user_id"])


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


WHEN_Q = ("Wann möchten Sie die Energie des Tages und Ihre Affirmation bekommen?\n\n☀️ <b>Morgens</b>: für den heutigen Tag.\n🌙 <b>Abends</b>: schon am Vorabend erfahren, welche Energie Sie morgen erwartet.")
EVENING_TIMES_PM = ["18:00", "19:00", "20:00", "21:00", "22:00"]


def when_kb(back=False):
    rows = [[Btn("☀️ Morgens, für heute", callback_data="den:dw:am")],
            [Btn("🌙 Abends, für morgen", callback_data="den:dw:pm")]]
    if back:
        rows.append([KEEP_BTN])
    return Kb(rows)


def when_done(du, short=False):
    if du["day_when"] == "pm":
        return (f"Abends um {du['evening']}: die Energie des nächsten Tages, abhaken, was geklappt hat, Dankbarkeiten und der Plan für morgen." if short
                else f"Fertig ✅ Die Energie des Tages kommt ab jetzt schon am Vorabend um {du['evening']}, zusammen mit der Abendnachricht.")
    return (f"Jeden Morgen um {du['morning']} erfahren Sie, wie Ihr Tag gestimmt ist, und abends um {du['evening']} schauen wir gemeinsam, was geklappt hat, und planen den nächsten Tag." if short
            else f"Fertig: morgens {du['morning']}, abends {du['evening']} ✅")


ZTXT_TMR = ("🔴 <b>Morgen ist ein Ruhetag</b> (das ist immer der 10., 20. und 30. eines Monats): Wichtiges lieber verschieben. Gut für Liegengebliebenes, Aufräumen und Erholung.")


def morning_text(du, d, tasks, greet=True, steps=(), tomorrow=False):
    """Энергия дня d. tomorrow=True — вечернее сообщение о завтрашнем дне."""
    n, p = day_energy(du["bd"], d)
    aff = DD.A[n][d.toordinal() % 3]
    head = f"☀️ Guten Morgen, {du['name']}! {cap(WDl[d.weekday()])}, {d.day}. {MNg[d.month]}\n\n"
    if not greet:  # кнопка «Мой день сегодня» в любое время дня
        head = f"☀️ <b>Mein Tag</b> · {cap(WDl[d.weekday()])}, {d.day}. {MNg[d.month]}\n\n"
    if tomorrow:
        head = f"🌙 Guten Abend, {du['name']}! Ihr morgiger Tag: <b>{WDl[d.weekday()]}, {d.day}. {MNg[d.month]}</b>\n\n"
    zero = ((ZTXT_TMR if tomorrow else ZTXT) + "\n\n") if d.day in ZERO else ""
    for s in steps:  # шаг к цели в этот день: в начале сообщения
        if not s["done"]:
            note = "Morgen ist laut Plan sein Tag." if tomorrow else step_today_note(du, d, s["kind"])
            head += f"🎯 <b>Schritt zum Wochenziel:</b> {s['text']}\n{note}\n\n"
    good = ((("🖋 <b>Morgen ist für alle ein guter Tag</b>" if tomorrow else "🖋 <b>Heute ist für alle ein guter Tag</b>") +
             ", um Verträge zu unterschreiben, Behördliches zu erledigen, Größeres zu kaufen, Reisen zu buchen oder Operationstermine zu planen.\n\n") if is_good(d) else "")
    if True:  # пробная неделя и платный доступ: одинаково подробно
        x = month_info(du["bd"], d)
        txt = (head + zero + good +
               f"🔮 <b>Worum es heute geht: {PLAIN[n]}</b>\n{first_sentence(DD.YARC[n][1])}\n<i>Stolperstein:</i> {low(DD.YARC[n][2].split(';')[0])}.\n\n🔢 <b>Ihr persönlicher Tag ({p}): {DD.PD[p][0].split(':')[0]}</b>\n{DD.PD[p][1]}\n<i>Heute lieber nicht:</i> {PDC[p]}.\n\n🌗 <b>Ihr {cap(MN[d.month])}:</b> {kind(x['df'])}. {cap(ms_advice(x['df']))}.\n\n💛 <i>„{aff}“</i>\n\n💡 <b>Kleiner Impuls:</b> {DD.TIP[n]}")
    else:
        txt = (head + zero + good +
               f"Heute ist ein Tag <b>„{PLAIN[n]}“</b>\n{first_sentence(DD.YARC[n][1])}\n<b>Was tun:</b> {DD.PD[p][0]}.\n\n💛 <i>„{aff}“</i>\n\n💡 {DD.TIP[n]}")
    if tomorrow:
        txt += (f"\n\n📝 <b>Ihre Aufgaben für morgen:</b>\n{tasks}" if tasks else
                "\n\n📝 Für morgen ist noch nichts geplant. Gleich frage ich Sie, was Sie sich vornehmen möchten.")
        return txt
    txt += (f"\n\n📝 <b>Ihre Aufgaben für heute:</b>\n{tasks}" if tasks else
            "\n\n📝 Für heute ist noch nichts geplant. Tippen Sie auf „📝 Aufgaben für heute“, dann gehen wir es gemeinsam durch.")
    return txt


async def send_period_plan(ctx, uid, du, start):
    for m in period_texts(du, start):
        await _send(ctx, uid, m)
    await db.day_set(uid, last_plan=start)
    if await db.bgoal_active(uid):
        return
    du = await db.day_user(uid)
    await _send(ctx, uid, "🎯 <b>Möchten Sie sich ein Ziel setzen?</b> " + goals_tail(du) + "\n\nIch helfe Ihnen, es in Etappen nach Monaten, in Wochen und Schritte aufzuteilen, und lege jeden Schritt auf einen Tag mit passender Energie.",
                Kb([[Btn("🎯 Ziel setzen", callback_data="den:zset"), Btn("ℹ️ So funktioniert es", callback_data="den:zinfo")],
                    [Btn("Nicht jetzt", callback_data="den:zno")]]))


H_NAME = {"m": "für den Monat", "q": "für 3 Monate", "h": "für ein halbes Jahr", "y": "für das Jahr"}
H_ICON = {"m": "🎯", "q": "🧭", "h": "🌗", "y": "🌟"}
H_EXPL = {
    "m": ("<b>Ziele für den Monat: kurzfristig.</b> Konkrete Schritte, die in 4 Wochen machbar sind: „2 Live-Termine durchführen“, „3-mal pro Woche Yoga“, „Unterlagen sortieren“. Sie verbinden Ihre Tagesaufgaben mit den großen Plänen. Lieber 1 bis 3 Ziele als 10."),
    "q": ("<b>Ziele für 3 Monate: mittelfristig.</b> Je ein Ziel in vier Bereichen: Geld und Beruf, Entwicklung, Gesundheit, Beziehungen. In 3 Monaten ist ein spürbares Ergebnis möglich: eine neue Gewohnheit, ein gestartetes Projekt, ein angesparter Betrag. Die vier Bereiche halten die Balance, damit nicht ein Lebensbereich alle Kraft nimmt."),
    "h": ("<b>Ziele für ein halbes Jahr: ein großes Ergebnis.</b> Das, wohin die Ziele der Quartale und Monate führen: „einen Kurs starten“, „ein neues Einkommen erreichen“, „10 km laufen“, „umziehen“. Ein halbes Jahr reicht, um etwas wirklich zu verändern."),
    "y": ("<b>Ziele für das Jahr: die Richtung.</b> Was sich bis zum Ende des Jahres in Ihrem Leben verändern soll, wie Sie sich selbst sehen möchten. Alle anderen Ziele werden zu Stufen auf dem Weg dorthin. Ein gutes Jahresziel begeistert und macht ein bisschen Angst."),
}
GOALS_INTRO = (
    "🎯 <b>Meine Ziele</b>\n\nEin Ziel macht aus einem Wunsch eine Richtung. Wenn ein Ziel aufgeschrieben ist, bemerkt die Aufmerksamkeit von selbst Möglichkeiten, und die Tagesaufgaben sind nicht mehr zufällig.\n\n• <b>Kurzfristig</b> (Monat): konkrete Schritte für die nächsten 4 Wochen.\n• <b>Mittelfristig</b> (3 Monate): ein spürbares Ergebnis in vier Lebensbereichen.\n• <b>Langfristig</b> (halbes Jahr, Jahr): Richtung und große Veränderungen.\n\nEin gutes Ziel ist konkret, messbar, Ihr eigenes und hat eine Frist. Ich erinnere Sie montags an die Monatsziele und helfe Ihnen am Ende jedes Zeitraums, Bilanz zu ziehen.\n\nWählen Sie, welche Ziele Sie ansehen oder aufschreiben möchten:")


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
    return Kb([[Btn("✍️ Jetzt aufschreiben", callback_data=f"den:gnow:{p}"),
                Btn("⏰ Später", callback_data=f"den:glat:{p}")],
               [Btn("Ohne Ziele" + (" in diesem Monat" if h == "m" else ""), callback_data=f"den:gnone:{p}")]])


async def ask_horizon_goals(ctx, uid, h, period):
    """Приглашение поставить цели (полгода, год) в начале периода."""
    await _send(ctx, uid, f"{H_ICON[h]} <b>Ziele {H_NAME[h]}</b> ({period:%d.%m.%Y} – {horizon_end(h, period):%d.%m.%Y})\n\n{H_EXPL[h]}\n\nSchreiben wir bis zu 3 Ziele auf? Ich frage Sie einzeln.",
                goals_prompt_kb(period, h))


GOAL_Q = {
    "m": {1: "was ist Ihnen in diesem Monat am wichtigsten?", 2: "was möchten Sie in diesem Monat noch schaffen?", 3: "was wäre ein schöner Bonus, wenn es klappt?"},
    "h": {1: "welches Hauptergebnis möchten Sie in einem halben Jahr erreichen?", 2: "was möchten Sie in diesem halben Jahr noch schaffen?", 3: "wovon träumen Sie, wenn alles gut läuft?"},
    "y": {1: "was soll sich in diesem Jahr in Ihrem Leben am meisten verändern?", 2: "welches Ergebnis möchten Sie am Ende des Jahres sehen?",
          3: "was macht dieses Jahr für Sie besonders?"},
}


async def ask_goal(ctx, uid, period, i, h="m"):
    """Цели по одной (месяц, полгода, год): 1, 2, 3."""
    ud = ctx.application.user_data[uid]
    have = await fetch_goals(uid, h, period)
    if i > 3 or len(have) >= 3:
        ud.pop("den_st", None)
        if not have:
            return await _send(ctx, uid, "Gut 🌿 Ziele können Sie jederzeit hinzufügen: „🌿 Mein Tag“ → „🎯 Meine Ziele“.")
        await db.day_goal_skip(uid, h, period, on=False)
        tail = ("Ich erinnere Sie am Montag daran, und am Ende des Monats ziehen wir Bilanz." if h == "m"
                else f"Am Ende des Zeitraums, am {horizon_end(h, period):%d.%m.%Y}, ziehen wir Bilanz.")
        return await _send(ctx, uid, f"Ziele {H_NAME[h]} gespeichert {H_ICON[h]}\n" + "\n".join(f"▫️ {r['text']}" for r in have) +
                           f"\n\n{tail} Alle Ziele finden Sie unter „🎯 Meine Ziele“.")
    ud.update(den_st="goal1", den_goals=period.isoformat(), den_gi=i, den_gh=h)
    await _send(ctx, uid, f"{H_ICON[h]} <b>Ziel {i}</b>: {GOAL_Q[h][i]}\nSchreiben Sie ein Ziel.",
                Kb([[Btn("Überspringen", callback_data="den:gskp"), Btn("Fertig", callback_data="den:gdone")]]))


async def lgoals_kb(uid, h, period):
    rows = await db.day_lgoals(uid, h, period)
    b = [[Btn(("✅ " if r["done"] else "▫️ ") + r["text"][:40], callback_data=f"den:lgt:{h}:{period:%Y%m%d}:{r['idx']}")] for r in rows]
    b.append([Btn("Fertig", callback_data=f"den:lgd:{h}:{period:%Y%m%d}")])
    return Kb(b)


async def send_lreview(ctx, uid, h, period):
    if await db.day_lgoals(uid, h, period):
        await _send(ctx, uid, f"{H_ICON[h]} <b>Bilanz der Ziele {H_NAME[h]}</b> ({period:%d.%m.%Y} – {horizon_end(h, period):%d.%m.%Y})\n\nMarkieren Sie die Ziele, die geklappt haben:", await lgoals_kb(uid, h, period))


async def goals_menu(ctx, chat, du):
    hs = [h for h in ("m", "q", "h", "y") if horizon_period(du, h)]
    if not hs:
        return await ctx.bot.send_message(chat, GOALS_INTRO.split("\n\nWählen Sie")[0] +
                                          "\n\nZiele für einen Monat und länger gibt es nach der Testwoche in der bezahlten Version von „Mein Tag“.",
                                          parse_mode="HTML", reply_markup=offer_kb(du["user_id"]))
    rows = [[Btn(f"{H_ICON[h]} Ziele {H_NAME[h]}", callback_data=f"den:gh:{h}")] for h in hs]
    rows.append([MENU_BTN])
    await ctx.bot.send_message(chat, GOALS_INTRO, parse_mode="HTML", reply_markup=Kb(rows))


async def horizon_screen(ctx, chat, uid, du, h):
    period = horizon_period(du, h)
    if not period:
        return await ctx.bot.send_message(chat, f"Ziele {H_NAME[h]} gibt es in den längeren Tarifen 🌿", reply_markup=offer_kb(uid))
    end = horizon_end(h, period)
    head = f"{H_ICON[h]} <b>Ziele {H_NAME[h]}</b> ({period:%d.%m.%Y} – {end:%d.%m.%Y})"
    goals = await fetch_goals(uid, h, period)
    p = f"{h}:{period:%Y%m%d}"
    if goals:
        kb = (await mgoals_kb(uid, period) if h == "m" else await qgoals_kb(uid, period) if h == "q" else await lgoals_kb(uid, h, period))
        extra = []
        if len(goals) < (4 if h == "q" else 3):
            extra.append(Btn("➕ Hinzufügen", callback_data=f"den:gnow:{p}"))
        extra.append(Btn("✍️ Neu aufschreiben", callback_data=f"den:gredo:{p}"))
        kb = Kb(list(kb.inline_keyboard) + [extra])
        return await ctx.bot.send_message(chat, head + "\nTippen Sie auf ein Ziel, um es als erreicht zu markieren:", parse_mode="HTML", reply_markup=kb)
    await ctx.bot.send_message(chat, head + f"\n\n{H_EXPL[h]}\n\nNoch keine Ziele. Schreiben wir welche auf? Ich frage Sie einzeln.",
                               parse_mode="HTML", reply_markup=goals_prompt_kb(period, h))


async def morning_job(ctx: ContextTypes.DEFAULT_TYPE):
    uid = ctx.job.data
    du = await db.day_user(uid)
    d = today()
    if not has_access(du, d):
        return
    eve = du["day_when"] == "pm"  # энергия дня приходит накануне вечером
    F = flags(du)
    if not eve and "energy" in F:
        rows = [[Btn("📝 Aufgaben für heute", callback_data="den:today")] +
                ([Btn("🗓 Mein Monat", callback_data="den:month")] if is_paid(du, d) else [])]
        y = d - timedelta(days=1)
        if any(not r["done"] for r in await db.day_tasks(uid, y)):  # вчера остались неотмеченные дела
            rows.append([Btn("✅ Gestrige Aufgaben abhaken", callback_data=f"den:yday:{y:%Y%m%d}")])
        txt = morning_text(du, d, await tasks_text(uid, d), steps=await db.gsteps_on(uid, d))
        if d.weekday() == 0 and "monday" in F:  # понедельник: обзор недели в том же сообщении, итоги прошлой по кнопке
            wk = await week_start_text(uid, du, d)
            if len(txt) + len(wk) < 3900:
                txt += "\n\n" + wk
            else:
                await _send(ctx, uid, txt, Kb(rows))
                txt, rows = wk, []
            txt += "\n\n📊 Ihre Bilanz der letzten Woche ist fertig."
            rows.append([Btn("📊 Bilanz ansehen", callback_data=f"den:wrep:{d - timedelta(days=7):%Y%m%d}"),
                         Btn("⏭ Überspringen", callback_data="den:wskip")])
        await _send(ctx, uid, txt, Kb(rows))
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
                await _send(ctx, uid, (await summary_text(uid, du, du["paid_from"], d - timedelta(days=1), "Bilanz des ersten Halbjahres", big=True))[:4000])
                await send_lreview(ctx, uid, "h", du["paid_from"])
    if is_paid(du, d) and (d.month, d.day) == (du["bd"].month, du["bd"].day):
        await _send(ctx, uid, birthday_text(du, d))
    if not is_paid(du, d) and du["trial_until"] == d + timedelta(days=1):
        await trial_summary(ctx, uid, du, d)
    # «Напишу позже» про цели месяца: напоминаем один раз на следующее утро
    for gl in ctx.application.user_data[uid].pop("den_goals_later", []) or []:
        h, _, ds = gl.partition(":")
        gp = datetime.strptime(ds, "%Y%m%d").date()
        if horizon_period(du, h, d) == gp and not await fetch_goals(uid, h, gp) and not await db.day_goal_skipped(uid, h, gp):
            await _send(ctx, uid, f"{H_ICON[h]} Ich erinnere Sie an Ihre Ziele {H_NAME[h]}: Schreiben wir sie auf? Ich frage Sie einzeln.", goals_prompt_kb(gp, h))
    # понедельник: итог прошлой недели по делам и обзор новой недели (у «вечерних» — в воскресенье вечером)
    if du["grat"] == "am" and not eve and "grat" in F:
        await ask_gratitude(ctx, uid)


async def week_start_text(uid, du, d):
    """Обзор недели, которая начинается в понедельник d."""
    txt = week_text(du, d)
    ps = period_start(du, d)
    g = await goals_text(uid, ps) if ps else None
    if g:
        txt += f"\n\n🎯 <b>Ihre Ziele für den Monat:</b>\n{g}"
    wtx = await week_overview(uid, du, d)
    if wtx:
        txt += "\n\n" + wtx.replace("📆", "🎯", 1)
    return txt


async def send_week_start(ctx, uid, du, d):
    """Обзор недели одним сообщением; итоги прошлой недели по кнопке (для «вечерних», в воскресенье)."""
    await _send(ctx, uid, (await week_start_text(uid, du, d))[:3900] + "\n\n📊 Ihre Bilanz der letzten Woche ist fertig.",
                Kb([[Btn("📊 Bilanz ansehen", callback_data=f"den:wrep:{d - timedelta(days=7):%Y%m%d}"),
                     Btn("⏭ Überspringen", callback_data="den:wskip")]]))


# Благодарности: три вопроса по одному. 1 себе, 2 людям, 3 по энергии дня.
GR_SELF = {"pm": ["Wofür möchten Sie sich heute selbst danken?", "Was ist Ihnen heute gelungen, auch wenn es nur eine Kleinigkeit war?",
                  "Wie haben Sie heute für sich gesorgt?"],
           "am": ["Wofür möchten Sie sich für den gestrigen Tag selbst danken?", "Was ist Ihnen gestern gelungen, auch wenn es nur eine Kleinigkeit war?",
                  "Wie haben Sie gestern für sich gesorgt?"]}
GR_PEOPLE = {"pm": "Welchem Menschen sind Sie heute dankbar und wofür?\n<i>Ihrer Familie, einer Freundin, einem Kollegen, sogar einem fremden Menschen.</i>",
             "am": "Welchem Menschen sind Sie für den gestrigen Tag dankbar und wofür?\n<i>Ihrer Familie, einer Freundin, einem Kollegen, sogar einem fremden Menschen.</i>"}
GR_DAY = {1: "Für welche neue Möglichkeit oder Idee sind Sie dankbar?",
          2: "Wofür sind Sie Ihrem Partner oder einem nahestehenden Menschen dankbar?",
          3: "Was haben Sie Neues gelernt oder erfahren?",
          4: "Für welche erledigte Arbeit oder welche Ordnung sind Sie dankbar?",
          5: "Für welches Gespräch oder welche Begegnung sind Sie dankbar?",
          6: "Wofür sind Sie Ihrem Zuhause, Ihrer Familie, Ihrem Körper dankbar?",
          7: "Für welchen ruhigen Moment oder Gedanken sind Sie dankbar?",
          8: "Für welches Ergebnis, welches Geld oder welche Möglichkeit sind Sie dankbar?",
          9: "Was haben Sie abgeschlossen oder mit Dankbarkeit losgelassen?",
          0: "Wofür in den vergangenen Tagen sind Sie dankbar?"}
GR_LABEL = {1: "Mir selbst", 2: "Menschen", 3: "Dem Tag"}
# Подпись третьей благодарности в итоге: тема энергии дня, чтобы совпадала с вопросом
GR_DAY_LABEL = {1: "Neues", 2: "Nahestehende", 3: "Neues Wissen", 4: "Arbeit und Ordnung", 5: "Begegnungen",
                6: "Zuhause und Familie", 7: "Ruhe", 8: "Ergebnis", 9: "Abschluss", 0: "Vergangene Tage"}


def grat_label(du, k):
    if k != 3:
        return GR_LABEL[k]
    d = today() - timedelta(days=1) if du["grat"] == "am" else today()
    return GR_DAY_LABEL[0 if d.day in ZERO else day_energy(du["bd"], d)[1]]


def lc(t):
    return t[:1].lower() + t[1:]


def grat_q(du, i):
    """Текст вопроса i (1–3) для сегодняшних (вечером) или вчерашних (утром) благодарностей."""
    am = du["grat"] == "am"
    d = today() - timedelta(days=1) if am else today()
    if i == 1:
        return "🙏 <b>Dankbarkeit des Tages</b>\nDie erste für Sie selbst. " + GR_SELF["am" if am else "pm"][d.toordinal() % 3]
    if i == 2:
        return "Die zweite für Menschen. " + GR_PEOPLE["am" if am else "pm"]
    if d.day in ZERO:
        return ("Die dritte nach der Energie des Tages. Gestern war ein Ruhetag: " if am else "Die dritte nach der Energie des Tages. Heute ist ein Ruhetag: ") + lc(GR_DAY[0])
    p = day_energy(du["bd"], d)[1]
    return (f"Die dritte nach der Energie des Tages. Gestern war ein {DAYN[p]}: " if am else f"Die dritte nach der Energie des Tages. Heute ist ein {DAYN[p]}: ") + lc(GR_DAY[p])


async def ask_gratitude(ctx, uid, then_plan=False, i=1):
    ud = ctx.application.user_data[uid]
    if i == 1:
        ud["den_gr"] = []
        ud["den_gr_then"] = then_plan
    ud["den_st"] = f"grq{i}"
    du = await db.day_user(uid)
    await _send(ctx, uid, grat_q(du, i),
                Kb([[Btn("Frage überspringen", callback_data=f"den:gq:{i}"), Btn("Heute überspringen", callback_data="den:gskip")]]))


async def grat_next(ctx, uid, du, i, reply):
    """После ответа или пропуска вопроса i: следующий вопрос или итог."""
    ud = ctx.application.user_data[uid]
    if i < 3:
        return await ask_gratitude(ctx, uid, i=i + 1)
    ud.pop("den_st", None)
    got = ud.pop("den_gr", [])
    then = ud.pop("den_gr_then", False)
    kb = None if then else Kb([[MENU_BTN]])
    if got:
        await db.day_grat_add(uid, today(), [f"{grat_label(du, k)}: {t}" for k, t in got])
        await db.day_grat(uid, today(), len(got))
        await reply("Notiert 🌿\n" + "\n".join(f"{n}. <b>{grat_label(du, k)}:</b> {html.escape(t)}" for n, (k, t) in enumerate(got, 1)) +
                    "\n\nDankbarkeit lenkt den Blick auf das Gute.", kb)
    else:
        await reply("Gut, ein andermal 🌿", kb)
    if then:
        await after_grat(ctx, uid, du)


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
        await _send(ctx, uid, (await summary_text(uid, du, du["paid_from"], d, f"Bilanz {SUM_TITLES.get(tm, 'der Laufzeit')}", big=True))[:4000])


async def evening_job(ctx: ContextTypes.DEFAULT_TYPE):
    uid = ctx.job.data
    du = await db.day_user(uid)
    d = today()
    if not has_access(du, d):
        return
    if du["paid_until"] == d and is_paid(du, d):
        await final_summaries(ctx, uid, du, d)
    F = flags(du)
    t = d + timedelta(days=1)
    pm_energy = du["day_when"] == "pm" and has_access(du, t) and "energy" in F
    if F & {"steps", "reviews", "grat"} and "evening" in F:  # подробный вечер: цепочка сообщений
        if await db.day_tasks(uid, d):
            await _send(ctx, uid, "🌙 Wie war Ihr Tag? Haken Sie ab, was geklappt hat:", await done_kb(uid, d))
        if "steps" in F:
            await steps_evening(ctx, uid)
        if pm_energy:  # энергия завтрашнего дня вечером
            await _send(ctx, uid, morning_text(du, t, await tasks_text(uid, t), steps=await db.gsteps_on(uid, t), tomorrow=True))
            if t.weekday() == 0 and "monday" in F:
                await send_week_start(ctx, uid, du, t)
        if "grat" in F and (du["grat"] == "pm" or du["day_when"] == "pm"):
            await ask_gratitude(ctx, uid, then_plan=True)
        else:
            await after_grat(ctx, uid, du)
        return
    if "evening" in F:
        return await evening_one(ctx, uid, du, pm_energy)
    if pm_energy:  # только энергия завтрашнего дня
        await _send(ctx, uid, morning_text(du, t, await tasks_text(uid, t), steps=await db.gsteps_on(uid, t), tomorrow=True))
        if t.weekday() == 0 and "monday" in F:
            await send_week_start(ctx, uid, du, t)
    if "grat" in F and (du["grat"] == "pm" or du["day_when"] == "pm"):  # без вечернего сообщения, только благодарности
        await ask_gratitude(ctx, uid, then_plan=False)


EVE_TAIL = "Sie müssen nichts antippen, morgen geht alles weiter 🌿"


async def evening_one(ctx, uid, du, pm_energy):
    """Одно вечернее сообщение с кнопками вместо цепочки (пункт 19)."""
    d = today()
    t = d + timedelta(days=1)
    td = trial_day(du)
    if not has_access(du, t) or (td in (1, 2) and not await db.day_tasks_range(uid, d - timedelta(days=td - 1), t)):
        return await ask_plan(ctx, uid, du)  # последний день доступа и первые дни пробы: свои сообщения
    rows = []
    tasks = await db.day_tasks(uid, d)
    if tasks:
        left = sum(1 for r in tasks if not r["done"])
        rows.append([Btn(f"✅ Aufgaben abhaken ({left})" if left else "✅ Meine Aufgaben heute", callback_data="den:evdone")])
    rows.append([Btn("🙏 Dankbarkeit", callback_data="den:evgrat"), Btn("📝 Aufgaben für morgen", callback_data="den:plan")])
    tsteps = [s for s in await db.gsteps_on(uid, t) if not s["done"]]
    if tsteps:
        rows.append([Btn("🎯 Schritt für morgen", callback_data="den:evstep")])
    wd = du["plan_wd"] if du["plan_wd"] is not None else 6
    if d.weekday() == wd and await db.bgoal_active(uid) and not await db.gsteps(uid, mon_of(d) + timedelta(days=7)):
        rows.append([Btn("🗓 Woche planen", callback_data="den:evwplan")])
    if pm_energy:
        txt = morning_text(du, t, await tasks_text(uid, t), steps=await db.gsteps_on(uid, t), tomorrow=True) + "\n\n" + EVE_TAIL
    else:
        n, p = day_energy(du["bd"], t)
        z = " 🔴 Ruhetag: Wichtiges lieber nicht einplanen." if t.day in ZERO else ""
        txt = (f"🌙 Guten Abend, {du['name']}!\nMorgen ist ein {DAYN[p]}: {low(dict(CATS)[p])}.{z}\n\n" + EVE_TAIL)
    await _send(ctx, uid, txt, Kb(rows))
    if pm_energy and t.weekday() == 0 and "monday" in flags(du):
        await send_week_start(ctx, uid, du, t)
    if td == 4 and not await db.bgoal_active(uid):
        await _send(ctx, uid, TRIAL4, Kb([[Btn("🎯 Ziel ausprobieren", callback_data="den:zset"), Btn("Nicht jetzt", callback_data="den:open")]]))


# Сколько сообщений получать (пункт 20)
OPT_KEYS = [("energy", "Energie des Tages"), ("evening", "Abendnachricht"), ("monday", "Wochenüberblick am Montag"),
            ("steps", "Erinnerungen an Schritte zum Ziel"), ("reviews", "Wochen- und Monatsbilanz"), ("grat", "Dankbarkeit")]
MODES = {"calm": ("🌱", "Ruhig", {"energy"}), "norm": ("🌿", "Normal", {"energy", "evening", "monday"}),
         "full": ("🌳", "Vollständig", {"energy", "evening", "monday", "steps", "reviews", "grat"})}
MODE_Q = ("🔔 <b>Wie viele Nachrichten möchten Sie bekommen?</b>\n\n🌱 <b>Ruhig:</b> eine Nachricht am Tag, die Energie des Tages und eine Affirmation. Alles andere über die Buttons im Menü, wann Sie möchten.\n🌿 <b>Normal:</b> die Energie des Tages und eine Abendnachricht mit Buttons. Wochenüberblick am Montag.\n🌳 <b>Vollständig:</b> alles, auch Erinnerungen an Schritte zum Ziel, Wochen- und Monatsbilanz.\n\nDen Plan für den neuen Monat, den Geburtstag und Nachrichten zum Zugang bekommen Sie immer.")


def flags(du):
    """Что присылать этому человеку."""
    m = du["mode"] or "norm"
    if m == "custom":
        return set((du["opts"] or "").split(",")) - {""}
    return set(MODES.get(m, MODES["norm"])[2])


def mode_kb(back=False):
    rows = [[Btn(f"{MODES[k][0]} {MODES[k][1]}", callback_data=f"den:md:{k}") for k in ("calm", "norm", "full")],
            [Btn("⚙️ Selbst einstellen", callback_data="den:md:custom")]]
    if back:
        rows.append([KEEP_BTN])
    return Kb(rows)


def opts_kb(on):
    rows = [[Btn(("✅ " if k in on else "▫️ ") + lab, callback_data=f"den:mo:{k}")] for k, lab in OPT_KEYS]
    rows.append([Btn("✔️ Fertig", callback_data="den:mo:ok")])
    return Kb(rows)


def mode_name(du):
    m = du["mode"] or "norm"
    return "⚙️ Selbst eingestellt" if m == "custom" else f"{MODES[m][0]} {MODES[m][1]}"


def trial_day(du, d=None):
    """Какой по счёту день недели в подарок (1–7) или 0, если это не пробная неделя."""
    d = d or today()
    if is_paid(du, d) or not du["trial_until"]:
        return 0
    k = (d - (du["trial_until"] - timedelta(days=TRIAL_DAYS - 1))).days + 1
    return k if 1 <= k <= TRIAL_DAYS else 0


TRIAL4 = ("🎯 Sie sind jetzt schon ein paar Tage bei „Mein Tag“. Möchten Sie eine weitere Funktion ausprobieren?\n\n<b>Ein Ziel für die restlichen Tage:</b> Sie schreiben, was Sie erreichen möchten, und ich teile es in 2–3 Schritte auf und lege jeden auf einen Tag mit passender Energie.\n\nUnd wenn Ihnen unterwegs etwas einfällt, notieren Sie es in <b>📒 Notizen</b>: einen Gedanken, einen Einkauf, einen Anruf. In ein paar Sekunden, und nichts geht verloren.")


async def after_grat(ctx, uid, du):
    """После благодарностей: итоги и план по целям, в воскресенье итог недели, потом план на завтра."""
    items, goal_user = await goal_evening_items(ctx, uid, du)
    F = flags(du)
    if "reviews" not in F:
        items = [i for i in items if i not in ("mrev", "wrev")]
    if today().weekday() == 6 and not goal_user and "reviews" in F:
        items.append("week")
    if trial_day(du) == 4 and not goal_user and "gnudge" not in items:
        items.append("trial4")
    UD(ctx, uid)["den_chain"] = [today().isoformat(), items + ["plan"]]
    await chain_next(ctx, uid)


async def ask_week(ctx, uid):
    ctx.application.user_data[uid]["den_st"] = "wk_good"
    await _send(ctx, uid, "🌿 <b>Ihr Wochenrückblick</b>: 3 kurze Fragen.\n\n<b>1. Was ist Ihnen diese Woche gelungen?</b>",
                Kb([[Btn("Rückblick überspringen", callback_data="den:wkskip")]]))


async def ask_qgoals(ctx, uid, qstart):
    await _send(ctx, uid, f"🧭 <b>Ein neues Quartal beginnt</b> ({qstart:%d.%m} – {add_months(qstart, 3) - timedelta(days=1):%d.%m}).\n\n{H_EXPL['q']}\n\nSetzen wir Ziele? Ein Satz pro Bereich. In 3 Monaten ziehen wir Bilanz.",
                goals_prompt_kb(qstart, "q"))


async def ask_qsphere(ctx, uid, qstart, i):
    ud = ctx.application.user_data[uid]
    if i >= len(SPHERES):
        ud.pop("den_st", None)
        g = await db.day_qgoals(uid, qstart)
        txt = "\n".join(f"{SPHERES[r['sphere']]}: {r['text']}" for r in g) or "Keine Ziele."
        if g:
            await db.day_goal_skip(uid, "q", qstart, on=False)
        return await _send(ctx, uid, f"Ziele für 3 Monate gespeichert 🧭\n\n{txt}\n\nSie finden sie immer unter „🎯 Meine Ziele“.")
    ud.update(den_st="qgoal", den_q=i, den_qs=qstart.isoformat())
    await _send(ctx, uid, f"<b>{i + 1}/4 · {SPHERES[i]}</b>\nWelches Ziel haben Sie für dieses Quartal?",
                Kb([[Btn("Überspringen", callback_data="den:qskip")]]))


async def qgoals_kb(uid, qstart):
    rows = await db.day_qgoals(uid, qstart)
    b = [[Btn(("✅ " if r["done"] else "▫️ ") + f"{SPHERES[r['sphere']].split()[0]} {r['text'][:36]}",
              callback_data=f"den:qgt:{qstart:%Y%m%d}:{r['sphere']}")] for r in rows]
    b.append([Btn("Fertig", callback_data=f"den:qgd:{qstart:%Y%m%d}")])
    return Kb(b)


async def send_qreview(ctx, uid, qstart):
    if not await db.day_qgoals(uid, qstart):
        return
    await _send(ctx, uid, f"🧭 <b>Bilanz des Quartals {qstart:%d.%m} – {add_months(qstart, 3) - timedelta(days=1):%d.%m}</b>\n\nMarkieren Sie die Ziele, die geklappt haben:", await qgoals_kb(uid, qstart))


def _pct(done, n):
    return round(100 * done / n) if n else 0


def _tip(pr, pct, repeated):
    p1, p3 = pr.get(1, [0, 0]), pr.get(3, [0, 0])
    if repeated:
        return "Wenn eine Aufgabe immer wieder verschoben wird, teilen Sie sie in einen kleinen ersten Schritt von 10 Minuten oder fragen Sie sich, ob Sie sie wirklich brauchen."
    if p1[0] and p1[1] / p1[0] < 0.6:
        return "Die Hauptaufgaben werden oft nicht fertig. Versuchen Sie, nur eine Hauptaufgabe zu planen und sie in der ersten Tageshälfte zu erledigen."
    if pct >= 80:
        return "Ein tolles Ergebnis! Sie spüren Ihre Kräfte gut. Sie können sich bei der Hauptaufgabe ruhig etwas mehr zutrauen."
    if p3[0] and p3[1] / p3[0] < 0.5 and p1[0] and p1[1] / p1[0] >= 0.6:
        return "Das Wichtigste erledigen Sie, die dritte Aufgabe bleibt oft liegen. Das ist normal: Sie heißt ja „wenn die Kraft reicht“."
    return "Schauen Sie, an welchen Tagen die Aufgaben leichter liefen, und planen Sie Wichtiges auf ähnliche Tage. Im Wochenüberblick sehen Sie, wofür sich jeder Tag eignet."


def _raz(c):
    return "Mal" if c % 10 in (2, 3, 4) and c % 100 not in (12, 13, 14) else "Mal"


SUM_TITLES = {1: "des Monats", 3: "der drei Monate", 6: "des Halbjahres", 12: "des Jahres"}


async def summary_text(uid, du, d1, d2, title, big=False):
    """Подробный итог за период: месяц, квартал, полгода или год."""
    rows = await db.day_tasks_range(uid, d1, d2)
    grats = await db.day_grat_range(uid, d1, d2)
    L = [f"📊 <b>{title}</b>", f"{d1:%d.%m.%Y} – {d2:%d.%m.%Y}", ""]
    n, done = len(rows), sum(1 for r in rows if r["done"])
    pct = _pct(done, n)
    if not rows:
        L.append("Für diesen Zeitraum wurden keine Aufgaben notiert.")
    else:
        L.append(f"📋 Geplant <b>{n}</b>, erledigt <b>{done}</b> ({pct} %)")
        pr = {}
        for r in rows:
            p = r["prio"] or r["idx"]
            a_ = pr.setdefault(p, [0, 0]); a_[0] += 1; a_[1] += r["done"]
        names = {1: "Hauptaufgaben", 2: "Aufgaben im Laufe des Tages", 3: "„Wenn die Kraft reicht“"}
        L += ["", "<b>Nach Wichtigkeit</b>"] + [f"{PRIO[p]} {names[p]}: {pr[p][1]} von {pr[p][0]} ({_pct(pr[p][1], pr[p][0])} %)"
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
            label = "Nach Wochen"
        else:
            for a_, b_ in segments(d1, d2):
                rr = [r for r in rows if a_ <= r["day"] <= b_]
                g = sum(1 for x in grats if a_ <= x["day"] <= b_)
                parts.append((f"{cap(MN[a_.month])[:3]} {a_.year % 100:02d}", sum(1 for r in rr if r["done"]), len(rr), g))
            label = "Nach Monaten"
        if parts:
            L += ["", f"<b>{label}</b>"]
            for p in parts:
                line = f"{p[0]}: {p[1]} von {p[2]}" + (f" ({_pct(p[1], p[2])}%)" if p[2] else "")
                if big:
                    line += f" · 🙏 {p[3]}"
                L.append(line)
            withn = [p for p in parts if p[2]]
            if len(withn) > 1:
                best = max(withn, key=lambda p: (p[1] / p[2], p[2]))
                worst = min(withn, key=lambda p: (p[1] / p[2], -p[2]))
                L.append(f"Am besten: {best[0]} ({_pct(best[1], best[2])} %)")
                if worst != best:
                    L.append(f"Am schwersten: {worst[0]} ({_pct(worst[1], worst[2])} %)")
            if big and len(withn) >= 4:
                h = len(withn) // 2
                p1 = _pct(sum(p[1] for p in withn[:h]), sum(p[2] for p in withn[:h]))
                p2 = _pct(sum(p[1] for p in withn[h:]), sum(p[2] for p in withn[h:]))
                L.append(f"Erste Hälfte {p1} %, zweite {p2} %: " + ("Sie finden Ihren Rhythmus ↑" if p2 > p1 else "zum Ende hin wurde es schwerer ↓" if p2 < p1 else "gleichmäßig"))
        # сравнение с предыдущим таким же периодом
        if not big:
            prev = await db.day_tasks_range(uid, d1 - (d2 - d1) - timedelta(days=1), d1 - timedelta(days=1))
            if prev:
                pp = _pct(sum(1 for r in prev if r["done"]), len(prev))
                L.append(f"Letzter Monat: {pp} %, jetzt {pct} % (" + ("↑ besser" if pct > pp else "↓ weniger" if pct < pp else "gleich") + ")")
        cnt = {}
        for r in rows:
            if not r["done"]:
                k = r["text"].strip().lower()
                cnt[k] = (cnt.get(k, (0, r["text"]))[0] + 1, r["text"])
        repeated = sorted([v for v in cnt.values() if v[0] >= 3], reverse=True)[:5]
        if repeated:
            L += ["", "<b>🔁 Am häufigsten verschoben</b>"] + [f"• {t}: {c} {_raz(c)}" for c, t in repeated]
        done_c = {}
        for r in rows:
            if r["done"]:
                k = r["text"].strip().lower()
                done_c[k] = (done_c.get(k, (0, r["text"]))[0] + 1, r["text"])
        habits = sorted([v for v in done_c.values() if v[0] >= 4], reverse=True)[:5]
        if habits:
            L += ["", "<b>💪 Ihre beständigen Aufgaben</b>"] + [f"• {t}: erledigt {c} {_raz(c)}" for c, t in habits]
        L += ["", f"💡 {_tip(pr, pct, repeated)}"]
    if grats:
        L.append(f"🙏 Dankbarkeit in diesem Zeitraum: {len(grats)}")
    nts = [r for r in await db.notes_all(uid) if d1 <= r["created_at"].astimezone(BERLIN).date() <= d2]
    if nts:
        L.append(f"📒 Notizen notiert: {len(nts)}, mit ✅ markiert {sum(1 for r in nts if r['done'])}")
    if big:
        qg = await db.day_qgoals_range(uid, d1, d2)
        if qg:
            L += ["", "<b>🧭 Ziele der Quartale</b>"] + [f"{'✅' if r['done'] else '▫️'} {r['qstart']:%d.%m} · {SPHERES[r['sphere']].split()[0]} {r['text']}" for r in qg]
            L.append(f"Erreicht {sum(1 for r in qg if r['done'])} von {len(qg)}")
        L += ["", "Überlegen Sie, was Sie aus diesem Zeitraum mitnehmen und was Sie hinter sich lassen möchten 💛"]
    return "\n".join(L)


async def mgoals_kb(uid, period):
    rows = await db.day_goals(uid, period)
    if not rows:
        return None
    b = [[Btn(("✅ " if r["done"] else "▫️ ") + r["text"][:40], callback_data=f"den:mgt:{period:%Y%m%d}:{r['idx']}")] for r in rows]
    b.append([Btn("Fertig", callback_data=f"den:mgd:{period:%Y%m%d}")])
    return Kb(b)


async def send_month_summary(ctx, uid, du, ps, pe):
    await _send(ctx, uid, (await summary_text(uid, du, ps, pe, "Bilanz des Monats"))[:4000])
    kb = await mgoals_kb(uid, ps)
    if kb:
        await _send(ctx, uid, "🎯 Markieren Sie die Monatsziele, die geklappt haben:", kb)


async def send_quarter_summary(ctx, uid, du, qs, qe):
    await _send(ctx, uid, (await summary_text(uid, du, qs, qe, "Bilanz des Quartals", big=True))[:4000])
    await send_qreview(ctx, uid, qs)


# Вопросы для планирования по энергии завтрашнего дня (по личному дню; 0 = день обнуления)
REC_Q = {
    1: ("Was Neues möchten Sie morgen beginnen, und sei es nur mit einem ersten kleinen Schritt?",
        "Wen sollten Sie morgen kennenlernen, kontaktieren oder mit wem eine Idee teilen?",
        "Welche Zeit widmen Sie morgen sich selbst und Ihren Zielen?"),
    2: ("Mit wem ist es morgen wichtig, sich zu treffen oder offen zu sprechen?",
        "Worüber möchten Sie sich einigen, oder was möchten Sie gemeinsam mit jemandem tun?",
        "Wie sorgen Sie morgen für sich, um besser zu verstehen, was Sie wollen?"),
    3: ("Was Neues möchten Sie morgen erfahren oder lernen?",
        "Welche Fahrt, welches Treffen oder welche Aufgabe in Bewegung können Sie für morgen planen?",
        "Welche Sache, die schon lange feststeckt, können Sie morgen voranbringen?"),
    4: ("Welche aufgeschobene Arbeit erledigen Sie morgen?",
        "Wo schaffen Sie morgen Ordnung: zu Hause, bei Aufgaben, bei Unterlagen?",
        "Welche Bewegung oder welchen Sport bauen Sie morgen in Ihren Tag ein?"),
    5: ("Wen sollten Sie morgen anrufen oder wem schreiben?",
        "Welche wichtige Frage lässt sich morgen besser im Gespräch klären?",
        "Welcher Schritt erweitert morgen Ihr Vorhaben oder Ihren Kreis?"),
    6: ("Womit machen Sie sich morgen eine Freude?",
        "Welche Zeit verbringen Sie mit Ihren Liebsten, und was unternehmen Sie gemeinsam?",
        "Was Schönes oder Angenehmes können Sie in den morgigen Tag bringen?"),
    7: ("Welche ruhige Zeit für sich planen Sie morgen: Übung, Spaziergang, Lesen?",
        "Worüber möchten Sie morgen in Ruhe nachdenken oder allein arbeiten?",
        "Welche eine Gewohnheit oder Aufgabe erledigen Sie morgen mit Disziplin?"),
    8: ("Welche wichtige Aufgabe bringen Sie morgen zum Ergebnis?",
        "Welche Geld- oder Arbeitsfrage sollten Sie morgen klären?",
        "Wo braucht es morgen Willenskraft, und welchen Schritt gehen Sie trotz Zweifeln?"),
    9: ("Welche begonnene Aufgabe schließen Sie morgen ab?",
        "Wovon Überflüssigem können Sie sich morgen trennen: Dinge, Aufgaben, Verpflichtungen?",
        "Wem können Sie morgen helfen oder wem danken?"),
    0: ("Welche leichte Aufgabe erledigen Sie morgen ohne Eile?",
        "Wie erholen Sie sich morgen und tanken Kraft?",
        "Welche Kleinigkeit, die schon lange offen ist, können Sie morgen erledigen?"),
}

TASK_Q = {1: "1️⃣ Welche Aufgabe ist <b>zuerst</b> dran?",
          2: "2️⃣ Welche Aufgabe erledigen Sie <b>im Laufe des Tages</b>?",
          3: "3️⃣ Welche Aufgabe können Sie machen, <b>wenn die Kraft reicht</b>?"}


async def ask_task(ctx, uid, d, q):
    """Задаёт вопрос q (1–3) про дела на день d. Пропускает уже записанные."""
    ud = ctx.application.user_data[uid]
    have = await db.day_tasks(uid, d)
    if q > 3 or len(have) >= 3:
        ud.pop("den_st", None)
        return await task_summary(ctx, uid, d)
    ud.update(den_st="task", den_td=d.isoformat(), den_q=q)
    when = "heute" if d == today() else "morgen"
    question = TASK_Q[q]
    if ud.get("den_rec"):  # вопросы по энергии дня (сегодня или завтра)
        du = await db.day_user(uid)
        p = 0 if d.day in ZERO else day_energy(du["bd"], d)[1]
        rq = REC_Q[p][q - 1]
        if d == today():
            rq = rq.replace("morgigen", "heutigen").replace("morgen", "heute")
        question = f"{PRIO[q]} {rq}"
    await _send(ctx, uid, question + f"\nSchreiben Sie eine Aufgabe für {when}.",
                Kb([[Btn("Überspringen", callback_data="den:tskip"), Btn("Fertig", callback_data="den:tdone")]]))


async def task_summary(ctx, uid, d):
    t = await tasks_text(uid, d)
    when = "heute" if d == today() else "morgen"
    if not t:
        return await _send(ctx, uid, f"Gut 🌿 Für {when} keine Aufgaben. Aufschreiben können Sie jederzeit: „🌿 Mein Tag“ → „📝 Aufgaben für heute“"
                                     + (" → „🗓 Aufgaben für morgen notieren“." if when == "morgen" else "."))
    await _send(ctx, uid, f"Notiert für {when}:\n{t}\n\n" + ("Am Abend schauen wir, was geklappt hat 🌿" if when == "heute" else "Ich erinnere Sie morgen früh 🌿"))
    du = await db.day_user(uid)
    if du:
        await send_menu(ctx, uid, du)


async def ask_plan(ctx, uid, du):
    d = today() + timedelta(days=1)
    if not has_access(du, d):
        ctx.application.user_data[uid].pop("den_st", None)
        if trial_day(du) == TRIAL_DAYS:
            return await _send(ctx, uid, "🌙 Heute ist der letzte Tag Ihrer geschenkten Woche. Danke, dass Sie diese Woche bei „Mein Tag“ waren 🌿\n\nWenn Sie weitermachen möchten, kommt morgen früh wie gewohnt die Energie des Tages und zu Monatsbeginn ein ausführlicher Plan.",
                               Kb([[Btn("💳 Weitermachen", callback_data="den:offer"), Btn("ℹ️ Was enthalten ist", callback_data="den:about")]]))
        return await _send(ctx, uid, "Morgen endet Ihr Zugang. Wenn Sie weitermachen möchten, tippen Sie in „Mein Tag“ auf „Zugang verlängern“ 🌿",
                           Kb([[Btn("💳 Zugang verlängern", callback_data="den:offer")]]))
    ctx.application.user_data[uid].pop("den_st", None)
    td = trial_day(du)
    if td in (1, 2) and not await db.day_tasks_range(uid, today() - timedelta(days=td - 1), d):
        n, p = day_energy(du["bd"], d)
        return await _send(ctx, uid, f"🌙 Morgen ist bei Ihnen ein <b>{DAYN[p]}</b>: {low(dict(CATS)[p])}.\n\nSollen wir eine Aufgabe für morgen notieren? Das dauert 10 Sekunden, und morgen früh sage ich Ihnen, wie sie am besten zur Energie des Tages passt.",
                           Kb([[Btn("📝 Aufgabe notieren", callback_data="den:plan"), Btn("Nicht jetzt", callback_data="den:noplan")]]))
    await _send(ctx, uid, f"🗓 {tomorrow_hint(du['bd'], d)}\n\nMöchten Sie Ihre Aufgaben für morgen planen?",
                Kb([[Btn("✨ Nach den Empfehlungen des Tages", callback_data="den:planrec")],
                    [Btn("✍️ Eigene Aufgaben", callback_data="den:plan")],
                    [Btn("⏰ Später", callback_data="den:planlater"), Btn("Ohne Plan", callback_data="den:noplan")]]))


async def plan_remind(ctx):
    """Напоминание через час после «Позже»."""
    uid = ctx.job.data
    du = await db.day_user(uid)
    if du and du["bd"] and len(await db.day_tasks(uid, today() + timedelta(days=1))) < 3:
        await ask_plan(ctx, uid, du)


PRIO = {1: "1️⃣", 2: "2️⃣", 3: "3️⃣"}


def day_name(d):
    t = today()
    if d == t + timedelta(days=1):
        return "Morgen"
    if d == t:
        return "Heute"
    if d == t - timedelta(days=1):
        return "Gestern"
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
    blocks = [f"<b>{day_name(d)}, {d.day}. {MNg[d.month]}</b>\n" + "\n".join(task_line(r) for r in by[d])
              for d in sorted(by, reverse=True)]
    past = [r for r in rows if r["day"] <= today()]
    head = f"📋 <b>Meine Aufgaben vom {d_lo.day}. {MNg[d_lo.month]} bis {d_hi.day}. {MNg[d_hi.month]}</b>"
    body = "\n\n".join(blocks) if blocks else "In diesen Tagen gab es keine Aufgaben."
    if past:
        body += f"\n\nIn diesen Tagen erledigt: {sum(1 for r in past if r['done'])} von {len(past)}"
    tot = await db.day_tasks_total(uid, today())
    if tot["n"]:
        body += f"\n📊 Insgesamt: erledigt {tot['done']} von {tot['n']} ({round(100 * tot['done'] / tot['n'])} %)"
    return head + "\n\n" + body + "\n\n1️⃣ Hauptaufgabe · 2️⃣ im Laufe des Tages · 3️⃣ wenn die Kraft reicht"


async def grats_week_text(uid, off=0):
    t0 = today() - timedelta(days=off)
    d_lo = t0 - timedelta(days=6)
    rows = await db.day_grat_range(uid, d_lo, t0)
    by = {}
    for r in rows:
        by.setdefault(r["day"], []).append(r["text"])
    head = f"🙏 <b>Wofür ich dankbar war: {d_lo.day}. {MNg[d_lo.month]} bis {t0.day}. {MNg[t0.month]}</b>"
    blocks = [f"<b>{day_name(d)}, {d.day}. {MNg[d.month]}</b>\n" + "\n".join("• " + x for x in by[d]) for d in sorted(by, reverse=True)]
    body = "\n\n".join(blocks) if blocks else "In diesen Tagen haben Sie nichts notiert."
    tot = await db.day_grat_total(uid)
    if tot:
        body += f"\n\n💛 Insgesamt notiert: {tot}"
    return head + "\n\n" + body


async def history_nav(kind, uid, off):
    first = await (db.day_tasks_first(uid) if kind == "tasks" else db.day_grat_first(uid))
    nav = []
    if first and first < today() - timedelta(days=off + 6):
        nav.append(Btn("◀️ Früher", callback_data=f"den:{kind}:{off + 7}"))
    if off > 0:
        nav.append(Btn("Später ▶️", callback_data=f"den:{kind}:{max(off - 7, 0)}"))
    return Kb([nav, [MENU_BTN]] if nav else [[MENU_BTN]])


async def weekly_tasks_report(uid, mon):
    """Подробный итог недели по делам (понедельник–воскресенье, начиная с mon)."""
    sun = mon + timedelta(days=6)
    rows = await db.day_tasks_range(uid, mon, sun)
    rng = f"{mon.day}. {MNg[mon.month]} – {sun.day}. {MNg[sun.month]}"
    if not rows:
        return (f"📊 <b>Ihre Woche in Zahlen · {rng}</b>\n\nLetzte Woche haben Sie keine Aufgaben notiert. Fangen Sie doch mit einer einzigen wichtigen Sache pro Tag an: So erkennen Sie Ihren Rhythmus leichter 🌿")
    n, done = len(rows), sum(1 for r in rows if r["done"])
    pct = round(100 * done / n)
    L = [f"📊 <b>Ihre Woche in Zahlen · {rng}</b>", "", f"Geplant <b>{n}</b>, erledigt <b>{done}</b> ({pct} %)."]
    # по важности
    pr = {}
    for r in rows:
        p = r["prio"] or r["idx"]
        a = pr.setdefault(p, [0, 0]); a[0] += 1; a[1] += r["done"]
    names = {1: "Hauptaufgaben", 2: "Aufgaben im Laufe des Tages", 3: "„Wenn die Kraft reicht“"}
    L += ["", "<b>Nach Wichtigkeit</b>"] + [f"{PRIO[p]} {cap(names[p])}: {pr[p][1]} von {pr[p][0]}" for p in sorted(pr) if p in names]
    # по дням
    days = {}
    for r in rows:
        a = days.setdefault(r["day"], [0, 0]); a[0] += 1; a[1] += r["done"]
    best = max(days.items(), key=lambda x: (x[1][1] / x[1][0], x[1][0]))
    worst = min(days.items(), key=lambda x: (x[1][1] / x[1][0], -x[1][0]))
    empty = [WDs[i] for i in range(7) if mon + timedelta(days=i) not in days]
    L += ["", "<b>Nach Tagen</b>", f"Bester Tag: {WDl[best[0].weekday()]} ({best[1][1]} von {best[1][0]})"]
    if worst[0] != best[0] and worst[1][1] < worst[1][0]:
        L.append(f"Am schwersten: {WDl[worst[0].weekday()]} ({worst[1][1]} von {worst[1][0]})")
    if empty:
        L.append("Tage ohne Plan: " + ", ".join(empty))
    # сравнение с прошлой неделей
    prev = await db.day_tasks_range(uid, mon - timedelta(days=7), mon - timedelta(days=1))
    if prev:
        pp = round(100 * sum(1 for r in prev if r["done"]) / len(prev))
        arrow = "↑ besser" if pct > pp else ("↓ weniger" if pct < pp else "gleich")
        L.append(f"Eine Woche davor: {pp} %, jetzt {pct} % ({arrow})")
    # что откладывается
    month = await db.day_tasks_range(uid, sun - timedelta(days=27), sun)
    cnt = {}
    for r in month:
        if not r["done"]:
            k = r["text"].strip().lower()
            cnt[k] = (cnt.get(k, (0, r["text"]))[0] + 1, r["text"])
    this_undone = {r["text"].strip().lower() for r in rows if not r["done"]}
    rep_ = [(c, t) for k, (c, t) in cnt.items() if c >= 2 and k in this_undone]
    raz = lambda c: "Mal" if c % 10 in (2, 3, 4) and c % 100 not in (12, 13, 14) else "Mal"
    undone = [r for r in rows if not r["done"]]
    if undone:
        L += ["", "<b>Nicht erledigt</b>"] + [f"▫️ {r['text']} ({WDs[r['day'].weekday()]})" for r in undone]
    if rep_:
        L += ["", "<b>🔁 Nicht zum ersten Mal verschoben</b>"] + [f"• {t}: {c} {raz(c)} nicht erledigt in 4 Wochen" for c, t in sorted(rep_, reverse=True)[:5]]
    # вывод
    p1 = pr.get(1, [0, 0]); p3 = pr.get(3, [0, 0])
    if rep_:
        tip = "Wenn eine Aufgabe immer wieder verschoben wird, teilen Sie sie in einen kleinen ersten Schritt von 10 Minuten oder fragen Sie sich, ob Sie sie wirklich brauchen."
    elif p1[0] and p1[1] / p1[0] < 0.6:
        tip = "Die Hauptaufgaben werden oft nicht fertig. Versuchen Sie, nur eine Hauptaufgabe zu planen und sie in der ersten Tageshälfte zu erledigen."
    elif pct >= 80:
        tip = "Eine richtig gute Woche! Sie schätzen Ihre Kräfte gut ein. Bei der wichtigsten Aufgabe dürfen Sie sich ruhig etwas mehr zutrauen."
    elif p3[0] and p3[1] / p3[0] < 0.5 and p1[0] and p1[1] / p1[0] >= 0.6:
        tip = "Das Wichtigste erledigen Sie, die dritte Aufgabe bleibt oft liegen. Das ist normal: Sie heißt ja „wenn die Kraft reicht“, machen Sie sich deswegen keine Vorwürfe."
    else:
        tip = "Schauen Sie, an welchen Tagen die Aufgaben leichter liefen, und planen Sie Wichtiges auf ähnliche Tage. Im Wochenüberblick sehen Sie, wofür sich jeder Tag eignet."
    L += ["", f"💡 {tip}"]
    g = await db.day_grat_range(uid, mon, sun)
    if g:
        L.append(f"🙏 Dankbare Momente in dieser Woche: {len(g)}")
    L += ["", "<b>Alle Aufgaben der Woche</b>"]
    by = {}
    for r in rows:
        by.setdefault(r["day"], []).append(r)
    for d in sorted(by):
        L.append(f"<b>{WDs[d.weekday()]} {d.day}.</b>: " + " · ".join(("✅ " if r["done"] else "▫️ ") + r["text"] for r in by[d]))
    return "\n".join(L)


async def done_kb(uid, d):
    rows = await db.day_tasks(uid, d)
    # в кнопке то, что человек видит (0/1): нажатие ставит противоположное, а не «переключает вслепую»
    btns = [[Btn(("✅ " if r["done"] else "▫️ ") + r["text"][:40], callback_data=f"den:done:{d:%Y%m%d}:{r['idx']}:{int(r['done'])}")] for r in rows]
    btns.append([Btn("Fertig", callback_data=f"den:donefin:{d:%Y%m%d}")])
    return Kb(btns)


async def ask_feedback(ctx, uid):
    await _send(ctx, uid, "Die Testwoche ist vorbei 💛 Erzählen Sie bitte, wie sie war: 3 kurze Fragen, Ihre Antworten helfen uns, „Mein Tag“ besser zu machen.\n\n<b>1. Was hat Ihnen am besten gefallen?</b>",
                Kb([[Btn(lab, callback_data=f"den:fb1:{k}")] for k, lab in LIKED]))


async def access_job(ctx: ContextTypes.DEFAULT_TYPE):
    """Раз в день: конец пробной недели, отзыв, напоминание о конце оплаченного срока."""
    d = today()
    for du in await db.day_all_users():
        if du["lang"] != LANG:
            continue
        uid = du["user_id"]
        if du["bd"] and has_access(du, d):
            await engagement(ctx, uid, du, d)
            if du["paid_from"] and is_paid(du, d) and not du["mfb_done"] and d >= du["paid_from"] + timedelta(days=30):
                await db.day_set(uid, mfb_done=True)
                UD(ctx, uid)["den_st"] = "mfb1"
                await _send(ctx, uid, "🌿 Sie sind jetzt seit einem Monat bei „Mein Tag“. Darf ich Ihnen 3 kurze Fragen stellen? Antworten Sie, wie es Ihnen passt, kurz oder ausführlich.\n\n<b>1. Was hat sich in diesem Monat verändert?</b>", Kb([[Btn("⏭ Feedback überspringen", callback_data="den:mfbskip")]]))
        elif not has_term(du, d):
            await forget_check(ctx, uid, du, d)
        paid = du["paid_until"]
        if paid and paid >= d - timedelta(days=1):
            if du["sub_id"] and not du["sub_cancel"]:
                continue  # подписка: напоминание присылает stripe_job
            if paid == d + timedelta(days=3):
                await _send(ctx, uid, f"⏳ In 3 Tagen, am {paid:%d.%m}, endet Ihr Zugang zu „Mein Tag“.\n\n" + offer_text(), offer_kb(uid))
            elif paid == d - timedelta(days=1):
                await _send(ctx, uid, "Ihr Zugang zu „Mein Tag“ ist abgelaufen. Danke, dass Sie dabei waren! 🌿\n\n" + offer_text(), offer_kb(uid))
            continue
        if not du["bd"]:
            continue
        if du["trial_until"] == d:
            await _send(ctx, uid, "Heute ist der letzte Tag der Testwoche 🌿\n\n" + offer_text(), offer_kb(uid))
        elif du["trial_until"] == d - timedelta(days=1) and not paid:
            await db.ev(uid, "trial_end")
            await notify_admins(ctx, f"🌿 Пробная неделя закончилась: {du['name']} (ID {uid})")
            if not du["fb_done"]:
                await ask_feedback(ctx, uid)
        elif du["trial_until"] == d - timedelta(days=3) and not paid and not du["trial_ask"]:
            await db.day_set(uid, trial_ask=True)
            await _send(ctx, uid, "🌿 Darf ich eine Frage stellen? Was hat Sie davon abgehalten, mit „Mein Tag“ weiterzumachen? Ihre Antwort hilft uns, ihn besser zu machen.",
                        Kb([[Btn("💶 Zu teuer", callback_data="den:ta:price"), Btn("⏳ Keine Zeit gehabt", callback_data="den:ta:time")],
                            [Btn("🙅 Nicht meins", callback_data="den:ta:notme"), Btn("🤔 Ich überlege noch", callback_data="den:ta:think")],
                            [Btn("✍️ Mit eigenen Worten", callback_data="den:ta:own")]]))


DEL_DAYS = 90  # через сколько дней без доступа и без активности удалять записи


async def forget_check(ctx, uid, du, d):
    """Записи «Мой день» удаляются через 3 месяца без доступа и активности; за 7 дней предупреждение."""
    vals = [x for x in (du["last_act"], du["trial_until"], du["paid_until"]) if x]
    if not vals:
        return
    last = max(vals)
    if du["del_warn"] is None and d >= last + timedelta(days=DEL_DAYS - 7):
        await db.day_set(uid, del_warn=d)
        return await _send(ctx, uid, f"🌿 Sie waren lange nicht bei „Mein Tag“. In 7 Tagen, am {d + timedelta(days=7):%d.%m}, lösche ich Ihre Einträge: Aufgaben, Dankbarkeiten, Notizen und Ziele. So schützen wir Ihre Daten.\n\nWenn Sie sie behalten möchten, tippen Sie auf den Button.",
                           Kb([[Btn("💾 Meine Einträge behalten", callback_data="den:keep")], [Btn("💳 Zurück zu „Mein Tag“", callback_data="den:offer")]]))
    if du["del_warn"] and d >= du["del_warn"] + timedelta(days=7) and (du["last_act"] is None or du["last_act"] <= du["del_warn"]):
        await db.ev(uid, "den_forget")
        await db.day_forget(uid)
        await notify_admins(ctx, f"🗑 «Мой день»: удалены записи неактивной участницы {du['name'] or ''} (ID {uid}): 3 месяца без доступа и активности")


async def engagement(ctx, uid, du, d):
    """Раз в день: один раз спросить про режим сообщений, мягко спросить, если человек пропал, и сделать бот тише."""
    await ensure_rkb(ctx, uid, du)
    if du["old_goals"] is None and await db.old_goals_any(uid):
        await db.day_set(uid, old_goals="asked")
        return await _send(ctx, uid, OLD_GOALS_MSG, Kb([[Btn("🎯 Zu den neuen Zielen wechseln", callback_data="den:oldc:new")],
                                                       [Btn("📋 Die früheren behalten", callback_data="den:oldc:old")]]))
    la = du["last_act"]
    if la is None:
        return await db.day_set(uid, last_act=d)
    if not du["mode_asked"] and trial_day(du, d) not in (1, 2, 3, 4):
        await db.day_set(uid, mode_asked=True)
        return await _send(ctx, uid, MODE_Q, mode_kb())
    gone = (d - la).days
    ci = du["checkin_at"]
    if gone >= 3 and (ci is None or ci < la):
        await db.day_set(uid, checkin_at=d)
        return await _send(ctx, uid, "🌿 Sie waren ein paar Tage nicht bei „Mein Tag“. Ist alles in Ordnung? Was trifft am ehesten zu?",
                           Kb([[Btn("⏳ Keine Zeit", callback_data="den:ci:time")], [Btn("📨 Zu viele Nachrichten", callback_data="den:ci:many")],
                               [Btn("🤔 Unklar, wie es funktioniert", callback_data="den:ci:help")],
                               [Btn("🌿 Alles gut, nur eine Pause", callback_data="den:ci:pause")]]))
    if ci and ci > la and (d - ci).days >= 3 and (du["mode"] or "norm") != "calm" and not du["prev_mode"]:
        await db.day_set(uid, prev_mode=du["mode"] or "norm", mode="calm")
        await _send(ctx, uid, "🌿 Ich schicke Ihnen vorerst nur die Energie des Tages, ohne Fragen. Wenn Sie zu Aufgaben und Dankbarkeit zurückkehren möchten, finden Sie alles im Menü.",
                    Kb([[Btn("Gut", callback_data="den:qt:ok"), Btn("Nein, alles wie vorher", callback_data="den:qt:back")]]))


async def trial_summary(ctx, uid, du, d):
    """6-й день недели в подарок: что уже получилось за эти дни."""
    d1 = du["trial_until"] - timedelta(days=TRIAL_DAYS - 1)
    tasks, g, n = await db.day_trial_stats(uid, d1, d - timedelta(days=1))
    done = sum(1 for t in tasks if t["done"])
    L = ["🌿 <b>Ihre Woche mit „Mein Tag“</b>", ""]
    if tasks:
        L.append(f"📝 Aufgaben notiert: <b>{len(tasks)}</b> · erledigt: <b>{done}</b>")
    if g:
        L.append(f"🙏 Dankbarkeiten: <b>{g}</b>")
    if n:
        L.append(f"📒 Notizen: <b>{n}</b>")
    by = {}
    for t in tasks:
        by.setdefault(t["day"], []).append(t["done"])
    good = [x for x in sorted(by) if len(by[x]) and sum(by[x]) == len(by[x])]
    if good:
        names = [f"{WDl[x.weekday()]}, {dmg(x)} ({DAYN[day_energy(du['bd'], x)[1]]})" for x in good[:3]]
        L.append("✨ Alle Aufgaben geschafft: " + ", ".join(names))
    if len(L) == 2:
        L.append("Diese Tage waren ein Kennenlernen. Auch wenn noch nichts notiert ist, können Sie es morgen noch ausprobieren: drei Aufgaben für den Tag und drei Dankbarkeiten am Abend.")
    else:
        L += ["", "Schauen Sie, an welchen Tagen die Aufgaben leichter gingen: oft passt das zur Energie des Tages. Je länger Sie „Mein Tag“ nutzen, desto besser sehen Sie Ihren Rhythmus."]
    L += ["", "Morgen ist der letzte Tag Ihrer geschenkten Woche. Wenn Sie weitermachen möchten: ein Monat kostet 7,90 €, mit Monatsplan, Wochenübersichten, Zielen und Bilanzen."]
    await _send(ctx, uid, "\n".join(L), Kb([[Btn("💳 Weitermachen", callback_data="den:offer")]]))
    await db.ev(uid, "trial_summary", f"{len(tasks)}/{done}/{g}")


async def admin_usage(update: Update, ctx: ContextTypes.DEFAULT_TYPE, is_admin):
    """/den_usage — чем пользуются в «Мой день» за 7 дней; /den_usage 30 — за 30 дней."""
    if not is_admin(update):
        return
    try:
        days = max(1, int(ctx.args[0])) if ctx.args else 7
    except ValueError:
        days = 7
    d1 = today() - timedelta(days=days - 1)
    since = datetime.combine(d1, dtime(0), tzinfo=BERLIN)
    r = await db.den_usage(d1, since)
    allu = [x for x in await db.day_all_users() if x["bd"] and has_term(x, today())]
    ev = {}
    for e in r["ev"]:
        ev[(e["kind"], e["detail"])] = (e["u"], e["n"])
    def b(k):
        u, n = ev.get(("den_btn", k), (0, 0))
        return f"{u} чел. ({n} раз)" if u else "0"
    t, g, nt, st = r["tasks"], r["grat"], r["notes"], r["steps"]
    avg = round(g["n"] / g["ud"], 1) if g["ud"] else 0
    L = [f"📊 <b>«Мой день» за {days} дн.</b> (с {d1:%d.%m})",
         f"Активных: <b>{r['active']}</b> из {len(allu)} с доступом", "",
         f"📝 Записывали дела: {t['u']} чел. · дел {t['n']} · сделано {t['done']} · отмечали {t['ud']} чел.",
         f"🙏 Благодарности: {g['u']} чел. · всего {g['n']} · в среднем {avg} за вечер",
         f"📒 Заметки: {nt['u']} чел. · записей {nt['n']}",
         f"🎯 Цели: поставили {r['goals']['n']} · шаги {st['u']} чел. · шагов {st['n']} · сделано {st['done']}",
         "", "<b>Нажатия кнопок</b>",
         f"☀️ Мой день сегодня: {b('today_energy')}",
         f"📝 Дела на сегодня: {b('today_tasks')} · ✅ вчерашние дела: {b('yday')}",
         f"📅 Мой год: {b('year')} · 🗓 Мой месяц: {b('month')} · 📆 Неделя: {b('week')}",
         f"📋 Мои дела: {b('tasks_list')} · 🙏 Мои благодарности: {b('grats_list')}",
         f"📒 Заметки: {b('notes')} · 📊 отчёт: {b('notes_report')}",
         f"🎯 Мои цели: {b('goals')} · 📖 Мой путь: {b('path')}",
         f"⏰ Время: {b('time')} · ℹ️ Что даёт: {b('about')} · 💳 Тарифы: {b('offer')}",
         f"🌿 Меню: {b('menu')}",
         f"⏸ Пауза: {ev.get(('den_pause', None), (0, 0))[0]} · 🇩🇪/🇷🇺 смена языка: {sum(v[0] for k, v in ev.items() if k[0] == 'lang')}",
         "", "<i>Нажатия кнопок считаются с момента установки этого обновления.</i>"]
    await update.message.reply_text("\n".join(L)[:4000], parse_mode="HTML")


async def admin_fit(update: Update, ctx: ContextTypes.DEFAULT_TYPE, is_admin):
    """/den_fit — выполняются ли дела чаще в определённые дни; /den_fit 30 — только за последние 30 дней."""
    if not is_admin(update):
        return
    try:
        days = max(1, int(ctx.args[0])) if ctx.args else None
    except ValueError:
        days = None
    d2 = today() - timedelta(days=1)  # только завершённые дни
    d1 = d2 - timedelta(days=days - 1) if days else date(2020, 1, 1)
    tasks, steps = await db.den_fit_data(d1, d2)

    def pc(a, n):
        return f"{a} из {n} ({round(100 * a / n)}%)" if n else "нет данных"

    def few(n):
        return " ⚠️ мало" if 0 < n < 30 else ""
    by_p, by_n, zero, rest, good, other = {}, {}, [0, 0], [0, 0], [0, 0], [0, 0]
    for r in tasks:
        n, p = day_energy(r["bd"], r["day"])
        for box in ((by_p.setdefault(p, [0, 0])), (zero if r["day"].day in ZERO else rest),
                    (good if is_good(r["day"]) else other)):
            box[0] += r["done"]
            box[1] += 1
        if r["day"].day not in ZERO:
            b = by_n.setdefault(n, [0, 0])
            b[0] += r["done"]
            b[1] += 1
    who = len({r["user_id"] for r in tasks})
    per = f"за последние {days} дн." if days else "за всё время"
    all_done = sum(r["done"] for r in tasks)
    L = [f"📊 <b>Энергии и выполнение дел</b> ({per})",
         f"Дел: {len(tasks)} у {who} чел. · выполнено в среднем {pc(all_done, len(tasks))}", "",
         "<b>По личному дню</b> (в какие дни дела получаются чаще):"]
    for p in range(1, 10):
        a, n = by_p.get(p, [0, 0])
        L.append(f"{p} · {DAYW[p]}: {pc(a, n)}{few(n)}")
    L += ["", f"🔴 Дни обнуления: {pc(*zero)}{few(zero[1])}", f"Остальные дни: {pc(*rest)}",
          f"🖋 Общие благоприятные дни: {pc(*good)}{few(good[1])}", f"Остальные дни: {pc(*other)}", "",
          "<b>По задаче дня</b> (без дней обнуления):"]
    for n in sorted(by_n, key=lambda k: -by_n[k][0] / by_n[k][1]):
        a, m = by_n[n]
        L.append(f"{n} «{PLAIN[n]}»: {pc(a, m)}{few(m)}")
    fit, unfit = [0, 0], [0, 0]
    for r in steps:
        p = day_energy(r["bd"], r["day"])[1]
        box = fit if p in KBEST.get(r["kind"], ()) else unfit
        box[0] += r["done"]
        box[1] += 1
    L += ["", "<b>Шаги к цели</b> (по типу шага):", f"В подходящий по энергии день: {pc(*fit)}{few(fit[1])}",
          f"В другой день: {pc(*unfit)}{few(unfit[1])}", "",
          "<i>⚠️ мало: меньше 30 дел в группе, разница может быть случайной. Выводы надёжнее, когда в каждой группе 30 и больше. "
          "Учитываются только записанные дела: неотмеченное дело считается невыполненным.</i>"]
    txt = "\n".join(L)
    for i in range(0, len(txt), 4000):
        await update.effective_message.reply_text(txt[i:i + 4000], parse_mode="HTML")


async def admin_oldgoals(update: Update, ctx: ContextTypes.DEFAULT_TYPE, is_admin):
    """/den_oldgoals — у кого есть записи в старых целях (до «🎯 Мои цели»)."""
    if not is_admin(update):
        return
    rows = await db.old_goals_users()
    if not rows:
        return await update.effective_message.reply_text("Записей в старых целях нет ни у кого ✅ Старые цели можно убирать.")
    L = [f"📋 <b>Старые цели</b>: записи есть у {len(rows)} чел.", ""]
    for r in rows:
        L.append(f"• {html.escape(r['name'] or '—')} (ID {r['user_id']}): месяц {r['m']}, квартал {r['q']}, полгода и год {r['l']}"
                 + (f" · последний период {r['last']:%m.%Y}" if r["last"] else ""))
    L += ["", "Этим людям после обновления придёт сообщение с выбором: перейти на новые цели или оставить старые."]
    await update.effective_message.reply_text("\n".join(L)[:4000], parse_mode="HTML")


async def admin_people(update: Update, ctx: ContextTypes.DEFAULT_TYPE, is_admin):
    """/den_people — кто чем пользуется за 7 дней; /den_people 30 — за 30 дней."""
    if not is_admin(update):
        return
    try:
        days = max(1, int(ctx.args[0])) if ctx.args else 7
    except ValueError:
        days = 7
    d1 = today() - timedelta(days=days - 1)
    since = datetime.combine(d1, dtime(0), tzinfo=BERLIN)
    BTN_NAMES = {"menu": "меню", "today_energy": "мой день сегодня", "year": "год", "month": "месяц", "week": "неделя",
                 "today_tasks": "дела на сегодня", "tasks_list": "мои дела", "grats_list": "мои благодарности", "notes": "заметки",
                 "notes_report": "отчёт заметок", "goals": "цели", "path": "мой путь", "time": "время", "about": "что даёт",
                 "offer": "тарифы", "yday": "вчерашние дела"}
    rows = await db.den_usage_people(d1, since)
    out = [f"👥 <b>Кто чем пользуется за {days} дн.</b> (с {d1:%d.%m})"]
    for r in rows:
        st = (f"до {r['paid_until']:%d.%m.%Y}" if r["paid_until"] and r["paid_until"] >= today() else
              f"проба до {r['trial_until']:%d.%m}" if r["trial_until"] and r["trial_until"] >= today() else "без доступа")
        flags = (" 🇩🇪" if r["lang"] == "de" else "") + ("" if r["active"] else " ⏸")
        L = [f"\n<b>{html.escape(r['name'] or '—')}</b> (ID {r['user_id']}) · {st}{flags}"]
        if r["tasks"]:
            L.append(f"📝 дела {r['tasks']} за {r['tdays']} дн. · сделано {r['done']} ({_pct(r['done'], r['tasks'])}%)")
        if r["grat"]:
            L.append(f"🙏 благодарности {r['grat']} за {r['gdays']} дн.")
        if r["notes"]:
            L.append(f"📒 заметки {r['notes']}")
        if r["goal"] or r["steps"]:
            L.append(f"🎯 цель {'есть' if r['goal'] else 'нет'} · шагов {r['steps']} · сделано {r['sdone']}")
        if r["btns"]:
            L.append("🔘 " + ", ".join(f"{BTN_NAMES.get(x.rsplit(' ', 1)[0], x.rsplit(' ', 1)[0])} {x.rsplit(' ', 1)[1]}"
                                         for x in r["btns"].split(", ")))
        if len(L) == 1:
            L.append("за этот период ничем не пользовался(ась)")
        L.append(f"🕒 последняя активность: {r['last']:%d.%m}" if r["last"] else "🕒 активности ещё не было")
        out.append("\n".join(L))
    text = "\n".join(out)
    while text:
        part, text = text[:3900], text[3900:]
        if text:
            cut = part.rfind("\n\n")
            if cut > 1000:
                part, text = part[:cut], part[cut:] + text
        await update.message.reply_text(part, parse_mode="HTML")


# ---------- регистрация и меню ----------
async def open_day(chat_id, uid, ctx):
    du = await db.day_user(uid)
    if du and du["bd"]:
        await ctx.bot.send_message(chat_id, f"🌿 <b>Mein Tag</b>\n{access_text(du)}", parse_mode="HTML", reply_markup=menu_kb(du))
        return
    await ctx.bot.send_message(chat_id, ABOUT, parse_mode="HTML")
    await ctx.bot.send_message(chat_id, INTRO, parse_mode="HTML",
                               reply_markup=Kb([[Btn("🌿 Ja, gern ausprobieren", callback_data="den:agree")]]))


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
        await ctx.bot.send_message(chat_id, "Danke! 💛 Ihren persönlichen Plan „Balance im Rhythmus“ als PDF erstellen wir und schicken ihn innerhalb von 3 Werktagen hierher." + ORDER_LEGAL,
                                   disable_web_page_preview=True)
        await PP.order(ctx.bot, u.id, du["name"] or u.first_name, du["bd"], LANG, 12, d, o["label"])
        if not du["bd"]:
            ctx.user_data["den_st"] = "pdf_bd"
            await ctx.bot.send_message(chat_id, "Für die Berechnung brauche ich Ihr Geburtsdatum. Schreiben Sie es bitte im Format TT.MM.JJJJ")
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
    txt = f"Danke! 💛 Tarif „{o['label']}“ bezahlt: Zugang bis {until:%d.%m.%Y}."
    if source == "den_msub":
        txt = (f"Danke! 💛 Ihr Abo ist abgeschlossen: {o['price']} € im Monat. Die nächste Abbuchung ist etwa am {until + timedelta(days=1):%d.%m.%Y}.\n3 Tage vor der Abbuchung erinnere ich Sie. Kündigen können Sie jederzeit: „Mein Tag“ → „🔄 Meine Verlängerung“.")
    if o["pdf"]:
        txt += "\n\nIhren persönlichen Plan als PDF erstellen wir und schicken ihn innerhalb von 3 Werktagen hierher."
    await ctx.bot.send_message(chat_id, txt + ORDER_LEGAL, disable_web_page_preview=True)
    if o["pdf"]:
        await PP.order(ctx.bot, u.id, du["name"] or u.first_name, du["bd"], LANG, o["months"], start, o["label"])
    du = await db.day_user(u.id)
    if not du["bd"]:
        return await open_day(chat_id, u.id, ctx)
    schedule(ctx.application, du)
    if cont:
        return await ctx.bot.send_message(chat_id, f"Die neue Laufzeit beginnt am {start:%d.%m.%Y}, den Plan dafür schicke ich Ihnen an diesem Tag 🌿")
    await open_period(ctx, u.id, du, start, until, o["months"])


async def open_period(ctx, uid, du, start, until, months):
    """Сообщения в начале оплаченного срока: обзор, план месяца, цели квартала."""
    if months >= 12:
        for m in year_overview_texts(du, start, until):
            await _send(ctx, uid, m)
    elif months > 1:
        await _send(ctx, uid, overview_text(du, start, until))
    await send_period_plan(ctx, uid, du, start)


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
    await ctx.bot.send_message(chat_id, f"🌿 In Ihrem Tarif ist „Mein Tag“ für ein Jahr enthalten: Zugang bis {until:%d.%m.%Y}.\nJeden Morgen erfahren Sie, wie Ihr Tag gestimmt ist, abends planen wir den nächsten Tag, und jeden Monat bekommen Sie einen ausführlichen Monatsplan.")
    du = await db.day_user(u.id)
    if not du["bd"]:
        return await open_day(chat_id, u.id, ctx)
    schedule(ctx.application, du)
    if cont:
        return
    await open_period(ctx, u.id, du, start, until, 12)


KEEP_BTN = Btn("↩️ So lassen", callback_data="den:open")


def time_kb(prefix, times, back=False):
    rows = [[Btn(t, callback_data=f"den:{prefix}:{t}") for t in times[i:i + 3]] for i in range(0, len(times), 3)]
    if back:
        rows.append([KEEP_BTN])
    return Kb(rows)


# какие кнопки считаем в /den_usage (нажатие → название функции)
USAGE_BTNS = {"open": "menu", "day": "today_energy", "year": "year", "month": "month", "mon": "month", "week": "week",
              "today": "today_tasks", "tasks": "tasks_list", "grats": "grats_list", "notes": "notes", "nrep": "notes_report",
              "goalsmenu": "goals", "zpath": "path", "time": "time", "about": "about", "offer": "offer", "yday": "yday",
              "recs": "records", "set": "settings"}


async def finish_menu(ctx, uid, hold):
    """Последнее сообщение человеку без кнопок и бот не ждёт ответа текстом: добавить кнопку меню."""
    m = hold.get(uid)
    if m is None or getattr(m, "reply_markup", None) is not None or getattr(m, "text", None) == RKB_TEXT:
        return
    if ctx.application.user_data.get(uid, {}).get("den_st"):
        return
    try:
        await ctx.bot.edit_message_reply_markup(uid, m.message_id, reply_markup=Kb([[MENU_BTN]]))
    except Exception as e:
        log.info("«Мой день»: кнопка меню не добавлена %s: %s", uid, e)


async def with_menu(fn, ctx, uid, *a):
    tok, hold = menu_track.start()
    try:
        res = await fn(*a)
        if res is not False:
            await finish_menu(ctx, uid, hold)
        return res
    finally:
        menu_track.stop(tok)


def menu_job(fn):
    async def job(ctx):
        return await with_menu(fn, ctx, ctx.job.data, ctx)
    job.__name__ = fn.__name__
    return job


async def on_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    return await with_menu(_on_cb, ctx, update.callback_query.from_user.id, update, ctx)


async def _on_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    parts = q.data.split(":")
    act = parts[1]
    chat = q.message.chat_id
    du = await db.day_user(uid)
    if act in USAGE_BTNS:
        await db.ev(uid, "den_btn", USAGE_BTNS[act])
    if du and du["last_act"] != today():
        await db.day_set(uid, last_act=today())
    await ensure_rkb(ctx, uid, du)

    if act == "open":
        ctx.user_data.pop("den_edit", None)
        ctx.user_data.pop("den_st", None)
        return await open_day(chat, uid, ctx)
    if act == "oldc" and du:  # выбор: новые цели или оставить старые
        try:
            await q.edit_message_reply_markup(None)
        except Exception:
            pass
        await db.day_set(uid, old_goals=parts[2])
        await db.ev(uid, "den_oldgoals", parts[2])
        if parts[2] == "old":
            return await ctx.bot.send_message(chat, "Gut 🌿 Ihre früheren Ziele finden Sie unter 📚 Meine Einträge → 📋 Meine früheren Ziele. Sie können sie abhaken. Zu den neuen Zielen wechseln können Sie jederzeit unter „🎯 Meine Ziele“.")
        return await goals_home(ctx, chat, await db.day_user(uid))
    if act == "oldg" and du:
        return await old_goals_screen(ctx, chat, uid, du)
    if act == "oldt" and du:
        await db.day_goal_toggle(uid, period_start(du) or today().replace(day=1), int(parts[2]))
        return await old_goals_screen(ctx, chat, uid, du, edit=q)
    if act == "keep" and du:
        try:
            await q.edit_message_reply_markup(None)
        except Exception:
            pass
        await db.day_set(uid, last_act=today(), del_warn=None)
        return await ctx.bot.send_message(chat, "Gespeichert ✅ Ihre Einträge bleiben weitere 3 Monate erhalten.")
    if act == "mfbskip":
        ctx.user_data.pop("den_st", None)
        try:
            await q.edit_message_reply_markup(None)
        except Exception:
            pass
        return await ctx.bot.send_message(chat, "Gut 🌿")
    if act == "mode" and du and du["bd"]:
        return await ctx.bot.send_message(chat, MODE_Q, parse_mode="HTML", reply_markup=mode_kb(back=True))
    if act == "md" and du:
        try:
            await q.edit_message_reply_markup(None)
        except Exception:
            pass
        if parts[2] == "custom":
            on = flags(du)
            await db.day_set(uid, mode="custom", opts=",".join(sorted(on)), mode_asked=True)
            return await ctx.bot.send_message(chat, "⚙️ Was soll ich schicken? Tippen Sie, um es einzuschalten ✅ oder auszuschalten ▫️:", reply_markup=opts_kb(on))
        await db.day_set(uid, mode=parts[2], prev_mode=None, mode_asked=True)
        await db.ev(uid, "den_mode", parts[2])
        return await ctx.bot.send_message(chat, f"Fertig ✅ Modus „{MODES[parts[2]][1]}“. Sie können das jederzeit ändern: ⚙️ Einstellungen → 🔔 Wie viele Nachrichten.")
    if act == "mo" and du:
        on = flags(du)
        if parts[2] == "ok":
            try:
                await q.edit_message_reply_markup(None)
            except Exception:
                pass
            await db.ev(uid, "den_mode", "custom:" + ",".join(sorted(on)))
            return await ctx.bot.send_message(chat, "Fertig ✅ Modus „Selbst eingestellt“. Sie können das jederzeit ändern: ⚙️ Einstellungen → 🔔 Wie viele Nachrichten.")
        on ^= {parts[2]}
        await db.day_set(uid, mode="custom", opts=",".join(sorted(on)))
        try:
            return await q.edit_message_reply_markup(opts_kb(on))
        except Exception:
            return
    if act == "ci" and du:  # ответ на «Всё ли хорошо?»
        try:
            await q.edit_message_reply_markup(None)
        except Exception:
            pass
        lab = {"time": "Нет времени", "many": "Слишком много сообщений", "help": "Непонятно, как пользоваться", "pause": "Просто перерыв"}[parts[2]]
        await db.ev(uid, "den_checkin", parts[2])
        await notify_admins(ctx, f"💬 «Мой день»: {du['name']} (ID {uid}) ответ на вопрос «Всё ли хорошо?»: {lab}")
        if parts[2] == "time":
            return await ctx.bot.send_message(chat, "Das verstehe ich 🌿 Sie können nur die Energie des Tages am Morgen behalten: das dauert eine Minute. Abendnachrichten und Fragen schalte ich vorerst aus.",
                                              reply_markup=Kb([[Btn("🌱 Ja, nur die Energie des Tages", callback_data="den:md:calm")],
                                                               [Btn("So lassen", callback_data="den:open")]]))
        if parts[2] == "many":
            return await ctx.bot.send_message(chat, "Danke, dass Sie es sagen 🌿 Dann schicke ich weniger. Wählen Sie, was Ihnen am besten passt:",
                                              reply_markup=mode_kb())
        if parts[2] == "help":
            return await ctx.bot.send_message(chat, "Ganz einfach, drei Schritte:\n1. Morgens lesen Sie die Energie des Tages: worum es heute geht und wofür der Tag gut ist.\n2. Sie notieren bis zu drei Aufgaben, die gut zur Energie des Tages passen.\n3. Abends haken Sie ab, was geklappt hat, und schreiben, wenn Sie möchten, Ihre Dankbarkeit.\n\nAlles andere ist freiwillig. Wenn Sie eine Frage haben, schreiben Sie uns über den Button „💬 Frage stellen“ im Hauptmenü des Bots.",
                                              reply_markup=Kb([[Btn("📝 Aufgaben für heute", callback_data="den:today")]]))
        return await ctx.bot.send_message(chat, "Gut 🌿 Ich bin da. Die Energie des Tages kommt weiter, und wenn Sie möchten, warten alle Funktionen im Menü auf Sie.")
    if act == "qt" and du:  # бот стал тише: оставить или вернуть как было
        try:
            await q.edit_message_reply_markup(None)
        except Exception:
            pass
        if parts[2] == "back" and du["prev_mode"]:
            await db.day_set(uid, mode=du["prev_mode"], prev_mode=None)
            return await ctx.bot.send_message(chat, "Gut, alles ist wieder wie vorher ✅")
        return await ctx.bot.send_message(chat, "Gut 🌿")
    if act == "ta" and du:  # что помешало продолжить после пробной недели
        try:
            await q.edit_message_reply_markup(None)
        except Exception:
            pass
        lab = {"price": "Дорого", "time": "Не было времени", "notme": "Не моё", "think": "Ещё подумаю", "own": "Напишет своими словами"}[parts[2]]
        await db.ev(uid, "den_trial_ask", parts[2])
        await notify_admins(ctx, f"💬 «Мой день»: {du['name']} (ID {uid}) о том, что помешало продолжить после пробной недели: {lab}")
        if parts[2] == "think":
            return await ctx.bot.send_message(chat, "Gut 🌿 Wenn Sie weitermachen möchten, finden Sie die Tarife hier.",
                                              reply_markup=Kb([[Btn("💳 Tarife", callback_data="den:offer")]]))
        if parts[2] == "own":
            ctx.user_data["den_st"] = "ta_own"
            return await ctx.bot.send_message(chat, "Schreiben Sie es bitte in einer Nachricht, ich gebe es weiter.")
        return await ctx.bot.send_message(chat, "Danke für die ehrliche Antwort 🌿 Das hilft wirklich.")
    if act in ("recs", "set") and du and du["bd"]:
        return await ctx.bot.send_message(chat, RECS_TXT if act == "recs" else SET_TXT, parse_mode="HTML",
                                          reply_markup=recs_kb(du) if act == "recs" else set_kb(du))
    if act in ("pay", "payok") and parts[2] in OLD_OFFER_KEYS:  # кнопка из старого предложения
        return await ctx.bot.send_message(chat, OLD_OFFER, reply_markup=Kb([[Btn("💳 Tarife „Mein Tag“", callback_data="den:offer")]]))
    if act == "pay":  # сначала согласие, потом ссылка Stripe
        if not pay_link(parts[2])[0]:
            return
        return await ctx.bot.send_message(chat, CONSENT, parse_mode="HTML", disable_web_page_preview=True,
                                          reply_markup=Kb([[Btn("✅ Ich stimme zu, weiter zur Zahlung", callback_data=f"den:payok:{parts[2]}")]]))
    if act == "payok":
        url, price = pay_link(parts[2])
        if not url:
            return
        await db.ev(uid, "consent", parts[2])
        return await q.edit_message_text(CONSENT + "\n\n✅ Bestätigt. Hier geht es zur Zahlung 👇", parse_mode="HTML",
                                         disable_web_page_preview=True,
                                         reply_markup=Kb([[Btn(f"💳 Bezahlen · {price} €", url=pay_url(url, uid))]]))
    if act == "agree":
        if not du and await db.trial_used(uid):
            return await ctx.bot.send_message(chat, "Willkommen zurück! 🌿 Ihre früheren Einträge wurden gelöscht, und Ihre geschenkte Woche hatten Sie bereits. Mit „Mein Tag“ weitermachen können Sie mit jedem Tarif.",
                                              reply_markup=Kb([[Btn("💳 Tarife", callback_data="den:offer")]]))
        if not du:
            await db.day_create(uid)
        ctx.user_data["den_st"] = "name"
        return await ctx.bot.send_message(chat, "Wie darf ich Sie ansprechen? Schreiben Sie mir einfach Ihren Vornamen.")
    if act == "dw":
        await db.day_set(uid, day_when=parts[2], **({"grat": "pm"} if parts[2] == "pm" else {}))
        edit = ctx.user_data.get("den_edit")
        if parts[2] == "am":
            return await ctx.bot.send_message(chat, "Wann soll morgens Ihre Nachricht kommen? Darin steht, wie Ihr Tag gestimmt ist, und ein kurzer Satz, der Sie durch den Tag begleitet.",
                                              reply_markup=time_kb("mt", MORNING_TIMES, back=bool(edit)))
        return await ctx.bot.send_message(chat, "Wann soll abends Ihre Nachricht kommen? Darin stehen die Energie des nächsten Tages, was geklappt hat, Dankbarkeiten und der Plan für morgen.",
                                          reply_markup=time_kb("et", EVENING_TIMES_PM, back=bool(edit)))
    if act in ("mt", "et"):
        t = parts[2] + ":" + parts[3]
        if act == "mt":
            await db.day_set(uid, morning=t)
            if ctx.user_data.get("den_edit"):
                return await ctx.bot.send_message(chat, "Uhrzeit am Abend:", reply_markup=time_kb("et", EVENING_TIMES, back=True))
            return await ctx.bot.send_message(chat, "Und wann am Abend? Dann haken Sie ab, was geklappt hat, und überlegen kurz, was Sie sich für morgen vornehmen.",
                                              reply_markup=time_kb("et", EVENING_TIMES))
        await db.day_set(uid, evening=t)
        du = await db.day_user(uid)
        if ctx.user_data.pop("den_edit", None):
            schedule(ctx.application, du)
            await ctx.bot.send_message(chat, when_done(du))
            return await send_menu(ctx, chat, du)
        if du["day_when"] != "pm":
            return await ctx.bot.send_message(chat, "Wann möchten Sie festhalten, wofür Sie dankbar sind?",
                                              reply_markup=Kb([[Btn("Morgens", callback_data="den:g:am"), Btn("Abends", callback_data="den:g:pm")]]))
        parts, act = ["den", "g", "pm"], "g"  # всё вечером: благодарности тоже вечером
    if act == "g":
        await db.day_set(uid, grat=parts[2])
        du = await db.day_user(uid)
        if not du["trial_until"] and not du["paid_until"]:
            await db.day_set(uid, trial_until=today() + timedelta(days=TRIAL_DAYS - 1), active=True)
            du = await db.day_user(uid)
            schedule(ctx.application, du)
            await notify_admins(ctx, f"🌿 «Мой день»: новая участница {du['name']} (ID {uid}), пробная неделя до {du['trial_until']:%d.%m}" + (" · 🇩🇪 немецкий" if LANG == "de" else ""))
            await ctx.bot.send_message(chat, f"Geschafft! 🎉 Ihre Testwoche läuft bis {du['trial_until']:%d.%m.%Y}.\n" + when_done(du, short=True))
            await ctx.bot.send_message(chat, year_text(du), parse_mode="HTML")
            ctx.user_data.pop("den_st", None)
            n, p = day_energy(du["bd"], today())
            pre = (ZTXT + "\n\n") if today().day in ZERO else ""
            return await ctx.bot.send_message(chat, pre + f"Heute ist ein <b>{DAYN[p]}</b>.\n{TMR_GOOD[p]}\n\nMöchten Sie sich bis zu 3 Dinge für heute vornehmen? Ich frage Sie einfach eins nach dem anderen.",
                                              parse_mode="HTML", reply_markup=Kb([[Btn("✨ Nach den Empfehlungen des Tages", callback_data="den:nowrec")],
                                                                                  [Btn("✍️ Eigene Aufgaben", callback_data="den:now"),
                                                                                   Btn("⏰ Später", callback_data="den:later")]]))
        if du["paid_until"] and du["bd"] and not du["last_plan"] and is_paid(du):
            # оплатили до регистрации: после регистрации сразу план
            schedule(ctx.application, du)
            return await open_period(ctx, uid, du, du["paid_from"] or today(), du["paid_until"], tariff_months(du))
        schedule(ctx.application, du)
        await ctx.bot.send_message(chat, "Dankbarkeit ab jetzt " + ("morgens" if parts[2] == "am" else "abends") + " ✅")
        return await send_menu(ctx, chat, du)

    # отзыв (работает и без доступа)
    if act == "fb1":
        lab = dict(LIKED).get(parts[2], parts[2])
        await db.day_fb_set(uid, liked=lab)
        ctx.user_data["den_st"] = "fb2"
        await q.edit_message_text(f"<b>1. Was hat Ihnen am besten gefallen?</b>\n{lab}", parse_mode="HTML")
        return await ctx.bot.send_message(chat, "<b>2. Was war unpraktisch oder überflüssig?</b> Schreiben Sie es in einem Satz.", parse_mode="HTML",
                                          reply_markup=Kb([[Btn("Alles passt", callback_data="den:fb2ok")]]))
    if act == "fb2ok":
        ctx.user_data.pop("den_st", None)
        await db.day_fb_set(uid, inconvenient="alles passt")
        await q.edit_message_text("<b>2. Was war unpraktisch oder überflüssig?</b>\nAlles passt", parse_mode="HTML")
        return await ask_fb3(ctx, chat)
    if act == "fb3":
        return await finish_fb(ctx, q, uid, parts[2])

    if act == "subinfo":
        return await ctx.bot.send_message(chat, SUB_INFO.format(price=OPT["den_msub"]["price"]), parse_mode="HTML",
                                          reply_markup=Kb([[Btn(f"Abschließen · {OPT['den_msub']['price']} € im Monat", callback_data="den:pay:den_msub")],
                                                           [Btn("◀️ Zurück", callback_data="den:term:m")]]))
    if act in ("sub", "subok", "subcancel", "subyes", "subresume") and du:
        if act == "subok":
            return await q.edit_message_reply_markup(None)
        if act == "sub":
            kb = None
            if du["sub_id"]:
                kb = Kb([[Btn("Verlängerung wieder einschalten", callback_data="den:subresume")]] if du["sub_cancel"]
                        else [[Btn("Verlängerung kündigen", callback_data="den:subcancel")]])
            return await ctx.bot.send_message(chat, sub_status_text(du), reply_markup=kb)
        if act == "subcancel":
            return await ctx.bot.send_message(chat, f"Verlängerung wirklich kündigen? „Mein Tag“ bleibt bis {du['paid_until']:%d.%m.%Y}, danach wird nichts mehr abgebucht.",
                                              reply_markup=Kb([[Btn("Ja, kündigen", callback_data="den:subyes"), Btn("Nein, behalten", callback_data="den:subok")]]))
        if not du["sub_id"]:
            return await ctx.bot.send_message(chat, sub_status_text(du))
        flag = "true" if act == "subyes" else "false"
        try:
            await stripe("POST", f"subscriptions/{du['sub_id']}", data={"cancel_at_period_end": flag})
        except Exception as e:
            log.warning("Stripe отмена %s: %s", uid, e)
            await notify_admins(ctx, f"⚠️ Не получилось изменить подписку {du['name']} (ID {uid}) в Stripe, проверьте вручную")
            return await ctx.bot.send_message(chat, "Die Verbindung zur Zahlung hat nicht geklappt. Wir haben schon Bescheid bekommen und erledigen alles von Hand 💛")
        await db.day_set(uid, sub_cancel=(act == "subyes"))
        if act == "subyes":
            await notify_admins(ctx, f"❌ «Мой день»: {du['name']} (ID {uid}) продление отменено, доступ до {du['paid_until']:%d.%m.%Y}")
            return await q.edit_message_text(f"Verlängerung gekündigt ✅ Es wird nichts mehr abgebucht. „Mein Tag“ läuft bis {du['paid_until']:%d.%m.%Y}. Zurückkommen können Sie jederzeit 🌿")
        await db.ev(uid, "sub_resume")
        await notify_admins(ctx, f"🔄 «Мой день»: {du['name']} (ID {uid}) продление возобновлено")
        return await q.edit_message_text("Verlängerung wieder eingeschaltet ✅")
    if not du or not du["bd"]:
        return await open_day(chat, uid, ctx)
    if act == "day":
        if not has_term(du):
            return await ctx.bot.send_message(chat, access_text(du) + "\n\n" + offer_text(), parse_mode="HTML", reply_markup=offer_kb(uid))
        await ctx.bot.send_message(chat, morning_text(du, today(), await tasks_text(uid, today()), greet=False, steps=await db.gsteps_on(uid, today())), parse_mode="HTML",
                                   reply_markup=Kb([[Btn("ℹ️ Was bringt mir „Mein Tag“?", callback_data="den:about")]]))
        return await send_menu(ctx, chat, du)
    if act == "about":
        return await ctx.bot.send_message(chat, ABOUT, parse_mode="HTML", reply_markup=Kb([[MENU_BTN]]))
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
            return await ctx.bot.send_message(chat, "Quartale gibt es in den Tarifen „Halbes Jahr“ und „Jahr“ 🌿")
        g = await db.day_qgoals(uid, qs)
        if not g:
            return await ctx.bot.send_message(chat, f"🧭 Quartal {qs:%d.%m} – {add_months(qs, 3) - timedelta(days=1):%d.%m}: noch keine Ziele.",
                                              reply_markup=Kb([[Btn("✍️ Ziele setzen", callback_data=f"den:qgo:{qs:%Y%m%d}")]]))
        return await ctx.bot.send_message(chat, f"🧭 <b>Quartal {qs:%d.%m} – {add_months(qs, 3) - timedelta(days=1):%d.%m}</b>\nTippen Sie auf ein Ziel, um es zu markieren:", parse_mode="HTML", reply_markup=await qgoals_kb(uid, qs))
    if act == "qgo":
        await q.edit_message_reply_markup(None)
        await db.day_goal_skip(uid, "q", datetime.strptime(parts[2], "%Y%m%d").date(), on=False)
        return await ask_qsphere(ctx, uid, datetime.strptime(parts[2], "%Y%m%d").date(), 0)
    if act == "qlater":
        await q.edit_message_reply_markup(None)
        return await ctx.bot.send_message(chat, "Gut 🌿 Ziele setzen können Sie jederzeit: „🌿 Mein Tag“ → „🎯 Meine Ziele“.")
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
        return await ctx.bot.send_message(chat, f"Monatsziele erreicht: {sum(1 for r in g if r['done'])} von {len(g)} 🌿")
    if act == "qgt":
        qs = datetime.strptime(parts[2], "%Y%m%d").date()
        await db.day_qgoal_toggle(uid, qs, int(parts[3]))
        return await q.edit_message_reply_markup(await qgoals_kb(uid, qs))
    if act == "qgd":
        qs = datetime.strptime(parts[2], "%Y%m%d").date()
        g = await db.day_qgoals(uid, qs)
        await q.edit_message_reply_markup(None)
        return await ctx.bot.send_message(chat, f"Quartalsziele erreicht: {sum(1 for r in g if r['done'])} von {len(g)} 🌿")
    if act == "offer":
        kb = offer_kb(uid)
        return await ctx.bot.send_message(chat, offer_text() if kb else "Die Zahlung ist bald verfügbar 🌿", parse_mode="HTML", reply_markup=kb)
    if act == "pdfonly":
        return await ctx.bot.send_message(chat, PDF_ONLY.format(price=OPT["den_pdf"]["price"]), parse_mode="HTML",
                                          reply_markup=Kb([[Btn(f"💳 Bezahlen · {OPT['den_pdf']['price']} €", callback_data="den:pay:den_pdf")],
                                                           [Btn("◀️ Zurück", callback_data="den:offer")]]))
    if act == "cons":
        txt, kb = cons_msg()
        return await ctx.bot.send_message(chat, txt, parse_mode="HTML", reply_markup=kb)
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
            return await ctx.bot.send_message(chat, f"Gut 🌿 Morgen früh erinnere ich Sie an die Ziele {H_NAME[h]}. Aufschreiben können Sie sie jederzeit: „🌿 Mein Tag“ → „🎯 Meine Ziele“.")
        await db.day_goal_skip(uid, h, p, on=True)
        ctx.user_data.pop("den_st", None)
        return await ctx.bot.send_message(chat, f"Gut 🌿 Dieser Zeitraum bleibt ohne Ziele {H_NAME[h]}.\n\nWenn Sie es sich anders überlegen, können Sie jederzeit Ziele aufschreiben: „🌿 Mein Tag“ → „🎯 Meine Ziele“ → „{H_ICON[h]} Ziele {H_NAME[h]}“ → „✍️ Jetzt aufschreiben“.")
    if act in ("gskp", "gdone"):
        await q.edit_message_reply_markup(None)
        p = date.fromisoformat(ctx.user_data.get("den_goals") or today().isoformat())
        h = ctx.user_data.get("den_gh", "m")
        return await ask_goal(ctx, uid, p, 4 if act == "gdone" else int(ctx.user_data.get("den_gi", 1)) + 1, h)
    if act == "goalsmenu":
        if not has_term(du):
            return await goals_menu(ctx, chat, du)
        ctx.user_data.pop("den_st", None)
        return await goals_home(ctx, chat, du)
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
        return await ctx.bot.send_message(chat, f"Ziele {H_NAME[h]} erreicht: {sum(1 for r in g if r['done'])} von {len(g)} 🌿")
    if act == "wkskip":
        await q.edit_message_text("Gut, die Bilanz ein andermal 🌿")
        return await (chain_next(ctx, uid) if in_chain(ctx, uid) else ask_plan(ctx, uid, du))
    if act == "wken":
        wk = today() - timedelta(days=today().weekday())
        await db.day_week_set(uid, wk, energy=parts[2])
        await q.edit_message_text(f"<b>3. Wie war die Energie der Woche?</b>\n{parts[2]}", parse_mode="HTML")
        n, done, g = await db.day_week_stats(uid, wk, wk + timedelta(days=6))
        await ctx.bot.send_message(chat, f"Notiert 💛 Erledigte Aufgaben in dieser Woche: {done} von {n}. Dankbarkeit: {g}.\nMorgen früh schicke ich Ihnen den Überblick über die neue Woche.")
        return await (chain_next(ctx, uid) if in_chain(ctx, uid) else ask_plan(ctx, uid, du))
    if act == "notes":
        ctx.user_data.pop("den_st", None)
        await db.ev(uid, "den_notes_view")
        return await notes_menu(ctx, chat, uid)
    if act == "nrep":
        return await ctx.bot.send_message(chat, await notes_report(uid), parse_mode="HTML",
                                          reply_markup=Kb([[Btn("📒 Alle Notizen", callback_data="den:notes"), MENU_BTN]]))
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
        return await ctx.bot.send_message(chat, "Der Zugang ist abgelaufen.\n\n" + offer_text(), parse_mode="HTML", reply_markup=offer_kb(uid))
    if act.startswith("z"):
        return await goal_cb(ctx, q, uid, du, parts)
    if act == "month":
        ps = period_start(du)
        if not ps:
            return await ctx.bot.send_message(chat, "Den Monatsplan gibt es im bezahlten Zugang 🌿", reply_markup=offer_kb(uid))
        months = paid_months(du)
        if len(months) > 1:  # несколько оплаченных месяцев: выбрать, какой открыть
            btns = [Btn(("👉 " if s == ps else "") + month_label(s), callback_data=f"den:mon:{s:%Y%m%d}") for s in months]
            return await ctx.bot.send_message(chat, "🗓 <b>Ihre bezahlten Monate</b>\nWählen Sie einen Monat, um seine Beschreibung zu lesen. 👉 aktueller Monat.", parse_mode="HTML",
                                              reply_markup=Kb([btns[i:i + 2] for i in range(0, len(btns), 2)] + [[MENU_BTN]]))
        for m in period_texts(du, ps):
            await ctx.bot.send_message(chat, m, parse_mode="HTML")
        g = await goals_text(uid, ps)
        if g:
            await ctx.bot.send_message(chat, f"🎯 <b>Ihre Ziele für den Monat:</b>\n{g}", parse_mode="HTML")
        bg = await db.bgoal_active(uid)
        if bg:
            stg = {r["month"]: r["text"] for r in await db.gstages(bg["id"])}.get(m1st(today()))
            if stg:
                await ctx.bot.send_message(chat, f"🎯 <b>Etappe im {MNg[today().month]}:</b> {stg}\nZiel: {bg['text']}", parse_mode="HTML")
        return await send_menu(ctx, chat, du)
    if act == "mon":  # описание выбранного оплаченного месяца
        s = datetime.strptime(parts[2], "%Y%m%d").date()
        if not du or s not in paid_months(du):
            return await ctx.bot.send_message(chat, "Dieser Monat gehört nicht zu Ihrem bezahlten Zeitraum 🌿")
        for m in period_texts(du, s):
            await ctx.bot.send_message(chat, m, parse_mode="HTML")
        if s == period_start(du):
            g = await goals_text(uid, s)
            if g:
                await ctx.bot.send_message(chat, f"🎯 <b>Ihre Ziele für den Monat:</b>\n{g}", parse_mode="HTML")
        return await ctx.bot.send_message(chat, "Einen anderen Monat ansehen oder zurück zum Menü:",
                                          reply_markup=Kb([[Btn("🗓 Anderer Monat", callback_data="den:month")], [MENU_BTN]]))
    if act == "wrep":
        try:
            rows = [r for r in q.message.reply_markup.inline_keyboard if not any((b.callback_data or "").startswith(("den:wrep", "den:wskip")) for b in r)]
            await q.edit_message_reply_markup(Kb(rows) if rows else None)
        except Exception:
            pass
        mon = datetime.strptime(parts[2], "%Y%m%d").date()
        return await ctx.bot.send_message(chat, (await weekly_tasks_report(uid, mon))[:4000], parse_mode="HTML",
                                          reply_markup=Kb([[Btn("📋 Meine Aufgaben", callback_data="den:tasks:0"),
                                                            Btn("🙏 Wofür ich dankbar bin", callback_data="den:grats:0")]]))
    if act == "wskip":
        try:
            rows = [r for r in q.message.reply_markup.inline_keyboard if not any((b.callback_data or "").startswith(("den:wrep", "den:wskip")) for b in r)]
            await q.edit_message_reply_markup(Kb(rows) if rows else None)
        except Exception:
            pass
        return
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
            await ctx.bot.send_message(chat, "📝 Aufgaben für heute. Tippen Sie auf eine Aufgabe, um sie abzuhaken:", reply_markup=await done_kb(uid, today()))
        kb = []
        if len(rows) < 3:
            kb += [[Btn("✨ Nach den Empfehlungen des Tages", callback_data="den:nowrec")],
                   [Btn("✍️ Eigene Aufgaben", callback_data="den:now"), Btn("⏰ Später", callback_data="den:later")]]
        tm = today() + timedelta(days=1)
        if du and has_access(du, tm) and len(await db.day_tasks(uid, tm)) < 3:  # дела на завтра можно записать в любой момент
            kb.append([Btn("🗓 Aufgaben für morgen notieren", callback_data="den:planask")])
        if not kb:
            return
        if len(rows) < 3:
            n, p = day_energy(du["bd"], today())
            hint = ("Heute ist ein <b>Ruhetag</b> 🔴: lieber leichte Aufgaben und Erholung." if today().day in ZERO
                    else f"Heute ist ein <b>{DAYN[p]}</b>.\n{TMR_GOOD[p]}")
            txt = hint + "\n\n" + ("Möchten Sie sich etwas für heute vornehmen?" if not rows else "Sie können noch eine Aufgabe hinzufügen.")
        else:
            txt = "Aufgaben für morgen können Sie hier notieren 👇"
        return await ctx.bot.send_message(chat, txt, parse_mode="HTML", reply_markup=Kb(kb))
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
        return await ctx.bot.send_message(chat, f"🗓 Aufgaben vom {y:%d.%m}. Haken Sie ab, was geklappt hat:",
                                          reply_markup=await done_kb(uid, y))
    if act == "donefin":
        d = datetime.strptime(parts[2], "%Y%m%d").date() if len(parts) > 2 else today()
        rows = await db.day_tasks(uid, d)
        n = sum(1 for r in rows if r["done"])
        when = "" if d == today() else (f"Gestern, {d:%d.%m}: " if d == today() - timedelta(days=1) else f"{d:%d.%m}: ")
        return await q.edit_message_text(when + f"Erledigt: {n} von {len(rows)}. " + ("Super! 🌟" if n == len(rows) else "Schön, dass Sie ehrlich abgehakt haben 💛 Den Rest können Sie auf morgen verschieben."))
    if act == "gskip":
        st = ctx.user_data.pop("den_st", None)
        got = ctx.user_data.get("den_gr") or []
        then = ctx.user_data.pop("den_gr_then", False)
        if got:  # часть благодарностей уже написана: сохраняем их
            ctx.user_data["den_st"], ctx.user_data["den_gr_then"] = "grq3", then
            await q.edit_message_reply_markup(None)
            return await grat_next(ctx, uid, du, 3, lambda t, kb=None: ctx.bot.send_message(q.message.chat_id, t, parse_mode="HTML", reply_markup=kb))
        ctx.user_data.pop("den_gr", None)
        await q.edit_message_text("Gut, ein andermal 🌿")
        if st == "grat_then_plan" or then:
            return await after_grat(ctx, uid, du)
        return
    if act == "gq":
        i = int(parts[2])
        if ctx.user_data.get("den_st") != f"grq{i}":
            return await q.edit_message_reply_markup(None)
        await q.edit_message_reply_markup(None)
        return await grat_next(ctx, uid, du, i, lambda t, kb=None: ctx.bot.send_message(q.message.chat_id, t, parse_mode="HTML", reply_markup=kb))
    if act == "planask":  # выбор: по рекомендациям, свои дела, позже, без плана
        await q.edit_message_reply_markup(None)
        return await ask_plan(ctx, uid, du)
    if act == "planlater":
        await q.edit_message_reply_markup(None)
        for j in ctx.job_queue.get_jobs_by_name(f"planlater_{uid}"):
            j.schedule_removal()
        ctx.job_queue.run_once(plan_remind, 3600, data=uid, name=f"planlater_{uid}")
        return await ctx.bot.send_message(chat, "Gut 🌿 Ich erinnere Sie in einer Stunde. Oder notieren Sie selbst jederzeit: „📝 Aufgaben für heute“ → „🗓 Aufgaben für morgen notieren“.")
    if act in ("now", "plan", "planrec", "nowrec"):
        await q.edit_message_reply_markup(None)
        ctx.user_data["den_rec"] = act in ("planrec", "nowrec")
        return await ask_task(ctx, uid, today() + timedelta(days=0 if act in ("now", "nowrec") else 1), 1)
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
        await ctx.bot.send_message(chat, "Gut 🌿 Aufgaben aufschreiben können Sie jederzeit: „🌿 Mein Tag“ → „📝 Aufgaben für heute“.\nAm Abend frage ich Sie von selbst nach den Aufgaben für morgen.")
        return await send_menu(ctx, chat, du)
    if act == "evdone":
        return await ctx.bot.send_message(chat, "🌙 Wie war Ihr Tag? Haken Sie ab, was geklappt hat:", reply_markup=await done_kb(uid, today()))
    if act == "evgrat":
        return await ask_gratitude(ctx, uid, then_plan=False)
    if act == "evstep":
        await step_remind(ctx, uid, du)
        return
    if act == "evwplan":
        return await week_plan_offer(ctx, uid, du, plan_ws())
    if act == "plandone":
        await q.edit_message_reply_markup(None)
        await ctx.bot.send_message(chat, "Einen schönen Abend 🌿")
        return await send_menu(ctx, chat, du)
    if act == "noplan":
        ctx.user_data.pop("den_st", None)
        await q.edit_message_text("Gut 🌿 Erholen Sie sich! Falls Sie es sich anders überlegen, können Sie die Aufgaben für morgen hier oder unter „📝 Aufgaben für heute“ notieren.",
                                  reply_markup=Kb([[Btn("✍️ Doch notieren", callback_data="den:planask")]]))
        return await send_menu(ctx, chat, du)
    if act == "nw":
        c = parts[2]
        ctx.user_data["den_st"], ctx.user_data["den_nc"] = "note", c
        hint = ("Sie können gleich mehrere schreiben, jede in einer neuen Zeile." if c != "i"
                else "Schreiben Sie, wie es Ihnen passt, gern auch mehrere Sätze.")
        return await ctx.bot.send_message(chat, f"{note_name(c)}\n\nSchreiben Sie Ihre Notiz 🖊 {hint}")
    if act == "time":
        ctx.user_data["den_edit"] = True
        return await ctx.bot.send_message(chat, WHEN_Q, parse_mode="HTML", reply_markup=when_kb(back=True))
    if act == "grat":
        return await ctx.bot.send_message(chat, "Wann möchten Sie festhalten, wofür Sie dankbar sind?",
                                          reply_markup=Kb([[Btn("Morgens", callback_data="den:g:am"), Btn("Abends", callback_data="den:g:pm")],
                                                           [KEEP_BTN]]))
    if act == "pause":
        await db.day_set(uid, active=not du["active"])
        await db.ev(uid, "den_pause" if du["active"] else "den_unpause")
        du = await db.day_user(uid)
        schedule(ctx.application, du)
        await ctx.bot.send_message(chat, "⏸ Die Nachrichten sind pausiert: morgens und abends schicke ich nichts. Wieder einschalten können Sie unter „🌿 Mein Tag“ → „▶️ Nachrichten wieder einschalten“." if not du["active"] else "Nachrichten wieder eingeschaltet ✅")
        return await send_menu(ctx, chat, du)


async def ask_fb3(ctx, chat):
    await ctx.bot.send_message(chat, "<b>3. Würden Sie „Mein Tag“ Freunden empfehlen?</b>", parse_mode="HTML",
                               reply_markup=Kb([[Btn(v, callback_data=f"den:fb3:{k}") for k, v in REC.items()]]))


async def finish_fb(ctx, q, uid, rec):
    await db.day_fb_set(uid, recommend=REC.get(rec, rec))
    await db.day_set(uid, fb_done=True)
    await q.edit_message_text(f"<b>3. Würden Sie „Mein Tag“ Freunden empfehlen?</b>\n{REC.get(rec, rec)}", parse_mode="HTML")
    chat = q.message.chat_id
    more = ("\n\nUnd wenn Sie selbst weitermachen möchten, können Sie Ihren Zugang jederzeit verlängern." if rec in ("yes", "maybe") else "")
    await ctx.bot.send_message(chat, f"Danke! 🌿 Wenn Sie möchten, teilen Sie den Link mit Freunden: Auch sie bekommen eine Woche geschenkt.\n{BOT_LINK}" + more,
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


async def steps_resume_text(update, ctx):
    """Бот перезапустился посреди шагов недели: принимаем текст как следующий шаг."""
    uid = update.effective_user.id
    text = (update.effective_message.text or "").strip()
    if not text or text.startswith("/") or not await db.day_user(uid):
        return False
    for w in sorted({mon_of(today()), plan_ws()}):
        st_ = await db.gsteps(uid, w)
        if st_ and not any(s_["day"] for s_ in st_) and len(st_) < 5:
            await db.gstep_add(uid, w, max(s_["idx"] for s_ in st_) + 1, text[:500])
            await step_ask(ctx, uid, w, len(st_) + 2)
            return True
    return False


async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Возвращает True, если сообщение обработано «Мой день»."""
    return await with_menu(_on_text, ctx, update.effective_user.id, update, ctx)


async def _on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if (update.effective_message.text or "").strip() in RKB_WORDS:
        for k in ("den_st", "den_edit"):
            ctx.user_data.pop(k, None)
        await open_day(update.effective_chat.id, update.effective_user.id, ctx)
        return True
    st = ctx.user_data.get("den_st")
    if not st:
        return await steps_resume_text(update, ctx)
    uid = update.effective_user.id
    text = (update.effective_message.text or "").strip()
    msg = update.effective_message
    if not text and (msg.voice or msg.audio or msg.video_note):
        await msg.reply_text("🎙 Sprachnachrichten verstehe ich leider noch nicht. Schreiben Sie bitte als Text, gern ganz kurz 🌿")
        return True
    if not text:
        return False
    du_a = await db.day_user(uid)
    if du_a and du_a["last_act"] != today():
        await db.day_set(uid, last_act=today())
    if st in ("mfb1", "mfb2", "mfb3"):
        i = int(st[3])
        await notify_admins(ctx, f"⭐ «Мой день», отзыв через месяц: {du_a['name'] if du_a else ''} (ID {uid})\n"
                                 f"{['', 'Что изменилось', 'Самое полезное', 'Чего не хватает'][i]}: {html.escape(text[:1500])}")
        await db.ev(uid, "den_mfb", f"{i}:{text[:500]}")
        if i < 3:
            ctx.user_data["den_st"] = f"mfb{i + 1}"
            await msg.reply_text(["", "", "<b>2. Was war für Sie am hilfreichsten?</b>", "<b>3. Was fehlt Ihnen, oder was ist unpraktisch?</b>"][i + 1],
                                 parse_mode="HTML", reply_markup=Kb([[Btn("⏭ Feedback überspringen", callback_data="den:mfbskip")]]))
        else:
            ctx.user_data.pop("den_st", None)
            await msg.reply_text("Danke! 🌿 Ihre Antworten helfen, „Mein Tag“ besser zu machen.")
        return True
    if st == "ta_own":
        ctx.user_data.pop("den_st", None)
        du0 = await db.day_user(uid)
        await notify_admins(ctx, f"💬 «Мой день»: {du0['name'] if du0 else ''} (ID {uid}) о том, что помешало продолжить:\n{html.escape(text[:1500])}")
        await msg.reply_text("Danke, ist weitergegeben 🌿")
        return True
    if st == "note":
        c = ctx.user_data.get("den_nc", "i")
        items = [text[:1000]] if c == "i" else split_items(text)
        await db.note_add(uid, c, items)
        ctx.user_data.pop("den_st", None)
        await msg.reply_text(f"Gespeichert in „{note_name(c)}“ ✅" if len(items) == 1 else
                             f"Gespeichert in „{note_name(c)}“: {len(items)} ✅",
                             reply_markup=Kb([[Btn("✍️ Noch eine Notiz", callback_data=f"den:nw:{c}"),
                                               Btn("📒 Ansehen", callback_data=f"den:nc:{c}")],
                                              [MENU_BTN]]))
        return True
    if st == "name":
        await db.day_set(uid, name=text[:40])
        ctx.user_data["den_st"] = "bd"
        await msg.reply_text("Wann haben Sie Geburtstag? Bitte so schreiben: TT.MM.JJJJ, zum Beispiel 04.10.1976.")
        return True
    if st == "bd":
        m = BD_RE.match(text)
        try:
            bd = date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None
        except ValueError:
            bd = None
        if not bd or not (1920 <= bd.year <= today().year - 14):
            await msg.reply_text("Das Datum habe ich leider nicht erkannt. Bitte so schreiben: TT.MM.JJJJ, zum Beispiel 04.10.1976.")
            return True
        await db.day_set(uid, bd=bd)
        ctx.user_data.pop("den_st")
        du0 = await db.day_user(uid)
        await PP.bd_ready(ctx.bot, uid, bd, du0["name"] if du0 else None)
        await msg.reply_text(WHEN_Q, parse_mode="HTML", reply_markup=when_kb())
        return True
    if st == "pdf_bd":
        m = BD_RE.match(text)
        try:
            bd = date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None
        except ValueError:
            bd = None
        if not bd:
            await msg.reply_text("Das Datum habe ich leider nicht erkannt. Bitte so schreiben: TT.MM.JJJJ, zum Beispiel 04.10.1976.")
            return True
        ctx.user_data.pop("den_st", None)
        await notify_admins(ctx, f"📄 Дата рождения для PDF: {update.effective_user.first_name} (ID {uid}): {bd:%d.%m.%Y}. Собираю PDF.")
        await PP.bd_ready(ctx.bot, uid, bd, update.effective_user.first_name)
        await msg.reply_text("Danke! Notiert 💛 Das PDF schicken wir innerhalb von 3 Werktagen hierher.")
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
    if st in ("grq1", "grq2", "grq3"):
        i = int(st[3])
        ctx.user_data.setdefault("den_gr", []).append((i, text.strip()[:500]))
        return await grat_next(ctx, uid, du, i, lambda t, kb=None: msg.reply_text(t, parse_mode="HTML", reply_markup=kb)) or True
    if st in ("grat", "grat_then_plan"):
        items = [l.strip(" -•–\t")[:300] for l in re.split(r"[\n;]+", text) if l.strip(" -•–\t")] or [text[:300]]
        await db.day_grat_add(uid, today(), items[:10])
        n = max(1, min(3, len(items)))
        await db.day_grat(uid, today(), n)
        await msg.reply_text("Danke 🙏 Dankbarkeit lenkt den Blick auf das Gute.")
        if st == "grat_then_plan":
            await after_grat(ctx, uid, du)
        else:
            ctx.user_data.pop("den_st", None)
        return True
    if st == "wk_good":
        wk = today() - timedelta(days=today().weekday())
        await db.day_week_set(uid, wk, good=text[:300])
        ctx.user_data["den_st"] = "wk_improve"
        await msg.reply_text("<b>2. Was verbessere ich nächste Woche (eine Sache)?</b>", parse_mode="HTML")
        return True
    if st == "wk_improve":
        wk = today() - timedelta(days=today().weekday())
        await db.day_week_set(uid, wk, improve=text[:300])
        ctx.user_data.pop("den_st", None)
        await msg.reply_text("<b>3. Wie war die Energie der Woche?</b>", parse_mode="HTML",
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
            await msg.reply_text("Für diesen Monat gibt es schon 3 Ziele 🙂")
            return True
        await msg.reply_text("Monatsziele gespeichert 🎯\n" + "\n".join(f"▫️ {t}" for t in items) + "\n\nIch erinnere Sie am Montag daran.")
        return True
    if st == "qgoal":
        qs = date.fromisoformat(ctx.user_data.get("den_qs"))
        i = int(ctx.user_data.get("den_q", 0))
        await db.day_qgoal_set(uid, qs, i, text.strip()[:120])
        await ask_qsphere(ctx, uid, qs, i + 1)
        return True
    if st.startswith("z_"):
        return await goal_text_in(ctx, uid, du, text, msg, st)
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
            await msg.reply_text("Für diesen Tag gibt es schon 3 Aufgaben 🙂 Das reicht.")
            return True
        when = "morgen" if st == "plan" else "heute"
        lst = "\n".join(f"▫️ {t}" for t in items)
        await msg.reply_text(f"Notiert für {when}:\n{lst}\n\n" + ("Ich erinnere Sie morgen früh 🌿" if st == "plan" else "Am Abend schauen wir, was geklappt hat 🌿"))
        return True
    return False


# ---------- 🎯 Мои цели: цель на срок → этапы по месяцам → цели недель → шаги по энергии дня ----------
# Название дня по личному числу дня (для подбора дней под шаги)
DAYN = {1: "Tag des Neuen", 2: "Tag der Beziehungen", 3: "Tag des Wissens und der Bewegung", 4: "Tag der Ordnung", 5: "Tag der Kommunikation",
        6: "Tag der Liebe und der Familie", 7: "Tag der Stille", 8: "Tag des Ergebnisses", 9: "Tag des Abschließens"}
DAYW = {1: "Neues", 2: "Beziehungen", 3: "Wissen und Bewegung", 4: "Ordnung", 5: "Kommunikation", 6: "Liebe und Familie",
        7: "Stille", 8: "Ergebnis", 9: "Abschluss"}
KINDS = [("t", "💬 Kontakte"), ("w", "🗂 Arbeit und Ordnung"), ("m", "💰 Geld und Entscheidungen"),
         ("s", "📚 Lernen"), ("h", "🏡 Zuhause und Familie"), ("n", "✨ Neues, Kreatives")]
KI = {k: lab.split()[0] for k, lab in KINDS}
KBEST = {"t": (5, 2), "m": (8,), "w": (4, 7), "n": (1, 3), "s": (3, 7), "h": (6, 2)}
GOODB = {"m": 5, "t": 2, "n": 2}
KWHY = {"t": "gut für Nachrichten, Anrufe und neue Kontakte", "m": "ein guter Tag für Geldentscheidungen",
        "w": "gut für ruhiges Arbeiten und Ordnung", "n": "gut für Neues und Kreatives",
        "s": "gut zum Lernen und für neues Wissen", "h": "gut für Zuhause und Familie"}
# Тема недели по личным дням: какая энергия на неделе сильнее
TH = {2: "talk", 5: "talk", 8: "res", 4: "res", 1: "new", 3: "new", 9: "fin", 7: "fin", 6: "close"}
TH_ORDER = ("res", "talk", "new", "fin", "close")
PICK_ORDER = (8, 5, 1, 2, 4, 3, 6, 9, 7)
WEEK_THEME = {
    "talk": ("Eine Woche für <b>Kontakte und Einladungen</b>.",
             "Mit wem möchten Sie diese Woche sprechen, wen einladen? Welches Ergebnis wäre für Sie gut?"),
    "res": ("Eine gute Woche, um <b>Dinge zu einem Ergebnis zu bringen</b>.",
            "Was möchten Sie diese Woche zu einem Ergebnis bringen?"),
    "new": ("Eine Woche für <b>Neues und erste Schritte</b>.",
            "Was Neues möchten Sie diese Woche beginnen, und sei es nur mit einem ersten Schritt?"),
    "fin": ("Eine gute Woche, um <b>Begonnenes abzuschließen</b> und Ordnung zu schaffen.",
            "Was bringt Sie diese Woche Ihrer Monatsetappe näher? Was möchten Sie zu Ende bringen?"),
    "close": ("Eine Woche für <b>Familie und Selbstfürsorge</b>, lieber nicht zu viele Schritte.",
              "Was Kleines, aber Wertvolles können Sie diese Woche tun?"),
    "hol": ("Eine Feiertagswoche: <b>lieber weniger Schritte</b>, sie eignet sich gut für herzliche Gespräche.",
            "Was Kleines, aber Wertvolles können Sie in der Feiertagswoche tun?"),
}
HOLIDAYS = {(12, 24), (12, 25), (12, 26), (12, 31), (1, 1)}
# Что может хорошо получиться в месяце: предложение этапа по личному месяцу
STAGE_HINT = {
    1: "beginnen: erste Schritte machen und Neues starten",
    2: "Verbündete finden: sich absprechen, zusammentun, um Hilfe bitten",
    3: "sich zeigen: ausprobieren, lernen, die eigene Arbeit zeigen",
    4: "das Fundament bauen: die Hauptarbeit Schritt für Schritt erledigen",
    5: "wachsen: neue Kontakte, Austausch, neue Möglichkeiten",
    6: "festigen, was da ist: Qualität, Fürsorge für sich und die Menschen um Sie",
    7: "in die Tiefe gehen: in Ruhe nacharbeiten, auswerten, auf sich hören",
    8: "zum Ergebnis bringen: konkrete Schritte, Geld, Zahlen",
    9: "abschließen: Begonnenes zu Ende bringen, Feedback und Bilanz sammeln, Überflüssiges loslassen",
}
STEP_Q = {1: "Womit können Sie schon diese Woche anfangen? Welche erste Handlung bringt Sie dem Ziel näher?",
          2: "Was müssen Sie vorbereiten oder tun, um weiterzukommen?",
          3: "Was müssen Sie entscheiden, herausfinden oder kaufen?",
          4: "Was hilft noch? Vielleicht mit jemandem sprechen oder etwas aktualisieren?",
          5: "Gibt es einen letzten Schritt, der zeigt, dass das Ziel erreicht ist? Wenn nicht, tippen Sie auf „Genug Schritte“."}
# Короткие пояснения к каждому шагу: зачем это, ценность и возможный результат
WHY = {
    "term": "💡 <b>Wozu ein Termin.</b> Ein Ziel ohne Termin schiebt man leicht „auf später“. Ein klares Datum hilft, sich zu sammeln und die Kräfte in Ruhe zu verteilen: wie viel in jedem Monat und jeder Woche. Sie können auch einen kürzeren Zeitraum wählen, wenn sich das ruhiger anfühlt.",
    "months": "💡 <b>Wozu die Energie der Monate.</b> Jeder Monat hat seinen eigenen Charakter: In dem einen fällt es leichter anzufangen und zu handeln, in einem anderen abzuschließen und Kraft zu sammeln. Wenn Sie im Voraus sehen, welche Monate kommen, können Sie aktive Schritte in starke Monate legen und in ruhigen nicht zu viel von sich verlangen. So kann das Ziel gleichmäßiger vorankommen, ohne Überlastung.",
    "goal": "💡 <b>Wozu diese Fragen.</b> Oft klingt ein Ziel vage: „mehr Kundinnen“, „mehr Ordnung“. Die Fragen helfen, es greifbar zu machen: was genau Sie wollen, woran Sie merken, dass Sie angekommen sind, und wofür Sie es wollen. Ein klares Ziel lässt sich leichter in Schritte teilen, und man findet leichter zu ihm zurück, wenn die Motivation nachlässt.",
    "stages": "💡 <b>Wozu Etappen.</b> Ein großes Ziel über mehrere Monate kann weit weg wirken. Wenn jeder Monat seine eigene klare Etappe hat, sieht man, was gerade jetzt zu tun ist, und jeder Monat kann das Gefühl geben, voranzukommen. Und wenn ein Monat nicht nach Plan läuft, lässt sich die nächste Etappe in Ruhe anpassen.",
    "weeks": "💡 <b>Wozu den Monat in Wochen teilen.</b> Eine Woche ist ein Zeitraum, den man gut im Kopf behält. Wenn jede Woche ihr eigenes kleines Ziel hat, rückt die Monatsetappe näher, und man sieht, ob das Nötige getan ist. Die Energie der Woche zeigt, wofür sie sich am besten eignet.",
    "steps": "💡 <b>Wozu Schritte.</b> Ein Wochenziel sagt noch nicht, was Sie morgen früh tun sollen. Ein konkreter Schritt, zum Beispiel „10 Bekannten schreiben“, ist klar und auf einmal machbar. Je konkreter die Schritte, desto leichter der Anfang und desto weniger Aufschieben.",
    "obst": "💡 <b>Wozu diese Frage.</b> Hindernisse sind meist vorhersehbar: Müdigkeit, Zeitmangel, Zweifel. Wenn Sie vorher überlegen, wie Sie damit umgehen, haben Sie im schwierigen Moment schon eine Lösung, und der Schritt wird seltener verschoben.",
    "kind": "💡 <b>Wozu die Art der Aufgabe.</b> Für verschiedene Aufgaben passen verschiedene Tage: Gespräche laufen leichter an Tagen der Kommunikation, Geldentscheidungen an Tagen des Ergebnisses. Wenn ich weiß, was für eine Aufgabe es ist, kann ich sie dorthin legen, wo sie Ihnen wahrscheinlich leichter fällt.",
    "plan": "💡 <b>Wozu ein Plan nach Energien.</b> Sie sehen die ganze Woche auf einen Blick und wissen, was an welchem Tag dran ist. Die Schritte liegen auf passenden Tagen, und die freien Tage bleiben für den Alltag und Erholung. So kann die Woche ruhiger verlaufen, ohne das Gefühl, alles auf einmal schaffen zu müssen.",
    "remind": "💡 <b>Wozu Erinnerungen und Häkchen.</b> Ein Schritt geht im Alltag leicht verloren. Die Erinnerung am Vorabend hilft, sich auf den Schritt einzustellen, die am Morgen hält das Ziel im Blick, und das Häkchen am Abend zeigt, dass Sie vorangekommen sind. Auch ein kleiner erledigter Schritt kann Kraft für den nächsten geben.",
    "wrev": "💡 <b>Wozu die Wochenbilanz.</b> Ein paar Minuten am Ende der Woche helfen zu sehen, was gelungen ist, was geholfen und was gestört hat. Ohne das „vergeht“ eine Woche oft einfach. Mit Bilanz kann die nächste Woche etwas genauer und leichter werden.",
    "mrev": "💡 <b>Wozu die Monatsbilanz.</b> Über einen Monat sieht man, was in einer Woche nicht auffällt: welche Gewohnheiten tragen und wohin die Kraft fließt. Die Bilanz hilft, die Etappe des nächsten Monats in Ruhe an das echte Leben anzupassen, nicht an einen perfekten Plan.",
    "trev": "💡 <b>Wozu die Bilanz des ganzen Zeitraums.</b> Das ist der Moment, den ganzen Weg zu sehen: wo Sie angefangen haben, was sich verändert hat und was Sie gelernt haben. Ein solcher Blick zurück zeigt oft, dass mehr geschafft ist, als es schien, und hilft, das nächste Ziel genauer zu setzen.",
}
GINTRO = (
    "🎯 <b>Meine Ziele: vom Wunsch zu Schritten</b>\n\nViele Wünsche bleiben Wünsche. Man weiß nicht, wo man anfangen soll, Aufgaben gehen im Alltag unter, und nach einem Monat scheint sich nichts bewegt zu haben. Hier wird ein großes Ziel zu einem klaren Weg in kleinen Schritten.\n\n<b>Warum das wertvoll ist</b>\nJeder Monat, jede Woche und jeder Tag hat seine eigene Energie. In manchen Zeiten fällt es leichter anzufangen, in anderen abzuschließen, sich auszutauschen, zu entscheiden oder sich zu erholen. Wenn die Schritte zur Energie der Zeit passen, fallen sie oft leichter, und Sie müssen sich seltener zwingen.\n\n<b>So funktioniert es</b>\n1. Sie setzen sich ein Ziel für die Laufzeit Ihres Tarifs.\n2. Ich helfe Ihnen, es in Etappen nach Monaten zu teilen, mit Blick auf die Energie jedes Monats und Ihr persönliches Jahr.\n3. Jeder Monat wird in Wochen geteilt und jede Woche in 3–5 konkrete Schritte.\n4. Jeden Schritt lege ich auf einen Tag, dessen Energie zu dieser Aufgabe passt.\n5. Am Vorabend und am Morgen erinnere ich Sie an den Schritt des Tages, am Abend haken Sie ihn ab. Am Ende jeder Woche, jedes Monats und des ganzen Zeitraums ziehen wir Bilanz.\n\n<b>Was es Ihnen geben kann</b>\n• <b>Klarheit</b>: statt „müsste ich irgendwann mal“ entsteht ein Plan.\n• <b>Leichtigkeit</b>: die Aufgaben liegen auf Tagen, die zu ihnen passen.\n• <b>Bewegung</b>: schon wenige Schritte pro Woche können Sie dem Ziel spürbar näherbringen.\n• <b>Selbstverständnis</b>: die Bilanzen zeigen, was Ihnen hilft und was Sie bremst.\n• <b>Die Gewohnheit, Begonnenes zu Ende zu bringen</b>, ohne strenge Disziplin: die Erinnerungen kommen von selbst.")
PRIO_INTRO = (
    "⭐️ <b>Setzen wir Prioritäten</b>\n\nWenn alles gleich wichtig erscheint, fließt die Kraft meist ins Leichte und Dringende, und das Wichtigste wird auf das Ende der Woche verschoben, wenn die Energie schon geringer ist.\n\n<b>Warum es wichtig ist, Prioritäten richtig zu setzen</b>\n• Der wichtigste Schritt bekommt den passendsten Tag und Ihre frische Energie.\n• Wenn die Woche nicht nach Plan läuft, kann das Wichtigste schon erledigt sein.\n• Weniger Hektik: klar ist, worauf Sie sich konzentrieren und was warten kann.\n• Mit der Zeit lernen Sie, Wichtiges von Dringendem zu unterscheiden. Diese Fähigkeit kann viel Kraft und Zeit sparen, in allem, nicht nur bei Zielen.\n\n<b>Mögliches Ergebnis:</b> in derselben Woche tun Sie weniger Unnötiges und mehr von dem, was Sie wirklich Ihrem Ziel näherbringt.\n\nWie ist es Ihnen lieber?")
PRIO_SHORT = "⭐️ <b>Setzen wir Prioritäten</b>: der wichtigste Schritt bekommt den passendsten Tag. Wie ist es Ihnen lieber?"
PRIO_TIP = ("💡 <b>Tipp für die Zukunft:</b> Wichtig ist, was Sie dem Ziel näherbringt. Dringend ist, was gerade jetzt nötig erscheint. Wenn Sie sich zuerst fragen „Was bringt mich meinem Ziel näher?“, ordnen sich die Prioritäten mit der Zeit wie von selbst.")
PRIO_WHY = {1: "bringt Sie direkt näher zum Ziel", 2: "das, was Sie aufschieben: wenn es entschieden ist, wird es oft leichter und ruhiger",
            0: "unterstützt die wichtigsten Schritte", 3: "geht schnell oder kann warten, lässt sich in einer freien Minute erledigen"}
NUM = {1: "1️⃣", 2: "2️⃣", 3: "3️⃣", 4: "4️⃣", 5: "5️⃣"}
RES = {"y": "🎉", "p": "🌗", "n": "▫️"}


def short(t, n=30):
    """Короткая подпись для кнопки; полный текст шага стоит в самом сообщении."""
    t = " ".join(t.split())
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def steps_list(steps):
    return "\n".join(f"{NUM.get(i, str(i))} {s['text']}" for i, s in enumerate(steps, 1))


def UD(ctx, uid):
    return ctx.application.user_data[uid]


def mon_of(d):
    return d - timedelta(days=d.weekday())


def m1st(d):
    return d.replace(day=1)


def dmg(d):
    return f"{d.day}. {MNg[d.month]}"


def till(m):
    """«февраля» или «ноября 2027», если месяц не в текущем году."""
    return f"{MNg[m.month]} {m.year}" if m.year != today().year else MNg[m.month]


def wdd(d):
    return f"{WDs[d.weekday()]} {d.day}."


def wk_range(mon):
    end = mon + timedelta(days=6)
    return f"{mon.day}.–{end.day}. {MNg[end.month]}" if mon.month == end.month else f"{mon.day}. {MNg[mon.month]} – {end.day}. {MNg[end.month]}"


def months_word(n):
    """«1 месяц», «3 месяца», «6 месяцев»."""
    if n % 10 == 1 and n % 100 != 11:
        return f"{n} Monat"
    return f"{n} Monate" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else f"{n} Monate"


def access_end(du):
    return du["paid_until"] if is_paid(du) else du["trial_until"]


def plan_ws(d=None):
    """Неделя, которую сейчас планируем: эта (пн–пт) или следующая (сб, вс)."""
    d = d or today()
    return mon_of(d) if d.weekday() <= 4 else mon_of(d) + timedelta(days=7)


def plan_d0(ws):
    """С какого дня ставить шаги: с понедельника или, если неделя идёт, с сегодня (до 14:00) или завтра."""
    now = datetime.now(BERLIN)
    first = now.date() if now.hour < 14 else now.date() + timedelta(days=1)
    return max(ws, first)


def week_month(ws):
    """Месяц недели: по четвергу (неделя на стыке относится к месяцу, где большая её часть)."""
    return m1st(ws + timedelta(days=3))


def goal_months(du, d=None):
    """Первый и последний календарный месяц, на которые можно поставить цель по тарифу."""
    d = d or today()
    if not is_paid(du, d):
        return None
    left = calendar.monthrange(d.year, d.month)[1] - d.day + 1
    m0 = m1st(d) if left >= 7 else add_months(m1st(d), 1)
    pu = du["paid_until"]
    last_day = calendar.monthrange(pu.year, pu.month)[1]
    ml = m1st(pu) if pu.day >= min(25, last_day) else add_months(m1st(pu), -1)
    if ml < m0:
        return None
    return m0, ml


def n_months(m1, m2):
    return (m2.year - m1.year) * 12 + m2.month - m1.month + 1


def g_months(g):
    return [add_months(g["m1"], k) for k in range(n_months(g["m1"], g["m2"]))]


def month_line(du, m):
    x = month_info(du["bd"], m)
    icon = "🌟" if x["df"] >= 3 else ("🌙" if x["df"] <= -3 else "🌿")
    return (f"{icon} <b>{cap(MN[m.month])}</b>: {low(DD.PM[x['pm']][0])}, Aufgabe des Monats „{PLAIN[x['ma']]}“. {cap(kind(x['df']))}: {ms_advice(x['df'])}.")


def months_energy_text(du, months):
    bd = du["bd"]
    L = ["Diese Monate liegen vor Ihnen:", ""]
    for i, m in enumerate(months):
        L.append(month_line(du, m))
        py = DD.VED[C.personal_year(bd, m.year)][0]
        if i == 0:
            L.append(f"Ihr persönliches Jahr bis Ende {m.year}: <b>{low(py)}</b>.")
        elif m.month == 1:
            L.append(f"Am 1. Januar beginnt Ihr neues persönliches Jahr: <b>{low(py)}</b>.")
        L.append("")
    lb = C.last_birthday(bd, months[0])
    yt = PLAIN[C.year_task(bd, lb.year)]
    nb = add_months(lb, 12)
    L.append(f"Aufgabe Ihres Jahres bis zum {dmg(nb)}: <b>„{yt}“</b>. Schön, wenn das Ziel Sie wirklich anspricht und nicht nur ein „Muss“ ist.")
    if nb <= months[-1] + timedelta(days=27):
        L.append(f"Ab dem {dmg(nb)} beginnt ein neues Lebensjahr mit der Aufgabe <b>„{PLAIN[C.year_task(bd, nb.year)]}“</b>.")
    if len(months) >= 6:
        tw = {"up": f"die Kraft wächst bis zum Geburtstag am {dmg(nb)}", "down": f"die Kraft nimmt bis zum Geburtstag am {dmg(nb)} ab, gut auf sich achten",
              "flat": "die Kräfte sind ausgeglichen"}[energy_trend(bd, months[0])[2]]
        L.append(f"Ihr Lebensjahr in diesem Zeitraum: {tw}.")
    return "\n".join(L)


def stage_hint(du, m):
    x = month_info(du["bd"], m)
    h = STAGE_HINT[x["pm"]]
    if x["df"] <= -3:
        h += ", in ruhigem Tempo, ohne große Starts"
    return h


def week_energy(du, ws, d0=None):
    """Энергия недели: заметные дни, тема и открытый вопрос."""
    d0 = d0 or ws
    days = [ws + timedelta(days=i) for i in range(7) if ws + timedelta(days=i) >= d0]
    pick, zero, score = [], [], {}
    for d in days:
        if d.day in ZERO:
            zero.append(d)
            continue
        p = day_energy(du["bd"], d)[1]
        g = is_good(d)
        score[TH[p]] = score.get(TH[p], 0) + (2 if g else 1)
        pick.append((0 if g else 1, PICK_ORDER.index(p), d, p, g))
    top, seen = [], set()
    for x in sorted(pick):  # самые заметные дни, без повторов одной энергии
        if x[3] not in seen and len(top) < 3:
            top.append(x)
            seen.add(x[3])
    top.sort(key=lambda x: x[2])
    parts = [f"{DAYN[p]} ({low(WDs[d.weekday()])} {d.day}." + (", allgemein günstiger Tag 🖋" if g else "") + ")" for _, _, d, p, g in top]
    txt = ""
    if parts:
        txt = "In dieser Woche: " + (", ".join(parts[:-1]) + " und " + parts[-1] if len(parts) > 1 else parts[0]) + "."
    for z in zero:
        txt += f" Der {dmg(z)} ist ein Ruhetag 🔴."
    if any((d.month, d.day) in HOLIDAYS for d in days):
        th = "hol"
    else:
        th = max(TH_ORDER, key=lambda t: (score.get(t, 0), -TH_ORDER.index(t))) if score else "close"
    return txt.strip(), WEEK_THEME[th][0], WEEK_THEME[th][1]


def week_days(du, ws, d0=None):
    """Дни недели, на которые можно ставить шаги: без дней обнуления и в пределах доступа."""
    d0 = d0 or ws
    end = access_end(du)
    return [ws + timedelta(days=i) for i in range(7)
            if ws + timedelta(days=i) >= d0 and (not end or ws + timedelta(days=i) <= end) and (ws + timedelta(days=i)).day not in ZERO]


def day_score(du, d, k):
    p = day_energy(du["bd"], d)[1]
    b = KBEST.get(k or "w", (4, 7))
    sc = 10 if p == b[0] else (8 if len(b) > 1 and p == b[1] else 0)
    if is_good(d):
        sc += GOODB.get(k, 0)
    if str(d.weekday()) in (du["step_days"] or "0123456"):
        sc += 30  # удобные человеку дни важнее всего
    if sc in (0, 30) and p in (7, 4, 6):
        sc += 1
    return sc


def assign_days(du, ws, steps, d0=None):
    """Каждому шагу свой день: самый важный шаг получает лучший день, в один день один шаг.
    Если задана очерёдность, дни идут строго по ней, а внутри порядка выбираются дни с лучшей энергией."""
    days = week_days(du, ws, d0)
    if any(s.get("seq") for s in steps) and days:
        return assign_days_seq(du, steps, days)
    used, out = set(), {}
    for s in sorted(steps, key=lambda r: (r["prio"] or 9, r["idx"])):
        cand = [d for d in days if d not in used] or days
        if not cand:
            out[s["idx"]] = None
            continue
        best = max(cand, key=lambda d: (day_score(du, d, s["kind"]), -days.index(d)))
        used.add(best)
        out[s["idx"]] = best
    return out


def assign_days_seq(du, steps, days):
    seq = sorted(steps, key=lambda r: (r.get("seq") or 99, r["idx"]))
    n, m = len(seq), len(days)
    strict = n <= m  # если шагов больше, чем дней, два шага могут попасть в один день
    W = {s["idx"]: 1 + (n - (s["prio"] or n)) * 0.3 for s in seq}
    NEG = -1e9
    # best[i][j]: лучшая сумма для первых i шагов, последний на дне j
    best = [[NEG] * m for _ in range(n)]
    back = [[-1] * m for _ in range(n)]
    for j in range(m):
        best[0][j] = W[seq[0]["idx"]] * day_score(du, days[j], seq[0]["kind"]) - j * 0.01
    for i in range(1, n):
        for j in range(m):
            sc = W[seq[i]["idx"]] * day_score(du, days[j], seq[i]["kind"]) - j * 0.01
            lim = j if strict else j + 1
            for k in range(lim):
                if best[i - 1][k] > NEG and best[i - 1][k] + sc > best[i][j]:
                    best[i][j], back[i][j] = best[i - 1][k] + sc, k
    j = max(range(m), key=lambda x: best[n - 1][x])
    out = {}
    for i in range(n - 1, -1, -1):
        out[seq[i]["idx"]] = days[j]
        j = back[i][j]
    return out


def step_reason(du, d, k):
    p = day_energy(du["bd"], d)[1]
    g = is_good(d)
    k = k or "w"
    if p in KBEST[k]:
        return f"{KI[k]} Ihr persönlicher Tag {p}, „{DAYW[p]}“" + (" und ein allgemein günstiger Tag 🖋" if g else "") + f": {KWHY[k]}"
    if g and k in GOODB:
        return f"{KI[k]} allgemein günstiger Tag 🖋: {KWHY[k]}"
    return f"{KI[k]} {DAYN[p]}: für diesen Schritt passt ein ruhiges Tempo, ohne Eile"


def step_reason_du(du, d, k, by_seq=False):
    """Пояснение к дню шага с учётом удобных человеку дней и очерёдности."""
    t = step_reason(du, d, k)
    p_ = day_energy(du["bd"], d)[1]
    if by_seq and p_ not in KBEST.get(k or "w", ()) and not (is_good(d) and k in GOODB):
        return f"{KI[k or 'w']} {DAYN[p_]}: dieser Tag wegen der Reihenfolge"
    sd = du["step_days"] or "0123456"
    p = day_energy(du["bd"], d)[1]
    if len(sd) < 7 and str(d.weekday()) in sd and p not in KBEST.get(k or "w", ()) and not (is_good(d) and k in GOODB):
        return f"{KI[k or 'w']} {DAYN[p]}, einer der Tage, die Ihnen passen: in Ruhe, in Ihrem Tempo"
    return t


def step_today_note(du, d, k):
    p = day_energy(du["bd"], d)[1]
    if p in KBEST.get(k or "w", ()) or (is_good(d) and k in GOODB):
        return "Heute ist ein guter Tag dafür" + (" 🖋" if is_good(d) else "") + "."
    return "Heute ist sein Tag laut Plan."


async def chain_next(ctx, uid):
    """Вечерняя цепочка: итог месяца → итог недели → план недели → напоминание о шаге → дела на завтра."""
    ud = UD(ctx, uid)
    ch = ud.get("den_chain")
    du = await db.day_user(uid)
    if not ch or ch[0] != today().isoformat():
        ud.pop("den_chain", None)
        return await send_menu(ctx, uid, du)
    if not ch[1]:
        ud.pop("den_chain", None)
        return
    item = ch[1].pop(0)
    if item == "mrev":
        return await month_review(ctx, uid, du)
    if item == "wrev":
        return await week_review(ctx, uid, du)
    if item == "wplan":
        gw = await db.gweek(uid, plan_ws())
        if not await db.bgoal_active(uid) and not (gw and gw["text"]):  # цель только что закрыта
            return await chain_next(ctx, uid)
        return await week_plan_offer(ctx, uid, du, plan_ws())
    if item == "gnudge":
        await _send(ctx, uid, "🎯 Kleine Erinnerung an die Ziele: Sie können sich ein Ziel setzen und es in Schritte an passenden Tagen teilen. Das dauert 5–7 Minuten.",
                    Kb([[Btn("🎯 Ziel setzen", callback_data="den:zset"), Btn("Nicht jetzt", callback_data="den:znext")]]))
        return
    if item == "week":
        return await ask_week(ctx, uid)
    if item == "trial4":
        await _send(ctx, uid, TRIAL4, Kb([[Btn("🎯 Ziel ausprobieren", callback_data="den:zset"), Btn("Nicht jetzt", callback_data="den:znext")]]))
        return
    # "plan": напоминание о завтрашнем шаге и вопрос о делах на завтра
    ud.pop("den_chain", None)
    tom = today() + timedelta(days=1)
    wd = du["plan_wd"] if du["plan_wd"] is not None else 6
    tsteps = [s for s in await db.gsteps_on(uid, tom) if not s["done"]]
    if today().weekday() == wd and tsteps and has_access(du, tom):  # в день планирования шаги уже в плане
        return await _send(ctx, uid, "🗓 <b>Morgen steht an:</b> " + "; ".join(s["text"] for s in tsteps) + ".\nMöchten Sie für morgen noch etwas hinzufügen?",
                           Kb([[Btn("➕ Aufgabe hinzufügen", callback_data="den:plan"), Btn("✅ Fertig", callback_data="den:plandone")]]))
    if "steps" in flags(du):
        await step_remind(ctx, uid, du)
    return await ask_plan(ctx, uid, du)


def in_chain(ctx, uid):
    ch = UD(ctx, uid).get("den_chain")
    return bool(ch) and ch[0] == today().isoformat()


async def goal_evening_items(ctx, uid, du):
    """Что из целей нужно сегодня вечером."""
    d = today()
    items = []
    g = await db.bgoal_active(uid)
    tom = d + timedelta(days=1)
    if g and tom.day == 1 and g["m1"] <= m1st(d) <= g["m2"]:
        items.append("mrev")
    wd = du["plan_wd"] if du["plan_wd"] is not None else 6
    cur = await db.gweek(uid, mon_of(d))
    ud = UD(ctx, uid)
    if d.weekday() == wd:
        if cur and cur["text"] and not cur["result"]:
            items.append("wrev")
        nxt = mon_of(d) + timedelta(days=7)
        if (g or (cur and cur["text"])) and has_access(du, nxt) and not await db.gsteps(uid, nxt):
            items.append("wplan")
        elif not g and not cur and ud.pop("z_nudge", None):
            items.append("gnudge")
    elif ud.get("z_later"):
        ws = date.fromisoformat(ud["z_later"])
        if d < ws + timedelta(days=4) and not await db.gsteps(uid, ws) and plan_ws(d) == ws:
            items.append("wplan")
        else:
            ud.pop("z_later", None)
    goal_user = bool(g or cur)
    return items, goal_user


# --- экран «🎯 Мои цели» ---
def goals_tail(du):
    gm = goal_months(du)
    if not is_paid(du):
        return "In der Testwoche können Sie sich ein Ziel für die Woche setzen. Ziele für einen Monat und länger gibt es in der Bezahlversion von „Mein Tag“."
    if not gm:
        return "Bis zum Ende Ihrer Laufzeit ist es weniger als ein Monat, deshalb können Sie jetzt ein Wochenziel setzen."
    n = n_months(*gm)
    return f"Mit Ihrem Tarif können Sie ein Ziel für <b>{months_word(n)} setzen: bis Ende {till(gm[1])}</b>. Auch ein kürzerer Zeitraum ist möglich."


async def goals_home(ctx, chat, du):
    uid = du["user_id"]
    if not du["g_intro"]:
        await db.day_set(uid, g_intro=True)
        return await ctx.bot.send_message(chat, GINTRO + "\n\n" + goals_tail(du), parse_mode="HTML",
                                          reply_markup=Kb([[Btn("🎯 Jetzt ein Ziel setzen", callback_data="den:zset"),
                                                            Btn("⏰ Später", callback_data="den:zlater")]]))
    g = await db.bgoal_active(uid)
    ws = mon_of(today())
    rows = []
    if g:
        txt = await goal_overview(uid, du, g)
    else:
        txt = "🎯 <b>Meine Ziele</b>\n\nIm Moment gibt es kein großes Ziel.\n" + goals_tail(du)
        rows.append([Btn("🎯 Jetzt ein Ziel setzen", callback_data="den:zset")])
    wtxt = await week_overview(uid, du, ws)
    if wtxt:
        txt += "\n\n" + wtxt
    pw = plan_ws()
    if pw != ws:
        ptxt = await week_overview(uid, du, pw)
        if ptxt:
            txt += "\n\n" + ptxt
    for w in sorted({ws, pw}):
        st_ = await db.gsteps(uid, w)
        if st_ and not any(s_["day"] for s_ in st_):
            rows.append([Btn(f"▶️ Schritte der Woche {wk_range(w)} fortsetzen", callback_data=f"den:zcont:{w:%Y%m%d}")])
    if (g or await db.gweek(uid, pw)) and has_access(du, pw) and not await db.gsteps(uid, pw):
        rows.append([Btn("📆 Schritte der Woche planen", callback_data=f"den:zwp:{pw:%Y%m%d}")])
    if await db.gsteps(uid, ws):
        rows.append([Btn("📅 Tag eines Schritts ändern", callback_data=f"den:zgch:{ws:%Y%m%d}"),
                     Btn("✍️ Schritte neu", callback_data=f"den:zst:{ws:%Y%m%d}:new")])
    if g:
        rows.append([Btn("✏️ Ziel ändern", callback_data="den:zedit")])
    rows.append([Btn("ℹ️ So funktioniert es", callback_data="den:zinfo"), Btn("📖 Mein Weg", callback_data="den:zpath")])
    if du["old_goals"] == "old" and await db.old_goals_any(uid) and [h for h in ("m", "q", "h", "y") if horizon_period(du, h)]:
        rows.append([Btn("📂 Frühere Ziele", callback_data="den:zold")])
    rows.append([MENU_BTN])
    await ctx.bot.send_message(chat, txt[:4000], parse_mode="HTML", reply_markup=Kb(rows))


async def goal_overview(uid, du, g):
    L = [f"🎯 <b>Ihr Ziel bis Ende {till(g['m2'])}</b>", g["text"]]
    if g["measure"]:
        L.append(f"<i>Erreicht, wenn:</i> {g['measure']}")
    st = await db.gstages(g["id"])
    if st and n_months(g["m1"], g["m2"]) > 1:
        L.append("")
        for r in st:
            mark_ = RES.get(r["result"] or "", "👉" if r["month"] == m1st(today()) else "▫️")
            L.append(f"{mark_} <b>{cap(MN[r['month'].month])}:</b> {r['text'] or '—'}")
    return "\n".join(L)


async def week_overview(uid, du, ws):
    gw = await db.gweek(uid, ws)
    steps = await db.gsteps(uid, ws)
    if not (gw and gw["text"]) and not steps:
        return None
    L = [f"📆 <b>Woche {wk_range(ws)}</b>" + (f": {gw['text']}" if gw and gw["text"] else "")]
    for s in sorted(steps, key=lambda r: (r["day"] or date.max, r["idx"])):
        L.append(("✅ " if s["done"] else "▫️ ") + (f"{wdd(s['day'])} · " if s["day"] else "") + s["text"])
    return "\n".join(L)


async def path_text(uid, du):
    L = ["📖 <b>Mein Weg</b>"]
    for g in await db.bgoals_all(uid):
        L += ["", f"🎯 <b>{g['text']}</b> ({cap(MN[g['m1'].month])} {g['m1'].year} – {MN[g['m2'].month]} {g['m2'].year})"
              + (f" {RES[g['status']]}" if g["status"] in RES else "")]
        for r in await db.gstages(g["id"]):
            L.append(f"{RES.get(r['result'] or '', '▫️')} {cap(MN[r['month'].month])}: {r['text'] or '—'}"
                     + (f"\n   <i>Mitnehmen:</i> {r['keep']}" if r["keep"] else ""))
        if g["valued"]:
            L.append(f"<i>Am wertvollsten:</i> {g['valued']}")
    d2 = today() + timedelta(days=7)
    for w in await db.gweeks(uid, date(2020, 1, 1), d2):
        if not w["text"]:
            continue
        steps = await db.gsteps(uid, w["week"])
        L += ["", f"📆 <b>{wk_range(w['week'])}</b> {RES.get(w['result'] or '', '')}".rstrip(), w["text"]]
        if steps:
            L.append(f"Schritte erledigt: {sum(1 for s in steps if s['done'])} von {len(steps)}")
        if w["helped"]:
            L.append(f"<i>Geholfen hat:</i> {w['helped']}")
        if w["hindered"]:
            L.append(f"<i>Gestört hat:</i> {w['hindered']}")
    if len(L) == 1:
        L.append("\nHier erscheinen Ihre Ziele, Schritte und Antworten aus den Bilanzen, damit Sie Ihren Weg sehen.")
    return "\n".join(L)


# --- постановка большой цели ---
async def goal_start(ctx, uid, du, force=False):
    g = await db.bgoal_active(uid)
    if g and not force:
        return await _send(ctx, uid, f"Sie haben schon ein Ziel: <b>{g['text']}</b>.\nStattdessen ein neues setzen?",
                           Kb([[Btn("Ja, ein neues", callback_data="den:zset:new"), Btn("Behalten", callback_data="den:zgoals")]]))
    gm = goal_months(du)
    if not gm:  # пробная неделя или до конца срока меньше месяца: цель недели
        return await week_goal_ask(ctx, uid, du, plan_ws())
    m0, ml = gm
    opts = [ml]
    if add_months(m0, 2) < ml:
        opts.append(add_months(m0, 2))
    if m0 < ml:
        opts.append(m0)
    rows = []
    for m in opts:
        n = n_months(m0, m)
        rows.append([Btn(f"🗓 Bis Ende {till(m)} ({months_word(n)})", callback_data=f"den:zh:{m0:%Y%m}:{m:%Y%m}")])
    rows.append([Btn("Nur für eine Woche", callback_data="den:zh:w")])
    await _send(ctx, uid, WHY["term"])
    await _send(ctx, uid, "Für welchen Zeitraum setzen wir das Ziel?", Kb(rows))


async def goal_ask(ctx, uid, key):
    ud = UD(ctx, uid)
    z = ud.setdefault("zg", {})
    m2 = date.fromisoformat(z["m2"])
    Q = {"text": f"Was möchten Sie bis Ende {till(m2)} erreichen? Ein Hauptziel, in Ihren eigenen Worten.",
         "measure": "Woran merken Sie, dass das Ziel erreicht ist? Was können Sie dann zählen oder sehen?",
         "why": "Warum ist Ihnen dieses Ziel wichtig? Was ändert sich, wenn Sie es erreichen?",
         "have": "Was haben Sie für dieses Ziel schon?",
         "obstacle": "Was könnte Sie aufhalten, und wie gehen Sie damit um?"}
    ud["den_st"], z["q"] = "z_goal", key
    if key == "text":
        await _send(ctx, uid, WHY["goal"])
    await _send(ctx, uid, Q[key])


GOAL_MORE = ("Ihr Ziel ist notiert ✅\n\nMöchten Sie noch 3 kurze Fragen beantworten? Sie helfen, das Ziel besser zu verstehen und rechtzeitig zu sehen, was im Weg stehen könnte:\n• Warum ist Ihnen dieses Ziel wichtig?\n• Was haben Sie dafür schon?\n• Was könnte im Weg stehen, und wie umgehen Sie es?")


async def goal_saved(ctx, uid):
    UD(ctx, uid).pop("den_st", None)
    await _send(ctx, uid, "An welchen Tagen passen Ihnen Schritte zum Ziel am besten? Ich lege die Schritte zuerst auf diese Tage und wähle darunter die mit passender Energie.",
                Kb([[Btn("Alle Tage", callback_data="den:zdays:0123456")],
                    [Btn("Werktage", callback_data="den:zdays:01234"), Btn("Freitag bis Sonntag", callback_data="den:zdays:456")],
                    [Btn("Nur am Wochenende", callback_data="den:zdays:56")]]))


async def goal_created(ctx, uid, du):
    ud = UD(ctx, uid)
    z = ud.get("zg") or {}
    m1, m2 = date.fromisoformat(z["m1"]), date.fromisoformat(z["m2"])
    gid = await db.bgoal_create(uid, m1, m2, text=z.get("text", "")[:1500], measure=(z.get("measure") or "")[:1500],
                                why=(z.get("why") or "")[:1500], have=(z.get("have") or "")[:1500], obstacle=(z.get("obstacle") or "")[:1500])
    z["gid"] = gid
    days = {"0123456": "an allen Tagen", "01234": "an Werktagen", "456": "von Freitag bis Sonntag", "56": "am Wochenende"}.get(du["step_days"] or "0123456", "")
    await _send(ctx, uid, f"Notiert 🎯\n<b>Ziel bis Ende {till(m2)}:</b> {z.get('text')}\n<b>Erreicht, wenn:</b> {z.get('measure') or '—'}\n<b>Wofür:</b> {z.get('why') or '—'}\n<b>Was schon da ist:</b> {z.get('have') or '—'}\n<b>Schritte</b> schlage ich {days} vor.")
    if n_months(m1, m2) == 1:
        await db.gstage_set(gid, m1, text=z.get("text", "")[:1500])
        return await after_path(ctx, uid, du)
    z["si"] = 0
    await _send(ctx, uid, WHY["stages"])
    await _send(ctx, uid, "Jetzt teilen wir das Ziel in Etappen, eine pro Monat. Ich schlage vor, wie das nach den Energien aussehen kann, und Sie passen es in Ihren Worten an.")
    await stage_ask(ctx, uid, du)


async def stage_ask(ctx, uid, du):
    ud = UD(ctx, uid)
    z = ud["zg"]
    g = await db.bgoal_active(uid)
    months = g_months(g)
    i = z.get("si", 0)
    if i >= len(months):
        ud.pop("den_st", None)
        st = {r["month"]: r["text"] for r in await db.gstages(g["id"])}
        L = [f"🎯 <b>Ihr Weg bis Ende {till(g['m2'])}</b>", f"Ziel: {g['text']}", ""]
        L += [f"<b>{cap(MN[m.month])}:</b> {st.get(m) or '—'}" for m in months]
        L += ["", "Jedes Wochenende schlage ich Ihnen vor, die Schritte der nächsten Woche für die Etappe des laufenden Monats zu planen."]
        return await _send(ctx, uid, "\n".join(L), Kb([[Btn("✅ Passt alles", callback_data="den:zpok"),
                                                         Btn("✏️ Etappen ändern", callback_data="den:zped")]]))
    m = months[i]
    x = month_info(du["bd"], m)
    z["hint"] = stage_hint(du, m)
    ud["den_st"] = "z_stage"
    head = f"<b>{cap(MN[m.month])}, {low(DD.PM[x['pm']][0])}, {kind(x['df'])}</b>"
    if m.month == 1:
        head += f", Beginn des persönlichen Jahres {C.personal_year(du['bd'], m.year)}"
    await _send(ctx, uid, f"{head}: gut gelingen kann jetzt: {z['hint']}.\n<i>Ihre Etappe im {MNg[m.month]}?</i>",
                Kb([[Btn("👍 Vorschlag übernehmen", callback_data="den:zstp")]]))


async def after_path(ctx, uid, du):
    du = await db.day_user(uid)
    if du["plan_wd"] is None:
        return await _send(ctx, uid, "Wann planen Sie Ihre Woche am liebsten? Am Wochenende ist meist Zeit, in Ruhe nachzudenken.",
                           Kb([[Btn("Samstag", callback_data="den:zwd:5"), Btn("Sonntag", callback_data="den:zwd:6")]]))
    g = await db.bgoal_active(uid)
    return await b1_start(ctx, uid, du, g["m1"])


# --- Б1: месяц по неделям, по одной неделе с открытым вопросом ---
def month_weeks(m):
    out, ws = [], mon_of(m)
    while m1st(ws + timedelta(days=3)) <= m:
        if week_month(ws) == m and ws >= plan_ws():
            out.append(ws)
        ws += timedelta(days=7)
    return out


async def b1_start(ctx, uid, du, m):
    g = await db.bgoal_active(uid)
    weeks = month_weeks(m)
    if not g or not weeks:
        return await week_plan_offer(ctx, uid, du, plan_ws())
    st = {r["month"]: r["text"] for r in await db.gstages(g["id"])}
    await _send(ctx, uid, WHY["weeks"])
    await _send(ctx, uid, f"🗓 <b>Etappe im {MNg[m.month]}:</b> {st.get(m) or g['text']}\n\nGehen wir die Wochen durch. Ich sage Ihnen, welche Energie die Woche hat, und Sie schreiben, was Sie in ihr tun möchten.",
                Kb([[Btn("▶️ Los geht's", callback_data=f"den:zwk:{m:%Y%m}"), Btn("🔀 Entscheide ich unterwegs", callback_data="den:zwkf")]]))


async def b1_ask(ctx, uid, du, m, i):
    ud = UD(ctx, uid)
    weeks = month_weeks(m)
    if i >= len(weeks):
        ud.pop("den_st", None)
        L = [f"🗓 <b>Ihr {MN[m.month]} in Wochen</b>"]
        for ws in weeks:
            w = await db.gweek(uid, ws)
            L.append(f"{wk_range(ws)}: {(w['text'] if w and w['text'] else '—')}")
        L += ["", "Am Wochenende vor jeder neuen Woche schlage ich Ihnen vor, das Ziel der Woche in Schritte zu teilen und auf passende Tage zu legen."]
        return await _send(ctx, uid, "\n".join(L), Kb([[Btn("✅ Gut", callback_data="den:zwkok"),
                                                         Btn("✏️ Wochen ändern", callback_data=f"den:zwk:{m:%Y%m}")]]))
    ws = weeks[i]
    en, th, qq = week_energy(du, ws, max(ws, today()))
    if th == WEEK_THEME["fin"][0]:
        qq = f"Was bringt Sie diese Woche Ihrer Etappe im {MNg[m.month]} näher? Was möchten Sie zu Ende bringen?"
    ud.update(den_st="z_wk", zb1=[m.isoformat(), i])
    await _send(ctx, uid, f"<b>Woche {wk_range(ws)}</b>\n{en} {th}\n\n{qq}")


# --- цель недели и шаги ---
async def week_goal_ask(ctx, uid, du, ws):
    """Цель недели своими словами (пробная неделя, «решу по ходу», неделя без записанной цели)."""
    ud = UD(ctx, uid)
    if not week_days(du, ws, plan_d0(ws)):
        return await _send(ctx, uid, "Für diese Woche sind keine Tage für Schritte mehr übrig 🌿 Sie können das Ziel für die nächste Woche setzen.")
    g = await db.bgoal_active(uid)
    en, th, qq = week_energy(du, ws, plan_d0(ws))
    stage = ""
    if g:
        st = {r["month"]: r["text"] for r in await db.gstages(g["id"])}
        if st.get(week_month(ws)):
            stage = f"\nEtappe im {MNg[week_month(ws).month]}: {st[week_month(ws)]}"
    ud.update(den_st="z_wtext", zws=ws.isoformat())
    await _send(ctx, uid, f"🎯 <b>Ziel für die Woche {wk_range(ws)}</b>\n{en} {th}{stage}\n\nWas möchten Sie in dieser Woche erreichen? Ein Hauptziel, in Ihren eigenen Worten.",
                Kb([[Btn("⏰ Später", callback_data=f"den:zpl:{ws:%Y%m%d}")]]))


async def week_plan_offer(ctx, uid, du, ws):
    """В1: предложение разбить цель недели на шаги (в выходные перед неделей)."""
    st_ = await db.gsteps(uid, ws)
    if st_ and not any(s_["day"] for s_ in st_):
        return await _send(ctx, uid, f"📆 Die Schritte der Woche {wk_range(ws)} sind noch nicht vollständig.",
                           Kb([[Btn("▶️ Schritte fortsetzen", callback_data=f"den:zcont:{ws:%Y%m%d}")]]))
    if st_:
        return await chain_next(ctx, uid)
    gw = await db.gweek(uid, ws)
    if not (gw and gw["text"]):
        return await week_goal_ask(ctx, uid, du, ws)
    g = await db.bgoal_active(uid)
    en, th, _ = week_energy(du, ws, plan_d0(ws))
    which = "der nächsten Woche" if ws > mon_of(today()) else "dieser Woche"
    by = f" für die Etappe im {MNg[week_month(ws).month]}" if g else ""
    await _send(ctx, uid, f"🎯 <b>Ziel {which}</b> ({wk_range(ws)}){by}: <b>{gw['text']}</b>.\n{en} {th}\n\nTeilen wir es in Schritte? Das dauert 3–4 Minuten, auf die Tage verteile ich sie selbst.",
                Kb([[Btn("🎯 In Schritte teilen", callback_data=f"den:zst:{ws:%Y%m%d}")],
                    [Btn("✏️ Wochenziel ändern", callback_data=f"den:zwe:{ws:%Y%m%d}"),
                     Btn("⏰ Später", callback_data=f"den:zpl:{ws:%Y%m%d}")]]))


async def steps_start(ctx, uid, du, ws):
    ud = UD(ctx, uid)
    ud["zws"] = ws.isoformat()
    gw = await db.gweek(uid, ws)
    if not gw or not gw["measure"]:
        ud["den_st"] = "z_wmeas"
        return await _send(ctx, uid, "Woran merken Sie, dass das Wochenziel erreicht ist?",
                           Kb([[Btn("Überspringen", callback_data="den:zms")]]))
    await steps_carry(ctx, uid, du, ws)


async def steps_carry(ctx, uid, du, ws):
    """Несделанные шаги прошлой недели можно взять в эту."""
    prev = [s for s in await db.gsteps(uid, ws - timedelta(days=7)) if not s["done"]]
    if prev and not await db.gsteps(uid, ws):
        UD(ctx, uid)["zcarry"] = [s["text"] for s in prev][:5]
        return await _send(ctx, uid, "Nicht erledigte Schritte der letzten Woche:\n" + "\n".join(f"▫️ {s['text']}" for s in prev[:5]) +
                           "\n\nIn diese Woche übernehmen?",
                           Kb([[Btn("Ja, übernehmen", callback_data="den:zcar:1"), Btn("Nein, neu anfangen", callback_data="den:zcar:0")]]))
    await step_ask(ctx, uid, ws, len(await db.gsteps(uid, ws)) + 1)


async def step_ask(ctx, uid, ws, i, carried=False, resumed=False):
    ud = UD(ctx, uid)
    have = await db.gsteps(uid, ws)
    if i > 5 or len(have) >= 5:
        return await steps_done(ctx, uid, ws)
    ud.update(den_st="z_step", zws=ws.isoformat(), zi=i)
    pre = ""
    if i == 1:
        await _send(ctx, uid, WHY["steps"])
        pre = "Schauen wir, wie Sie zum Wochenziel kommen. Ich stelle ein paar Fragen, beantworten Sie jede mit <b>einem Schritt</b>. Insgesamt höchstens 5 Schritte.\n\n"
    elif resumed and have:
        pre = "Machen wir weiter 🌿 Schon notiert:\n" + "\n".join(f"{n}. {s['text']}" for n, s in enumerate(have, 1)) + "\n\n"
    elif carried:
        pre = "In diese Woche übernommen:\n" + "\n".join(f"{n}. {s['text']}" for n, s in enumerate(have, 1)) + "\n\n"
    elif have:
        pre = f"Notiert ✅ {len(have)}. {have[-1]['text']}\n\n"
    kb = Kb([[Btn("Genug Schritte ✅", callback_data="den:zsok")]]) if len(have) >= 2 else None
    await _send(ctx, uid, pre + f"<b>Schritt {i}.</b> {STEP_Q[i]}", kb)


async def steps_done(ctx, uid, ws):
    ud = UD(ctx, uid)
    ud.pop("den_st", None)
    steps = await db.gsteps(uid, ws)
    if not steps:
        return await _send(ctx, uid, "Noch keine Schritte 🌿 Sie finden sie jederzeit unter „🎯 Meine Ziele“.")
    full = ud.pop("z_prio_full", None)
    if not full:
        await _send(ctx, uid, "Ihre Schritte zum Ziel:\n" + "\n".join(f"{i}. {s['text']}" for i, s in enumerate(steps, 1)))
    if len(steps) == 1:
        await db.gstep_set(uid, ws, steps[0]["idx"], prio=1)
        return await obst_ask(ctx, uid, ws)
    du = await db.day_user(uid)
    if await weeks_planned(uid, ws) >= 3 and not full:
        return await _send(ctx, uid, "⭐️ Sollen wir die Schritte dieser Woche nach Wichtigkeit ordnen, oder lassen wir sie in der Reihenfolge, in der Sie sie notiert haben?",
                           Kb([[Btn("⭐️ Ich ordne sie", callback_data="den:zpf"), Btn("➡️ So wie notiert", callback_data="den:zpw")]]))
    help_first = (du["g_help"] or 0) < 4
    b_self = Btn("✋ Ich ordne selbst", callback_data="den:zpr:s")
    b_help = Btn("🤝 Helfen Sie mir dabei", callback_data="den:zpr:h")
    await _send(ctx, uid, PRIO_INTRO if (du["g_help"] or 0) < 3 else PRIO_SHORT,
                Kb([[b_help], [b_self]] if help_first else [[b_self, b_help]]))


def order_kb(steps, order):
    rows = []
    for s in steps:
        n = order.index(s["idx"]) + 1 if s["idx"] in order else None
        rows.append([Btn((f"✅ {n} · " if n else "") + short(s["text"], 34), callback_data=f"den:zpo:{s['idx']}")])
    rows.append([Btn("↩️ Von vorn", callback_data="den:zpo:r"), Btn("✅ Fertig", callback_data="den:zpo:ok")])
    return Kb(rows)


async def prio_help_q(ctx, uid, ws, qn):
    ud = UD(ctx, uid)
    steps = await db.gsteps(uid, ws)
    zh = ud.setdefault("zh", {})
    left = [s for s in steps if s["idx"] not in zh.values()]
    Q = {1: "<b>Frage 1 von 3.</b> Stellen Sie sich vor, diese Woche klappt nur ein einziger Schritt. Welcher bringt Sie dem Ziel am meisten näher?",
         2: "<b>Frage 2 von 3.</b> Welchen Schritt schieben Sie am längsten auf, obwohl Sie wissen, dass er wichtig ist? Oft ist es etwas, das eine Entscheidung oder etwas Mut braucht.",
         3: "<b>Frage 3 von 3.</b> Welcher Schritt geht schnell oder kann ohne Nachteil warten?"}
    if qn > 3 or len(left) < (1 if qn < 3 else 2):
        return await prio_help_result(ctx, uid, ws)
    nums = {s["idx"]: i for i, s in enumerate(steps, 1)}
    rows = [[Btn(f"{NUM.get(nums[s['idx']], '')} {short(s['text'])}", callback_data=f"den:zph:{qn}:{s['idx']}")] for s in left]
    if qn == 2:
        rows.append([Btn("So einen gibt es nicht", callback_data="den:zph:2:0")])
    full = "\n".join(f"{NUM.get(nums[s['idx']], '')} {s['text']}" for s in left)
    await _send(ctx, uid, Q[qn] + "\n\n" + full, Kb(rows))


async def prio_help_result(ctx, uid, ws):
    ud = UD(ctx, uid)
    zh = {int(k): v for k, v in (ud.get("zh") or {}).items()}
    steps = await db.gsteps(uid, ws)
    by = {s["idx"]: s for s in steps}
    first = [zh[k] for k in (1, 2) if zh.get(k)]
    last = [zh[3]] if zh.get(3) else []
    mid = [s["idx"] for s in steps if s["idx"] not in first + last]
    order = first + mid + last
    why = {zh.get(1): PRIO_WHY[1], zh.get(2): PRIO_WHY[2], zh.get(3): PRIO_WHY[3]}
    ud["zo"] = order
    L = ["Diese Reihenfolge ist entstanden:", ""]
    for n, i in enumerate(order, 1):
        L.append(f"<b>{n}. {by[i]['text']}</b>\n{why.get(i) or PRIO_WHY[0]}")
    L += ["", PRIO_TIP]
    du = await db.day_user(uid)
    await db.day_set(uid, g_help=(du["g_help"] or 0) + 1)
    await _send(ctx, uid, "\n".join(L), Kb([[Btn("✅ Passt", callback_data="den:zpa"),
                                             Btn("✏️ Reihenfolge ändern", callback_data="den:zpr:s")]]))


async def prio_save(ctx, uid, ws, order):
    for n, i in enumerate(order, 1):
        await db.gstep_set(uid, ws, i, prio=n)
    await seq_ask(ctx, uid, ws)


async def seq_ask(ctx, uid, ws):
    """Очерёдность: какие шаги нужно сделать раньше других (важность ≠ порядок)."""
    if len(await db.gsteps(uid, ws)) < 2:
        return await obst_ask(ctx, uid, ws)
    await _send(ctx, uid, "🔢 <b>Reihenfolge der Schritte</b>\nGibt es Schritte, die erst gelingen, wenn ein anderer erledigt ist? Zum Beispiel: erst entscheiden, worum es in den Posts geht, dann schreiben, dann veröffentlichen.",
                Kb([[Btn("🔢 Ja, Reihenfolge festlegen", callback_data="den:zq:s")],
                    [Btn("Reihenfolge ist egal", callback_data="den:zq:n")]]))


def seq_kb(steps, order):
    rows = []
    for s in steps:
        n = order.index(s["idx"]) + 1 if s["idx"] in order else None
        rows.append([Btn((f"✅ {n} · " if n else "") + short(s["text"], 34), callback_data=f"den:zqo:{s['idx']}")])
    rows.append([Btn("↩️ Von vorn", callback_data="den:zqo:r"), Btn("✅ Fertig", callback_data="den:zqo:ok")])
    return Kb(rows)


async def weeks_planned(uid, ws):
    """Сколько недель с шагами было до недели ws."""
    return len({r["week"] for r in await db.gsteps_range(uid, date(2000, 1, 3), ws - timedelta(days=1))})


async def obst_ask(ctx, uid, ws):
    ud = UD(ctx, uid)
    if await weeks_planned(uid, ws) >= 2 and ws.day > 7:  # после двух недель «что помешает» раз в месяц, в первую неделю месяца
        ud["zws"] = ws.isoformat()
        return await kind_ask(ctx, uid, ws, first=True)
    ud.update(den_st="z_wobst", zws=ws.isoformat())
    await _send(ctx, uid, WHY["obst"])
    await _send(ctx, uid, "Was könnte Sie diese Woche aufhalten, und wie gehen Sie damit um?",
                Kb([[Btn("Überspringen", callback_data="den:zobs")]]))


async def kind_ask(ctx, uid, ws, first=False):
    steps = sorted(await db.gsteps(uid, ws), key=lambda r: (r["prio"] or 9, r["idx"]))
    left = [s for s in steps if not s["kind"]]
    if not left:
        return await plan_make(ctx, uid, ws)
    s = left[0]
    if first:
        await _send(ctx, uid, WHY["kind"])
    n = steps.index(s) + 1
    rows = [[Btn(lab, callback_data=f"den:zk:{s['idx']}:{k}") for k, lab in KINDS[j:j + 2]] for j in range(0, 6, 2)]
    await _send(ctx, uid, f"Schritt {n} von {len(steps)}: <b>„{s['text']}“</b>. Was für eine Aufgabe ist das? Dann finde ich einen passenden Tag dafür.", Kb(rows))


async def plan_make(ctx, uid, ws):
    du = await db.day_user(uid)
    steps = await db.gsteps(uid, ws)
    for idx, d in assign_days(du, ws, steps, plan_d0(ws)).items():
        await db.gstep_set(uid, ws, idx, day=d)
    await _send(ctx, uid, WHY["plan"])
    await plan_show(ctx, uid, ws)


async def plan_text(uid, du, ws):
    gw = await db.gweek(uid, ws)
    g = await db.bgoal_active(uid)
    steps = await db.gsteps(uid, ws)
    L = [f"🎯 <b>Wochenziel:</b> {gw['text'] if gw and gw['text'] else '—'}"]
    if gw and gw["measure"]:
        L.append(f"<i>Erreicht, wenn:</i> {gw['measure']}")
    L.append("")
    used = set()
    for s in sorted(steps, key=lambda r: (r["day"] or date.max, r["prio"] or 9)):
        if s["day"]:
            used.add(s["day"])
            L += [f"<b>{wdd(s['day'])}</b> · <b>{s['text']}</b>", step_reason_du(du, s["day"], s["kind"], bool(s.get("seq"))), ""]
        else:
            L += [f"<b>{s['text']}</b>", "diese Woche fand sich kein freier Tag, wählen Sie den Tag bitte selbst", ""]
    d0 = plan_d0(ws)
    end = access_end(du)
    free = [ws + timedelta(days=i) for i in range(7) if ws + timedelta(days=i) >= d0 and ws + timedelta(days=i) not in used
            and (ws + timedelta(days=i)).day not in ZERO and (not end or ws + timedelta(days=i) <= end)]
    zero = [ws + timedelta(days=i) for i in range(7) if (ws + timedelta(days=i)).day in ZERO and ws + timedelta(days=i) >= d0]
    if free:
        names = [f"<b>{wdd(d)}</b>" for d in free]
        L.append((", ".join(names[:-1]) + " und " + names[-1] if len(names) > 1 else names[0]) +
                 (" sind frei für den Alltag." if len(names) > 1 else " ist frei für den Alltag."))
    for z in zero:
        L.append(f"<b>{wdd(z)}</b> Ruhetag 🔴: ohne Schritte.")
    if g:
        L += ["", f"<i>Das sind Schritte zur Etappe im {MNg[week_month(ws).month]} und zu Ihrem Ziel bis Ende {till(g['m2'])}.</i>"]
    L += ["", "An jeden Schritt erinnere ich Sie am Vorabend und am Morgen seines Tages, am Abend haken Sie ihn ab."]
    return "\n".join(L)


async def plan_show(ctx, uid, ws, final=False):
    du = await db.day_user(uid)
    await _send(ctx, uid, (await plan_text(uid, du, ws))[:4000],
                None if final else Kb([[Btn("✅ Passt alles", callback_data=f"den:zgok:{ws:%Y%m%d}"),
                                        Btn("📅 Tag ändern", callback_data=f"den:zgch:{ws:%Y%m%d}")]]))


# --- в течение недели: утро, вечер накануне, отметка ---
async def step_remind(ctx, uid, du):
    tom = today() + timedelta(days=1)
    for s in await db.gsteps_on(uid, tom):
        if s["done"]:
            continue
        p = day_energy(du["bd"], tom)[1]
        k = s["kind"] or "w"
        if p in KBEST[k]:
            why = f"Morgen ist Ihr {DAYN[p]}" + (" und ein allgemein günstiger Tag 🖋" if is_good(tom) else "") + f": {KWHY[k]}."
        elif is_good(tom) and k in GOODB:
            why = f"Morgen ist ein allgemein günstiger Tag 🖋: {KWHY[k]}."
        else:
            why = f"Morgen ist ein {DAYN[p]}. Sie können schon heute überlegen, womit Sie anfangen."
        await _send(ctx, uid, f"🎯 <b>Morgen ein Schritt zu Ihrem Ziel:</b> {s['text']}\n{why}",
                    Kb([[Btn("👍 Denke dran", callback_data="den:zrem"),
                         Btn("📅 Schritt verschieben", callback_data=f"den:zmv:{s['week']:%Y%m%d}:{s['idx']}")]]))


async def steps_evening(ctx, uid):
    for s in await db.gsteps_on(uid, today()):
        if not s["done"]:
            await _send(ctx, uid, f"🎯 <b>Schritt zum Ziel heute:</b> {s['text']}\nHat es geklappt?",
                        Kb([[Btn("✅ Ja", callback_data=f"den:zsd:{s['week']:%Y%m%d}:{s['idx']}:1"),
                             Btn("Noch nicht", callback_data=f"den:zsd:{s['week']:%Y%m%d}:{s['idx']}:0")]]))


async def move_kb(du, uid, ws, idx, after):
    steps = await db.gsteps(uid, ws)
    busy = {s["day"] for s in steps if s["idx"] != idx and s["day"]}
    days = [d for d in week_days(du, ws) if d > after]
    days.sort(key=lambda d: (d in busy, d))
    rows = [[Btn(f"{wdd(d)} · {DAYN[day_energy(du['bd'], d)[1]]}" + (" 🖋" if is_good(d) else "") + (" · schon ein Schritt" if d in busy else ""),
                 callback_data=f"den:zgd:{ws:%Y%m%d}:{idx}:{d:%Y%m%d}")] for d in days[:6]]
    return rows


# --- итоги ---
async def week_review(ctx, uid, du):
    ws = mon_of(today())
    gw = await db.gweek(uid, ws)
    steps = await db.gsteps(uid, ws)
    await _send(ctx, uid, WHY["wrev"])
    UD(ctx, uid)["zrw"] = ws.isoformat()
    await _send(ctx, uid, f"🎯 <b>Wochenbilanz</b>\nZiel: {gw['text']}\n" +
                (f"Schritte erledigt: <b>{sum(1 for s in steps if s['done'])} von {len(steps)}</b>\n" if steps else "") +
                "\nHaben Sie das Ziel erreicht?",
                Kb([[Btn("🎉 Ja", callback_data="den:zwr:y"), Btn("🌗 Teilweise", callback_data="den:zwr:p"),
                     Btn("Nein", callback_data="den:zwr:n")]]))


async def month_review(ctx, uid, du):
    g = await db.bgoal_active(uid)
    m = m1st(today())
    if not g:
        return await chain_next(ctx, uid)
    UD(ctx, uid)["zrm"] = m.isoformat()
    if m >= g["m2"]:
        return await total_review(ctx, uid, du, g)
    st = {r["month"]: r for r in await db.gstages(g["id"])}
    ws_ = [w for w in await db.gweeks(uid, mon_of(m), add_months(m, 1)) if week_month(w["week"]) == m and w["text"]]
    steps = [s for s in await db.gsteps_range(uid, mon_of(m), add_months(m, 1)) if week_month(s["week"]) == m]
    await _send(ctx, uid, WHY["mrev"])
    await _send(ctx, uid, f"🗓 <b>Bilanz {MNg[m.month]}</b>\nEtappe: {(st.get(m) and st[m]['text']) or g['text']}\nWochenziele erreicht: <b>{sum(1 for w in ws_ if w['result'] == 'y')} von {len(ws_)}</b> · Schritte erledigt: <b>{sum(1 for s in steps if s['done'])} von {len(steps)}</b>\n\nWie nah sind Sie Ihrer Etappe im {MNg[m.month]} gekommen?",
                Kb([[Btn("🎉 Ganz", callback_data="den:zmr:y"), Btn("🌗 Teilweise", callback_data="den:zmr:p"),
                     Btn("Noch nicht", callback_data="den:zmr:n")]]))


async def total_review(ctx, uid, du, g):
    st = await db.gstages(g["id"])
    steps = await db.gsteps_range(uid, mon_of(g["m1"]), add_months(g["m2"], 1))
    n = n_months(g["m1"], g["m2"])
    await _send(ctx, uid, WHY["trev"])
    line = " · ".join(f"{cap(MN[r['month'].month])}: {RES.get(r['result'] or '', '▫️')}" for r in st if r["month"] < g["m2"]) if n > 1 else ""
    await _send(ctx, uid, f"🎯 <b>Bilanz des Ziels</b>\nZiel: {g['text']}\n" + (line + "\n" if line else "") +
                f"Schritte erledigt insgesamt: <b>{sum(1 for s in steps if s['done'])} von {len(steps)}</b>\n\nHaben Sie das Ziel erreicht?",
                Kb([[Btn("🎉 Ja", callback_data="den:ztr:y"), Btn("🌗 Teilweise", callback_data="den:ztr:p"),
                     Btn("Nein", callback_data="den:ztr:n")]]))


async def goal_cb(ctx, q, uid, du, parts):
    """Кнопки «🎯 Мои цели» (den:z…)."""
    act = parts[1]
    chat = q.message.chat_id
    ud = ctx.user_data

    async def nokb():
        try:
            await q.edit_message_reply_markup(None)
        except Exception:
            pass

    if act == "zgoals":
        await nokb()
        return await goals_home(ctx, chat, du)
    if act == "zinfo":
        return await ctx.bot.send_message(chat, GINTRO + "\n\n" + goals_tail(du), parse_mode="HTML",
                                          reply_markup=Kb([[Btn("🎯 Ziel setzen", callback_data="den:zset")], [MENU_BTN]]))
    if act == "zlater":
        await nokb()
        ud["z_nudge"] = True
        await ctx.bot.send_message(chat, "Gut 🌿 Ich erinnere Sie am nächsten Wochenende mit einer Zeile. Ein Ziel setzen können Sie jederzeit: „🌿 Mein Tag“ → „🎯 Meine Ziele“.")
        return await send_menu(ctx, chat, du)
    if act == "znext":
        await nokb()
        return await chain_next(ctx, uid)
    if act in ("zqadd", "zqskip"):
        await nokb()
        if act == "zqadd":
            return await goal_ask(ctx, uid, "why")
        return await goal_saved(ctx, uid)
    if act == "zno":
        await nokb()
        return await ctx.bot.send_message(chat, "Gut 🌿 Ein Ziel setzen können Sie jederzeit: „🌿 Mein Tag“ → „🎯 Meine Ziele“.")
    if act == "zold":
        hs = [h for h in ("m", "q", "h", "y") if horizon_period(du, h)]
        return await ctx.bot.send_message(chat, "📂 <b>Frühere Ziele</b>", parse_mode="HTML",
                                          reply_markup=Kb([[Btn(f"{H_ICON[h]} Ziele {H_NAME[h]}", callback_data=f"den:gh:{h}")] for h in hs] + [[MENU_BTN]]))
    if act == "zpath":
        return await ctx.bot.send_message(chat, (await path_text(uid, du))[:4000], parse_mode="HTML",
                                          reply_markup=Kb([[Btn("🎯 Meine Ziele", callback_data="den:zgoals"), MENU_BTN]]))
    if act == "zset":
        await nokb()
        ud.pop("den_st", None)
        ud["zg"] = {}
        return await goal_start(ctx, uid, du, force=len(parts) > 2)
    if act == "zh":
        await nokb()
        if parts[2] == "w":
            return await week_goal_ask(ctx, uid, du, plan_ws())
        m0, m2 = datetime.strptime(parts[2], "%Y%m").date(), datetime.strptime(parts[3], "%Y%m").date()
        ud["zg"] = {"m1": m0.isoformat(), "m2": m2.isoformat()}
        months = [add_months(m0, k) for k in range(n_months(m0, m2))]
        await ctx.bot.send_message(chat, WHY["months"], parse_mode="HTML")
        return await ctx.bot.send_message(chat, months_energy_text(du, months), parse_mode="HTML",
                                          reply_markup=Kb([[Btn("Verstanden, weiter", callback_data="den:zen")]]))
    if act == "zen":
        await nokb()
        return await goal_ask(ctx, uid, "text")
    if act == "zdays":
        await nokb()
        await db.day_set(uid, step_days=parts[2])
        du = await db.day_user(uid)
        if ud.get("zg", {}).get("m1") and not ud["zg"].get("gid"):
            return await goal_created(ctx, uid, du)
        return await ctx.bot.send_message(chat, "Notiert ✅")
    if act == "zstp":
        await nokb()
        z = ud.get("zg") or {}
        g = await db.bgoal_active(uid)
        if not g or "si" not in z:
            return
        await db.gstage_set(g["id"], g_months(g)[z["si"]], text=z.get("hint", "")[:1500])
        z["si"] += 1
        return await stage_ask(ctx, uid, du)
    if act == "zped":
        await nokb()
        g = await db.bgoal_active(uid)
        if not g:
            return
        ud.setdefault("zg", {})["si"] = 0
        return await stage_ask(ctx, uid, du)
    if act == "zpok":
        await nokb()
        return await after_path(ctx, uid, du)
    if act == "zwd":
        await nokb()
        await db.day_set(uid, plan_wd=int(parts[2]))
        du = await db.day_user(uid)
        await ctx.bot.send_message(chat, f"Gut 🌿 {'Samstags' if parts[2] == '5' else 'Sonntags'} am Abend ziehe ich mit Ihnen Wochenbilanz und schlage vor, die nächste Woche zu planen.")
        g = await db.bgoal_active(uid)
        if g:
            return await b1_start(ctx, uid, du, g["m1"])
        return await week_plan_offer(ctx, uid, du, plan_ws())
    if act == "zwk":
        await nokb()
        return await b1_ask(ctx, uid, du, datetime.strptime(parts[2], "%Y%m").date(), 0)
    if act in ("zwkf", "zwkok"):
        await nokb()
        if act == "zwkf":
            await ctx.bot.send_message(chat, "Gut 🌿 Dann frage ich Sie am Wochenende vor jeder neuen Woche nach Ihrem Ziel für die Woche, mit einer Beschreibung der Energie der Woche.")
        if in_chain(ctx, uid):
            return await chain_next(ctx, uid)
        return await week_plan_offer(ctx, uid, du, plan_ws())
    if act == "zcont":
        await nokb()
        w = datetime.strptime(parts[2], "%Y%m%d").date()
        n = len(await db.gsteps(uid, w))
        UD(ctx, uid)["zws"] = w.isoformat()
        if n >= 5:
            return await steps_done(ctx, uid, w)
        return await step_ask(ctx, uid, w, n + 1, resumed=True)
    if act == "zwp":
        await nokb()
        return await week_plan_offer(ctx, uid, du, datetime.strptime(parts[2], "%Y%m%d").date())
    if act == "zwe":
        await nokb()
        return await week_goal_ask(ctx, uid, du, datetime.strptime(parts[2], "%Y%m%d").date())
    if act == "zpl":
        await nokb()
        ud.pop("den_st", None)
        ud["z_later"] = datetime.strptime(parts[2], "%Y%m%d").date().isoformat()
        await ctx.bot.send_message(chat, "Gut 🌿 Ich erinnere Sie morgen Abend. Oder planen Sie selbst, wann Sie möchten: „🎯 Meine Ziele“.")
        return await chain_next(ctx, uid)
    if act == "zst":
        await nokb()
        ws = datetime.strptime(parts[2], "%Y%m%d").date()
        if len(parts) > 3:
            await db.gsteps_clear(uid, ws)
        elif any(s["day"] for s in await db.gsteps(uid, ws)):
            await plan_show(ctx, uid, ws, final=True)
            return await ctx.bot.send_message(chat, "Für diese Woche gibt es schon einen Plan.", reply_markup=Kb(
                [[Btn("📅 Tag ändern", callback_data=f"den:zgch:{ws:%Y%m%d}"),
                  Btn("✍️ Neu erstellen", callback_data=f"den:zst:{ws:%Y%m%d}:new")]]))
        return await steps_start(ctx, uid, du, ws)
    ws = date.fromisoformat(ud["zws"]) if ud.get("zws") else None
    if ws is None and act in ("zms", "zcar", "zsok", "zpr", "zpo", "zph", "zpa", "zq", "zqo", "zobs", "zk"):
        await nokb()
        return await ctx.bot.send_message(chat, "Lassen Sie uns diesen Schritt neu beginnen: „🌿 Mein Tag“ → „🎯 Meine Ziele“ 🌿")
    if act == "zms":
        await nokb()
        ud.pop("den_st", None)
        return await steps_carry(ctx, uid, du, ws)
    if act == "zcar":
        await nokb()
        if parts[2] == "1":
            for i, t in enumerate(ud.pop("zcarry", []) or [], 1):
                await db.gstep_add(uid, ws, i, t[:500])
        return await step_ask(ctx, uid, ws, len(await db.gsteps(uid, ws)) + 1, carried=parts[2] == "1")
    if act == "zsok":
        await nokb()
        return await steps_done(ctx, uid, ws)
    if act == "zpr":
        await nokb()
        if parts[2] == "s":
            ud["zo"] = []
            return await ctx.bot.send_message(chat, "Tippen Sie die Schritte in der Reihenfolge ihrer Wichtigkeit an: zuerst den wichtigsten. Die Nummern erscheinen beim Antippen.\n\n" + steps_list(await db.gsteps(uid, ws)),
                                              reply_markup=order_kb(await db.gsteps(uid, ws), []))
        ud["zh"] = {}
        return await prio_help_q(ctx, uid, ws, 1)
    if act == "zpo":
        steps = await db.gsteps(uid, ws)
        order = ud.setdefault("zo", [])
        if parts[2] == "r":
            order.clear()
        elif parts[2] == "ok":
            order += [s["idx"] for s in steps if s["idx"] not in order]
            await nokb()
            return await prio_save(ctx, uid, ws, order)
        elif int(parts[2]) not in order:
            order.append(int(parts[2]))
        try:
            return await q.edit_message_reply_markup(order_kb(steps, order))
        except Exception:
            return
    if act == "zph":
        await nokb()
        qn, i = int(parts[2]), int(parts[3])
        zh = ud.setdefault("zh", {})
        if i:
            zh[qn] = i
        return await prio_help_q(ctx, uid, ws, qn + 1)
    if act == "zpf":
        await nokb()
        ud["z_prio_full"] = True
        return await steps_done(ctx, uid, ws)
    if act == "zpw":
        await nokb()
        for n, s in enumerate(await db.gsteps(uid, ws), 1):
            await db.gstep_set(uid, ws, s["idx"], prio=n, seq=None)
        return await obst_ask(ctx, uid, ws)
    if act == "zpa":
        await nokb()
        return await prio_save(ctx, uid, ws, ud.get("zo") or [s["idx"] for s in await db.gsteps(uid, ws)])
    if act == "zq":
        await nokb()
        if parts[2] == "n":
            for s in await db.gsteps(uid, ws):
                await db.gstep_set(uid, ws, s["idx"], seq=None)
            return await obst_ask(ctx, uid, ws)
        ud["zqo"] = []
        steps = await db.gsteps(uid, ws)
        return await ctx.bot.send_message(chat, "Tippen Sie die Schritte in der Reihenfolge an, in der sie sinnvoll sind.\n💡 Tipp: Fragen Sie sich bei jedem Schritt: „Was muss vorher erledigt sein?“\n\n" + steps_list(steps),
                                          reply_markup=seq_kb(steps, []))
    if act == "zqo":
        steps = await db.gsteps(uid, ws)
        order = ud.setdefault("zqo", [])
        if parts[2] == "r":
            order.clear()
        elif parts[2] == "ok":
            order += [s["idx"] for s in steps if s["idx"] not in order]
            await nokb()
            for n, i in enumerate(order, 1):
                await db.gstep_set(uid, ws, i, seq=n)
            by = {s["idx"]: s["text"] for s in steps}
            await ctx.bot.send_message(chat, "Reihenfolge notiert ✅\n" + "\n".join(f"{n}. {by[i]}" for n, i in enumerate(order, 1)))
            return await obst_ask(ctx, uid, ws)
        elif int(parts[2]) not in order:
            order.append(int(parts[2]))
        try:
            return await q.edit_message_reply_markup(seq_kb(steps, order))
        except Exception:
            return
    if act == "zobs":
        await nokb()
        ud.pop("den_st", None)
        return await kind_ask(ctx, uid, ws, first=True)
    if act == "zk":
        await nokb()
        await db.gstep_set(uid, ws, int(parts[2]), kind=parts[3])
        return await kind_ask(ctx, uid, ws)
    if act == "zgok":
        await nokb()
        ws2 = datetime.strptime(parts[2], "%Y%m%d").date()
        await db.ev(uid, "goal_week_plan", f"{ws2:%d.%m}")
        await ctx.bot.send_message(chat, "Wunderbar 🌿 Der Wochenplan steht. Sie sehen ihn jederzeit unter „🎯 Meine Ziele“.")
        return await chain_next(ctx, uid)
    if act == "zgch":
        ws2 = datetime.strptime(parts[2], "%Y%m%d").date()
        steps = [s for s in await db.gsteps(uid, ws2) if not s["done"]]
        if not steps:
            return await ctx.bot.send_message(chat, "Alle Schritte dieser Woche sind schon erledigt ✅")
        return await ctx.bot.send_message(chat, "Welchen Schritt verschieben?\n\n" + "\n".join(
            (f"<b>{wdd(s['day'])}</b> · " if s["day"] else "") + s["text"] for s in steps), parse_mode="HTML", reply_markup=Kb(
            [[Btn((f"{wdd(s['day'])} · " if s["day"] else "") + short(s["text"], 26), callback_data=f"den:zmv:{ws2:%Y%m%d}:{s['idx']}")] for s in steps]))
    if act == "zmv":
        await nokb()
        ws2, idx = datetime.strptime(parts[2], "%Y%m%d").date(), int(parts[3])
        rows = await move_kb(du, uid, ws2, idx, today() - timedelta(days=1))
        if not rows:
            return await ctx.bot.send_message(chat, "Diese Woche sind keine freien Tage für den Schritt mehr übrig. Sie können ihn in den Plan der nächsten Woche nehmen 🌿")
        return await ctx.bot.send_message(chat, "Auf welchen Tag verschieben? Neben dem Tag steht seine Energie:",
                                          reply_markup=Kb(rows + [[Btn("Nicht verschieben", callback_data="den:zrem")]]))
    if act == "zgd":
        await nokb()
        ws2, idx, d = datetime.strptime(parts[2], "%Y%m%d").date(), int(parts[3]), datetime.strptime(parts[4], "%Y%m%d").date()
        await db.gstep_set(uid, ws2, idx, day=d)
        await ctx.bot.send_message(chat, f"Verschoben auf {wdd(d)} ✅")
        if not in_chain(ctx, uid) and ws2 >= mon_of(today()):
            return await plan_show(ctx, uid, ws2, final=True)
        return
    if act == "zrem":
        return await nokb()
    if act == "zsd":
        ws2, idx = datetime.strptime(parts[2], "%Y%m%d").date(), int(parts[3])
        await db.gstep_set(uid, ws2, idx, done=parts[4] == "1")
        if parts[4] == "1":
            return await q.edit_message_text(q.message.text_html + "\n\n✅ Erledigt! Ein weiterer Schritt zum Ziel 🌟", parse_mode="HTML")
        await nokb()
        rows = await move_kb(du, uid, ws2, idx, today())
        if not rows:
            return await ctx.bot.send_message(chat, "Nicht schlimm 🌿 Diese Woche sind keine Tage mehr übrig, Sie können den Schritt in den Plan der nächsten Woche nehmen.")
        return await ctx.bot.send_message(chat, "Nicht schlimm 🌿 Den Schritt auf einen anderen Tag dieser Woche verschieben?",
                                          reply_markup=Kb(rows + [[Btn("Nicht verschieben", callback_data="den:zrem")]]))
    if act == "zwr":
        await nokb()
        wsr = date.fromisoformat(ud.get("zrw") or mon_of(today()).isoformat())
        await db.gweek_set(uid, wsr, result=parts[2])
        ud.update(den_st="z_help")
        return await ctx.bot.send_message(chat, "Was hat Ihnen diese Woche geholfen?")
    if act == "zmr":
        await nokb()
        g = await db.bgoal_active(uid)
        m = date.fromisoformat(ud.get("zrm") or m1st(today()).isoformat())
        if g:
            await db.gstage_set(g["id"], m, result=parts[2])
        ud["den_st"] = "z_mkeep"
        return await ctx.bot.send_message(chat, f"Was aus dem {MNg[m.month]} möchten Sie mitnehmen, und was lassen Sie hinter sich?")
    if act == "zmk":
        await nokb()
        g = await db.bgoal_active(uid)
        nm = add_months(date.fromisoformat(ud.get("zrm")), 1)
        return await b1_start(ctx, uid, du, nm) if g else await chain_next(ctx, uid)
    if act == "zme":
        await nokb()
        ud["den_st"] = "z_stedit"
        nm = add_months(date.fromisoformat(ud.get("zrm")), 1)
        return await ctx.bot.send_message(chat, f"Schreiben Sie die Etappe für {MNg[nm.month]} in Ihren Worten.")
    if act == "ztr":
        await nokb()
        g = await db.bgoal_active(uid)
        if g:
            await db.bgoal_set(g["id"], status=parts[2])
            await db.gstage_set(g["id"], g["m2"], result=parts[2])
            ud["zgid"] = g["id"]
        ud["den_st"] = "z_value"
        return await ctx.bot.send_message(chat, "Was war in dieser Zeit für Sie am wertvollsten?")
    if act == "zedit":
        return await ctx.bot.send_message(chat, "Was möchten Sie ändern?", reply_markup=Kb(
            [[Btn("✏️ Formulierung des Ziels", callback_data="den:zetx")], [Btn("🗓 Etappen nach Monaten", callback_data="den:zped")],
             [Btn("🏁 Ziel abschließen", callback_data="den:zclose")], [Btn("↩️ So lassen", callback_data="den:zgoals")]]))
    if act == "zetx":
        await nokb()
        ud["den_st"] = "z_edit"
        return await ctx.bot.send_message(chat, "Schreiben Sie das Ziel neu.")
    if act == "zclose":
        await nokb()
        g = await db.bgoal_active(uid)
        if g:
            await db.bgoal_set(g["id"], status="closed")
        return await ctx.bot.send_message(chat, "Das Ziel ist abgeschlossen 🌿 Es bleibt unter „📖 Mein Weg“. Ein neues können Sie jederzeit setzen.",
                                          reply_markup=Kb([[Btn("🎯 Neues Ziel setzen", callback_data="den:zset")], [MENU_BTN]]))


async def goal_text_in(ctx, uid, du, text, msg, st):
    """Ответы текстом в «🎯 Мои цели»."""
    ud = ctx.user_data
    t = text.strip()
    if st == "z_goal":
        z = ud.setdefault("zg", {})
        key = z.get("q", "text")
        z[key] = t[:1500]
        nxt = {"text": "measure", "measure": "why", "why": "have", "have": "obstacle"}.get(key)
        if key == "text":
            await msg.reply_text("Eine gute Richtung 🌿")
        if key == "measure":  # два главных вопроса заданы, остальные три по желанию
            ud.pop("den_st", None)
            return await msg.reply_text(GOAL_MORE, parse_mode="HTML",
                                        reply_markup=Kb([[Btn("➕ Fragen beantworten", callback_data="den:zqadd"),
                                                          Btn("⏭ Überspringen", callback_data="den:zqskip")]])) or True
        if nxt:
            await goal_ask(ctx, uid, nxt)
        else:
            await goal_saved(ctx, uid)
        return True
    if st == "z_stage":
        z = ud.get("zg") or {}
        g = await db.bgoal_active(uid)
        if g and "si" in z:
            await db.gstage_set(g["id"], g_months(g)[z["si"]], text=t[:1500])
            z["si"] += 1
            await stage_ask(ctx, uid, du)
        return True
    if st == "z_wk":
        m, i = ud.get("zb1")
        m = date.fromisoformat(m)
        weeks = month_weeks(m)
        g = await db.bgoal_active(uid)
        if i < len(weeks):
            await db.gweek_set(uid, weeks[i], text=t[:1500], goal_id=g["id"] if g else None)
            if i + 1 < len(weeks):
                await msg.reply_text(f"Notiert ✅ <b>{wk_range(weeks[i])}:</b> {t[:1500]}", parse_mode="HTML")
        await b1_ask(ctx, uid, du, m, i + 1)
        return True
    if st == "z_wtext":
        ws = date.fromisoformat(ud["zws"])
        g = await db.bgoal_active(uid)
        await db.gweek_set(uid, ws, text=t[:1500], goal_id=g["id"] if g else None, measure=None)
        ud.pop("den_st", None)
        await msg.reply_text("Ein gutes Ziel 🌿")
        await steps_start(ctx, uid, du, ws)
        return True
    if st == "z_wmeas":
        ws = date.fromisoformat(ud["zws"])
        await db.gweek_set(uid, ws, measure=t[:1500])
        ud.pop("den_st", None)
        await steps_carry(ctx, uid, du, ws)
        return True
    if st == "z_step":
        ws = date.fromisoformat(ud["zws"])
        have = await db.gsteps(uid, ws)
        if len(have) < 5:
            await db.gstep_add(uid, ws, max([s["idx"] for s in have], default=0) + 1, t[:500])
        await step_ask(ctx, uid, ws, int(ud.get("zi", 1)) + 1)
        return True
    if st == "z_wobst":
        ws = date.fromisoformat(ud["zws"])
        await db.gweek_set(uid, ws, obstacle=t[:1500])
        ud.pop("den_st", None)
        await msg.reply_text("Ein guter Plan für diesen Fall 💪 Ich erinnere Sie am Vorabend und am Morgen an den Schritt.")
        await kind_ask(ctx, uid, ws, first=True)
        return True
    if st == "z_help":
        await db.gweek_set(uid, date.fromisoformat(ud.get("zrw") or mon_of(today()).isoformat()), helped=t[:1500])
        ud["den_st"] = "z_hind"
        await msg.reply_text("Was hat gestört, und was machen Sie anders?")
        return True
    if st == "z_hind":
        wsr = date.fromisoformat(ud.get("zrw") or mon_of(today()).isoformat())
        await db.gweek_set(uid, wsr, hindered=t[:1500])
        ud.pop("den_st", None)
        steps = await db.gsteps(uid, wsr)
        n, done = len(steps), sum(1 for s in steps if s["done"])
        if n and done == n:
            await msg.reply_text("Danke 🌿 Alle Schritte der Woche sind erledigt, ein wunderbares Ergebnis 🌟")
        elif n:
            await msg.reply_text(f"Danke für Ihre Ehrlichkeit 🌿 {done} von {n} ist Bewegung nach vorn. Nicht erledigte Schritte können Sie in die nächste Woche mitnehmen.")
        else:
            await msg.reply_text("Danke für Ihre Ehrlichkeit 🌿")
        await chain_next(ctx, uid)
        return True
    if st == "z_mkeep":
        g = await db.bgoal_active(uid)
        m = date.fromisoformat(ud.get("zrm") or m1st(today()).isoformat())
        ud.pop("den_st", None)
        if g:
            await db.gstage_set(g["id"], m, keep=t[:1500])
        nm = add_months(m, 1)
        if not g or nm > g["m2"]:
            await msg.reply_text("Eine gute Bilanz 🌿")
            await chain_next(ctx, uid)
            return True
        st_ = {r["month"]: r["text"] for r in await db.gstages(g["id"])}
        x = month_info(du["bd"], nm)
        yr = f" Am 1. Januar beginnt Ihr persönliches Jahr {C.personal_year(du['bd'], nm.year)}." if nm.month == 1 else ""
        await msg.reply_text(f"Eine gute Bilanz 🌿\nIm {cap(MN[nm.month])} geht es für Sie um <b>{low(DD.PM[x['pm']][0])}</b>, Aufgabe des Monats „{PLAIN[x['ma']]}“, {kind(x['df'])}.{yr} Etappe im {MNg[nm.month]}: <b>{st_.get(nm) or '—'}</b>. Mit Blick auf den {MN[m.month]}: lassen wir sie so oder passen wir sie an?",
                             parse_mode="HTML", reply_markup=Kb([[Btn("✅ So lassen", callback_data="den:zmk"),
                                                                  Btn("✏️ Etappe anpassen", callback_data="den:zme")]]))
        return True
    if st == "z_stedit":
        g = await db.bgoal_active(uid)
        nm = add_months(date.fromisoformat(ud.get("zrm")), 1)
        ud.pop("den_st", None)
        if g:
            await db.gstage_set(g["id"], nm, text=t[:1500])
            await msg.reply_text("Notiert ✅")
            await b1_start(ctx, uid, du, nm)
        return True
    if st == "z_value":
        if ud.get("zgid"):
            await db.bgoal_set(ud.pop("zgid"), valued=t[:1500])
        ud.pop("den_st", None)
        nm = add_months(m1st(today()), 1)
        x = month_info(du["bd"], nm)
        await msg.reply_text(f"Danke 🌿 Ihre Antworten aus allen Wochen und Monaten finden Sie unter „📖 Mein Weg“.\n\nSetzen wir das nächste Ziel? Im {cap(MN[nm.month])} geht es für Sie um <b>{low(DD.PM[x['pm']][0])}</b>.",
                             parse_mode="HTML", reply_markup=Kb([[Btn("🎯 Neues Ziel", callback_data="den:zset:new"),
                                                                  Btn("📖 Mein Weg", callback_data="den:zpath")],
                                                                 [Btn("Später", callback_data="den:znext")]]))
        return True
    if st == "z_edit":
        g = await db.bgoal_active(uid)
        ud.pop("den_st", None)
        if g:
            await db.bgoal_set(g["id"], text=t[:1500])
        await msg.reply_text("Notiert ✅")
        await goals_home(ctx, msg.chat_id, await db.day_user(uid))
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
        return await _send(ctx, uid, f"🌿 Ihr Zugang zu „Mein Tag“ wurde bis {until:%d.%m.%Y} verlängert.")
    await _send(ctx, uid, f"🌿 „Mein Tag“ ist für Sie freigeschaltet: {low(OPT[KEY_BY_MONTHS[months]]['label'])}, bis {until:%d.%m.%Y}.")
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
