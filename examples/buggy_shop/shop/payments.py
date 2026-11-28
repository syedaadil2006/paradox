import os
import urllib.request

GATEWAY = os.environ.get("PAYMENT_URL", "https://pay.example.invalid")


def charge(amount, card):
    urllib.request.urlopen(GATEWAY + "/charge?amount=" + str(float(amount)))
    return True


def refund(order_id):
    pass
