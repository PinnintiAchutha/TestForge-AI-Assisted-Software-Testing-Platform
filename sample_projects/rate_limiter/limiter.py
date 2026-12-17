"""Sample token-bucket rate limiter for TestForge coverage demos."""


class TokenBucket:
    def __init__(self, capacity: int, refill_per_second: float) -> None:
        if capacity <= 0 or refill_per_second <= 0:
            raise ValueError("Capacity and refill rate must be positive")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.tokens = float(capacity)
        self.last_ts = 0.0

    def allow(self, now_ts: float, cost: int = 1) -> bool:
        if self.last_ts == 0.0:
            self.last_ts = now_ts
        elapsed = max(0.0, now_ts - self.last_ts)
        self.tokens = min(float(self.capacity), self.tokens + elapsed * self.refill_per_second)
        self.last_ts = now_ts
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False
