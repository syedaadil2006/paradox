import sqlite3

from .framework import app

SCHEMA = "CREATE TABLE IF NOT EXISTS subscriptions (user_id INTEGER, plan TEXT)"
ACTIVE = {}


def is_premium(user_id):
    return ACTIVE.get(user_id) == "premium"


def subscribe(db, user_id, plan):
    ACTIVE[user_id] = plan
    db.execute("INSERT INTO orders (user_id, item) VALUES (?, ?)", (user_id, "plan:" + plan))


@app.route("/apply", methods=["POST"])
def apply_plan(user_id, plan):
    return subscribe(sqlite3.connect(":memory:"), user_id, plan)
