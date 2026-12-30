"""Small environment helpers shared by the local suite."""

import math
import os


def positive_number(name: str, default: float) -> float:
    message = f"{name} must be a positive, finite number"
    try:
        value = float(os.getenv(name, str(default)))
    except ValueError:
        raise ValueError(message) from None
    if not math.isfinite(value) or value <= 0:
        raise ValueError(message)
    return value
