"""Sample authentication microservice logic for TestForge execution & coverage demos."""

import hashlib
import hmac
import time


def hash_api_secret(secret: str, salt: str = "testforge") -> str:
    if len(secret) < 8:
        raise ValueError("Secret must be at least 8 characters")
    return hashlib.pbkdf2_hmac("sha256", secret.encode(), salt.encode(), 1000).hex()


def verify_hmac_token(secret: str, payload: str, signature: str) -> bool:
    expected = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def is_account_locked(failed_attempts: int, last_failed_epoch: float, now_epoch: float | None = None) -> bool:
    now = now_epoch if now_epoch is not None else time.time()
    if failed_attempts < 5:
        return False
    return (now - last_failed_epoch) < 900
