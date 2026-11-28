"""SQLite persistence: index, cache, memory, run accounting, baselines."""
import json
import sqlite3
import time
from pathlib import Path

SCHEMA = """
create table if not exists files(path text primary key, hash text, size int, lang text,
  symbols text, imports text, error text);
create table if not exists cache(key text primary key, value text, created real);
create table if not exists memory(id text primary key, created real, project text, files text,
  symbols text, description text, evidence text, resolution text, status text, applies text,
  pattern text, valid int default 1);
create table if not exists runs(id integer primary key autoincrement, ts real, capability text,
  cache_hit int, duration real, est_tokens int, raw_tokens int, files_total int, files_reparsed int);
create table if not exists baseline(name text, fid text, primary key(name, fid));
create table if not exists kv(k text primary key, v text);
"""


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        ign = path.parent / ".gitignore"
        if not ign.exists():
            ign.write_text("*\n")  # self-ignoring: no user file is modified
        self.path = path
        try:
            self._open()
        except sqlite3.DatabaseError:
            # Corrupted DB: keep it for inspection, start fresh. Never lose data silently.
            self.db.close()  # Windows cannot rename an open file
            path.rename(path.with_suffix(f".corrupt-{int(time.time())}"))
            self.recovered = True
            self._open()

    def _open(self):
        self.recovered = getattr(self, "recovered", False)
        self.db = sqlite3.connect(self.path)
        self.db.execute("pragma quick_check").fetchone()
        self.db.executescript(SCHEMA)

    def q(self, sql, args=()):
        cur = self.db.execute(sql, args)
        self.db.commit()
        return cur.fetchall()

    def cache_get(self, key):
        r = self.q("select value from cache where key=?", (key,))
        return json.loads(r[0][0]) if r else None

    def cache_put(self, key, value):
        self.q("insert or replace into cache values(?,?,?)", (key, json.dumps(value), time.time()))

    def cache_clear(self):
        n = self.q("select count(*) from cache")[0][0]
        self.q("delete from cache")
        return n

    def kv_get(self, k):
        r = self.q("select v from kv where k=?", (k,))
        return r[0][0] if r else None

    def kv_put(self, k, v):
        self.q("insert or replace into kv values(?,?)", (k, v))
