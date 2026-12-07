# -*- coding: utf-8 -*-
"""Тексты бота на немецком: только то, что видит человек с немецким языком вне «Mein Tag».
Эфиры, гайды и консультации в немецкой версии не показываются."""

LANG_ASK = "Выберите язык 🌿\nBitte wählen Sie Ihre Sprache 🌿"
BTN_LANG_RU = "🇷🇺 Русский"
BTN_LANG_DE = "🇩🇪 Deutsch"

WELCOME = (
    "Hallo, {name}! 🌿\n\n"
    "Schön, dass Sie da sind. Ich bin die Assistentin von „Ritm Goda“ und begleite Sie mit „Mein Tag“ durch Ihren Alltag, "
    "in Ihrem eigenen Rhythmus:\n\n"
    "☀️ morgens: wie Ihr Tag gestimmt ist und wofür er sich gut eignet;\n"
    "🙏 drei Dinge, für die Sie dankbar sind;\n"
    "📝 abends: abhaken, was geklappt hat, und höchstens 3 Dinge für morgen vornehmen;\n"
    "🎯 Ihre Ziele, Notizen und Ihr ganzes Jahr auf einen Blick.\n\n"
    "Eine Woche gratis. Womit möchten Sie anfangen? 👇"
)
WELCOME_BACK = "Schön, dass Sie wieder da sind, {name}! 🌿 Was darf es sein? 👇"
BTN_DAY = "🌿 Mein Tag · eine Woche gratis"
BTN_QUESTION = "💬 Frage stellen"
ASK_DIRECT = (
    "Sie haben eine Frage? Schreiben Sie uns einfach hier, wir antworten Ihnen persönlich 💛\n\n"
    "Oder tippen Sie auf /start, um das Menü zu öffnen."
)
STOPPED = "Alles klar, ab jetzt schicke ich Ihnen keine Nachrichten mehr. Wenn Sie zurückkommen möchten, tippen Sie einfach auf /start."
DELETED = "Ihre Daten sind gelöscht. Danke, dass Sie dabei waren 🌿"
PRIVACY = (
    "Was ich speichere: Ihren Namen in Telegram, Ihre ID, über welchen Link Sie gekommen sind und Ihre Sprache. "
    "Wenn Sie „Mein Tag“ nutzen: Name, Geburtsdatum (für die Berechnung der Tagesenergie), gewählte Uhrzeit, "
    "Ihre Tagesaufgaben, Ziele, Antworten zur Wochenbilanz und Ihre Rückmeldung zur Probewoche, "
    "Ihre Dankbarkeit und Notizen, damit Sie sie wieder lesen können. "
    "Diese Daten brauche ich nur für den Bot, sie werden an niemanden weitergegeben.\n\n"
    "/stop: keine Nachrichten mehr bekommen\n"
    "/delete_me: alle Ihre Daten löschen\n"
    "{privacy_url}"
)
STATUS = "Ihre Einstellungen im Bot:\n\nSprache: Deutsch\n{state}"
STATUS_ON = "Nachrichten sind eingeschaltet ✅"
STATUS_STOPPED = "Alle Nachrichten sind ausgeschaltet (Sie haben /stop gesendet). Um wieder Nachrichten zu bekommen, tippen Sie auf /start."
LANG_SET = "Die Sprache ist jetzt Deutsch 🇩🇪"
LANG_SET_RU = "Язык бота: русский 🇷🇺"
PDF_CAPTION = ("Ihr persönlicher Plan „Balance im Rhythmus“ 💛\n\n"
               "Am besten ausdrucken (A4, beidseitig) und in einem Ordner abheften. Möge Ihr Jahr in Ihrem eigenen Rhythmus verlaufen 🌿")

# Описание бота в Telegram (видно до нажатия «Starten») и короткое описание в профиле
BOT_DESCRIPTION = (
    "🌿 „Mein Tag“: 10–15 Minuten am Tag nur für Sie.\n\n"
    "Nicht jeder Tag ist gleich. Aus Ihrem Geburtsdatum lässt sich ablesen, wie Ihre Tage gestimmt sind, "
    "und damit planen Sie leichter: Wichtiges an starken Tagen, Ruhe an ruhigen.\n\n"
    "☀️ Morgens: wie Ihr Tag gestimmt ist\n"
    "🙏 Dankbarkeit und 📝 höchstens 3 Vorhaben pro Tag\n"
    "🎯 Ziele, 📒 Notizen, Ihr Monat und Ihr Jahr auf einen Blick\n\n"
    "Eine Woche gratis. Tippen Sie auf „Starten“ 👇"
)
BOT_SHORT = "Wie ist Ihr Tag gestimmt? Tagesimpuls, Dankbarkeit und 3 Vorhaben, passend zu Ihrem Geburtsdatum. Eine Woche gratis 🌿"

# Основные имя и короткое описание (превью ссылок вне Telegram видят все): на двух языках
NAME_BOTH = "Ритм года помощница · Ritm Goda"
NAME_DE = "Ritm Goda · Mein Tag"
SHORT_BOTH = "Помощница канала «Ритм года» 🌿 Mein Tag: Energie des Tages, Affirmationen, Aufgaben. Eine Woche gratis"
