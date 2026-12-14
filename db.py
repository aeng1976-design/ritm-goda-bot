# -*- coding: utf-8 -*-
"""Работа с базой PostgreSQL."""
import asyncpg

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            BIGINT PRIMARY KEY,
    first_name    TEXT,
    username      TEXT,
    source        TEXT,
    news_consent  BOOLEAN,
    stopped       BOOLEAN NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS webinars (
    id         SERIAL PRIMARY KEY,
    starts_at  TIMESTAMPTZ NOT NULL,
    title      TEXT NOT NULL,
    link       TEXT,
    sent_24h   BOOLEAN NOT NULL DEFAULT FALSE,
    sent_1h    BOOLEAN NOT NULL DEFAULT FALSE,
    sent_10m   BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE TABLE IF NOT EXISTS registrations (
    user_id    BIGINT REFERENCES users(id) ON DELETE CASCADE,
    webinar_id INT REFERENCES webinars(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, webinar_id)
);
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS reviews (
    id         SERIAL PRIMARY KEY,
    user_id    BIGINT REFERENCES users(id) ON DELETE CASCADE,
    text       TEXT NOT NULL,
    consent    TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS attended (
    user_id    BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    reminded   BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE TABLE IF NOT EXISTS day_users (
    user_id     BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    name        TEXT,
    bd          DATE,
    morning     TEXT NOT NULL DEFAULT '07:00',
    evening     TEXT NOT NULL DEFAULT '20:00',
    grat        TEXT NOT NULL DEFAULT 'pm',
    trial_until DATE,
    paid_until  DATE,
    plan_pdf    BOOLEAN NOT NULL DEFAULT FALSE,
    active      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS day_tasks (
    user_id  BIGINT REFERENCES users(id) ON DELETE CASCADE,
    day      DATE NOT NULL,
    idx      INT NOT NULL,
    text     TEXT NOT NULL,
    done     BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (user_id, day, idx)
);
ALTER TABLE day_tasks ADD COLUMN IF NOT EXISTS prio INT;
CREATE TABLE IF NOT EXISTS day_lgoals (
    user_id  BIGINT REFERENCES users(id) ON DELETE CASCADE,
    horizon  TEXT NOT NULL,
    period   DATE NOT NULL,
    idx      INT NOT NULL,
    text     TEXT NOT NULL,
    done     BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (user_id, horizon, period, idx)
);
CREATE TABLE IF NOT EXISTS day_goal_skip (
    user_id  BIGINT REFERENCES users(id) ON DELETE CASCADE,
    horizon  TEXT NOT NULL,
    period   DATE NOT NULL,
    PRIMARY KEY (user_id, horizon, period)
);
CREATE TABLE IF NOT EXISTS day_qgoals (
    user_id  BIGINT REFERENCES users(id) ON DELETE CASCADE,
    qstart   DATE NOT NULL,
    sphere   INT NOT NULL,
    text     TEXT NOT NULL,
    done     BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (user_id, qstart, sphere)
);
CREATE TABLE IF NOT EXISTS day_gratitude (
    id         BIGSERIAL PRIMARY KEY,
    user_id    BIGINT REFERENCES users(id) ON DELETE CASCADE,
    day        DATE NOT NULL,
    text       TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS day_gratitude_user ON day_gratitude(user_id, day);
CREATE TABLE IF NOT EXISTS day_notes (
    id         BIGSERIAL PRIMARY KEY,
    user_id    BIGINT REFERENCES users(id) ON DELETE CASCADE,
    cat        TEXT NOT NULL,
    text       TEXT NOT NULL,
    done       BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS day_notes_user ON day_notes(user_id, cat);
ALTER TABLE day_notes ADD COLUMN IF NOT EXISTS done_at TIMESTAMPTZ;
ALTER TABLE users ADD COLUMN IF NOT EXISTS lang TEXT NOT NULL DEFAULT 'ru';
ALTER TABLE users ADD COLUMN IF NOT EXISTS den_trial_used BOOLEAN NOT NULL DEFAULT FALSE;
CREATE TABLE IF NOT EXISTS plan_pdfs (
    id         BIGSERIAL PRIMARY KEY,
    user_id    BIGINT REFERENCES users(id) ON DELETE CASCADE,
    name       TEXT,
    bd         DATE,
    lang       TEXT NOT NULL DEFAULT 'ru',
    months     INT NOT NULL DEFAULT 12,
    start      DATE NOT NULL,
    label      TEXT,
    status     TEXT NOT NULL,
    file_id    TEXT,
    pages      INT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE day_notes ADD COLUMN IF NOT EXISTS hidden BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS paid_from DATE;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS last_plan DATE;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS plan_key TEXT;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS fb_done BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS sub_id TEXT;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS sub_cancel BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS sub_reminded DATE;
CREATE TABLE IF NOT EXISTS day_goals (
    user_id  BIGINT REFERENCES users(id) ON DELETE CASCADE,
    period   DATE NOT NULL,
    idx      INT NOT NULL,
    text     TEXT NOT NULL,
    done     BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (user_id, period, idx)
);
CREATE TABLE IF NOT EXISTS day_week (
    user_id  BIGINT REFERENCES users(id) ON DELETE CASCADE,
    week     DATE NOT NULL,
    good     TEXT,
    improve  TEXT,
    energy   TEXT,
    PRIMARY KEY (user_id, week)
);
CREATE TABLE IF NOT EXISTS day_feedback (
    user_id     BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    liked       TEXT,
    inconvenient TEXT,
    recommend   TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS day_log (
    user_id  BIGINT REFERENCES users(id) ON DELETE CASCADE,
    day      DATE NOT NULL,
    grat     INT NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, day)
);
CREATE TABLE IF NOT EXISTS events (
    id       BIGSERIAL PRIMARY KEY,
    user_id  BIGINT REFERENCES users(id) ON DELETE CASCADE,
    at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    kind     TEXT NOT NULL,
    detail   TEXT
);
CREATE INDEX IF NOT EXISTS events_user ON events(user_id, at);
CREATE INDEX IF NOT EXISTS events_at ON events(at);
CREATE TABLE IF NOT EXISTS consult_choice (
    user_id    BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    product    TEXT,
    choice     TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS day_bgoal (
    id         BIGSERIAL PRIMARY KEY,
    user_id    BIGINT REFERENCES users(id) ON DELETE CASCADE,
    m1         DATE NOT NULL,
    m2         DATE NOT NULL,
    text       TEXT NOT NULL,
    measure    TEXT,
    why        TEXT,
    have       TEXT,
    obstacle   TEXT,
    status     TEXT NOT NULL DEFAULT 'active',
    valued     TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS day_bgoal_user ON day_bgoal(user_id, status);
CREATE TABLE IF NOT EXISTS day_gstage (
    goal_id  BIGINT REFERENCES day_bgoal(id) ON DELETE CASCADE,
    month    DATE NOT NULL,
    text     TEXT,
    result   TEXT,
    keep     TEXT,
    PRIMARY KEY (goal_id, month)
);
CREATE TABLE IF NOT EXISTS day_gweek (
    user_id  BIGINT REFERENCES users(id) ON DELETE CASCADE,
    week     DATE NOT NULL,
    goal_id  BIGINT,
    text     TEXT,
    measure  TEXT,
    obstacle TEXT,
    result   TEXT,
    helped   TEXT,
    hindered TEXT,
    PRIMARY KEY (user_id, week)
);
CREATE TABLE IF NOT EXISTS day_gstep (
    user_id  BIGINT REFERENCES users(id) ON DELETE CASCADE,
    week     DATE NOT NULL,
    idx      INT NOT NULL,
    text     TEXT NOT NULL,
    prio     INT,
    kind     TEXT,
    day      DATE,
    done     BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (user_id, week, idx)
);
CREATE INDEX IF NOT EXISTS day_gstep_day ON day_gstep(user_id, day);
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS plan_wd INT;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS step_days TEXT;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS g_help INT NOT NULL DEFAULT 0;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS g_intro BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE day_gstep ADD COLUMN IF NOT EXISTS seq INT;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS day_when TEXT NOT NULL DEFAULT 'am';
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS mode TEXT NOT NULL DEFAULT 'norm';
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS prev_mode TEXT;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS opts TEXT;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS mode_asked BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS last_act DATE;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS checkin_at DATE;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS trial_ask BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS mfb_done BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS del_warn DATE;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS old_goals TEXT;
ALTER TABLE day_users ADD COLUMN IF NOT EXISTS rkb BOOLEAN NOT NULL DEFAULT FALSE;
"""


class DB:
    def __init__(self, url):
        # Neon добавляет channel_binding=require — asyncpg этот параметр не понимает, убираем
        import re
        url = re.sub(r"[?&]channel_binding=[^&]*", "", url).replace("?&", "?")
        self.url = url
        self.pool = None

    async def connect(self):
        # min_size=0 и закрытие простаивающих соединений через 60 с: база Neon может «заснуть»
        # через 5 минут без запросов, и у бота не остаётся «мёртвых» соединений
        self.pool = await asyncpg.create_pool(self.url, min_size=0, max_size=5,
                                              max_inactive_connection_lifetime=60)
        async with self.pool.acquire() as c:
            await c.execute(SCHEMA)
        if not await self.get_setting("events_since"):
            from datetime import datetime, timezone
            await self.set_setting("events_since", datetime.now(timezone.utc).isoformat())

    # --- журнал событий (для статистики) ---
    async def ev(self, uid, kind, detail=None):
        try:
            await self.pool.execute("INSERT INTO events(user_id,kind,detail) VALUES($1,$2,$3)", uid, kind,
                                    None if detail is None else str(detail)[:300])
        except Exception:
            pass

    async def close(self):
        if self.pool:
            await self.pool.close()

    # --- «Мой день» ---
    async def day_user(self, uid):
        return await self.pool.fetchrow("SELECT d.*, COALESCE(u.lang, 'ru') AS lang FROM day_users d LEFT JOIN users u ON u.id=d.user_id "
                                     "WHERE d.user_id=$1", uid)

    async def day_create(self, uid):
        r = await self.pool.execute("INSERT INTO day_users(user_id) VALUES($1) ON CONFLICT DO NOTHING", uid)
        if r.endswith("1"):
            await self.ev(uid, "den_open")

    async def day_set(self, uid, **kw):
        keys = list(kw)
        sets = ", ".join(f"{k}=${i+2}" for i, k in enumerate(keys))
        await self.pool.execute(f"UPDATE day_users SET {sets} WHERE user_id=$1", uid, *[kw[k] for k in keys])
        if kw.get("trial_until"):
            await self.ev(uid, "den_trial", f"{kw['trial_until']:%d.%m.%Y}")
        if kw.get("paid_until") and "plan_key" in kw:
            await self.ev(uid, "den_paid", f"{kw.get('plan_key')} до {kw['paid_until']:%d.%m.%Y}")
        if kw.get("sub_cancel") is True:
            await self.ev(uid, "sub_cancel")
        if "sub_id" in kw and kw["sub_id"] is None and "plan_key" in kw:
            await self.ev(uid, "sub_end")

    async def day_active_users(self):
        return await self.pool.fetch("SELECT d.*, COALESCE(u.lang, 'ru') AS lang FROM day_users d LEFT JOIN users u ON u.id=d.user_id "
                                     "WHERE d.active AND d.bd IS NOT NULL")

    async def day_all_users(self):
        return await self.pool.fetch("SELECT d.*, COALESCE(u.lang, 'ru') AS lang FROM day_users d LEFT JOIN users u ON u.id=d.user_id "
                                     "ORDER BY d.created_at")

    async def day_tasks(self, uid, day):
        return await self.pool.fetch("SELECT * FROM day_tasks WHERE user_id=$1 AND day=$2 ORDER BY idx", uid, day)

    async def day_add_task(self, uid, day, idx, text, prio=None):
        await self.pool.execute("INSERT INTO day_tasks(user_id,day,idx,text,prio) VALUES($1,$2,$3,$4,$5) ON CONFLICT DO NOTHING",
                                uid, day, idx, text, prio)

    async def day_tasks_range(self, uid, d1, d2):
        return await self.pool.fetch("SELECT * FROM day_tasks WHERE user_id=$1 AND day BETWEEN $2 AND $3 ORDER BY day, idx",
                                     uid, d1, d2)

    async def day_tasks_first(self, uid):
        return await self.pool.fetchval("SELECT min(day) FROM day_tasks WHERE user_id=$1", uid)

    async def day_tasks_total(self, uid, until):
        return await self.pool.fetchrow("SELECT count(*) AS n, count(*) FILTER (WHERE done) AS done FROM day_tasks "
                                        "WHERE user_id=$1 AND day <= $2", uid, until)

    async def day_qgoals(self, uid, qstart):
        return await self.pool.fetch("SELECT * FROM day_qgoals WHERE user_id=$1 AND qstart=$2 ORDER BY sphere", uid, qstart)

    async def day_qgoal_set(self, uid, qstart, sphere, text):
        await self.pool.execute("""INSERT INTO day_qgoals(user_id,qstart,sphere,text) VALUES($1,$2,$3,$4)
                                   ON CONFLICT (user_id,qstart,sphere) DO UPDATE SET text=$4, done=FALSE""", uid, qstart, sphere, text)

    async def day_qgoal_toggle(self, uid, qstart, sphere):
        await self.pool.execute("UPDATE day_qgoals SET done = NOT done WHERE user_id=$1 AND qstart=$2 AND sphere=$3", uid, qstart, sphere)

    async def day_qgoals_all(self, uid):
        return await self.pool.fetch("SELECT * FROM day_qgoals WHERE user_id=$1 ORDER BY qstart, sphere", uid)

    async def day_grat_add(self, uid, day, texts):
        for t in texts:
            await self.pool.execute("INSERT INTO day_gratitude(user_id,day,text) VALUES($1,$2,$3)", uid, day, t)

    async def day_grat_range(self, uid, d1, d2):
        return await self.pool.fetch("SELECT * FROM day_gratitude WHERE user_id=$1 AND day BETWEEN $2 AND $3 ORDER BY day, id",
                                     uid, d1, d2)

    async def day_grat_first(self, uid):
        return await self.pool.fetchval("SELECT min(day) FROM day_gratitude WHERE user_id=$1", uid)

    async def day_grat_total(self, uid):
        return await self.pool.fetchval("SELECT count(*) FROM day_gratitude WHERE user_id=$1", uid)

    async def note_add(self, uid, cat, texts):
        for t in texts:
            await self.pool.execute("INSERT INTO day_notes(user_id,cat,text) VALUES($1,$2,$3)", uid, cat, t)
        await self.ev(uid, "den_note", cat)

    async def notes(self, uid, cat):
        return await self.pool.fetch("SELECT * FROM day_notes WHERE user_id=$1 AND cat=$2 AND NOT hidden ORDER BY id", uid, cat)

    async def notes_counts(self, uid):
        rows = await self.pool.fetch("SELECT cat, count(*) AS n FROM day_notes WHERE user_id=$1 AND NOT done AND NOT hidden GROUP BY cat", uid)
        return {r["cat"]: r["n"] for r in rows}

    async def notes_all(self, uid):
        return await self.pool.fetch("SELECT * FROM day_notes WHERE user_id=$1 ORDER BY id", uid)

    async def notes_views(self, uid, since):
        return await self.pool.fetchrow("SELECT count(*) AS n, max(at) AS last FROM events "
                                        "WHERE user_id=$1 AND kind='den_notes_view' AND at >= $2", uid, since)

    async def note_toggle(self, uid, nid):
        await self.pool.execute("UPDATE day_notes SET done = NOT done, done_at = CASE WHEN done THEN NULL ELSE now() END "
                                "WHERE user_id=$1 AND id=$2", uid, nid)

    async def notes_clear_done(self, uid, cat):
        return await self.pool.execute("UPDATE day_notes SET hidden=TRUE WHERE user_id=$1 AND cat=$2 AND done", uid, cat)

    async def day_set_done(self, uid, day, idx, done):
        await self.pool.execute("UPDATE day_tasks SET done=$4 WHERE user_id=$1 AND day=$2 AND idx=$3", uid, day, idx, done)

    async def day_toggle(self, uid, day, idx):
        await self.pool.execute("UPDATE day_tasks SET done = NOT done WHERE user_id=$1 AND day=$2 AND idx=$3", uid, day, idx)

    async def day_reset(self, uid):
        await self.ev(uid, "den_reset")
        for t in ("day_gstep", "day_gweek", "day_bgoal", "day_tasks", "day_goals", "day_qgoals", "day_lgoals", "day_goal_skip", "day_week", "day_feedback", "day_log", "day_gratitude", "day_notes", "plan_pdfs", "day_users"):
            await self.pool.execute(f"DELETE FROM {t} WHERE user_id=$1", uid)

    async def day_goals(self, uid, period):
        return await self.pool.fetch("SELECT * FROM day_goals WHERE user_id=$1 AND period=$2 ORDER BY idx", uid, period)

    # --- цели: полгода и год, «без целей», очистка ---
    async def day_lgoals(self, uid, h, period):
        return await self.pool.fetch("SELECT * FROM day_lgoals WHERE user_id=$1 AND horizon=$2 AND period=$3 ORDER BY idx", uid, h, period)

    async def day_lgoal_add(self, uid, h, period, idx, text):
        await self.pool.execute("INSERT INTO day_lgoals(user_id,horizon,period,idx,text) VALUES($1,$2,$3,$4,$5) ON CONFLICT DO NOTHING",
                                uid, h, period, idx, text)

    async def day_lgoal_toggle(self, uid, h, period, idx):
        await self.pool.execute("UPDATE day_lgoals SET done = NOT done WHERE user_id=$1 AND horizon=$2 AND period=$3 AND idx=$4",
                                uid, h, period, idx)

    async def day_goals_clear(self, uid, h, period):
        if h == "m":
            await self.pool.execute("DELETE FROM day_goals WHERE user_id=$1 AND period=$2", uid, period)
        elif h == "q":
            await self.pool.execute("DELETE FROM day_qgoals WHERE user_id=$1 AND qstart=$2", uid, period)
        else:
            await self.pool.execute("DELETE FROM day_lgoals WHERE user_id=$1 AND horizon=$2 AND period=$3", uid, h, period)

    async def day_goal_skip(self, uid, h, period, on=True):
        if on:
            await self.pool.execute("INSERT INTO day_goal_skip VALUES($1,$2,$3) ON CONFLICT DO NOTHING", uid, h, period)
        else:
            await self.pool.execute("DELETE FROM day_goal_skip WHERE user_id=$1 AND horizon=$2 AND period=$3", uid, h, period)

    async def day_goal_skipped(self, uid, h, period):
        return bool(await self.pool.fetchval("SELECT 1 FROM day_goal_skip WHERE user_id=$1 AND horizon=$2 AND period=$3", uid, h, period))

    async def day_goal_toggle(self, uid, period, idx):
        await self.pool.execute("UPDATE day_goals SET done = NOT done WHERE user_id=$1 AND period=$2 AND idx=$3", uid, period, idx)

    async def day_goals_range(self, uid, d1, d2):
        return await self.pool.fetch("SELECT * FROM day_goals WHERE user_id=$1 AND period BETWEEN $2 AND $3 ORDER BY period, idx", uid, d1, d2)

    async def day_qgoals_range(self, uid, d1, d2):
        return await self.pool.fetch("SELECT * FROM day_qgoals WHERE user_id=$1 AND qstart BETWEEN $2 AND $3 ORDER BY qstart, sphere", uid, d1, d2)

    async def day_add_goal(self, uid, period, idx, text):
        await self.pool.execute("INSERT INTO day_goals(user_id,period,idx,text) VALUES($1,$2,$3,$4) ON CONFLICT DO NOTHING",
                                uid, period, idx, text)

    # --- 🎯 Мои цели: большая цель, этапы по месяцам, цели недель, шаги ---
    async def bgoal_active(self, uid):
        return await self.pool.fetchrow("SELECT * FROM day_bgoal WHERE user_id=$1 AND status='active' ORDER BY id DESC LIMIT 1", uid)

    async def bgoals_all(self, uid):
        return await self.pool.fetch("SELECT * FROM day_bgoal WHERE user_id=$1 ORDER BY id", uid)

    async def bgoal_create(self, uid, m1, m2, **kw):
        await self.pool.execute("UPDATE day_bgoal SET status='closed' WHERE user_id=$1 AND status='active'", uid)
        gid = await self.pool.fetchval("INSERT INTO day_bgoal(user_id,m1,m2,text) VALUES($1,$2,$3,$4) RETURNING id",
                                       uid, m1, m2, kw.pop("text"))
        if kw:
            await self.bgoal_set(gid, **kw)
        await self.ev(uid, "goal_set", f"{m1:%m.%Y}–{m2:%m.%Y}")
        return gid

    async def bgoal_set(self, gid, **kw):
        keys = list(kw)
        sets = ", ".join(f"{k}=${i+2}" for i, k in enumerate(keys))
        await self.pool.execute(f"UPDATE day_bgoal SET {sets} WHERE id=$1", gid, *[kw[k] for k in keys])

    async def gstages(self, gid):
        return await self.pool.fetch("SELECT * FROM day_gstage WHERE goal_id=$1 ORDER BY month", gid)

    async def gstage_set(self, gid, month, **kw):
        await self.pool.execute("INSERT INTO day_gstage(goal_id,month) VALUES($1,$2) ON CONFLICT DO NOTHING", gid, month)
        keys = list(kw)
        sets = ", ".join(f"{k}=${i+3}" for i, k in enumerate(keys))
        await self.pool.execute(f"UPDATE day_gstage SET {sets} WHERE goal_id=$1 AND month=$2", gid, month, *[kw[k] for k in keys])

    async def gweek(self, uid, week):
        return await self.pool.fetchrow("SELECT * FROM day_gweek WHERE user_id=$1 AND week=$2", uid, week)

    async def gweek_set(self, uid, week, **kw):
        await self.pool.execute("INSERT INTO day_gweek(user_id,week) VALUES($1,$2) ON CONFLICT DO NOTHING", uid, week)
        keys = list(kw)
        sets = ", ".join(f"{k}=${i+3}" for i, k in enumerate(keys))
        await self.pool.execute(f"UPDATE day_gweek SET {sets} WHERE user_id=$1 AND week=$2", uid, week, *[kw[k] for k in keys])

    async def gweeks(self, uid, d1, d2):
        return await self.pool.fetch("SELECT * FROM day_gweek WHERE user_id=$1 AND week BETWEEN $2 AND $3 ORDER BY week", uid, d1, d2)

    async def gsteps(self, uid, week):
        return await self.pool.fetch("SELECT * FROM day_gstep WHERE user_id=$1 AND week=$2 ORDER BY idx", uid, week)

    async def gstep_add(self, uid, week, idx, text):
        await self.pool.execute("INSERT INTO day_gstep(user_id,week,idx,text) VALUES($1,$2,$3,$4) ON CONFLICT DO NOTHING",
                                uid, week, idx, text)

    async def gstep_set(self, uid, week, idx, **kw):
        keys = list(kw)
        sets = ", ".join(f"{k}=${i+4}" for i, k in enumerate(keys))
        await self.pool.execute(f"UPDATE day_gstep SET {sets} WHERE user_id=$1 AND week=$2 AND idx=$3", uid, week, idx,
                                *[kw[k] for k in keys])

    async def gsteps_clear(self, uid, week):
        await self.pool.execute("DELETE FROM day_gstep WHERE user_id=$1 AND week=$2", uid, week)

    async def gsteps_on(self, uid, day):
        return await self.pool.fetch("SELECT * FROM day_gstep WHERE user_id=$1 AND day=$2 ORDER BY prio NULLS LAST, idx", uid, day)

    async def gsteps_range(self, uid, d1, d2):
        return await self.pool.fetch("SELECT * FROM day_gstep WHERE user_id=$1 AND week BETWEEN $2 AND $3 ORDER BY week, idx", uid, d1, d2)

    async def den_usage(self, d1, since):
        """Сколько людей пользовались функциями «Мой день» с даты d1."""
        f = self.pool.fetchrow
        r = {}
        r["tasks"] = await f("SELECT count(DISTINCT user_id) AS u, count(*) AS n, count(*) FILTER (WHERE done) AS done, "
                             "count(DISTINCT user_id) FILTER (WHERE done) AS ud FROM day_tasks WHERE day >= $1 AND day <= current_date", d1)
        r["grat"] = await f("SELECT count(DISTINCT user_id) AS u, count(*) AS n, count(DISTINCT (user_id, day)) AS ud "
                            "FROM day_gratitude WHERE day >= $1", d1)
        r["notes"] = await f("SELECT count(DISTINCT user_id) AS u, count(*) AS n FROM day_notes WHERE created_at >= $1", since)
        r["goals"] = await f("SELECT count(*) AS n FROM day_bgoal WHERE created_at >= $1", since)
        r["steps"] = await f("SELECT count(DISTINCT user_id) AS u, count(*) AS n, count(*) FILTER (WHERE done) AS done "
                             "FROM day_gstep WHERE day >= $1 AND day <= current_date", d1)
        r["ev"] = await self.pool.fetch("SELECT kind, detail, count(*) AS n, count(DISTINCT user_id) AS u FROM events "
                                        "WHERE at >= $1 AND (kind IN ('den_btn','den_pause','den_unpause','goal_week_plan','lang')) "
                                        "GROUP BY 1,2", since)
        r["active"] = await self.pool.fetchval(
            "SELECT count(DISTINCT user_id) FROM ("
            " SELECT user_id FROM day_tasks WHERE day >= $1 AND day <= current_date"
            " UNION SELECT user_id FROM day_gratitude WHERE day >= $1"
            " UNION SELECT user_id FROM day_notes WHERE created_at >= $2"
            " UNION SELECT user_id FROM events WHERE at >= $2 AND kind = 'den_btn') x", d1, since)
        return r

    async def den_fit_data(self, d1, d2):
        """Дела и шаги к цели за прошедшие дни, с датой рождения: для /den_fit."""
        t = await self.pool.fetch("SELECT t.user_id, t.day, t.done, d.bd FROM day_tasks t JOIN day_users d ON d.user_id=t.user_id "
                                  "WHERE d.bd IS NOT NULL AND t.day >= $1 AND t.day <= $2", d1, d2)
        s = await self.pool.fetch("SELECT s.user_id, s.day, s.kind, s.done, d.bd FROM day_gstep s JOIN day_users d ON d.user_id=s.user_id "
                                  "WHERE d.bd IS NOT NULL AND s.day IS NOT NULL AND s.kind IS NOT NULL AND s.day >= $1 AND s.day <= $2", d1, d2)
        return t, s

    async def den_usage_people(self, d1, since):
        """По каждому человеку «Мой день»: дела, отметки, благодарности, заметки, шаги к цели, кнопки, последний день."""
        return await self.pool.fetch("""
            SELECT d.user_id, d.name, d.trial_until, d.paid_until, d.plan_key, d.active, COALESCE(u.lang,'ru') AS lang,
              (SELECT count(*) FROM day_tasks t WHERE t.user_id=d.user_id AND t.day BETWEEN $1 AND current_date) AS tasks,
              (SELECT count(*) FROM day_tasks t WHERE t.user_id=d.user_id AND t.day BETWEEN $1 AND current_date AND t.done) AS done,
              (SELECT count(DISTINCT t.day) FROM day_tasks t WHERE t.user_id=d.user_id AND t.day BETWEEN $1 AND current_date) AS tdays,
              (SELECT count(*) FROM day_gratitude g WHERE g.user_id=d.user_id AND g.day >= $1) AS grat,
              (SELECT count(DISTINCT g.day) FROM day_gratitude g WHERE g.user_id=d.user_id AND g.day >= $1) AS gdays,
              (SELECT count(*) FROM day_notes n WHERE n.user_id=d.user_id AND n.created_at >= $2) AS notes,
              (SELECT count(*) FROM day_bgoal b WHERE b.user_id=d.user_id AND b.status='active') AS goal,
              (SELECT count(*) FROM day_gstep s WHERE s.user_id=d.user_id AND s.day BETWEEN $1 AND current_date) AS steps,
              (SELECT count(*) FROM day_gstep s WHERE s.user_id=d.user_id AND s.day BETWEEN $1 AND current_date AND s.done) AS sdone,
              (SELECT string_agg(e.detail || ' ' || e.n, ', ' ORDER BY e.n DESC) FROM
                 (SELECT detail, count(*) AS n FROM events WHERE user_id=d.user_id AND kind='den_btn' AND at >= $2
                  GROUP BY detail) e) AS btns,
              GREATEST((SELECT max(t.day) FROM day_tasks t WHERE t.user_id=d.user_id AND t.day <= current_date),
                       (SELECT max(g.day) FROM day_gratitude g WHERE g.user_id=d.user_id),
                       (SELECT max(n.created_at)::date FROM day_notes n WHERE n.user_id=d.user_id),
                       (SELECT max(e.at)::date FROM events e WHERE e.user_id=d.user_id AND e.kind='den_btn')) AS last
            FROM day_users d LEFT JOIN users u ON u.id=d.user_id
            WHERE d.bd IS NOT NULL ORDER BY d.created_at""", d1, since)

    async def day_trial_stats(self, uid, d1, d2):
        """Итог пробной недели: дела, отметки, благодарности, заметки."""
        t = await self.pool.fetch("SELECT day, done FROM day_tasks WHERE user_id=$1 AND day BETWEEN $2 AND $3", uid, d1, d2)
        g = await self.pool.fetchval("SELECT count(*) FROM day_gratitude WHERE user_id=$1 AND day BETWEEN $2 AND $3", uid, d1, d2)
        n = await self.pool.fetchval("SELECT count(*) FROM day_notes WHERE user_id=$1 AND created_at::date BETWEEN $2 AND $3", uid, d1, d2)
        return t, g, n

    async def trial_used(self, uid):
        return bool(await self.pool.fetchval("SELECT den_trial_used FROM users WHERE id=$1", uid))

    async def day_forget(self, uid):
        """Удалить данные «Мой день», оставив отметку, что пробная неделя уже была."""
        await self.pool.execute("UPDATE users SET den_trial_used=TRUE WHERE id=$1", uid)
        await self.day_reset(uid)

    async def old_goals_users(self):
        """Кто записал что-то в старых целях (месяц, квартал, полгода, год): для /den_oldgoals."""
        return await self.pool.fetch(
            "SELECT u.user_id, u.name, COALESCE(g.n,0) AS m, COALESCE(q.n,0) AS q, COALESCE(l.n,0) AS l, "
            "GREATEST(g.last, q.last, l.last) AS last FROM day_users u "
            "LEFT JOIN (SELECT user_id, count(*) n, max(period) last FROM day_goals GROUP BY user_id) g ON g.user_id=u.user_id "
            "LEFT JOIN (SELECT user_id, count(*) n, max(qstart) last FROM day_qgoals GROUP BY user_id) q ON q.user_id=u.user_id "
            "LEFT JOIN (SELECT user_id, count(*) n, max(period) last FROM day_lgoals GROUP BY user_id) l ON l.user_id=u.user_id "
            "WHERE COALESCE(g.n,0)+COALESCE(q.n,0)+COALESCE(l.n,0) > 0 ORDER BY u.name")

    async def old_goals_any(self, uid):
        return bool(await self.pool.fetchval(
            "SELECT (SELECT count(*) FROM day_goals WHERE user_id=$1) + (SELECT count(*) FROM day_qgoals WHERE user_id=$1)"
            " + (SELECT count(*) FROM day_lgoals WHERE user_id=$1)", uid))

    async def day_week_set(self, uid, week, **kw):
        await self.pool.execute("INSERT INTO day_week(user_id,week) VALUES($1,$2) ON CONFLICT DO NOTHING", uid, week)
        keys = list(kw)
        sets = ", ".join(f"{k}=${i+3}" for i, k in enumerate(keys))
        await self.pool.execute(f"UPDATE day_week SET {sets} WHERE user_id=$1 AND week=$2", uid, week, *[kw[k] for k in keys])

    async def day_week_stats(self, uid, d1, d2):
        t = await self.pool.fetchrow("SELECT count(*) AS n, count(*) FILTER (WHERE done) AS done FROM day_tasks "
                                     "WHERE user_id=$1 AND day BETWEEN $2 AND $3", uid, d1, d2)
        g = await self.pool.fetchval("SELECT coalesce(sum(grat),0) FROM day_log WHERE user_id=$1 AND day BETWEEN $2 AND $3", uid, d1, d2)
        return t["n"], t["done"], g

    async def day_fb_set(self, uid, **kw):
        if kw.get("recommend"):
            await self.ev(uid, "feedback", kw["recommend"])
        await self.pool.execute("INSERT INTO day_feedback(user_id) VALUES($1) ON CONFLICT DO NOTHING", uid)
        keys = list(kw)
        sets = ", ".join(f"{k}=${i+2}" for i, k in enumerate(keys))
        await self.pool.execute(f"UPDATE day_feedback SET {sets} WHERE user_id=$1", uid, *[kw[k] for k in keys])

    async def day_fb(self, uid):
        return await self.pool.fetchrow("SELECT * FROM day_feedback WHERE user_id=$1", uid)

    async def day_fb_all(self):
        return await self.pool.fetch("SELECT f.*, d.name FROM day_feedback f LEFT JOIN day_users d USING(user_id) ORDER BY f.created_at")

    async def day_grat(self, uid, day, n):
        await self.pool.execute("""INSERT INTO day_log(user_id,day,grat) VALUES($1,$2,$3)
                                   ON CONFLICT (user_id,day) DO UPDATE SET grat=EXCLUDED.grat""", uid, day, n)

    # --- пользователи ---
    async def upsert_user(self, uid, first_name, username, source=None):
        new = await self.pool.fetchval(
            """INSERT INTO users (id, first_name, username, source) VALUES ($1,$2,$3,$4)
               ON CONFLICT (id) DO UPDATE SET first_name=$2, username=$3,
                 stopped=FALSE, last_seen=now(),
                 source=COALESCE(users.source, EXCLUDED.source)
               RETURNING (xmax = 0)""",
            uid, first_name, username, source)
        if new:
            await self.ev(uid, "new", source)
        elif source:
            await self.ev(uid, "start", source)

    async def get_user(self, uid):
        return await self.pool.fetchrow("SELECT * FROM users WHERE id=$1", uid)

    async def set_consent(self, uid, value):
        await self.pool.execute("UPDATE users SET news_consent=$2 WHERE id=$1", uid, value)
        await self.ev(uid, "news_yes" if value else "news_no")

    async def stop_user(self, uid):
        r = await self.pool.execute("UPDATE users SET stopped=TRUE WHERE id=$1 AND stopped=FALSE", uid)
        if r.endswith("1"):
            await self.ev(uid, "stop")

    async def plan_create(self, uid, name, bd, lang, months, start, label, status):
        await self.ev(uid, "pdf_order", f"{months} {lang}")
        return await self.pool.fetchval(
            "INSERT INTO plan_pdfs(user_id,name,bd,lang,months,start,label,status) VALUES($1,$2,$3,$4,$5,$6,$7,$8) RETURNING id",
            uid, name, bd, lang, months, start, label, status)

    async def plan_get(self, oid):
        return await self.pool.fetchrow("SELECT * FROM plan_pdfs WHERE id=$1", oid)

    async def plan_waiting(self, uid):
        return await self.pool.fetch("SELECT * FROM plan_pdfs WHERE user_id=$1 AND status='wait_bd' ORDER BY id", uid)

    async def plan_last(self, uid):
        return await self.pool.fetchrow("SELECT * FROM plan_pdfs WHERE user_id=$1 ORDER BY id DESC LIMIT 1", uid)

    async def plan_set(self, oid, **kw):
        cols = list(kw)
        await self.pool.execute(f"UPDATE plan_pdfs SET {', '.join(f'{c}=${i + 2}' for i, c in enumerate(cols))} WHERE id=$1",
                                oid, *[kw[c] for c in cols])

    async def voice_stats(self):
        return await self.pool.fetchrow(
            "SELECT count(*) AS n, count(DISTINCT user_id) AS users, "
            "count(*) FILTER (WHERE at >= now() - interval '30 days') AS n30 FROM events WHERE kind='voice'")

    async def get_lang(self, uid):
        return await self.pool.fetchval("SELECT lang FROM users WHERE id=$1", uid) or "ru"

    async def set_lang(self, uid, lang):
        await self.pool.execute("UPDATE users SET lang=$2 WHERE id=$1", uid, lang)
        await self.ev(uid, "lang", lang)

    async def delete_user(self, uid):
        await self.pool.execute("DELETE FROM users WHERE id=$1", uid)

    async def news_recipients(self):
        rows = await self.pool.fetch(
            "SELECT id FROM users WHERE news_consent IS TRUE AND stopped IS FALSE AND lang <> 'de'")
        return [r["id"] for r in rows]

    async def news_unregistered(self):
        """Согласившиеся на новости, которые не записаны ни на один предстоящий эфир."""
        rows = await self.pool.fetch(
            """SELECT u.id FROM users u
               WHERE u.news_consent IS TRUE AND u.stopped IS FALSE AND u.lang <> 'de'
                 AND NOT EXISTS (SELECT 1 FROM registrations r JOIN webinars w ON w.id=r.webinar_id
                                 WHERE r.user_id=u.id AND w.starts_at > now())""")
        return [r["id"] for r in rows]

    async def user_registrations(self, uid):
        """Предстоящие эфиры, на которые записан пользователь."""
        return await self.pool.fetch(
            """SELECT w.* FROM registrations r JOIN webinars w ON w.id=r.webinar_id
               WHERE r.user_id=$1 AND w.starts_at > now() ORDER BY w.starts_at""", uid)

    async def stats(self):
        return await self.pool.fetchrow(
            """SELECT count(*) AS total,
                      count(*) FILTER (WHERE news_consent IS TRUE AND NOT stopped) AS subscribed,
                      count(*) FILTER (WHERE stopped) AS stopped,
                      count(*) FILTER (WHERE created_at > now() - interval '7 days') AS week
               FROM users""")

    async def sources(self):
        return await self.pool.fetch(
            "SELECT COALESCE(source,'—') AS source, count(*) AS n FROM users GROUP BY 1 ORDER BY 2 DESC")

    # --- эфиры ---
    async def add_webinar(self, starts_at, title):
        return await self.pool.fetchval(
            "INSERT INTO webinars (starts_at, title) VALUES ($1,$2) RETURNING id", starts_at, title)

    async def set_link(self, wid, link):
        r = await self.pool.execute("UPDATE webinars SET link=$2 WHERE id=$1", wid, link)
        return r.endswith("1")

    async def delete_webinar(self, wid):
        r = await self.pool.execute("DELETE FROM webinars WHERE id=$1", wid)
        return r.endswith("1")

    async def webinars(self):
        return await self.pool.fetch(
            """SELECT w.*, (SELECT count(*) FROM registrations r WHERE r.webinar_id=w.id) AS regs
               FROM webinars w ORDER BY starts_at""")

    async def upcoming_webinars(self, limit=8):
        return await self.pool.fetch(
            "SELECT * FROM webinars WHERE starts_at > now() ORDER BY starts_at LIMIT $1", limit)

    async def next_webinar(self):
        return await self.pool.fetchrow(
            "SELECT * FROM webinars WHERE starts_at > now() ORDER BY starts_at LIMIT 1")

    async def get_webinar(self, wid):
        return await self.pool.fetchrow("SELECT * FROM webinars WHERE id=$1", wid)

    async def register(self, uid, wid):
        r = await self.pool.execute(
            "INSERT INTO registrations (user_id, webinar_id) VALUES ($1,$2) ON CONFLICT DO NOTHING",
            uid, wid)
        if r.endswith("1"):
            await self.ev(uid, "reg", wid)
        return r.endswith("1")

    async def unregister(self, uid, wid):
        await self.pool.execute(
            "DELETE FROM registrations WHERE user_id=$1 AND webinar_id=$2", uid, wid)
        await self.ev(uid, "unreg", wid)

    async def registrants_full(self, wid):
        return await self.pool.fetch(
            """SELECT u.id, u.first_name, u.username, u.source, u.stopped, r.created_at
               FROM registrations r JOIN users u ON u.id=r.user_id
               WHERE r.webinar_id=$1 ORDER BY r.created_at""", wid)

    async def users_by_ids(self, ids):
        return await self.pool.fetch("SELECT id, first_name, username FROM users WHERE id = ANY($1::bigint[])", list(ids))

    async def registrants(self, wid):
        rows = await self.pool.fetch(
            """SELECT u.id FROM registrations r JOIN users u ON u.id=r.user_id
               WHERE r.webinar_id=$1 AND u.stopped IS FALSE""", wid)
        return [r["id"] for r in rows]

    async def due_reminders(self):
        """Эфиры, по которым пора отправить напоминание: (webinar, kind)."""
        out = []
        for kind, delta in (("sent_24h", "24 hours"), ("sent_1h", "1 hour"), ("sent_10m", "10 minutes")):
            rows = await self.pool.fetch(
                f"""SELECT * FROM webinars WHERE NOT {kind}
                    AND now() >= starts_at - interval '{delta}' AND now() < starts_at""")
            out += [(r, kind) for r in rows]
        return out

    async def mark_sent(self, wid, kind):
        assert kind in ("sent_24h", "sent_1h", "sent_10m")
        # если пропустили более раннее напоминание (бот был выключен) — не шлём его задним числом
        extra = {"sent_1h": ", sent_24h=TRUE", "sent_10m": ", sent_24h=TRUE, sent_1h=TRUE"}.get(kind, "")
        await self.pool.execute(f"UPDATE webinars SET {kind}=TRUE{extra} WHERE id=$1", wid)

    # --- настройки, отзывы, «был на эфире» ---
    async def get_setting(self, key, default=None):
        v = await self.pool.fetchval("SELECT value FROM settings WHERE key=$1", key)
        return v if v is not None else default

    async def set_setting(self, key, value):
        await self.pool.execute(
            "INSERT INTO settings (key, value) VALUES ($1,$2) "
            "ON CONFLICT (key) DO UPDATE SET value=$2", key, value)

    async def add_review(self, uid, text):
        await self.ev(uid, "review")
        return await self.pool.fetchval(
            "INSERT INTO reviews (user_id, text) VALUES ($1,$2) RETURNING id", uid, text)

    async def set_review_consent(self, rid, uid, consent):
        r = await self.pool.execute(
            "UPDATE reviews SET consent=$3 WHERE id=$1 AND user_id=$2", rid, uid, consent)
        return r.endswith("1")

    async def last_reviews(self, n=10):
        return await self.pool.fetch(
            """SELECT r.id, r.text, r.consent, r.created_at, u.first_name, u.username
               FROM reviews r JOIN users u ON u.id=r.user_id ORDER BY r.id DESC LIMIT $1""", n)

    async def mark_attended(self, uid):
        await self.pool.execute(
            "INSERT INTO attended (user_id) VALUES ($1) ON CONFLICT DO NOTHING", uid)
        await self.ev(uid, "attended")

    async def due_review_reminders(self):
        rows = await self.pool.fetch(
            """SELECT a.user_id FROM attended a JOIN users u ON u.id=a.user_id
               WHERE NOT a.reminded AND NOT u.stopped AND a.created_at < now() - interval '20 hours'
                 AND NOT EXISTS (SELECT 1 FROM reviews r WHERE r.user_id=a.user_id)""")
        return [r["user_id"] for r in rows]

    async def mark_review_reminded(self, uids):
        await self.pool.execute("UPDATE attended SET reminded=TRUE WHERE user_id = ANY($1::bigint[])", uids)

    async def counts_extra(self):
        return await self.pool.fetchrow(
            "SELECT (SELECT count(*) FROM attended) AS attended, (SELECT count(*) FROM reviews) AS reviews")

    # --- выбор консультанта после оплаты ---
    async def set_consult(self, uid, product, choice):
        await self.pool.execute(
            """INSERT INTO consult_choice (user_id, product, choice) VALUES ($1,$2,$3)
               ON CONFLICT (user_id) DO UPDATE SET product=$2, choice=$3, created_at=now()""",
            uid, product, choice)
        await self.ev(uid, "consult", f"{product}: {choice}")

    async def last_consults(self, n=20):
        return await self.pool.fetch(
            """SELECT c.user_id, c.product, c.choice, c.created_at, u.first_name, u.username
               FROM consult_choice c JOIN users u ON u.id=c.user_id
               ORDER BY c.created_at DESC LIMIT $1""", n)

    # --- статистика ---
    async def events_period(self, since):
        return await self.pool.fetch("SELECT kind, detail, count(*) AS n FROM events WHERE at >= $1 GROUP BY 1,2", since)

    async def last_events(self, n=30):
        return await self.pool.fetch(
            """SELECT e.*, u.first_name, u.username FROM events e LEFT JOIN users u ON u.id=e.user_id
               ORDER BY e.at DESC LIMIT $1""", n)

    async def user_events(self, uid):
        return await self.pool.fetch("SELECT * FROM events WHERE user_id=$1 ORDER BY at", uid)

    async def user_history(self, uid):
        """Старые записи (до появления журнала): регистрации на эфиры, «был на эфире», отзывы, «Мой день», консультации."""
        return await self.pool.fetch(
            """SELECT r.created_at AS at, 'reg' AS kind, r.webinar_id::text AS detail FROM registrations r WHERE r.user_id=$1
               UNION ALL SELECT created_at, 'attended', NULL FROM attended WHERE user_id=$1
               UNION ALL SELECT created_at, 'review', NULL FROM reviews WHERE user_id=$1
               UNION ALL SELECT created_at, 'den_open', NULL FROM day_users WHERE user_id=$1
               UNION ALL SELECT created_at, 'consult', product || ': ' || choice FROM consult_choice WHERE user_id=$1""", uid)

    async def counts_since(self, since):
        return await self.pool.fetchrow(
            """SELECT (SELECT count(*) FROM users WHERE created_at >= $1) AS new_users,
                      (SELECT count(*) FROM registrations WHERE created_at >= $1) AS regs,
                      (SELECT count(*) FROM attended WHERE created_at >= $1) AS attended,
                      (SELECT count(*) FROM reviews WHERE created_at >= $1) AS reviews,
                      (SELECT count(*) FROM day_users WHERE created_at >= $1 AND bd IS NOT NULL) AS den_users""", since)

    async def export_users(self):
        return await self.pool.fetch(
            """SELECT u.*, d.name AS den_name, d.bd AS den_bd, d.created_at AS den_since, d.trial_until, d.paid_until,
                      d.plan_key, d.plan_pdf, d.sub_id, d.sub_cancel, d.active AS den_active,
                      (SELECT string_agg(to_char(w.starts_at AT TIME ZONE 'Europe/Berlin','DD.MM'), ', ' ORDER BY w.starts_at)
                         FROM registrations r JOIN webinars w ON w.id=r.webinar_id WHERE r.user_id=u.id) AS webinars,
                      EXISTS(SELECT 1 FROM attended a WHERE a.user_id=u.id) AS was_live,
                      (SELECT count(*) FROM reviews r WHERE r.user_id=u.id) AS n_reviews,
                      c.product AS consult_product, c.choice AS consult_choice,
                      f.liked, f.inconvenient, f.recommend
               FROM users u LEFT JOIN day_users d ON d.user_id=u.id
               LEFT JOIN consult_choice c ON c.user_id=u.id LEFT JOIN day_feedback f ON f.user_id=u.id
               ORDER BY u.created_at""")

    async def export_events(self):
        return await self.pool.fetch(
            """SELECT e.at, e.user_id, u.first_name, u.username, e.kind, e.detail
               FROM events e LEFT JOIN users u ON u.id=e.user_id ORDER BY e.at""")
