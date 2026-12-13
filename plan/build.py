# -*- coding: utf-8 -*-
"""Личный план «Баланс в ритме» / «Balance im Rhythmus» для бота: собирается автоматически
по имени, дате рождения, языку, дате начала и сроку (3, 6 или 12 месяцев).
Основа: генератор планов v6 (generator_planov). Личные тексты (коротко о годе, график, кварталы,
обязательные аффирмации) бот составляет сам по расчётам.

Запуск отдельным процессом (чтобы память освобождалась после сборки):
    python3 plan/build.py '{"name": "Nicole", "bd": "2003-04-22", "lang": "de", "start": "2026-12-02", "months": 12}' out.pdf
"""
import base64
import calendar
import datetime as dt
import html as H
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import day_calc as C  # noqa: E402

E = H.escape


def add_months(d, n):
    m = d.month - 1 + n
    y = d.year + m // 12
    m = m % 12 + 1
    return dt.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def L(n, h=7):
    return ''.join(f'<div class="ln" style="height:{h}mm"></div>' for _ in range(n))


def last_sunday(y, m):
    d = (dt.date(y, m + 1, 1) if m < 12 else dt.date(y + 1, 1, 1)) - dt.timedelta(days=1)
    while d.weekday() != 6:
        d -= dt.timedelta(days=1)
    return d


def dots(n):
    return '●' * n + '<span class="off">' + '●' * (3 - n) + '</span>'


SVG_STYLE = {
    'gr': 'stroke:#e2e2e2;stroke-width:1', 'gr z': 'stroke:#888;stroke-width:1',
    'ax': 'font-size:10px;fill:#666', 'yr': 'font-size:8px;fill:#aaa',
    'vl': 'font-size:10px;fill:#333;font-weight:600', 'now': 'fill:#e6ecfa',
    'nowl': 'font-size:10px;fill:#56416C;font-weight:600',
    'up': 'stroke:#3c9a52;stroke-width:2.6', 'dn': 'stroke:#c9563c;stroke-width:2.6', 'fl': 'stroke:#888;stroke-width:2.6',
    'pt': 'fill:#fff;stroke:#56416C;stroke-width:2', 'pt cur': 'fill:#c9563c;stroke:#c9563c;stroke-width:2',
    'bp': 'fill:#5aa86a', 'bn': 'fill:#d0705a', 'b0': 'fill:#999'}


def svg_inline(svg):
    """WeasyPrint красит SVG надёжнее через атрибут style, чем через классы из CSS."""
    import re

    def rep(m):
        tag, pre, c, post = m.group(1), m.group(2), m.group(3), m.group(4)
        st = SVG_STYLE.get(c)
        if st is None:
            return m.group(0)
        if tag == 'text' and 'text-anchor' not in pre + post:
            st += ';text-anchor:middle'
        return f'<{tag}{pre}style="{st}"{post}>'
    return re.sub(r'<(\w+)([^>]*?)class="([^"]+)"([^>]*)>', rep, svg)


def ystr(d):
    return f'{d:+d}' if d else '0'


def birthday_in(bd, y):
    try:
        return dt.date(y, bd.month, bd.day)
    except ValueError:
        return dt.date(y, 3, 1)


# ---------- короткие тексты, которых нет в справочнике ----------
PY_AFF = {
    'ru': {1: 'Я смело начинаю новое и доверяю своим решениям.', 2: 'Я строю отношения на уважении и терпении.',
           3: 'Я разрешаю себе проявляться и делиться своими знаниями.', 4: 'Я спокойно строю прочный фундамент своей жизни.',
           5: 'Я открыта переменам и новым возможностям.', 6: 'Я забочусь о близких, не забывая о себе.',
           7: 'Я слышу себя и доверяю своему внутреннему знанию.', 8: 'Я принимаю большие решения ясно и смело.',
           9: 'Я с благодарностью завершаю старое и освобождаю место новому.'},
    'de': {1: 'Ich beginne Neues mutig und vertraue meinen Entscheidungen.', 2: 'Ich baue Beziehungen auf Respekt und Geduld.',
           3: 'Ich erlaube mir, mich zu zeigen und mein Wissen zu teilen.', 4: 'Ich baue in Ruhe ein festes Fundament für mein Leben.',
           5: 'Ich bin offen für Veränderungen und neue Möglichkeiten.', 6: 'Ich sorge für meine Liebsten, ohne mich selbst zu vergessen.',
           7: 'Ich höre auf mich und vertraue meinem inneren Wissen.', 8: 'Ich treffe große Entscheidungen klar und mutig.',
           9: 'Ich schließe Altes dankbar ab und mache Platz für Neues.'},
}
EN_AFF = {
    'ru': {'up': 'Мои силы растут, и я направляю их на самое важное.',
           'dn': 'Я трачу силы с умом и отдаю другим то, что они могут сделать сами.',
           'fl': 'Я держу свой темп и берегу свой ритм.'},
    'de': {'up': 'Meine Kraft wächst, und ich lenke sie auf das Wichtigste.',
           'dn': 'Ich setze meine Kraft klug ein und gebe ab, was andere tun können.',
           'fl': 'Ich halte mein Tempo und schütze meinen Rhythmus.'},
}


def build(name, bd, lang, start, months):
    """Возвращает (список HTML-кусков для фронта, список кусков дневника, css, сводка)."""
    if lang == 'de':
        import text_de as X  # noqa
    else:
        import text_ru as X  # noqa
    A, TIP, YARC, VED, PM, PD, ME, SH, EG, SUN, MOON = X.A, X.TIP, X.YARC, X.VED, X.PM, X.PD, X.ME, X.SH, X.EG, X.SUN, X.MOON
    WD, WDs, MN, dtext = X.WD, X.WDs, X.MN, X.dtext
    ME2, PM2 = getattr(X, 'ME2', ME), getattr(X, 'PM2', None)
    de = lang == 'de'

    def T(ru, dee):
        return dee if de else ru

    def yo(n):
        if de:
            return f'{n} ' + ('Jahr' if n == 1 else 'Jahre')
        return f'{n} ' + ('год' if n % 10 == 1 and n % 100 != 11 else
                          ('года' if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else 'лет'))

    def dd(d):  # 02.12.
        return f'{d:%d.%m.}' if de else f'{d:%d.%m}'

    def jn(lst):
        lst = [x if de else x.lower() for x in lst]
        if not lst:
            return '–'
        return lst[0] if len(lst) == 1 else ', '.join(lst[:-1]) + (' und ' if de else ' и ') + lst[-1]

    end = add_months(start, months) - dt.timedelta(days=1)
    period = f'{start:%d.%m.%Y} – {end:%d.%m.%Y}'
    title = T('Баланс в ритме', 'Balance im Rhythmus')
    in_p = lambda d: start <= d <= end  # noqa: E731

    age = lambda d: C.age_on(bd, d)  # noqa: E731
    solar = lambda d: C.year_task(bd, C.last_birthday(bd, d).year)  # noqa: E731
    pyear = lambda y: C.personal_year(bd, y)  # noqa: E731
    marc = lambda y, m: C.r22(C.year_task(bd, y) + m)  # noqa: E731
    menergy = lambda y, m: C.red(pyear(y) + m)  # noqa: E731
    pday = lambda d: C.red(menergy(d.year, d.month) + d.day)  # noqa: E731
    dnum = lambda d: C.day_task(bd, d)  # noqa: E731
    aname = lambda n: YARC[n][0]  # noqa: E731
    g = lambda a: C.energy(bd, a)  # noqa: E731
    gtxt = lambda a: f'{g(a)} → {g(a + 1)}'  # noqa: E731

    def gdir(a):
        x, y = g(a), g(a + 1)
        return '↑' if y > x else ('↓' if y < x else '→')

    # дни рождения и периоды Марса, которые касаются срока
    bdays = [birthday_in(bd, y) for y in range(start.year, end.year + 2)]
    bin_p = [b for b in bdays if start < b <= end]
    mars = []
    for b in bdays:
        m0 = add_months(b, -1)
        if m0 <= end and b - dt.timedelta(days=1) >= start:
            mars.append((max(m0, start), b - dt.timedelta(days=1), m0))

    # отрезки: смена личного года (1 января) и года жизни (день рождения)
    cuts = sorted({start} | {dt.date(y, 1, 1) for y in range(start.year + 1, end.year + 1)} | set(bin_p))
    segs = [(a, (cuts[i + 1] - dt.timedelta(days=1)) if i + 1 < len(cuts) else end) for i, a in enumerate(cuts)]

    # месяцы (строки таблицы), месяц дня рождения делится
    rows = []
    d = dt.date(start.year, start.month, 1)
    while d <= end:
        a = max(d, start)
        b = min(dt.date(d.year, d.month, calendar.monthrange(d.year, d.month)[1]), end)
        parts = [(a, b)]
        for bb in bin_p:
            if a < bb <= b:
                parts = [(a, bb - dt.timedelta(days=1)), (bb, b)]
        for i, (x, y) in enumerate(parts):
            (_, _, _), (mo, su, df) = C.moon_sun(bd, x)
            sc = 3 if df >= 3 else (1 if df <= -3 else 2)
            notes = [dtext(df)]
            if su in SUN:
                notes.append(SUN[su])
            if mo in MOON:
                notes.append(MOON[mo])
            for ms0, ms1, _ in mars:
                if x <= ms0 <= y:
                    notes.append(T(f'с {ms0:%d.%m}: период Марса (месяц до дня рождения) – ревизия, без громких запусков',
                                   f'ab {ms0:%d.%m.}: Mars-Periode (Monat vor dem Geburtstag) – Bilanz, keine großen Starts'))
            lab = ''
            if len(parts) > 1:
                lab = T(f'до {y:%d.%m}', f'bis {y:%d.%m.}') if i == 0 else T(f'с {x:%d.%m}', f'ab {x:%d.%m.}')
            elif (x.day != 1 or y.day != calendar.monthrange(y.year, y.month)[1]):
                lab = f'{x.day}–{y.day}'
            rows.append(dict(y=x.year, m=x.month, a=x, b=y, lab=lab, mo=mo, su=su, df=df, sc=sc, notes=notes, age=age(x)))
        d = add_months(d, 1)
    multi_year = len({(r['m']) for r in rows}) < len({(r['y'], r['m']) for r in rows})

    def mname(y, m):
        dup = sum(1 for r in rows if r['m'] == m and r['y'] != y) > 0
        return f'{MN[m]} {y}' if dup else MN[m]

    ym = []
    for r in rows:
        if (r['y'], r['m']) not in ym:
            ym.append((r['y'], r['m']))

    def second(y, m, e):
        """Второй вариант текстов месяца: на полгода и год, когда это число месяца уже было (чередуем)."""
        if months < 6 or (y, m) not in ym:
            return False
        return sum(1 for yy, mm in ym[:ym.index((y, m))] if menergy(yy, mm) == e) % 2 == 1
    best = [mname(y, m) for y, m in ym if all(r['sc'] == 3 for r in rows if (r['y'], r['m']) == (y, m))]
    care = [mname(y, m) for y, m in ym if all(r['sc'] == 1 for r in rows if (r['y'], r['m']) == (y, m))]
    a_first, a_last = age(start), age(end)
    ages_p = list(range(a_first, a_last + 1))

    # ---------- автоматические личные тексты ----------
    py0 = pyear(start.year)
    pys = sorted({pyear(a.year) for a, _ in segs}, key=lambda v: [pyear(a.year) for a, _ in segs].index(v))
    sol0 = solar(start)

    def fs(t):
        return C_low(t.split('. ')[0].rstrip('.'))

    def C_low(t):
        return t if de else t[:1].lower() + t[1:]

    # личный год всегда календарный: 01.01. – 31.12.
    p1 = [T(f'Ваш план на период {period}. Личный год всегда идёт с 1 января по 31 декабря.',
            f'Ihr Plan für den Zeitraum {period}. Das persönliche Jahr gilt immer vom 1. Januar bis zum 31. Dezember.')]
    for y in range(start.year, end.year + 1):
        p = pyear(y)
        head = (T(f'В {y} году', f'Im Jahr {y}') if y == start.year else T(f'С 1 января {y} года', f'Ab dem 1. Januar {y}'))
        p1.append(T(f'{head} у вас <b>личный год {p}</b> · {VED[p][0].lower()}: {C_low(VED[p][1].split(". ")[0])}.',
                    f'{head} gilt Ihr <b>persönliches Jahr {p}</b> · {VED[p][0]}: {VED[p][1].split(". ")[0]}.'))
    if bin_p:
        b = bin_p[0]
        s1_, s2_ = solar(b - dt.timedelta(days=1)), solar(b)
        p1.append(T(f'До дня рождения действует <b>аркан {s1_} ({YARC[s1_][0]})</b>: {fs(YARC[s1_][1])}. '
                    f'С {b:%d.%m} начинается год <b>аркана {s2_} ({YARC[s2_][0]})</b>: {fs(YARC[s2_][1])}.',
                    f'Bis zum Geburtstag wirkt das <b>Arkanum {s1_} ({YARC[s1_][0]})</b>: {fs(YARC[s1_][1])}. '
                    f'Ab dem {b:%d.%m.} beginnt das Jahr des <b>Arkanums {s2_} ({YARC[s2_][0]})</b>: {fs(YARC[s2_][1])}.'))
    else:
        nb = [b for b in bdays if b > end][0]
        lb = C.last_birthday(bd, start)
        p1.append(T(f'Аркан года действует от дня рождения до дня рождения: весь этот период у вас <b>аркан {sol0} ({YARC[sol0][0]})</b> '
                    f'({lb:%d.%m.%Y} – {nb - dt.timedelta(days=1):%d.%m.%Y}): {fs(YARC[sol0][1])}. Следующий аркан начнётся в день рождения {nb:%d.%m.%Y}, уже после этого плана.',
                    f'Das Jahresarkanum gilt von Geburtstag zu Geburtstag: im ganzen Zeitraum wirkt Ihr <b>Arkanum {sol0} ({YARC[sol0][0]})</b> '
                    f'({lb:%d.%m.%Y} – {nb - dt.timedelta(days=1):%d.%m.%Y}): {fs(YARC[sol0][1])}. Das nächste Arkanum beginnt an Ihrem Geburtstag am {nb:%d.%m.%Y}, nach dem Ende dieses Plans.'))
    msy = [(a, C.moon_sun(bd, a)[0][2]) for a in [start] + bin_p]
    if len(msy) == 1:
        p2 = T(f'Луна и Солнце в этом году жизни: <b>{ystr(msy[0][1])}</b> ({C_low(dtext(msy[0][1]))}).',
               f'Mond und Sonne in diesem Lebensjahr: <b>{ystr(msy[0][1])}</b> ({dtext(msy[0][1])}).')
    else:
        p2 = T(f'Луна и Солнце: до дня рождения <b>{ystr(msy[0][1])}</b> ({C_low(dtext(msy[0][1]))}), после него <b>{ystr(msy[1][1])}</b> ({C_low(dtext(msy[1][1]))}).',
               f'Mond und Sonne: bis zum Geburtstag <b>{ystr(msy[0][1])}</b> ({dtext(msy[0][1])}), danach <b>{ystr(msy[1][1])}</b> ({dtext(msy[1][1])}).')
    p2 += ' ' + T(f'Самые сильные месяцы: {jn(best)}.' if best else 'Явно сильных месяцев немного: опирайтесь на ровные месяцы и действуйте шаг за шагом.',
                  f'Ihre stärksten Monate: {jn(best)}.' if best else 'Ausgesprochen starke Monate gibt es wenige: Nutzen Sie die ausgeglichenen Monate und gehen Sie Schritt für Schritt.')
    if care:
        p2 += ' ' + T(f'Беречь силы: {jn(care)}.', f'Kräfte schonen: {jn(care)}.')
    dirs = [gdir(a) for a in ages_p]
    en_parts = []
    for i, a in enumerate(ages_p):
        when = '' if len(ages_p) == 1 else (T('до дня рождения', 'bis zum Geburtstag') if i == 0 else T('после дня рождения', 'nach dem Geburtstag'))
        word = {'↑': T('растёт', 'steigt'), '↓': T('снижается', 'sinkt'), '→': T('ровная', 'bleibt gleich')}[gdir(a)]
        en_parts.append(T(f'{when} энергия {word}: {g(a)} → {g(a + 1)} ({C_low(EG[g(a)][0])})',
                          f'{when} {word} die Energie: {g(a)} → {g(a + 1)} ({EG[g(a)][0]})').strip())
    tail = (T('Всё большое лучше запускать, пока график растёт, а в остальное время больше отдыхать и не брать лишнего.',
              'Große Vorhaben starten Sie am besten, solange die Kurve steigt; in der übrigen Zeit mehr Erholung und keine zusätzlichen Verpflichtungen.')
            if '↓' in dirs and '↑' in dirs else
            T('Это не значит меньше успеха, это значит меньше запаса сил: расставляйте приоритеты, делегируйте и высыпайтесь.',
              'Das bedeutet nicht weniger Erfolg, sondern weniger Reserven: Prioritäten setzen, delegieren und ausreichend schlafen.')
            if '↓' in dirs else
            T('Хорошее время, чтобы брать новые задачи и расширяться.', 'Eine gute Zeit für neue Aufgaben und um sich zu erweitern.'))
    en_s = '; '.join(en_parts) + '. ' + tail
    p3 = T('<b>График энергии.</b> ', '<b>Energiekurve.</b> ') + en_s[:1].upper() + en_s[1:]
    summary = ' '.join(p1) + '<br><br>' + p2 + '<br><br>' + p3

    code = C.energy_code(bd)
    seq = [int(c) for c in code]
    top = max(seq)
    nxt = [a for a in range(a_first, a_first + 3 * len(code)) if g(a) == top][:2]
    gnote = T(f'Ваш код энергии: {" → ".join(code)}, цикл повторяется каждые {len(code)} {yo(len(code)).split()[1]}. '
              f'Самая сильная ступень {top}: ' + ', '.join(f'в {a} ({bd.year + a})' for a in nxt) + '. ',
              f'Ihr Energiecode: {" → ".join(code)}, der Zyklus wiederholt sich alle {len(code)} Jahre. '
              f'Die stärkste Stufe {top}: ' + ', '.join(f'mit {a} ({bd.year + a})' for a in nxt) + '. ')
    if 0 in seq:
        gnote += T('Годы с 0 — время перемен и внутренней работы, а не неудач.',
                   'Jahre mit 0 sind eine Zeit der Wandlung und der inneren Arbeit, kein Misserfolg.')

    # кварталы (по 3 месяца от начала срока)
    Q = []
    for qi in range(max(1, months // 3)):
        qa, qb = add_months(start, 3 * qi), add_months(start, 3 * qi + 3) - dt.timedelta(days=1)
        qb = min(qb, end)
        qr = [r for r in rows if qa <= r['a'] <= qb]
        scs = [r['sc'] for r in qr]
        if scs.count(3) >= 2 and 1 not in scs:
            ttl = T('Время действовать', 'Zeit zu handeln')
        elif scs.count(1) >= 2 and 3 not in scs:
            ttl = T('Беречь силы', 'Kräfte schonen')
        elif 3 in scs and 1 in scs:
            ttl = T('Действие и отдых по очереди', 'Handeln und Erholung im Wechsel')
        elif 3 in scs:
            ttl = T('Спокойный старт и сильные месяцы', 'Ruhiger Rhythmus und starke Monate')
        elif 1 in scs:
            ttl = T('Ровно и бережно', 'Gleichmäßig und behutsam')
        else:
            ttl = T('Ровный ритм', 'Gleichmäßiger Rhythmus')
        parts = []
        for r in qr:
            nm = mname(r['y'], r['m']) + (f' ({r["lab"]})' if r['lab'] and not r['lab'][0].isdigit() else '')
            parts.append(f'{nm} ({ystr(r["df"])}): {C_low(dtext(r["df"]))}')
        txt = '. '.join(parts) + '.'
        for b in bin_p:
            if qa <= b <= qb:
                s2_ = solar(b)
                txt += ' ' + T(f'С {b:%d.%m} начинается ваш новый год жизни: аркан {s2_} ({YARC[s2_][0]}).',
                               f'Ab dem {b:%d.%m.} beginnt Ihr neues Lebensjahr: Arkanum {s2_} ({YARC[s2_][0]}).')
        for ms0, ms1, _ in mars:
            if qa <= ms0 <= qb:
                txt += ' ' + T(f'С {ms0:%d.%m} период Марса: время для итогов, без громких запусков.',
                               f'Ab dem {ms0:%d.%m.} Mars-Periode: Zeit für Bilanz, keine großen Starts.')
        Q.append((f'{qa:%d.%m.%Y} – {qb:%d.%m.%Y}', ttl, txt))

    # обязательные аффирмации
    core = [(PY_AFF[lang][py0], T(f'личный год {py0}: {VED[py0][0].lower()}', f'persönliches Jahr {py0}: {VED[py0][0]}'))]
    if len(pys) > 1:
        core.append((PY_AFF[lang][pys[1]], T(f'личный год {pys[1]} с 1 января', f'persönliches Jahr {pys[1]} ab dem 1. Januar')))
    if bin_p:
        b = bin_p[0]
        s1_, s2_ = solar(b - dt.timedelta(days=1)), solar(b)
        core.append((A[s1_][0], T(f'аркан {s1_} ({YARC[s1_][0]}) до дня рождения', f'Arkanum {s1_} ({YARC[s1_][0]}) bis zum Geburtstag')))
        core.append((A[s2_][1], T(f'аркан {s2_} ({YARC[s2_][0]}) с {b:%d.%m}', f'Arkanum {s2_} ({YARC[s2_][0]}) ab dem {b:%d.%m.}')))
    else:
        core.append((A[sol0][0], T(f'аркан {sol0} ({YARC[sol0][0]})', f'Arkanum {sol0} ({YARC[sol0][0]})')))
        core.append((A[sol0][1], T(f'аркан {sol0}: тема периода', f'Arkanum {sol0}: Thema des Zeitraums')))
    k = 'dn' if '↓' in dirs else ('up' if '↑' in dirs else 'fl')
    core.append((EN_AFF[lang][k], T('график энергии: ', 'Energiekurve: ') + ', '.join(gtxt(a) for a in ages_p)))
    if best:
        core.append((T('Я использую свои сильные месяцы в полную силу.', 'Ich nutze meine starken Monate mit voller Kraft.'), jn(best)))
    core.append((T('Отдых и забота о себе делают меня сильнее.', 'Ruhe und Erholung machen mich stärker.'),
                 (jn(care) if care else T('месяцы с ●', 'Monate mit ●')) + (T(' и период Марса', ' und die Mars-Periode') if mars else '')))
    core.append((T('Я благодарю себя за каждый шаг на своём пути.', 'Ich danke mir für jeden Schritt auf meinem Weg.'),
                 T('благодарность каждый день', 'Dankbarkeit jeden Tag')))
    core = core[:7]

    # ---------- страницы ----------
    lp = os.path.join(HERE, 'logo.jpg')
    LOGO = f'<img class="logo" src="data:image/jpeg;base64,{base64.b64encode(open(lp, "rb").read()).decode()}">'
    nweeks = ((end - (start - dt.timedelta(days=start.weekday()))).days // 7) + 1
    cover = f'''<div class="page cov"><div class="covin">{LOGO}<div class="brand">{T("Ритм года", "Ritm Goda")}</div><div class="eb">{T("Личный спутник", "Ihr persönlicher Begleiter")}</div>
<h1 class="ct">{title}</h1><div class="cvn">{E(name)}</div><div class="cd">{T("дата рождения", "Geburtsdatum")} {bd:%d.%m.%Y}</div><div class="cd">{period}</div>
<div class="toc"><b>{T("Содержание", "Inhalt")}</b>
<p><span>1</span> {T("Ваш период: энергия, график энергии, Луна и Солнце, все месяцы", "Ihr Zeitraum: Energie, Energiekurve, Mond und Sonne, alle Monate")}</p>
<p><span>2</span> {T("Аффирмации: обязательные аффирмации, правила, благодарность, чек-лист, каждый день, трекер", "Affirmationen: Ihre persönlichen Affirmationen, Regeln, Dankbarkeit, Checkliste, jeder Tag, Tracker")}</p>
<p><span>3</span> {T(f"Дневник: кварталы, месяцы и {nweeks} недель для заполнения", f"Tagebuch: Quartale, Monate und {nweeks} Wochen zum Ausfüllen")}</p></div>
<div class="covnote">ritmgoda.de<br><br>{T("Для печати (A4, с двух сторон) и папки. Слева место для дырокола.", "Zum Ausdrucken (A4, beidseitig) und für einen Ordner. Links Platz zum Lochen.")}</div></div></div>'''

    def ptab():
        trs = ''
        for a, b in segs:
            s_ = solar(a)
            lb = C.last_birthday(bd, a)
            nb = birthday_in(bd, lb.year + 1) - dt.timedelta(days=1)
            trs += (f'<tr><td><b>{a:%d.%m.%Y} – {b:%d.%m.%Y}</b></td>'
                    f'<td>{s_} · {YARC[s_][0]}<br><span class="mut">{lb:%d.%m.%Y} – {nb:%d.%m.%Y}</span></td>'
                    f'<td>{pyear(a.year)}<br><span class="mut">01.01. – 31.12.{a.year}</span></td>'
                    f'<td>{ystr(C.moon_sun(bd, a)[0][2])}</td><td>{gdir(age(a))} {gtxt(age(a))}</td></tr>')
        return (f'<table class="tb"><tr><th>{T("Период", "Zeitraum")}</th><th>{T("Аркан года (соляр)", "Jahresarkanum (Solar)")}</th>'
                f'<th>{T("Личный год", "Persönliches Jahr")}</th><th>{T("Луна/Солнце", "Mond/Sonne")}</th><th>{T("График энергии", "Energiekurve")}</th></tr>{trs}</table>')

    mars_note = ''.join(T(f'<p class="note">Период Марса {m0:%d.%m} – {m1:%d.%m.%Y}: месяц до дня рождения — «проверка» года. Хорош для ревизии и отдыха, не для крупных запусков.</p>',
                          f'<p class="note">Mars-Periode {m0:%d.%m.} – {m1:%d.%m.%Y}: der Monat vor dem Geburtstag, die „Prüfung“ des Jahres. Gut für Bilanz und Erholung, nicht für große Starts.</p>')
                        for m0, m1, _ in mars)
    sols = []
    for a, b in segs:
        if solar(a) not in [x[0] for x in sols]:
            sols.append((solar(a), a, b))
    for i in range(len(sols) - 1):
        sols[i] = (sols[i][0], sols[i][1], sols[i + 1][1] - dt.timedelta(days=1))
    if sols:
        sols[-1] = (sols[-1][0], sols[-1][1], end)
    s1 = f'''<section class="fl"><div class="mh"><span class="eb">{T("Часть 1 · Ваш период", "Teil 1 · Ihr Zeitraum")}</span><h1>{T("Ваш период коротко", "Ihr Zeitraum auf einen Blick")}</h1></div>
<div class="box lead">{summary}</div>
<p class="note">{T("Что означают эти понятия? Арканы и личный год подробно описаны в разделе «Энергия вашего периода». Сразу после него коротко обо всех четырёх методах.", "Was bedeuten diese Begriffe? Die Arkana und das persönliche Jahr werden im Abschnitt „Die Energie Ihres Zeitraums“ ausführlich erklärt. Danach folgen alle vier Methoden im Überblick.")}</p>
<h2>{T("Периоды", "Die Abschnitte Ihres Zeitraums")}</h2>{ptab()}
<p class="note">{T("Новая строка начинается, когда меняется личный год (1 января) или аркан года и год жизни (в день рождения). Под каждым значением указано, с какого и по какое число оно действует целиком.", "Eine neue Zeile beginnt, wenn sich das persönliche Jahr (am 1. Januar) oder das Jahresarkanum und das Lebensjahr (am Geburtstag) ändern. Unter jedem Wert steht, von wann bis wann er insgesamt gilt.")}</p>
{mars_note}
<div class="two"><div class="box good"><b>{T("Ваши самые сильные месяцы", "Ihre stärksten Monate")}</b><br>{jn(best)}</div><div class="box care"><b>{T("Месяцы беречь силы", "Monate, um Kräfte zu schonen")}</b><br>{jn(care)}</div></div>
</section>'''

    def yblock(n, when):
        t, a, b = YARC[n]
        return (f'<div class="box"><b class="rt">{T("Аркан", "Arkanum")} {n} · {t}</b> <span class="mut">{when}</span><p>{a}</p>'
                f'<p><b>{T("На что обратить внимание:", "Worauf Sie achten sollten:")}</b> {b}</p><p class="aff">{T("«", "„")}{E(A[n][0])}{T("»", "“")}</p></div>')
    yb = ''.join(yblock(n, f'{a:%d.%m.%Y} – {b:%d.%m.%Y}') for n, a, b in sols)
    pyb = ''
    for p in pys:
        vt, va, vb = VED[p]
        yy = [a.year for a, _ in segs if pyear(a.year) == p][0]
        frm = T('с 1 января', 'ab 1. Januar') if dt.date(yy, 1, 1) >= start else T(f'в {yy} году', f'im Jahr {yy}')
        pyb += (f'<h2>{T("Личный год", "Persönliches Jahr")} {p} · {vt} ({frm})</h2>'
                f'<p class="mut">{bd:%d.%m}.{yy} → {T("сумма всех цифр", "Quersumme aller Ziffern")} → {p}</p>'
                f'<div class="box"><p>{va}</p><p><b>{T("На что обратить внимание:", "Worauf Sie achten sollten:")}</b> {vb}</p></div>')
    s2 = f'''<section class="fl"><div class="mh"><span class="eb">{T("Ваш период", "Ihr Zeitraum")}</span><h1>{T("Энергия вашего периода", "Die Energie Ihres Zeitraums")}</h1></div>
<h2>{T("Аркан года (соляр, с дня рождения)", "Jahresarkanum (Solar, ab dem Geburtstag)")}</h2>
<p>{T("Аркан года действует от дня рождения до дня рождения. С 1 января энергия нового аркана уже немного ощущается, в основном своими плюсами. Но до дня рождения год ещё определяет прежний аркан.", "Das Jahresarkanum gilt von Geburtstag zu Geburtstag. Ab dem 1. Januar ist die Energie des neuen Arkanums schon leicht spürbar, vor allem mit ihren positiven Seiten. Bis zum Geburtstag bestimmt aber noch das bisherige Arkanum Ihr Jahr.")}</p>
{yb}{pyb}
<p>{T("<b>Личный месяц</b> = личный год + номер месяца, <b>личный день</b> = личный месяц + число. <b>Аркан месяца</b> = аркан года + номер месяца, <b>аркан дня</b> = аркан месяца + число. Всё это уже стоит на страницах месяцев и дней в дневнике.", "<b>Persönlicher Monat</b> = persönliches Jahr + Monat, <b>persönlicher Tag</b> = persönlicher Monat + Tag. <b>Monatsarkanum</b> = persönliches Arkanum des Kalenderjahres + Monat, <b>Tagesarkanum</b> = Monatsarkanum + Tag. All das steht bereits auf den Monats- und Tagesseiten im Tagebuch.")}</p>
</section>'''
    s2m = T('''<section class="fl"><div class="mh"><span class="eb">Ваш период</span><h1>Четыре метода: что показывает каждый</h1></div>
<table class="tb"><tr><th>Метод</th><th>С какой даты</th><th>Что показывает</th></tr>
<tr><td><b>1. Личный год, месяц, день (1–9)</b><br><span class="mut">год: день + месяц рождения + текущий год; месяц: личный год + месяц; день: личный месяц + число</span></td><td>год с 1 января, месяц с 1-го числа, каждый день</td><td>Этап девятилетнего цикла и характер месяца и дня: когда начинать, договариваться, решать, отдыхать</td></tr>
<tr><td><b>2. Аркан года, месяца, дня (1–22)</b><br><span class="mut">год: день + месяц рождения + год; месяц: аркан года + месяц; день: аркан месяца + число</span></td><td>аркан года по соляру, с дня рождения; месяц и день по календарю</td><td>Тему года: о чём он и где будут проверки; тему месяца и события дня</td></tr>
<tr><td><b>3. Луна и Солнце</b></td><td>год по возрасту, месяцы по формуле</td><td>Плюс или минус времени: действовать или беречься</td></tr>
<tr><td><b>4. График энергии</b></td><td>год, с дня рождения</td><td>Сколько у вас сил и растут они или убывают</td></tr></table>
<p><b>Если коротко:</b> аркан говорит, <b>о чём</b> период. Личный год показывает <b>этап</b>. Луна и Солнце — <b>плюс или минус</b>, график — <b>силы</b>. Когда всё в плюсе — время для рывков. Когда два-три метода в минусе — время для внутренней работы и заботы о себе.</p></section>''',
            '''<section class="fl"><div class="mh"><span class="eb">Ihr Zeitraum</span><h1>Vier Methoden: was jede zeigt</h1></div>
<table class="tb"><tr><th>Methode</th><th>Ab wann</th><th>Was sie zeigt</th></tr>
<tr><td><b>1. Persönliches Jahr, Monat, Tag (1–9)</b><br><span class="mut">Jahr: Tag + Monat der Geburt + aktuelles Jahr; Monat: persönliches Jahr + Monat; Tag: persönlicher Monat + Datum</span></td><td>Jahr ab 1. Januar, Monat ab dem 1., jeder Tag</td><td>Die Etappe im neunjährigen Zyklus und der Charakter von Monat und Tag: wann beginnen, verhandeln, entscheiden, ausruhen</td></tr>
<tr><td><b>2. Arkanum des Jahres, Monats, Tages (1–22)</b><br><span class="mut">Jahr: Tag + Monat der Geburt + Jahr; Monat: Jahresarkanum + Monat; Tag: Monatsarkanum + Datum</span></td><td>Jahresarkanum nach Solar, ab dem Geburtstag; Monat und Tag nach Kalender</td><td>Das Thema des Jahres: worum es geht und wo es Prüfungen gibt; das Thema des Monats und die Ereignisse des Tages</td></tr>
<tr><td><b>3. Mond und Sonne</b></td><td>Jahr nach Alter, Monate nach Formel</td><td>Plus oder Minus der Zeit: handeln oder auf sich achten</td></tr>
<tr><td><b>4. Energiekurve</b></td><td>Jahr, ab dem Geburtstag</td><td>Wie viel Kraft Sie haben und ob sie wächst oder abnimmt</td></tr></table>
<p><b>Zusammengefasst:</b> Das Arkanum sagt, <b>worum</b> es im Zeitraum geht. Das persönliche Jahr zeigt die <b>Etappe</b>. Mond und Sonne zeigen <b>Plus oder Minus</b>, die Kurve Ihre <b>Kraft</b>. Wenn alles im Plus ist, ist Zeit für große Schritte. Wenn zwei oder drei Methoden im Minus sind, ist Zeit für innere Arbeit und Selbstfürsorge.</p></section>''')

    # график энергии
    a0 = a_first
    ages = list(range(max(17, a0 - 12), a0 + 9))
    vals = [g(x) for x in ages]
    cw, ch = 660, 250
    l_, rt, t_, bt = 30, 12, 14, 46
    Xc = lambda i: l_ + i * (cw - l_ - rt) / (len(ages) - 1)  # noqa: E731
    Yc = lambda v: t_ + (9 - v) * (ch - t_ - bt) / 9  # noqa: E731
    s = [f'<svg viewBox="0 0 {cw} {ch}" class="eg">']
    for v in range(0, 10, 3):
        s.append(f'<line x1="{l_}" x2="{cw - rt}" y1="{Yc(v):.1f}" y2="{Yc(v):.1f}" class="gr"/><text x="{l_ - 7}" y="{Yc(v) + 4:.1f}" class="ax" text-anchor="end">{v}</text>')
    i0 = ages.index(a0)
    i1 = min(i0 + len(ages_p), len(ages) - 1)
    s.append(f'<rect x="{Xc(i0):.1f}" y="{t_ - 6}" width="{Xc(i1) - Xc(i0):.1f}" height="{ch - t_ - bt + 12}" class="now"/>')
    for i in range(len(ages) - 1):
        c = 'up' if vals[i + 1] > vals[i] else ('dn' if vals[i + 1] < vals[i] else 'fl')
        s.append(f'<line x1="{Xc(i):.1f}" y1="{Yc(vals[i]):.1f}" x2="{Xc(i + 1):.1f}" y2="{Yc(vals[i + 1]):.1f}" class="{c}"/>')
    for i, (a, v) in enumerate(zip(ages, vals)):
        s.append(f'<circle cx="{Xc(i):.1f}" cy="{Yc(v):.1f}" r="4.5" class="pt{" cur" if a in ages_p else ""}"/><text x="{Xc(i):.1f}" y="{Yc(v) - 8:.1f}" class="vl">{v}</text>')
        s.append(f'<text x="{Xc(i):.1f}" y="{ch - bt + 15}" class="ax">{a}</text><text x="{Xc(i):.1f}" y="{ch - bt + 28}" class="yr">{bd.year + a}</text>')
    s.append(f'<text x="{(Xc(i0) + Xc(i1)) / 2:.1f}" y="{t_ + 2}" class="nowl">{start.year}{"–" + str(end.year) if end.year != start.year else ""}</text></svg>')
    used = sorted(set(seq))
    egt = ''.join(f'<tr><td class="big">{x}</td><td><b>{EG[x][0]}</b><br>{EG[x][1]}</td><td>{EG[x][2]}</td></tr>' for x in used)
    past = {}
    for a in range(17, a0):
        past.setdefault(g(a), []).append(f'{a}')
    pastt = ''.join(f'<tr><td class="big">{x}</td><td>{", ".join(past[x])}</td></tr>' for x in sorted(past, reverse=True))
    yrs = ' · '.join(f'{yo(a)} ({T("с", "ab")} {birthday_in(bd, bd.year + a):%d.%m.%Y}) {gdir(a)} {gtxt(a)}' for a in ages_p)
    s3 = f'''<section class="fl"><div class="mh"><span class="eb">{T("Ваш период", "Ihr Zeitraum")}</span><h1>{T("Ваш график энергии", "Ihre Energiekurve")}</h1></div>
<p><b>{T("Ваш код энергии:", "Ihr Energiecode:")}</b> {f"{bd.day:02d}{bd.month:02d}".lstrip("0")} × {bd.year} = <b>{code}</b>. {T("Каждая цифра — один год жизни, начиная с 17 лет. Цикл повторяется. Год жизни идёт от дня рождения до дня рождения.", "Jede Ziffer steht für ein Lebensjahr, ab dem 17. Lebensjahr. Der Zyklus wiederholt sich. Ein Lebensjahr reicht von Geburtstag zu Geburtstag.")}</p>
{svg_inline("".join(s))}
<p class="mut">{T("Под каждым возрастом — год, в котором он начинается. Голубым отмечен ваш период.", "Unter jedem Alter steht das Jahr, in dem es beginnt. Blau markiert ist Ihr Zeitraum.")}</p>
<div class="box"><b>{T("Как читать: точка и линия.", "So lesen Sie die Kurve: Punkt und Linie.")}</b> {T("Точка — энергия, с которой начинается год жизни. Линия до следующей точки — как энергия меняется в течение этого года. Если линия растёт, подъём чувствуется весь год. Если падает, даже на фоне хороших событий может быть усталость.", "Der Punkt ist die Energie, mit der ein Lebensjahr beginnt. Die Linie bis zum nächsten Punkt zeigt, wie sich die Energie im Laufe dieses Jahres verändert. Steigt die Linie, ist der Aufschwung das ganze Jahr spürbar. Fällt sie, kann selbst bei guten Ereignissen Müdigkeit da sein.")}</div>
<div class="box"><b>{T("Ваш период:", "Ihr Zeitraum:")}</b> {yrs}<br><br>{gnote}</div>
<h2>{T("Что значат ваши цифры", "Was Ihre Zahlen bedeuten")}</h2>
<table class="tb"><tr><th></th><th>{T("Что это значит", "Bedeutung")}</th><th>{T("Как беречь энергию", "So schonen Sie Ihre Energie")}</th></tr>{egt}</table>
<div class="keep"><h2>{T("Сверьте график со своим прошлым", "Vergleichen Sie die Kurve mit Ihrer Vergangenheit")}</h2>
<p>{T("Если прошлые пики и спады совпадают с событиями вашей жизни, графику можно доверять и при планировании. Возраст 40 — это год от 40-летия до 41-летия.", "Wenn frühere Hochs und Tiefs zu Ereignissen in Ihrem Leben passen, können Sie der Kurve auch bei der Planung vertrauen. Alter 30 bedeutet das Jahr vom 30. bis zum 31. Geburtstag.")}</p>
<table class="tb nar"><tr><th>{T("Энергия", "Energie")}</th><th>{T("Ваш возраст", "Ihr Alter")}</th></tr>{pastt}</table></div></section>'''

    # Луна и Солнце
    def yr_ms(a, when):
        mo, su, df = C.moon_sun(bd, birthday_in(bd, bd.year + a))[0]
        n = [dtext(df)]
        if su in SUN:
            n.append(SUN[su])
        if mo in MOON:
            n.append(MOON[mo])
        return f'<tr><td><b>{yo(a)}</b><br><span class="mut">{when}</span></td><td>{mo}</td><td>{su}</td><td class="big">{ystr(df)}</td><td>{"<br>".join(n)}</td></tr>'
    yms = ''.join(yr_ms(a, f'{T("с", "ab")} {birthday_in(bd, bd.year + a):%d.%m.%Y}') for a in ages_p)
    bw, bh = 660, 200
    lb, tb, bb = 30, 14, 34
    vals2 = [r['df'] for r in rows]
    mx = max(12, max(abs(v) for v in vals2))
    BX = lambda i: lb + i * (bw - lb - 8) / len(rows)  # noqa: E731
    BY = lambda v: tb + (mx - v) * (bh - tb - bb) / (2 * mx)  # noqa: E731
    b_ = [f'<svg viewBox="0 0 {bw} {bh}" class="eg">']
    for v in range(-12, 13, 4):
        if abs(v) <= mx:
            b_.append(f'<line x1="{lb}" x2="{bw - 8}" y1="{BY(v):.1f}" y2="{BY(v):.1f}" class="gr{" z" if v == 0 else ""}"/><text x="{lb - 5}" y="{BY(v) + 4:.1f}" class="ax" text-anchor="end">{v:+d}</text>')
    wdt = (bw - lb - 8) / len(rows)
    for i, r in enumerate(rows):
        y0, y1 = BY(0), BY(r['df'])
        tp = min(y0, y1)
        hh = max(abs(y1 - y0), 1.5)
        b_.append(f'<rect x="{BX(i) + 3:.1f}" y="{tp:.1f}" width="{wdt - 6:.1f}" height="{hh:.1f}" class="{"bp" if r["df"] > 0 else ("bn" if r["df"] < 0 else "b0")}"/>')
        b_.append(f'<text x="{BX(i) + wdt / 2:.1f}" y="{(tp - 4) if r["df"] >= 0 else (tp + hh + 11):.1f}" class="vl">{ystr(r["df"])}</text>')
        lab = MN[r['m']][:3] + ('↓' if r['lab'].startswith(('до', 'bis')) else ('↑' if r['lab'].startswith(('с ', 'ab')) else ''))
        b_.append(f'<text x="{BX(i) + wdt / 2:.1f}" y="{bh - bb + 18}" class="ax">{lab}</text>')
    b_.append('</svg>')
    s4 = f'''<section class="fl"><div class="mh"><span class="eb">{T("Ваш период", "Ihr Zeitraum")}</span><h1>{T("Луна и Солнце", "Mond und Sonne")}</h1></div>
<p>{T("Метод сравнивает две силы: <b>Луну</b> (чувства, внутренние переживания, проверки) и <b>Солнце</b> (действия, успех, внешние события). Если Солнце больше — время в <b>плюсе</b>: действовать, начинать, проявляться. Если больше Луна — в <b>минусе</b>: беречься, внутренняя работа, без рискованных решений. Год считается по возрасту, месяцы — по отдельной формуле.", "Die Methode vergleicht zwei Kräfte: den <b>Mond</b> (Gefühle, inneres Erleben, Prüfungen) und die <b>Sonne</b> (Handeln, Erfolg, äußere Ereignisse). Ist die Sonne größer, ist die Zeit im <b>Plus</b>: handeln, beginnen, sich zeigen. Ist der Mond größer, ist sie im <b>Minus</b>: auf sich achten, innere Arbeit, keine riskanten Entscheidungen. Das Jahr wird nach dem Alter berechnet, die Monate nach einer eigenen Formel.")}</p>
<p class="mut">{T("Код жизни", "Lebenscode")}: {bd.day} × {bd.month} × {bd.year} = {str(bd.day * bd.month * bd.year).ljust(6, "0")}. {T("Код ÷ возраст → из первых цифр получаются Луна и Солнце.", "Code ÷ Alter → aus den ersten Ziffern ergeben sich Mond und Sonne.")}</p>
<table class="tb"><tr><th>{T("Год", "Jahr")}</th><th>{T("Луна", "Mond")}</th><th>{T("Солнце", "Sonne")}</th><th>{T("Разница", "Differenz")}</th><th>{T("Значение", "Bedeutung")}</th></tr>{yms}</table>
<h2>{T("Месяцы на одной картинке", "Die Monate auf einen Blick")}</h2>{svg_inline("".join(b_))}
<p class="mut">{T("Зелёный столбик — месяц в плюсе (Солнце больше). Красный — месяц беречься. Месяц дня рождения разделён (↓ до, ↑ после).", "Grüner Balken: Monat im Plus (Sonne größer). Roter Balken: Monat, um auf sich zu achten. Der Geburtstagsmonat ist geteilt (↓ davor, ↑ danach).")}</p>
<p class="mut">{T("Самые жёсткие формулировки смягчены: это зоны внимания, а не приговор.", "Die härtesten Formulierungen sind abgemildert: Es sind Bereiche, die Aufmerksamkeit brauchen, kein Urteil.")}</p></section>'''

    trs = ''
    for r in rows:
        e = menergy(r['y'], r['m'])
        ma = marc(r['y'], r['m'])
        gt = f"{gdir(r['age'])} {gtxt(r['age'])}"
        nts = '<br>'.join(E(x) if not x.startswith(('Луна', 'Солнце', 'Mond', 'Sonne')) else '<i>' + E(x) + '</i>' for x in r['notes'])
        lab = ('<br><span class=mut>' + r['lab'] + '</span>') if r['lab'] else ''
        trs += (f'<tr><td><b>{mname(r["y"], r["m"])}</b><br><span class=mut>{T("аркан", "Arkanum")} {ma}</span>{lab}</td>'
                f'<td>{e}<br><span class="mut">{SH[e]}</span></td><td>{r["mo"]} · {r["su"]} · <b>{ystr(r["df"])}</b></td>'
                f'<td>{gt}</td><td class="dots">{dots(r["sc"])}</td><td>{nts}</td></tr>')
    s5 = f'''<section class="fl"><div class="mh"><span class="eb">{T("Ваш период", "Ihr Zeitraum")}</span><h1>{T("Все месяцы", "Alle Monate")}</h1></div>
<p class="mut">{T("Энергия = личный месяц (личный год + месяц) · аркан месяца = аркан года + месяц · Л · С · Разн. = Луна, Солнце, разница · Оценка: ●●● действовать, ●● ровно, ● беречься", "Energie = persönlicher Monat (persönliches Jahr + Monat) · Monatsarkanum = Arkanum des Jahres + Monat · M · S · Diff. = Mond, Sonne, Differenz · Bewertung: ●●● handeln, ●● ausgeglichen, ● schonen")}</p>
<table class="tb cal"><tr><th>{T("Месяц", "Monat")}</th><th>{T("Энергия", "Energie")}</th><th>{T("Л · С · Разн.", "M · S · Diff.")}</th><th>{T("График", "Kurve")}</th><th>{T("Оценка", "Bewertung")}</th><th>{T("На что обратить внимание", "Worauf achten")}</th></tr>{trs}</table></section>'''

    if dirs and all(x == '↓' for x in dirs):
        rule3 = T('Особенно в этот период: график весь период идёт вниз.', 'Besonders in diesem Zeitraum: Ihre Kurve fällt die ganze Zeit.')
    elif '↓' in dirs:
        i = dirs.index('↓')
        rule3 = (T(f'Особенно до {(bin_p[0] - dt.timedelta(days=1)):%d.%m}, пока график идёт вниз.', f'Besonders bis zum {(bin_p[0] - dt.timedelta(days=1)):%d.%m.}, solange die Kurve fällt.')
                 if i == 0 and bin_p else
                 T(f'Особенно с {bin_p[0]:%d.%m}, когда график идёт вниз.', f'Besonders ab dem {bin_p[0]:%d.%m.}, wenn die Kurve fällt.') if bin_p else
                 T('Особенно сейчас, пока график идёт вниз.', 'Besonders jetzt, solange die Kurve fällt.'))
    else:
        rule3 = T('Особенно в месяцы, отмеченные ●.', 'Besonders in den Monaten mit ●.')
    qb = ''.join(f'<div class="box"><b class="rt">{i + 1}. {a}: {b2}</b><p>{c}</p></div>' for i, (a, b2, c) in enumerate(Q))
    s6 = f'''<section class="fl"><div class="mh"><span class="eb">{T("Ваш период", "Ihr Zeitraum")}</span><h1>{T("Стратегия на период", "Strategie für Ihren Zeitraum")}</h1></div>{qb}
<div class="box"><b class="rt">{T("Пять правил", "Fünf Regeln für Ihren Zeitraum")}</b>
<p>{T("1. В плюсовые месяцы действовать: переговоры, договоры, запуски, выход к людям. В минусовые — готовиться, учиться, отдыхать.", "1. In den Plus-Monaten handeln: Verhandlungen, Verträge, Starts, unter Menschen gehen. In den Minus-Monaten vorbereiten, lernen, ausruhen.")}</p>
<p>{T("2. Важные решения в месяцы с ● не принимать спонтанно: переспать с ними ночь.", "2. Wichtige Entscheidungen in Monaten mit ● nicht spontan treffen: eine Nacht darüber schlafen.")}</p>
<p>{T("3. Сон, движение и природа — ваши источники сил.", "3. Schlaf, Bewegung und Natur sind Ihre Kraftquellen.")} {rule3}</p>
<p>{T("4. Раз в месяц коротко подводить итоги на странице месяца — так виден ваш ритм.", "4. Einmal im Monat kurz Bilanz auf der Monatsseite ziehen: so wird Ihr Rhythmus sichtbar.")}</p>
<p>{T("5. Этот план — карта, а не приговор. Как пройдёт период, зависит и от вас.", "5. Dieser Plan ist eine Landkarte, kein Urteil. Wie der Zeitraum verläuft, hängt auch von Ihnen ab.")}</p></div></section>'''

    # аффирмации на каждый день
    days = {}
    cnt = {}
    d = start
    while d <= end:
        n = dnum(d)
        k2 = cnt.get(n, 0)
        cnt[n] = k2 + 1
        days[d] = dict(n=n, aff=A[n][k2 % 3])
        d += dt.timedelta(days=1)
    q1, q2 = T('«', '„'), T('»', '“')
    corehtml = ''.join(f'<div class="core"><span class="cnum">{i + 1}</span><div><div class="ctx">{E(a)}</div><div class="cs">{b2}</div></div></div>' for i, (a, b2) in enumerate(core))
    ap1 = T(f'''<div class="page"><div class="mh"><span class="eb">Часть 2 · Аффирмации · {E(name)}</span><h1>Мои обязательные аффирмации</h1><div class="meta">Каждый день: утром и вечером, вслух или письменно</div></div>{corehtml}
<div class="box"><b class="rt">Мой ежедневный ритуал (3–5 минут)</b>
<p><b>Утром</b>, сразу после пробуждения: прочитать обязательные аффирмации вслух, затем аффирмацию дня — 3 раза медленно, с ощущением.</p>
<p><b>Вечером</b>, перед сном: аффирмацию дня ещё раз вслух и 1–2 обязательные, которые сегодня особенно нужны. Отметить в трекере.</p>
<p><b>Днём</b>, когда трудно: одна аффирмация про себя, три раза глубоко вдохнуть и медленно выдохнуть.</p></div></div>''',
            f'''<div class="page"><div class="mh"><span class="eb">Teil 2 · Affirmationen · {E(name)}</span><h1>Meine persönlichen Affirmationen</h1><div class="meta">Jeden Tag: morgens und abends, laut oder schriftlich</div></div>{corehtml}
<div class="box"><b class="rt">Mein tägliches Ritual (3–5 Minuten)</b>
<p><b>Morgens</b>, gleich nach dem Aufwachen: die persönlichen Affirmationen laut lesen, dann die Affirmation des Tages dreimal langsam und mit Gefühl.</p>
<p><b>Abends</b>, vor dem Schlafen: die Affirmation des Tages noch einmal laut lesen und 1–2 persönliche, die heute besonders wichtig sind. Im Tracker abhaken.</p>
<p><b>Tagsüber</b>, wenn es schwer wird: eine Affirmation still für sich und dreimal tief einatmen und langsam ausatmen.</p></div></div>''')
    rules = RULES_RU if not de else RULES_DE
    ap2 = (f'<div class="page"><div class="mh"><span class="eb">{T("Правила", "Regeln")}</span><h1>{T("Как делать аффирмации, чтобы они работали", "So wirken Affirmationen")}</h1></div>'
           f'<div class="box"><ol class="rl">{"".join(f"<li>{x}</li>" for x in rules)}</ol></div>'
           f'<div class="box"><b class="rt">{T("Что важно учитывать вам", "Was für Sie wichtig ist")}</b>'
           f'<p>• <b>{T("В месяцы с ●", "In den Monaten mit ●")} ({jn(care)}):</b> {T("выбирайте мягкие аффирмации — про спокойствие, опору, право на отдых.", "wählen Sie sanfte Affirmationen über Ruhe, Halt und das Recht auf Erholung.")}</p>'
           f'<p>• <b>{T("В сильные месяцы", "In den starken Monaten")} ({jn(best)}):</b> {T("соединяйте аффирмацию с действием — тогда она работает вдвойне.", "verbinden Sie die Affirmation mit einer Handlung, dann wirkt sie doppelt.")}</p>'
           f'<p>• <b>{T("Тело:", "Körper:")}</b> {T("аффирмации сильнее во время прогулки или после движения — проговаривайте их на ходу.", "Affirmationen wirken stärker beim Spazierengehen oder nach Bewegung: sprechen Sie sie im Gehen.")}</p></div>'
           f'<div class="box"><b class="rt">{T("Чек-лист", "Checkliste")}</b>{CHECK_RU if not de else CHECK_DE}</div></div>')
    amp = []
    for y, m in ym:
        e = menergy(y, m)
        dsx = [x for x in days if (x.year, x.month) == (y, m)]
        tr = ''.join(f'<tr class="{"we" if x.weekday() >= 5 else ""}"><td class="d">{x:%d.%m}</td><td class="w">{WDs[x.weekday()]}</td><td class="a">{E(days[x]["aff"])}</td><td class="c">☐</td><td class="c">☐</td><td class="c">☐</td></tr>' for x in dsx)
        amp.append(f'''<div class="page"><div class="mh2"><b>{MN[m]} {y}</b><span class="meta"> · {T("энергия", "Energie")} {e}</span><div class="man">{T("Манифест месяца", "Manifest des Monats")}: {q1}{E((ME2 if second(y, m, e) else ME)[e][2])}{q2}</div></div>
<table class="t"><tr><th>{T("Дата", "Datum")}</th><th></th><th>{T("Аффирмация дня", "Affirmation des Tages")}</th><th>{T("Утро", "Morgens")}</th><th>{T("Вечер", "Abends")}</th><th>{T("Обяз.", "Pers.")}</th></tr>{tr}</table>
<div class="mf"><span>{T("Какая аффирмация месяца откликнулась сильнее всего:", "Welche Affirmation des Monats hat mich am meisten bewegt:")}</span><div class="ln" style="height:6mm"></div></div></div>''')
    head = f'<tr><th class="ml">{T("Месяц", "Monat")}</th>' + ''.join(f'<th>{i}</th>' for i in range(1, 32)) + '<th>Σ</th></tr>'
    body = ''.join(f'<tr><td class="ml">{MN[m][:3]} {y % 100:02d}</td>' + ''.join(
        '<td></td>' if dt.date(y, m, min(i, 28)) and i <= calendar.monthrange(y, m)[1] and in_p(dt.date(y, m, i)) else '<td class="x"></td>'
        for i in range(1, 32)) + '<td></td></tr>' for y, m in ym)
    trk = (f'<div class="page"><div class="mh"><span class="eb">{T("Трекер", "Tracker")}</span><h1>{T("Трекер аффирмаций", "Affirmations-Tracker")}</h1>'
           f'<div class="meta">{T("Закрашивайте клетку в каждый день, когда сделали аффирмации. Половина клетки — только утро или только вечер.", "Malen Sie jeden Tag ein Kästchen aus, an dem Sie die Affirmationen gemacht haben. Ein halbes Kästchen: nur morgens oder nur abends.")}</div></div>'
           f'<table class="yt">{head}{body}</table>'
           f'<div class="box"><b class="rt">{T("Мои цели по трекеру", "Meine Tracker-Ziele")}</b><p>{T("☐ 21 день подряд — первая привычка &nbsp; ☐ 40 дней — устойчивый эффект &nbsp; ☐ 100 дней — новая норма", "☐ 21 Tage am Stück: erste Gewohnheit &nbsp; ☐ 40 Tage: stabile Wirkung &nbsp; ☐ 100 Tage: neue Normalität")}</p>'
           f'<p>{T("Награда себе за 21 день: ____________________ &nbsp; за 100 дней: ____________________", "Meine Belohnung für 21 Tage: ____________________ &nbsp; für 100 Tage: ____________________")}</p></div>'
           f'<div class="box"><b class="rt">{T("Что изменилось за период (заполнить в конце)", "Was sich verändert hat (am Ende ausfüllen)")}</b>{L(6, 7.5)}</div></div>')

    # ---------- дневник ----------
    EN = f'<span class="en">{T("Энергия", "Energie")} ' + ''.join(f'<i>{i}</i>' for i in range(1, 11)) + '</span>'
    qstarts = {add_months(start, 3 * i): i for i in range(len(Q))}

    def items(d):
        it = []
        if d == start:
            it.append(T('Записать намерение на этот период (страница квартала)', 'Absicht für diesen Zeitraum aufschreiben (Quartalsseite)'))
        if d.day == 1 or d == start:
            it.append(T('Заполнить страницу месяца: мои цели на месяц', 'Monatsseite ausfüllen: meine Ziele für den Monat'))
        for ms0, ms1, m0 in mars:
            if d == m0:
                it.append(T(f'Начало периода Марса (до {ms1:%d.%m}): ревизия года, без громких запусков', f'Beginn der Mars-Periode (bis {ms1:%d.%m.}): Bilanz des Jahres, keine großen Starts'))
        if d in bin_p:
            it = [T(f'День рождения! Праздник для себя — начинается год аркана {solar(d)}', f'Geburtstag! Ein Fest für sich: das Jahr des Arkanums {solar(d)} beginnt')]
        if d == last_sunday(d.year, d.month):
            it.append(T('Итоги месяца (15 мин) на странице месяца', 'Monatsbilanz (15 Min.) auf der Monatsseite'))
        if d == end:
            it.append(T('Итоги периода и 3 намерения на следующий', 'Bilanz des Zeitraums und 3 Absichten für den nächsten'))
        return it
    HOL = {}
    for y in range(start.year, end.year + 1):
        HOL[dt.date(y, 1, 1)] = T('Новый год', 'Neujahr')
        HOL[dt.date(y, 12, 31)] = T('Новогодний вечер', 'Silvester')

    def dayblock(d):
        x = days.get(d)
        if not x:
            return f'<div class="day off"><div class="dh"><b>{WD[d.weekday()]}</b><span class="dt">{d:%d.%m.%Y}</span><span class="muted">{T("— вне периода", "– außerhalb des Zeitraums")}</span></div></div>'
        we = d.weekday() >= 5
        hol = f'<span class="hol">{HOL[d]}</span>' if d in HOL else ''
        tk = ''.join(f'<div class="task">☐ {E(t)}</div>' for t in items(d))
        body = (f'<div class="aff">{q1}{E(x["aff"])}{q2}</div><div class="task">☐ {E(TIP[x["n"]])}</div>{tk}'
                f'<div class="checks">{T("☐ аффирмация &nbsp; ☐ движение &nbsp; ☐ сон до 23:00", "☐ Affirmation &nbsp; ☐ Bewegung &nbsp; ☐ Schlafen vor 23:00")}</div><span class="lab">{T("Благодарю:", "Ich bin dankbar für:")}</span>'
                f'<div class="num"><span>1</span>{L(1, 6.4)}</div><div class="num"><span>2</span>{L(1, 6.4)}</div><div class="num"><span>3</span>{L(1, 6.4)}</div>')
        if we or d.weekday() == 4:
            body += f'<div class="num"><span class="lab2">{T("Заметки:", "Notizen:")}</span>{L(1, 6.4)}</div>'
        return (f'<div class="day{" we" if we else ""}"><div class="dh"><b>{WD[d.weekday()]}</b><span class="dt">{d:%d.%m.%Y}</span>'
                f'<span class="nm">{T("аркан дня", "Tagesarkanum")} {x["n"]} · {E(aname(x["n"]))}</span>{hol}</div>'
                f'<div class="pd"><b>{T("Личный день", "Persönlicher Tag")} {pday(d)}:</b> {E(PD[pday(d)][0])}</div>{body}<div class="ft">{EN}</div></div>')

    def mrow(ref):
        a = age(ref)
        df = C.moon_sun(bd, ref)[1][2]
        e = menergy(ref.year, ref.month)
        return T(f'{MN[ref.month]}: энергия {e} · Луна/Солнце {ystr(df)} · график {gdir(a)} {gtxt(a)}',
                 f'{MN[ref.month]}: Energie {e} · Mond/Sonne {ystr(df)} · Kurve {gdir(a)} {gtxt(a)}')

    def q(lb_, n):
        return f'<span class="lab b">{lb_}</span>' + L(n, 7)

    def week(mon, wno):
        ds_ = [mon + dt.timedelta(i) for i in range(7)]
        inn = [x for x in ds_ if in_p(x)]
        ref = inn[0]
        hd = (f'<div class="wh"><div><span class="wk">{T("Неделя", "Woche")} {wno}</span> <span class="rng">{ds_[0]:%d.%m.} – {ds_[6]:%d.%m.%Y}</span></div><div class="meta">{mrow(ref)}</div></div>'
              f'<div class="wtop"><span class="lab">{T("3 главных дела недели:", "Die 3 wichtigsten Aufgaben der Woche:")}</span>{L(1, 6)}{L(1, 6)}</div>')
        front = f'<div class="page">{hd}' + ''.join(dayblock(x) for x in ds_[:4]) + '</div>'
        if wno == 1 and not any(in_p(x) for x in ds_[:4]):
            front = (f'<div class="page mp"><div class="mh"><span class="eb">{T("Неделя 1 · Старт", "Woche 1 · Start")}</span><h1>{T("Мой старт", "Mein Start")}</h1>'
                     f'<div class="meta">{T(f"Период начинается {start:%d.%m.%Y} (на обороте).", f"Ihr Zeitraum beginnt am {start:%d.%m.%Y} (Rückseite).")}</div></div>'
                     f'<div class="box grow">{q(T("Что я забираю из прошлого периода (чем горжусь):", "Was ich aus der letzten Zeit mitnehme (worauf ich stolz bin):"), 4)}'
                     f'{q(T("Что я оставляю позади:", "Was ich zurücklasse:"), 3)}{q(T("Моё намерение на этот период одной фразой:", "Meine Absicht für diesen Zeitraum in einem Satz:"), 2)}'
                     f'{q(T("Три желания на этот период:", "Drei Wünsche für diesen Zeitraum:"), 3)}{q(T("Какой я хочу себя чувствовать в конце периода:", "Wie ich mich am Ende des Zeitraums fühlen möchte:"), 3)}</div></div>')
        rev = (f'<div class="rev"><b class="rt">{T("Итог недели", "Wochenbilanz")}</b>'
               f'<div class="two"><div><span class="lab">{T("Что получилось:", "Was gelungen ist:")}</span>{L(2, 6)}</div><div><span class="lab">{T("Что улучшу (одна вещь):", "Was ich verbessere (eine Sache):")}</span>{L(2, 6)}</div></div>'
               f'<div class="two"><div><span class="lab">{T("Работа / деньги:", "Arbeit / Geld:")}</span>{L(1, 6)}<span class="lab">{T("Здоровье:", "Gesundheit:")}</span>{L(1, 6)}</div>'
               f'<div><span class="lab">{T("Развитие / обучение:", "Entwicklung / Lernen:")}</span>{L(1, 6)}<span class="lab">{T("Отношения:", "Beziehungen:")}</span>{L(1, 6)}</div></div>'
               f'<span class="lab">{T("Аффирмация, которая откликнулась сильнее всего:", "Die Affirmation, die mich am meisten bewegt hat:")}</span>{L(1, 6)}</div>')
        back = '<div class="page">' + ''.join(dayblock(x) for x in ds_[4:]) + rev + '</div>'
        return [front, back]

    def mpage(y, m):
        e = menergy(y, m)
        v2 = second(y, m, e)
        t, goals, man = (ME2 if v2 else ME)[e]
        pt, ptx = PM[e]
        if v2 and PM2:
            ptx = PM2[e]
        ma = marc(y, m)
        gl = ''.join(f'<div class="task big">☐ {E(x)}</div>' for x in goals)
        ref = max(dt.date(y, m, 1), start)
        return (f'<div class="page mp"><div class="mh"><span class="eb">{MN[m]} {y}</span><h1>{E(t)}</h1><div class="meta">{mrow(ref)}</div></div>'
                f'<div class="box"><b class="rt">{T("Личный месяц", "Persönlicher Monat")} {e} · {E(pt)}</b><p class="pmt">{E(ptx)}</p><p class="pmt"><b>{T("Аркан месяца", "Monatsarkanum")} {ma} · {E(aname(ma))}:</b> {E(YARC[ma][1].split(". ")[0])}.</p></div>'
                f'<div class="box"><b class="rt">{T("Фокус месяца (предложения)", "Fokus des Monats (Vorschläge)")}</b>{gl}<span class="lab">{T("Мои цели на месяц:", "Meine Ziele für den Monat:")}</span>{L(2, 7)}</div>'
                f'<div class="box"><b class="rt">{T("Манифест месяца", "Manifest des Monats")}</b><div class="man">{q1}{E(man)}{q2}</div></div>'
                f'<div class="box"><b class="rt">{T("Важные даты", "Wichtige Termine")}</b>{L(2, 7)}</div>'
                f'<div class="box grow"><b class="rt">{T("Итоги месяца (в последнее воскресенье)", "Monatsbilanz (am letzten Sonntag)")}</b>'
                f'<span class="lab">{T("Цели месяца: что сделано, что переношу →", "Ziele des Monats: was erledigt ist, was ich verschiebe →")}</span>{L(3, 7)}'
                f'<div class="two"><div><span class="lab">{T("Работа / деньги:", "Arbeit / Geld:")}</span>{L(1, 7)}</div><div><span class="lab">{T("Здоровье:", "Gesundheit:")}</span>{L(1, 7)}</div></div>'
                f'<span class="lab">{T("3 главных события месяца:", "Die 3 wichtigsten Ereignisse des Monats:")}</span>{L(3, 7)}'
                f'<span class="lab">{T("Чему я научилась ★:", "Was ich gelernt habe ★:")}</span>{L(2, 7)}'
                f'<span class="lab">{T("Благодарность себе:", "Dank an mich selbst:")}</span>{L(2, 7)}'
                f'<div class="ft">{T("Энергия месяца", "Energie des Monats")} {"".join(f"<i class=c>{i}</i>" for i in range(1, 11))}</div></div></div>')

    def qpage(i):
        a, b2, c = Q[i]
        intent = q(T('Моё намерение на этот период (одна фраза):', 'Meine Absicht für diesen Zeitraum (ein Satz):'), 2) if i == 0 else ''
        return (f'<div class="page mp"><div class="mh"><span class="eb">{T("Квартал", "Quartal")} {i + 1} · {a}</span><h1>{b2}</h1><div class="meta">{c}</div></div>'
                f'<div class="box">{intent}{q(T("1. Деньги и дело", "1. Geld und Beruf"), 3)}{q(T("2. Развитие и обучение", "2. Entwicklung und Lernen"), 3)}'
                f'{q(T("3. Здоровье и энергия", "3. Gesundheit und Energie"), 3)}{q(T("4. Отношения, семья, близкие", "4. Beziehungen, Familie, nahe Menschen"), 3)}</div>'
                f'<div class="box grow"><b class="rt">{T("Итог квартала (заполнить в конце)", "Quartalsbilanz (am Ende ausfüllen)")}</b>'
                f'{q(T("Достигнуто? Если нет — почему (без обвинений себя):", "Erreicht? Wenn nicht, warum (ohne Selbstvorwürfe):"), 3)}'
                f'{q(T("Что изменю в следующем квартале:", "Was ich im nächsten Quartal ändere:"), 3)}{q(T("Чем я горжусь:", "Worauf ich stolz bin:"), 3)}</div></div>')
    howto = T(HOWTO_RU, HOWTO_DE).replace('{name}', E(name))
    arc_ref = (f'<div class="page mp"><div class="mh"><span class="eb">{T("Справка · Аркан дня", "Übersicht · Tagesarkanum")}</span><h1>{T("22 аркана дня: о чём день", "22 Tagesarkana: worum es geht")}</h1></div><div class="ref">'
               + ''.join(f'<div><b>{n} · {E(YARC[n][0])}</b><br>{E(YARC[n][1].split(". ")[0])}. <i>{E(YARC[n][2].split(";")[0])}.</i></div>' for n in range(1, 23)) + '</div></div>')
    pd_ref = (f'<div class="page mp"><div class="mh"><span class="eb">{T("Справка · Личный день", "Übersicht · Persönlicher Tag")}</span><h1>{T("Личный день 1–9: что делать", "Persönlicher Tag 1–9: was zu tun ist")}</h1></div>'
              + ''.join(f'<div class="box"><b class="rt">{T("Личный день", "Persönlicher Tag")} {n} · {E(PD[n][0].split(":")[0])}</b><p>{E(PD[n][1])}</p></div>' for n in range(1, 10))
              + f'<p class="mut">{T("Расчёт: личный месяц + число дня, свести до 1–9.", "Berechnung: persönlicher Monat + Tag, auf 1–9 reduziert.")}</p></div>')
    notes = f'<div class="page mp"><div class="mh"><span class="eb">{T("Заметки", "Notizen")}</span><h1>{T("Заметки", "Notizen")}</h1></div><div class="box grow">' + L(30, 7.6) + '</div></div>'

    # куски дневника: [(страница или пара страниц недели)], с выравниванием недели на нечётную страницу
    diary = [howto, arc_ref, pd_ref]
    cntp = 4  # следующая страница дневника (howto = 1)
    mon = start - dt.timedelta(days=start.weekday())
    wno = 1
    done = set()
    chunks = []
    cur = list(diary)
    while mon <= end:
        wk = [mon + dt.timedelta(i) for i in range(7)]
        for x in wk:
            if x in qstarts:
                cur.append(qpage(qstarts[x]))
                cntp += 1
            if in_p(x) and (x.day == 1 or x == start) and (x.year, x.month) not in done:
                cur.append(mpage(x.year, x.month))
                done.add((x.year, x.month))
                cntp += 1
        if cntp % 2 == 0:
            cur.append(notes)
            cntp += 1
        cur.extend(week(mon, wno))
        cntp += 2
        wno += 1
        mon += dt.timedelta(days=7)
        if len(cur) >= 24:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    front = [[cover, INTRO_RU if not de else INTRO_DE, s1, s2, s2m, s3, s4, s5, s6], [ap1, ap2, GRAT_RU if not de else GRAT_DE] + amp[:6], amp[6:] + [trk]]
    front = [f for f in front if f]
    info = dict(best=best, care=care, weeks=wno - 1, summary=summary, Q=Q, core=core)
    return front, chunks, notes, info


# ---------- постоянные страницы (из генератора v6) ----------
INTRO_RU = '''<div class="page mp"><div class="mh"><span class="eb">Перед началом</span><h1>Время вернуться к себе</h1></div>
<div class="box lead"><p>Перед вами не ежедневник для дел и встреч. Списков задач в жизни и так хватает: работа, дом, близкие, бесконечное «надо». Среди них очень легко потерять одного важного человека: себя.</p>
<p>Этот план о другом. Это <b>план возвращения к себе</b>. Он помогает каждый день находить немного времени, чтобы остановиться, прислушаться и спросить: как я сейчас? Что мне по-настоящему важно? Чего хочу именно я, а не родители, партнёр, начальник или окружение?</p></div>
<div class="box"><b class="rt">Почему это важно</b>
<p>Когда мы долго живём чужими ожиданиями, усталость копится незаметно. Уходит радость, решения даются тяжело, и кажется, что год прошёл мимо. А когда человек знает себя, он легче делает выбор, спокойнее говорит «нет» и увереннее идёт к своему. Время для себя не роскошь и не эгоизм. Это забота, из которой потом хватает сил и на близких, и на дела.</p></div>
<div class="box"><b class="rt">Всего 10–15 минут в день</b>
<p><b>Утром, 3 минуты:</b> прочитать аффирмацию дня и настроиться.</p>
<p><b>Вечером, 5–7 минут:</b> записать три благодарности и отметить, сколько сил было сегодня.</p>
<p><b>В воскресенье, 10 минут:</b> подвести короткий итог недели.</p>
<p>Через несколько месяцев вы начнёте видеть свой ритм: когда у вас много сил, а когда лучше отдохнуть, что наполняет, а что забирает энергию. Это и есть понимание себя.</p></div>
<div class="box"><b class="rt">Как пользоваться планом</b>
<p>Расчёты подсказывают, какие месяцы хороши для действий, а какие для отдыха и внутренней работы. Это карта, а не приговор: решаете всегда вы. Если какой-то день остался пустым, ничего страшного, просто вернитесь к записям завтра. Здесь нет оценок и нет «неправильно».</p></div>
<div class="box grow"><b class="rt">Зачем мне это время (запишите своими словами)</b>''' + L(4, 7.5) + '''<p class="aff qa">«Я выбираю себя и дарю себе это время.»</p></div></div>'''
INTRO_DE = '''<div class="page mp"><div class="mh"><span class="eb">Vor dem Start</span><h1>Zeit, zu sich zurückzukehren</h1></div>
<div class="box lead"><p>Vor Ihnen liegt kein Terminkalender für Aufgaben und Besprechungen. Listen mit Erledigungen gibt es im Leben genug: Arbeit, Zuhause, Familie, das endlose „Ich muss“. Dazwischen verliert man leicht einen wichtigen Menschen aus dem Blick: sich selbst.</p>
<p>Dieser Plan ist anders. Er ist ein <b>Plan, um zu sich zurückzukehren</b>. Er hilft Ihnen, jeden Tag ein wenig Zeit zu finden, um innezuhalten, in sich hineinzuhören und zu fragen: Wie geht es mir gerade? Was ist mir wirklich wichtig? Was will ich, nicht meine Eltern, mein Partner, mein Chef oder mein Umfeld?</p></div>
<div class="box"><b class="rt">Warum das wichtig ist</b>
<p>Wer lange nach den Erwartungen anderer lebt, sammelt unbemerkt Müdigkeit an. Die Freude geht verloren, Entscheidungen fallen schwer, und es fühlt sich an, als wäre das Jahr an einem vorbeigezogen. Wer sich selbst kennt, wählt leichter, sagt ruhiger „Nein“ und geht sicherer den eigenen Weg. Zeit für sich ist kein Luxus und kein Egoismus. Sie ist Fürsorge, aus der später Kraft für die Liebsten und für alle Aufgaben entsteht.</p></div>
<div class="box"><b class="rt">Nur 10–15 Minuten am Tag</b>
<p><b>Morgens, 3 Minuten:</b> die Affirmation des Tages lesen und sich einstimmen.</p>
<p><b>Abends, 5–7 Minuten:</b> drei Dinge aufschreiben, für die Sie dankbar sind, und notieren, wie viel Kraft Sie heute hatten.</p>
<p><b>Am Sonntag, 10 Minuten:</b> eine kurze Wochenbilanz ziehen.</p>
<p>Nach einigen Monaten erkennen Sie Ihren Rhythmus: wann Sie viel Kraft haben und wann Ruhe besser ist, was Sie erfüllt und was Ihnen Energie raubt. Genau das ist Selbsterkenntnis.</p></div>
<div class="box"><b class="rt">So nutzen Sie den Plan</b>
<p>Die Berechnungen zeigen, welche Monate gut zum Handeln sind und welche für Erholung und innere Arbeit. Es ist eine Landkarte, kein Urteil: Sie entscheiden immer selbst. Wenn ein Tag leer bleibt, ist das in Ordnung, machen Sie einfach morgen weiter. Hier gibt es keine Noten und kein „falsch“.</p></div>
<div class="box grow"><b class="rt">Wofür ich mir diese Zeit nehme (in eigenen Worten)</b>''' + L(4, 7.5) + '''<p class="aff qa">„Ich wähle mich und schenke mir diese Zeit.“</p></div></div>'''
GRAT_RU = '''<div class="page mp"><div class="mh"><span class="eb">Практика</span><h1>Благодарность: как писать и почему это работает</h1></div>
<div class="box lead"><p>Наш мозг устроен так, что в первую очередь замечает проблемы и опасности. Когда-то это помогало выжить, а сегодня мешает радоваться. Благодарность мягко переключает внимание на то хорошее, что уже есть.</p>
<p>Если каждый вечер записывать три благодарности, уже через несколько недель вы начнёте замечать хорошее и днём: тёплое слово, вкусный завтрак, решённый вопрос. Становится спокойнее, легче засыпать, меньше тревоги и больше ощущения, что жизнь наполнена.</p></div>
<div class="box"><b class="rt">Как писать, чтобы работало</b><ol class="rl">
<li><b>Конкретно.</b> Не «спасибо за всё», а «спасибо коллеге, что помогла с отчётом».</li>
<li><b>Своими словами.</b> Правильных формулировок нет, важно, чтобы слова шли от сердца.</li>
<li><b>Замечать мелочи.</b> Солнце утром, звонок подруги, тихий вечер. Маленькое тоже считается.</li>
<li><b>Благодарить себя.</b> «Благодарю себя за смелость сказать „нет“», «за спокойный вечер без спешки».</li>
<li><b>И в трудный день тоже.</b> Можно поблагодарить за урок, за поддержку или просто за то, что этот день закончился.</li>
<li><b>Не повторяться.</b> Старайтесь каждый день находить что-то новое: этот поиск и есть тренировка внимания.</li>
<li><b>Почувствовать.</b> Записав, задержитесь на несколько секунд и вспомните это тепло внутри.</li></ol></div>
<div class="box"><b class="rt">Где и когда</b>
<p>На каждом дне дневника есть строка «Благодарю» и три пункта. Лучше всего заполнять её вечером, перед сном: так день заканчивается на хорошей ноте. В конце месяца на странице итогов есть место для благодарности себе.</p></div>
<div class="box grow"><b class="rt">Попробуйте прямо сейчас: три благодарности за сегодня</b>
<div class="num"><span>1</span>''' + L(1, 7) + '''</div><div class="num"><span>2</span>''' + L(1, 7) + '''</div><div class="num"><span>3</span>''' + L(1, 7) + '''</div></div></div>'''
GRAT_DE = '''<div class="page mp"><div class="mh"><span class="eb">Übung</span><h1>Dankbarkeit: wie man schreibt und warum es wirkt</h1></div>
<div class="box lead"><p>Unser Gehirn bemerkt zuerst Probleme und Gefahren. Früher half das beim Überleben, heute hindert es uns daran, uns zu freuen. Dankbarkeit lenkt die Aufmerksamkeit sanft auf das Gute, das schon da ist.</p>
<p>Wenn Sie jeden Abend drei Dinge aufschreiben, für die Sie dankbar sind, bemerken Sie schon nach einigen Wochen das Gute auch tagsüber: ein freundliches Wort, ein gutes Frühstück, eine gelöste Frage. Man wird ruhiger, schläft leichter ein, sorgt sich weniger und spürt öfter, dass das Leben erfüllt ist.</p></div>
<div class="box"><b class="rt">So schreiben Sie, damit es wirkt</b><ol class="rl">
<li><b>Konkret.</b> Nicht „danke für alles“, sondern „danke an meine Kollegin, die mir beim Bericht geholfen hat“.</li>
<li><b>In eigenen Worten.</b> Es gibt keine richtigen Formulierungen, wichtig ist, dass es von Herzen kommt.</li>
<li><b>Kleinigkeiten bemerken.</b> Sonne am Morgen, ein Anruf von einem Freund, ein ruhiger Abend. Auch Kleines zählt.</li>
<li><b>Sich selbst danken.</b> „Ich danke mir für den Mut, Nein zu sagen“, „für einen ruhigen Abend ohne Eile“.</li>
<li><b>Auch an schweren Tagen.</b> Sie können für eine Lektion danken, für Unterstützung oder einfach dafür, dass dieser Tag vorbei ist.</li>
<li><b>Nicht wiederholen.</b> Suchen Sie jeden Tag etwas Neues: genau diese Suche trainiert die Aufmerksamkeit.</li>
<li><b>Nachspüren.</b> Bleiben Sie nach dem Schreiben ein paar Sekunden bei diesem warmen Gefühl.</li></ol></div>
<div class="box"><b class="rt">Wo und wann</b>
<p>Auf jeder Tagesseite im Tagebuch gibt es die Zeile „Ich bin dankbar für“ mit drei Punkten. Am besten füllen Sie sie abends vor dem Schlafen aus: So endet der Tag mit einem guten Gefühl. Am Monatsende gibt es auf der Bilanzseite Platz für den Dank an sich selbst.</p></div>
<div class="box grow"><b class="rt">Probieren Sie es gleich aus: drei Dinge, für die Sie heute dankbar sind</b>
<div class="num"><span>1</span>''' + L(1, 7) + '''</div><div class="num"><span>2</span>''' + L(1, 7) + '''</div><div class="num"><span>3</span>''' + L(1, 7) + '''</div></div></div>'''
RULES_RU = ['<b>Настоящее время:</b> «я принимаю», а не «я буду принимать». Подсознание понимает только «сейчас».',
            '<b>От первого лица:</b> «я», «мне», «моя» — это о вас, а не о других.',
            '<b>Без частицы «не»:</b> «я спокойна» вместо «я не волнуюсь». Подсознание пропускает «не» и слышит «волнуюсь».',
            '<b>Коротко и конкретно:</b> одна мысль — одна аффирмация. Её легко запомнить и повторить.',
            '<b>С чувством:</b> произносите так, как будто это уже правда, и представляйте, каково это. Без чувства — просто слова.',
            '<b>Регулярность важнее количества:</b> каждый день понемногу лучше, чем много раз в неделю. Эффект накапливается за 21–40 дней.',
            '<b>Утро и вечер:</b> сразу после пробуждения и перед сном мозг лучше всего принимает новые установки.',
            '<b>Вслух или письменно:</b> вслух — сильнее, письменно — глубже. Можно чередовать.',
            '<b>Если внутри «не верю»:</b> добавьте «я учусь…» или «я разрешаю себе…». Например: «Я учусь принимать помощь с радостью». Это честно и работает.',
            '<b>Аффирмация + действие:</b> аффирмация настраивает, а действие закрепляет. После «я раскрываю свои таланты» — одно маленькое действие наружу.',
            '<b>Без проверки результата:</b> не проверяйте каждый день «сработало ли». Просто делайте — результат приходит постепенно.',
            '<b>Пропустили день — не страшно.</b> Не наверстывайте, просто продолжайте со следующего. Без самокритики: это тоже практика.']
RULES_DE = ['<b>Gegenwart:</b> „ich nehme an“, nicht „ich werde annehmen“. Das Unterbewusstsein versteht nur „jetzt“.',
            '<b>In der Ich-Form:</b> „ich“, „mir“, „mein“: es geht um Sie, nicht um andere.',
            '<b>Ohne „nicht“:</b> „ich bin ruhig“ statt „ich mache mir keine Sorgen“. Das Unterbewusstsein überhört das „nicht“ und hört „Sorgen“.',
            '<b>Kurz und konkret:</b> ein Gedanke, eine Affirmation. So lässt sie sich leicht merken und wiederholen.',
            '<b>Mit Gefühl:</b> sprechen Sie sie, als wäre sie schon wahr, und stellen Sie sich vor, wie sich das anfühlt. Ohne Gefühl sind es nur Worte.',
            '<b>Regelmäßigkeit vor Menge:</b> jeden Tag ein wenig ist besser als oft an einem Tag pro Woche. Die Wirkung baut sich in 21–40 Tagen auf.',
            '<b>Morgens und abends:</b> direkt nach dem Aufwachen und vor dem Schlafen nimmt das Gehirn neue Muster am besten auf.',
            '<b>Laut oder schriftlich:</b> laut wirkt stärker, schriftlich tiefer. Sie können abwechseln.',
            '<b>Wenn innerlich „glaube ich nicht“ kommt:</b> ergänzen Sie „ich lerne …“ oder „ich erlaube mir …“. Zum Beispiel: „Ich lerne, Hilfe mit Freude anzunehmen.“ Das ist ehrlich und wirkt.',
            '<b>Affirmation + Handlung:</b> die Affirmation stimmt ein, die Handlung festigt. Nach „ich entfalte meine Talente“ folgt ein kleiner Schritt nach außen.',
            '<b>Ohne Erfolgskontrolle:</b> prüfen Sie nicht jeden Tag, ob es „gewirkt hat“. Einfach machen, das Ergebnis kommt nach und nach.',
            '<b>Einen Tag verpasst? Kein Problem.</b> Nicht nachholen, einfach am nächsten Tag weitermachen. Ohne Selbstkritik: auch das ist Übung.']
CHECK_RU = '''<p>☐ Распечатать страницу обязательных аффирмаций и повесить на видное место (зеркало, холодильник, рядом с кроватью)</p>
<p>☐ Утром: обязательные + аффирмация дня, 3 раза, с ощущением</p>
<p>☐ Вечером: аффирмация дня + 1–2 нужные обязательные</p>
<p>☐ Отметить в трекере месяца: утро ☐ вечер ☐</p>
<p>☐ Раз в неделю (воскресенье): какая аффирмация откликалась сильнее всего? Записать в итог недели</p>
<p>☐ Раз в месяц: посмотреть трекер и порадоваться заполненным дням</p>'''
CHECK_DE = '''<p>☐ Die Seite mit den persönlichen Affirmationen ausdrucken und gut sichtbar aufhängen (Spiegel, Kühlschrank, neben dem Bett)</p>
<p>☐ Morgens: persönliche Affirmationen + Affirmation des Tages, dreimal, mit Gefühl</p>
<p>☐ Abends: Affirmation des Tages + 1–2 passende persönliche</p>
<p>☐ Im Monatstracker abhaken: morgens ☐ abends ☐</p>
<p>☐ Einmal pro Woche (Sonntag): Welche Affirmation hat am meisten bewegt? In der Wochenbilanz notieren</p>
<p>☐ Einmal im Monat: den Tracker ansehen und sich über die ausgefüllten Tage freuen</p>'''
HOWTO_RU = '''<div class="page mp"><div class="mh"><span class="eb">Часть 3 · Дневник · {name}</span><h1>Как вести дневник</h1></div>
<div class="box"><p>• <b>Каждая неделя — один лист с двух сторон.</b> Лицевая сторона: понедельник — четверг. Оборот: пятница — воскресенье и итог недели. Печатать с двух сторон (переворот по длинному краю).</p>
<p>• <b>Уже напечатано:</b> дата, аркан дня, личный день, аффирмация и совет дня. А для месяца — аркан месяца, личный месяц, Луна/Солнце и направление графика.</p>
<p>• <b>Каждый день (2–3 минуты):</b> прочитать аффирмацию, отметить галочки, записать 3 благодарности. Вечером обвести энергию дня (1–10).</p>
<p>• <b>Каждую неделю (10 минут, воскресенье):</b> 3 главных дела на новую неделю и итог недели.</p>
<p>• <b>Каждый месяц:</b> 1-го числа — страница месяца (цели), в последнее воскресенье — итоги месяца.</p>
<p>• <b>Каждый квартал:</b> цели в четырёх сферах и короткий итог в конце.</p>
<p>• <b>Пустые строки — это нормально.</b> Дневник — помощник, а не обязанность. Лучше понемногу, но регулярно.</p></div>
<div class="box"><b class="rt">Порядок в папке</b><p>Страница квартала → страница месяца → недели этого месяца → следующий месяц …<br>Неделя на стыке месяцев стоит в том месяце, в котором начинается.</p></div>
<div class="box"><b class="rt">Как читать день</b><p><b>Аркан дня</b> (1–22) показывает, <b>о чём</b> день: какие события и темы вероятны. По нему подобраны аффирмация и совет дня.</p><p><b>Личный день</b> (1–9) показывает, <b>что делать</b>: какое действие день поддерживает.</p><p>Если они звучат по-разному (например, аркан зовёт к паузе, а личный день к действию), делайте то, что подсказывает личный день, но в духе аркана: спокойно, без спешки. Описание всех чисел — на следующих двух страницах.</p></div>
<div class="box grow"><b class="rt">Мои заметки</b>''' + L(6, 7.5) + '''</div></div>'''
HOWTO_DE = '''<div class="page mp"><div class="mh"><span class="eb">Teil 3 · Tagebuch · {name}</span><h1>So führen Sie das Tagebuch</h1></div>
<div class="box"><p>• <b>Jede Woche ist ein Blatt, beidseitig.</b> Vorderseite: Montag bis Donnerstag. Rückseite: Freitag bis Sonntag und die Wochenbilanz. Beidseitig drucken (Wenden an der langen Kante).</p>
<p>• <b>Bereits gedruckt:</b> Datum, Tagesarkanum, persönlicher Tag, Affirmation und Tipp des Tages. Für den Monat: Monatsarkanum, persönlicher Monat, Mond/Sonne und Richtung der Kurve.</p>
<p>• <b>Jeden Tag (2–3 Minuten):</b> die Affirmation lesen, abhaken, 3 Dinge notieren, für die Sie dankbar sind. Abends die Energie des Tages einkreisen (1–10).</p>
<p>• <b>Jede Woche (10 Minuten, Sonntag):</b> die 3 wichtigsten Aufgaben für die neue Woche und die Wochenbilanz.</p>
<p>• <b>Jeden Monat:</b> am 1. die Monatsseite (Ziele), am letzten Sonntag die Monatsbilanz.</p>
<p>• <b>Jedes Quartal:</b> Ziele in vier Bereichen und eine kurze Bilanz am Ende.</p>
<p>• <b>Leere Zeilen sind in Ordnung.</b> Das Tagebuch ist eine Hilfe, keine Pflicht. Lieber wenig, aber regelmäßig.</p></div>
<div class="box"><b class="rt">Reihenfolge im Ordner</b><p>Quartalsseite → Monatsseite → Wochen dieses Monats → nächster Monat …<br>Eine Woche am Monatswechsel steht in dem Monat, in dem sie beginnt.</p></div>
<div class="box"><b class="rt">So lesen Sie einen Tag</b><p>Das <b>Tagesarkanum</b> (1–22) zeigt, <b>worum</b> es an diesem Tag geht: welche Ereignisse und Themen wahrscheinlich sind. Danach sind Affirmation und Tipp des Tages gewählt.</p><p>Der <b>persönliche Tag</b> (1–9) zeigt, <b>was zu tun ist</b>: welche Handlung der Tag unterstützt.</p><p>Wenn beide unterschiedlich klingen (zum Beispiel ruft das Arkanum zur Pause, der persönliche Tag zum Handeln), folgen Sie dem persönlichen Tag, aber im Geist des Arkanums: ruhig, ohne Eile. Alle Zahlen sind auf den nächsten zwei Seiten beschrieben.</p></div>
<div class="box grow"><b class="rt">Meine Notizen</b>''' + L(6, 7.5) + '''</div></div>'''


def css():
    fonts = ''.join(f'@font-face{{font-family:"Golos Text";font-weight:{w};src:url("file://{os.path.join(HERE, f"golos-text-{w}.ttf")}")}}\n'
                    for w in (400, 600))
    return fonts + open(os.path.join(HERE, 'style.css')).read()


def render(spec, out_path):
    """Собирает PDF кусками (экономит память) и склеивает. Возвращает число страниц."""
    import weasyprint
    from pypdf import PdfReader, PdfWriter
    bd = dt.date.fromisoformat(spec['bd'])
    start = dt.date.fromisoformat(spec['start'])
    front, chunks, notes, info = build(spec['name'], bd, spec['lang'], start, int(spec['months']))
    style = css()
    writer = PdfWriter()

    def pdf(pages):
        doc = f'<!doctype html><html lang="{spec["lang"]}"><head><meta charset="utf-8"><style>{style}</style></head><body>{"".join(pages)}</body></html>'
        return PdfReader(io.BytesIO(weasyprint.HTML(string=doc, base_url=HERE).write_pdf()))
    total = 0
    for part in front:
        r = pdf(part)
        for p in r.pages:
            writer.add_page(p)
        total += len(r.pages)
    if total % 2 == 1:  # дневник с нечётной страницы, чтобы недели печатались на развороте листа
        r = pdf([notes])
        writer.add_page(r.pages[0])
        total += 1
    for part in chunks:
        r = pdf(part)
        for p in r.pages:
            writer.add_page(p)
        total += len(r.pages)
    writer.add_metadata({'/Title': f'{("Balance im Rhythmus" if spec["lang"] == "de" else "Баланс в ритме")} · {spec["name"]}'})
    with open(out_path, 'wb') as f:
        writer.write(f)
    return total


if __name__ == '__main__':
    spec = json.loads(sys.argv[1])
    n = render(spec, sys.argv[2])
    print(json.dumps({'pages': n}))
