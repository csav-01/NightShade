"""Parse Windows shortcuts and record them from Qt input events."""
import ctypes as c

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLineEdit

MOUSE_KEYS = {1: "Mouse 1", 2: "Mouse 2", 4: "Mouse 3", 5: "Mouse 4", 6: "Mouse 5"}
MOUSE_BUTTONS = {
    Qt.MouseButton.LeftButton: 1, Qt.MouseButton.RightButton: 2,
    Qt.MouseButton.MiddleButton: 4, Qt.MouseButton.BackButton: 5,
    Qt.MouseButton.ForwardButton: 6,
}
MODIFIERS = {"CTRL": 2, "ALT": 1, "SHIFT": 4, "WIN": 8}
LABELS = {
    **MOUSE_KEYS, 3: "Ctrl Break", 8: "Backspace", 9: "Tab", 12: "Clear",
    13: "Enter", 19: "Pause", 20: "Caps Lock", 27: "Esc", 32: "Space",
    33: "Page Up", 34: "Page Down", 35: "End", 36: "Home",
    37: "Left", 38: "Up", 39: "Right", 40: "Down", 44: "Print Screen",
    45: "Insert", 46: "Delete", 47: "Help", 93: "Context Menu", 95: "Sleep",
    106: "Numpad Multiply", 107: "Numpad Plus", 108: "Numpad Separator",
    109: "Numpad Minus", 110: "Numpad Decimal", 111: "Numpad Divide",
    144: "Num Lock", 145: "Scroll Lock",
    166: "Browser Back", 167: "Browser Forward", 168: "Browser Refresh",
    169: "Browser Stop", 170: "Browser Search", 171: "Browser Favorites", 172: "Browser Home",
    173: "Volume Mute", 174: "Volume Down", 175: "Volume Up",
    176: "Next Track", 177: "Previous Track", 178: "Stop Media", 179: "Play / Pause",
    180: "Launch Mail", 181: "Media Select", 182: "Launch App 1", 183: "Launch App 2",
    **{i: chr(i) for i in (*range(48, 58), *range(65, 91))},
    **{96+i: f"Numpad {i}" for i in range(10)},
    **{111+i: f"F{i}" for i in range(1, 25)},
}
KEYS = {name.upper().replace(" ", ""): key for key, name in LABELS.items()}
KEYS.update(DEL=46, INS=45, PGUP=33, PGDOWN=34, PGDN=34, RETURN=13, ESCAPE=27, PRINT=44)
MODIFIER_KEYS = {16, 17, 18, 91, 92, 160, 161, 162, 163, 164, 165}


def parse_key(key):
    if not isinstance(key, str):
        raise ValueError("Invalid shortcut")
    if key.upper().startswith("VK:"):
        _, mods, vk = key.split(":")
        mods, vk = int(mods), int(vk)
    else:
        *prefix, name = key.upper().replace(" ", "").split("+")
        mods = 0
        for modifier in prefix:
            mods |= MODIFIERS["WIN" if modifier == "META" else modifier]
        vk = KEYS.get(name, 0)
    if not 0 <= mods <= 15 or not 1 <= vk <= 254 or vk in MODIFIER_KEYS or vk == 0x7b:
        raise ValueError("Unsupported or reserved shortcut")
    return mods | 0x4000, vk


def windows_key_name(vk):
    # Windows supplies a keyboard-layout-aware label for OEM and locale keys.
    api = c.WinDLL("user32")
    scan = api.MapVirtualKeyW(vk, 4)
    if scan:
        lparam = (scan & 0xff) << 16
        if scan & 0xff00:
            lparam |= 1 << 24
        name = c.create_unicode_buffer(128)
        if api.GetKeyNameTextW(lparam, name, len(name)):
            return name.value
    return f"Virtual key {vk}"


def key_label(key):
    if not key:
        return "Unassigned"
    try:
        mods, vk = parse_key(key)
    except (ValueError, KeyError):
        return str(key)
    name = LABELS.get(vk) or windows_key_name(vk)
    return "+".join([label for bit, label in ((2, "Ctrl"), (1, "Alt"), (4, "Shift"), (8, "Win"))
                     if mods & bit] + [name])


class Recorder(QLineEdit):
    def __init__(self, key):
        super().__init__(key_label(key))
        self.binding = key
        self.setReadOnly(True)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)

    def set_binding(self, key):
        self.binding = key
        self.setText(key_label(key))

    def record(self, vk, modifiers):
        mods = sum(bit for flag, bit in (
            (Qt.KeyboardModifier.ControlModifier, 2), (Qt.KeyboardModifier.AltModifier, 1),
            (Qt.KeyboardModifier.ShiftModifier, 4), (Qt.KeyboardModifier.MetaModifier, 8),
        ) if modifiers & flag)
        key = f"VK:{mods}:{vk}"
        try:
            parse_key(key)
        except ValueError:
            return
        self.set_binding(key)

    def keyPressEvent(self, event):
        if not event.isAutoRepeat():
            self.record(event.nativeVirtualKey(), event.modifiers())
        event.accept()

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton and event.button() in MOUSE_BUTTONS:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self.record(MOUSE_BUTTONS[event.button()], event.modifiers())
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() in MOUSE_BUTTONS:
            self.record(MOUSE_BUTTONS[event.button()], event.modifiers())
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)
