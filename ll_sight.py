"""Display tone preset inspired by the LL optic comparison."""

MODE = "LL Sight"
SCOPE_CONTROLS = (
    ("Scope shadow lift", "Shadows", 38),
    ("Cool tint", "ll_cool_tint", 100),
    ("Scope strength", "Master intensity", 100),
)

PRESET = {
    "mode": MODE,
    "clarity_layer": False,
    "Gamma": 130,
    "Brightness": 0,
    "Contrast": 100,
    "Shadows": 38,
    "Green intensity": 0,
    "Curve shadows": 61,
    "Curve midtones": 42,
    "Curve highlights": 40,
}


def shadow_gain(level, channel, strength=1):
    # Fade the cyan bias out before the bright part of the tone curve.
    weight = max(0.0, 1.0 - level / 0.65) ** 2
    return 1.0 - (0.35, 0.0, 0.06)[channel] * weight * strength
