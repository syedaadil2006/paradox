from . import discounts, subscriptions  # noqa: F401  (register routes)
from .auth import require_premium
from .framework import app
from .payments import charge
from .reports import dashboard_stats


@app.route("/admin/delete_user", methods=["POST"])
def delete_user(user_id):
    return {"deleted": user_id}


@app.route("/stats")
def stats():
    return dashboard_stats()


@app.route("/checkout", methods=["POST"])
def checkout(user_id, amount, card):
    if not require_premium(user_id):
        amount = amount * 1.1
    try:
        charge(amount, card)
    except Exception:
        pass
    return {"ok": True}


def send_receipt(email):
    pass


if __name__ == "__main__":
    print(sorted(app.routes))
