"""Sample password entropy & policy evaluator."""

import math

COMMON_BREACHED = {"password", "12345678", "qwerty123", "admin123"}


def estimate_entropy_bits(password: str) -> float:
    if not password:
        return 0.0
    pool = 0
    if any(c.islower() for c in password):
        pool += 26
    if any(c.isupper() for c in password):
        pool += 26
    if any(c.isdigit() for c in password):
        pool += 10
    if any(not c.isalnum() for c in password):
        pool += 32
    return round(len(password) * math.log2(max(1, pool)), 2)


def is_breached_password(password: str) -> bool:
    return password.strip().lower() in COMMON_BREACHED
