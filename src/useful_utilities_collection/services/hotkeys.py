"""Translate the first Qt key combination for the keyboard library."""

KEY_NAMES = {
    "meta": "win",
    "ins": "insert",
    "del": "delete",
    "pgup": "page up",
    "pgdn": "page down",
    "return": "enter",
}


def keyboard_sequence(sequence: str, fallback: str) -> str:
    if not sequence:
        return fallback
    keys = sequence.partition(",")[0].lower().split("+")
    return "+".join(KEY_NAMES.get(key.strip(), key.strip()) for key in keys)
