"""Собирает day_de.py и day_data_de.py из day.py и day_data.py по словарям de_day.json и de_data.json.
Запуск из папки бота: python3 i18n/build_de.py
Новые русские строки без перевода: python3 i18n/i18n.py extract day.py new.tsv i18n/de_day.json"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import i18n
SRC = os.path.dirname(HERE)
ok = True
s = open(f'{SRC}/day_data.py').read()
out, m, w = i18n.build(s, json.load(open(os.path.join(HERE, 'de_data.json'))))
open(f'{SRC}/day_data_de.py', 'w').write('# АВТОМАТИЧЕСКИ СОБРАНО из day_data.py, не редактировать вручную\n' + out)
if m or w: ok = False; print('day_data missing', m, 'warn', w)
s = open(f'{SRC}/day.py').read()
out, m, w = i18n.build(s, json.load(open(os.path.join(HERE, 'de_day.json'))), [
    ("import day_data as DD", "import day_data_de as DD"),
    ("def low(t):\n    return t[:1].lower() + t[1:]", "def low(t):\n    return t"),
    ('LANG = "ru"  #', 'LANG = "de"  #'),
    ('LANG_BTN, LANG_CB = "🇩🇪 Deutsch", "lang:de"', 'LANG_BTN, LANG_CB = "🇷🇺 Русский", "lang:ru"'),
    ('log = logging.getLogger("ritm.day")', 'log = logging.getLogger("ritm.day_de")'),
    ('BOT_LINK = "t.me/ritm_goda_bot?start=den"', 'BOT_LINK = "t.me/ritm_goda_bot?start=den_de"'),
    # даты по-немецки: «2. Dezember», «7.–13. Dezember»
    ('f"{mon.day} {MNg[mon.month]} – {sun.day} {MNg[sun.month]}"', 'f"{mon.day}. {MNg[mon.month]} – {sun.day}. {MNg[sun.month]}"'),
    ('f"{s.day}–{e.day} {MNg[s.month]}"', 'f"{s.day}.–{e.day}. {MNg[s.month]}"'),
    ('f"{s.day} {MNg[s.month]}"', 'f"{s.day}. {MNg[s.month]}"'),
    ('f"{mon.day}–{end.day} {MNg[end.month]}"', 'f"{mon.day}.–{end.day}. {MNg[end.month]}"'),
    ('f"{mon.day} {MNg[mon.month]} – {end.day} {MNg[end.month]}"', 'f"{mon.day}. {MNg[mon.month]} – {end.day}. {MNg[end.month]}"'),
    ('f"<b>{day_name(d)}, {d.day} {MNg[d.month]}</b>\\n"', 'f"<b>{day_name(d)}, {d.day}. {MNg[d.month]}</b>\\n"'),
    ('f"<b>{WDs[i]} {d.day}</b> «{PLAIN[n]}»: {low(dict(CATS)[p])}"', 'f"<b>{WDs[i]} {d.day}.</b> „{PLAIN[n]}“: {low(dict(CATS)[p])}"'),
    ('f"<b>{WDs[d.weekday()]} {d.day}</b>: "', 'f"<b>{WDs[d.weekday()]} {d.day}.</b>: "'),
    ('f"{s.day} {MNg[s.month]} – {e.day} {MNg[e.month]}"', 'f"{s.day}. {MNg[s.month]} – {e.day}. {MNg[e.month]}"'),
    # «🎯 Мои цели»: «14. Dezember», «Mo 14.», «(di 8.»
    ('return f"{d.day} {MNg[d.month]}"', 'return f"{d.day}. {MNg[d.month]}"'),
    ('return f"{WDs[d.weekday()]} {d.day}"', 'return f"{WDs[d.weekday()]} {d.day}."'),
    ('f"{DAYN[p]} ({low(WDs[d.weekday()])} {d.day}"', 'f"{DAYN[p]} ({low(WDs[d.weekday()])} {d.day}."'),
])
open(f'{SRC}/day_de.py', 'w').write('# АВТОМАТИЧЕСКИ СОБРАНО из day.py, не редактировать вручную\n' + out)
if m or w: ok = False; print('day missing', len(m)); [print('  ', x[:100]) for x in m]; print('warn', w)
print('OK' if ok else 'INCOMPLETE')
sys.exit(0 if ok else 1)
