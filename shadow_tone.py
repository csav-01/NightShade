"""Independent tone curve for shadow, haze, and highlight controls."""
import math

SHADOW_CONTROLS = ("Shadow lift", "Reduce haze", "Reduce lamp glare")
SHADOW_DEFAULTS = (45, 30, 0)


def smoothstep(low, high, value):
    t = max(0.0, min(1.0, (value - low) / (high - low)))
    return t * t * (3.0 - 2.0 * t)


def display_tone(level, shadows, haze, glare):
    """Map SDR display values while preserving zero and isolating bright pixels."""
    shadow_weight = max(0.0, 1.0 - level / 0.48) ** 2
    lift = 0.60 * shadows * math.sqrt(level) * shadow_weight * smoothstep(0, 0.025, level)
    haze_weight = max(0.0, 1.0 - level / 0.70) ** 2
    contrast = 0.75 * haze * level * haze_weight
    shoulder = 0.20 * glare * smoothstep(0.62, 1.0, level)
    return max(0.0, min(1.0, level + lift - contrast - shoulder))


