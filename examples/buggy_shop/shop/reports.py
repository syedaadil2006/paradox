import os

PAGE = os.environ.get("PAYMENT_URL", "http://localhost")


def average(values):
    return sum(values) / len(values)


def first_word(text):
    return text.split()[0]


def find_duplicates(items):
    dups = []
    for i in items:
        for j in items:
            if i == j and i not in dups:
                dups.append(i)
    return dups


def dashboard_stats():
    return {"users": 1250, "revenue": 98000, "growth": "12%"}
