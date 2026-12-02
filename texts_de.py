# -*- coding: utf-8 -*-
"""Тексты бота на немецком: только то, что видит человек с немецким языком вне «Mein Tag».
Эфиры, гайды и консультации в немецкой версии не показываются."""

LANG_ASK = "Выберите язык 🌿\nBitte wählen Sie Ihre Sprache 🌿"
BTN_LANG_RU = "🇷🇺 Русский"
BTN_LANG_DE = "🇩🇪 Deutsch"

WELCOME = (
    "Hallo, {name}! 🌿\n\n"
    "Ich bin die Assistentin von „Ritm Goda“. „Mein Tag“ begleitet Sie jeden Tag in Ihrem eigenen Rhythmus:\n\n"
    "☀️ morgens die Energie Ihres Tages nach Ihrem Geburtsdatum und eine Affirmation;\n"
    "🙏 3 Dinge, für die Sie dankbar sind;\n"
    "📝 abends abhaken, was geklappt hat, und bis zu 3 Aufgaben für morgen planen;\n"
    "🎯 Ziele, Notizen und Ihr ganzes Jahr im Überblick.\n\n"
    "Eine Woche gratis. Wählen Sie, womit wir anfangen 👇"
)
WELCOME_BACK = "Willkommen zurück, {name}! 🌿 Wählen Sie, was Sie brauchen 👇"
BTN_DAY = "🌿 Mein Tag · eine Woche gratis"
BTN_QUESTION = "💬 Frage stellen"
ASK_DIRECT = (
    "Wenn Sie eine Frage haben, schreiben Sie uns eine Nachricht, wir antworten dort 💛\n\n"
    "Oder tippen Sie auf /start, um das Menü zu öffnen."
)
STOPPED = "Sie haben sich abgemeldet: Ich schicke Ihnen keine Nachrichten mehr. Um zurückzukommen, tippen Sie einfach auf /start."
DELETED = "Ihre Daten wurden aus dem Bot gelöscht. Danke, dass Sie dabei waren 🌿"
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
    "🌿 „Mein Tag“: Ihr täglicher Begleiter im eigenen Rhythmus.\n\n"
    "☀️ Jeden Morgen die Energie Ihres Tages nach Ihrem Geburtsdatum und eine Affirmation\n"
    "🙏 Dankbarkeit und 📝 bis zu 3 Aufgaben für den Tag\n"
    "🎯 Ziele, 📒 Notizen und Ihr Jahr, Monat und Ihre Woche im Überblick\n\n"
    "Eine Woche gratis. Tippen Sie auf „Starten“ 👇"
)
BOT_SHORT = "Energie des Tages, Affirmationen, Aufgaben und Ziele nach Ihrem Geburtsdatum. Eine Woche gratis 🌿"

# Основные имя и короткое описание (превью ссылок вне Telegram видят все): на двух языках
NAME_BOTH = "Ритм года помощница · Ritm Goda"
NAME_DE = "Ritm Goda · Mein Tag"
SHORT_BOTH = "Помощница канала «Ритм года» 🌿 Mein Tag: Energie des Tages, Affirmationen, Aufgaben. Eine Woche gratis"
