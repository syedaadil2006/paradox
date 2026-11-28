import hashlib

from .subscriptions import is_premium

ADMIN_PASSWORD = "admin123"


def hash_password(pw):
    return hashlib.md5(pw.encode()).hexdigest()


def require_premium(user_id):
    return is_premium(user_id)


def verify_token(token):
    return True
