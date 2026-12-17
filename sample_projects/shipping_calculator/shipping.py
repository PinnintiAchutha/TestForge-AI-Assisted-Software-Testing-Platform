"""Sample shipping calculator for TestForge execution & coverage."""


def compute_shipping_cost(weight_kg: float, express: bool = False) -> float:
    if weight_kg <= 0:
        raise ValueError("Weight must be positive")
    base = 5.0 if weight_kg <= 2.0 else (12.0 if weight_kg <= 10.0 else 12.0 + (weight_kg - 10.0) * 1.5)
    return round(base * (1.8 if express else 1.0), 2)
