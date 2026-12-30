import sqlite3, os, json
from contextlib import contextmanager
PATH = os.getenv("DB_PATH", "agency.db")
SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, run_id TEXT, agent TEXT, input TEXT,
 output TEXT DEFAULT '', status TEXT, error TEXT DEFAULT '', created TEXT DEFAULT CURRENT_TIMESTAMP, finished TEXT);
CREATE TABLE IF NOT EXISTS approvals(id INTEGER PRIMARY KEY, plugin TEXT, payload TEXT,
 status TEXT DEFAULT 'pending', result TEXT DEFAULT '', created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS clients(id INTEGER PRIMARY KEY, name TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY, name TEXT, client_id INTEGER REFERENCES clients(id), status TEXT DEFAULT 'active');
CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY, kind TEXT CHECK(kind IN('income','expense')),
 paise INTEGER CHECK(paise>0), note TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, event TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
"""
@contextmanager
def connect():
    c = sqlite3.connect(PATH, timeout=20)
    c.row_factory = sqlite3.Row
    try:
        with c:
            yield c
    finally:
        c.close()
def run(sql, *a):
    with connect() as c:
        cur = c.execute(sql, a)
        return cur.lastrowid if sql.lstrip().upper().startswith("INSERT") else cur.rowcount
def rows(sql, *a):
    with connect() as c:
        return [dict(r) for r in c.execute(sql, a)]
def init():
    with connect() as c:
        c.executescript(SCHEMA)
def stopped():
    return bool(rows("SELECT 1 FROM settings WHERE key='stop' AND value='1'"))
def audit(event):
    run("INSERT INTO audit(event) VALUES(?)", event)
