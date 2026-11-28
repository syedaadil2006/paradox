from .framework import app


def apply_discount(db, order_id, code):
    # TODO: prevent the same code being applied twice
    db.execute(f"UPDATE orders SET discount = '{code}' WHERE id = {order_id}")


@app.route("/apply", methods=["POST"])
def apply_code(order_id, code):
    return apply_discount(None, order_id, code)
