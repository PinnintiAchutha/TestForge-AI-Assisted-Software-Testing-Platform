"""Sample e-commerce promo & inventory module."""


def apply_promo_discount(cart_total: float, discount_percent: float, vip_member: bool = False) -> float:
    if cart_total < 0:
        raise ValueError("Cart total cannot be negative")
    if discount_percent < 0 or discount_percent > 40:
        raise ValueError("Promo discount must be between 0% and 40%")
    effective_pct = discount_percent + (5.0 if vip_member else 0.0)
    effective_pct = min(effective_pct, 45.0)
    return round(cart_total * (1.0 - effective_pct / 100.0), 2)


def reserve_stock(available: int, requested: int) -> int:
    if requested <= 0:
        raise ValueError("Requested quantity must be positive")
    if requested > available:
        raise ValueError("Insufficient stock")
    return available - requested
