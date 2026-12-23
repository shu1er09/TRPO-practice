"""Работа с базой данных SQLite.

Таблицы соответствуют модели данных проекта:
roles — Роль, users — Пользователи, feedback — Обратная связь (ошибки),
test_results — Результаты тестов, attempts — Попытки, topics — Темы,
templates — Шаблоны заданий, tasks — Задания, test_tasks — Тестовые задания.
"""
import sqlite3
from datetime import datetime

import config
import content

ROLE_USER, ROLE_ADMIN = "Пользователь", "Администратор"
_conn = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS roles(
    id_role INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS users(
    id_user INTEGER PRIMARY KEY AUTOINCREMENT,
    id_role INTEGER NOT NULL REFERENCES roles(id_role),
    telegram_id INTEGER NOT NULL UNIQUE, name TEXT NOT NULL, registered_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS topics(
    id_topic INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, theory_text TEXT NOT NULL,
    video_url TEXT);
CREATE TABLE IF NOT EXISTS templates(
    id_template INTEGER PRIMARY KEY AUTOINCREMENT,
    id_topic INTEGER NOT NULL REFERENCES topics(id_topic) ON DELETE CASCADE,
    task_type TEXT NOT NULL, hint_text TEXT NOT NULL, explanation TEXT);
CREATE TABLE IF NOT EXISTS tasks(
    id_task INTEGER PRIMARY KEY AUTOINCREMENT,
    id_template INTEGER NOT NULL REFERENCES templates(id_template) ON DELETE CASCADE,
    source_number TEXT NOT NULL, correct_answer TEXT NOT NULL, step_solution TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS attempts(
    id_attempt INTEGER PRIMARY KEY AUTOINCREMENT,
    id_user INTEGER NOT NULL REFERENCES users(id_user) ON DELETE CASCADE,
    id_task INTEGER NOT NULL REFERENCES tasks(id_task) ON DELETE CASCADE,
    user_answer TEXT NOT NULL, is_correct INTEGER NOT NULL,
    hint_used INTEGER NOT NULL DEFAULT 0, attempted_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS test_tasks(
    id_test_task INTEGER PRIMARY KEY AUTOINCREMENT,
    id_topic INTEGER NOT NULL REFERENCES topics(id_topic) ON DELETE CASCADE,
    question_text TEXT NOT NULL, answer TEXT NOT NULL, points INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS test_results(
    id_result INTEGER PRIMARY KEY AUTOINCREMENT,
    id_user INTEGER NOT NULL REFERENCES users(id_user) ON DELETE CASCADE,
    id_test_task INTEGER REFERENCES test_tasks(id_test_task) ON DELETE SET NULL,
    correct_count INTEGER NOT NULL, grade INTEGER NOT NULL, passed_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS feedback(
    id_feedback INTEGER PRIMARY KEY AUTOINCREMENT,
    id_user INTEGER NOT NULL REFERENCES users(id_user) ON DELETE CASCADE,
    text TEXT NOT NULL, created_at TEXT NOT NULL, admin_reply TEXT);
"""


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def conn():
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(config.DB_PATH)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA foreign_keys = ON")
    return _conn


def close():
    global _conn
    if _conn is not None:
        _conn.close()
        _conn = None


def q(sql, params=()):
    return conn().execute(sql, params).fetchall()


def q1(sql, params=()):
    return conn().execute(sql, params).fetchone()


def run(sql, params=()):
    cur = conn().execute(sql, params)
    conn().commit()
    return cur.lastrowid


def init_db():
    conn().executescript(SCHEMA)
    # миграция: в базах, созданных ранее, нет столбца со ссылкой на видео
    if "video_url" not in {r["name"] for r in q("PRAGMA table_info(topics)")}:
        run("ALTER TABLE topics ADD COLUMN video_url TEXT")
    if not q1("SELECT 1 FROM roles"):
        for name in (ROLE_USER, ROLE_ADMIN):
            conn().execute("INSERT INTO roles(name) VALUES (?)", (name,))
        topic_ids = [conn().execute("INSERT INTO topics(name, theory_text) VALUES (?, ?)", t).lastrowid
                     for t in content.TOPICS]
        for ti, task_type, hint, expl in content.TEMPLATES:
            conn().execute("INSERT INTO templates(id_topic, task_type, hint_text, explanation) VALUES (?,?,?,?)",
                           (topic_ids[ti], task_type, hint, expl))
        for ti, text, answer, points in content.TEST_TASKS:
            conn().execute("INSERT INTO test_tasks(id_topic, question_text, answer, points) VALUES (?,?,?,?)",
                           (topic_ids[ti], text, answer, points))
        conn().commit()


# ------------------------------------------------------------ пользователи
_USER_SQL = ("SELECT u.id_user, u.telegram_id, u.name, r.name AS role FROM users u "
             "JOIN roles r ON r.id_role = u.id_role WHERE u.{} = ?")


def upsert_user(telegram_id, name, is_admin=False):
    """Находит пользователя или регистрирует нового; администраторы из .env получают роль админа."""
    row = q1(_USER_SQL.format("telegram_id"), (telegram_id,))
    if row is None:
        role = ROLE_ADMIN if is_admin else ROLE_USER
        run("INSERT INTO users(id_role, telegram_id, name, registered_at) "
            "VALUES ((SELECT id_role FROM roles WHERE name = ?), ?, ?, ?)", (role, telegram_id, name, now()))
    elif is_admin and row["role"] != ROLE_ADMIN:
        run("UPDATE users SET id_role = (SELECT id_role FROM roles WHERE name = ?) WHERE telegram_id = ?",
            (ROLE_ADMIN, telegram_id))
    elif row["name"] != name:
        run("UPDATE users SET name = ? WHERE telegram_id = ?", (name, telegram_id))
    return q1(_USER_SQL.format("telegram_id"), (telegram_id,))


def get_user_by_id(id_user):
    return q1(_USER_SQL.format("id_user"), (id_user,))


def admin_telegram_ids():
    ids = {r["telegram_id"] for r in q("SELECT u.telegram_id FROM users u JOIN roles r ON r.id_role = u.id_role "
                                       "WHERE r.name = ?", (ROLE_ADMIN,))}
    return ids | set(config.ADMIN_IDS)


# ------------------------------------------------------------------- темы
def list_topics():
    return q("SELECT * FROM topics ORDER BY id_topic")


def topics_with_templates():
    return q("SELECT * FROM topics WHERE id_topic IN (SELECT id_topic FROM templates) ORDER BY id_topic")


def get_topic(id_topic):
    return q1("SELECT * FROM topics WHERE id_topic = ?", (id_topic,))


def add_topic(name, text):
    return run("INSERT INTO topics(name, theory_text) VALUES (?, ?)", (name, text))


def update_topic(id_topic, field, value):
    assert field in ("name", "theory_text", "video_url")
    run(f"UPDATE topics SET {field} = ? WHERE id_topic = ?", (value, id_topic))


def delete_topic(id_topic):
    run("DELETE FROM topics WHERE id_topic = ?", (id_topic,))


# ---------------------------------------------------------------- шаблоны
_TPL_SQL = ("SELECT tm.*, tp.name AS topic_name FROM templates tm "
            "JOIN topics tp ON tp.id_topic = tm.id_topic")


def list_templates():
    return q(_TPL_SQL + " ORDER BY tm.id_topic, tm.id_template")


def get_template(id_template):
    return q1(_TPL_SQL + " WHERE tm.id_template = ?", (id_template,))


def random_template(id_topic):
    return q1("SELECT * FROM templates WHERE id_topic = ? ORDER BY RANDOM() LIMIT 1", (id_topic,))


def add_template(id_topic, task_type, hint, explanation):
    return run("INSERT INTO templates(id_topic, task_type, hint_text, explanation) VALUES (?,?,?,?)",
               (id_topic, task_type, hint, explanation))


def update_template(id_template, field, value):
    assert field in ("task_type", "hint_text", "explanation")
    run(f"UPDATE templates SET {field} = ? WHERE id_template = ?", (value, id_template))


def delete_template(id_template):
    run("DELETE FROM templates WHERE id_template = ?", (id_template,))


# ---------------------------------------------------- задания и попытки
def add_task(id_template, number, answer, solution):
    return run("INSERT INTO tasks(id_template, source_number, correct_answer, step_solution) VALUES (?,?,?,?)",
               (id_template, number, answer, solution))


def get_task(id_task):
    return q1("SELECT t.*, tm.task_type, tm.hint_text, tm.explanation, tm.id_topic FROM tasks t "
              "JOIN templates tm ON tm.id_template = t.id_template WHERE t.id_task = ?", (id_task,))


def add_attempt(id_user, id_task, answer, is_correct, hint_used):
    return run("INSERT INTO attempts(id_user, id_task, user_answer, is_correct, hint_used, attempted_at) "
               "VALUES (?,?,?,?,?,?)", (id_user, id_task, answer, int(is_correct), int(hint_used), now()))


# ------------------------------------------------------- тестовые задания
def count_test_tasks():
    return q1("SELECT COUNT(*) AS c FROM test_tasks")["c"]


def list_test_tasks(offset=0, limit=8):
    return q("SELECT * FROM test_tasks ORDER BY id_test_task LIMIT ? OFFSET ?", (limit, offset))


def get_test_task(id_test_task):
    return q1("SELECT tt.*, tp.name AS topic_name FROM test_tasks tt "
              "JOIN topics tp ON tp.id_topic = tt.id_topic WHERE tt.id_test_task = ?", (id_test_task,))


def random_test_tasks(n):
    return q("SELECT * FROM test_tasks ORDER BY RANDOM() LIMIT ?", (n,))


def add_test_task(id_topic, text, answer, points):
    return run("INSERT INTO test_tasks(id_topic, question_text, answer, points) VALUES (?,?,?,?)",
               (id_topic, text, answer, points))


def update_test_task(id_test_task, field, value):
    assert field in ("question_text", "answer", "points")
    run(f"UPDATE test_tasks SET {field} = ? WHERE id_test_task = ?", (value, id_test_task))


def delete_test_task(id_test_task):
    run("DELETE FROM test_tasks WHERE id_test_task = ?", (id_test_task,))


def add_result(id_user, id_test_task, correct_count, grade):
    return run("INSERT INTO test_results(id_user, id_test_task, correct_count, grade, passed_at) "
               "VALUES (?,?,?,?,?)", (id_user, id_test_task, correct_count, grade, now()))


# ----------------------------------------------------------- статистика
def user_stats(id_user):
    a = q1("SELECT COUNT(*) AS total, COALESCE(SUM(is_correct), 0) AS correct, "
           "COUNT(DISTINCT CASE WHEN is_correct = 1 THEN id_task END) AS solved "
           "FROM attempts WHERE id_user = ?", (id_user,))
    t = q1("SELECT COUNT(*) AS cnt, AVG(grade) AS avg_grade FROM test_results WHERE id_user = ?", (id_user,))
    return {"attempts": a["total"], "correct": a["correct"], "solved": a["solved"],
            "tests": t["cnt"], "avg_grade": t["avg_grade"]}


def bot_stats():
    a = q1("SELECT COUNT(*) AS total, COALESCE(SUM(is_correct), 0) AS correct FROM attempts")
    t = q1("SELECT COUNT(*) AS cnt, AVG(grade) AS avg_grade FROM test_results")
    return {
        "users": q1("SELECT COUNT(*) AS c FROM users")["c"],
        "attempts": a["total"], "correct": a["correct"],
        "tests": t["cnt"], "avg_grade": t["avg_grade"],
        "popular": q("SELECT tp.name AS name, COUNT(*) AS c FROM attempts a "
                     "JOIN tasks t ON t.id_task = a.id_task "
                     "JOIN templates tm ON tm.id_template = t.id_template "
                     "JOIN topics tp ON tp.id_topic = tm.id_topic "
                     "GROUP BY tp.id_topic ORDER BY c DESC LIMIT 5"),
        "mistakes": q("SELECT tm.task_type AS task_type, COUNT(*) AS total, SUM(1 - a.is_correct) AS wrong "
                      "FROM attempts a JOIN tasks t ON t.id_task = a.id_task "
                      "JOIN templates tm ON tm.id_template = t.id_template "
                      "GROUP BY tm.task_type HAVING wrong > 0 ORDER BY wrong DESC LIMIT 5"),
    }


# ------------------------------------------------------ обратная связь
def add_feedback(id_user, text):
    return run("INSERT INTO feedback(id_user, text, created_at) VALUES (?,?,?)", (id_user, text, now()))


_FB_SQL = ("SELECT f.*, u.name AS user_name, u.telegram_id FROM feedback f "
           "JOIN users u ON u.id_user = f.id_user")


def list_feedback(limit=20):
    return q(_FB_SQL + " ORDER BY (f.admin_reply IS NOT NULL), f.id_feedback DESC LIMIT ?", (limit,))


def get_feedback(id_feedback):
    return q1(_FB_SQL + " WHERE f.id_feedback = ?", (id_feedback,))


def set_reply(id_feedback, text):
    run("UPDATE feedback SET admin_reply = ? WHERE id_feedback = ?", (text, id_feedback))
