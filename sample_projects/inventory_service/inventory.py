"""Sample inventory & SKU management service for TestForge coverage demos."""

import re


def validate_sku(sku: str) -> bool:
    return bool(re.match(r"^[A-Z]{2,4}-\d{4,6}$", sku.strip()))


def compute_reorder_quantity(current_stock: int, min_threshold: int, target_capacity: int) -> int:
    if current_stock < 0 or min_threshold < 0 or target_capacity <= min_threshold:
        raise ValueError("Invalid inventory thresholds")
    if current_stock >= min_threshold:
        return 0
    return target_capacity - current_stock
