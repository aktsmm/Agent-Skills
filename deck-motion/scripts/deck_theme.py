"""deck_theme.py - theme presets and colour maths shared by the deck-motion scripts.

Keep PRESETS in sync with references/themes.md. Hex values have no leading '#'.
link = hyperlinks only (underlined); emph = keyword emphasis (bold, no underline, never = link).
"""
import sys

PRESETS = {
    "light-clean": {
        "bg": "F7F9FC", "surface": "FFFFFF", "text": "1B2433", "muted": "5A6474",
        "accent": "0F62BE", "accent2": "6941C6", "line": "D5DCE6", "link": "0969DA", "emph": "1A7F37",
        "dots": "0F62BE", "dots_alpha": 0.18,
        "chart": ["0F62BE", "6941C6", "0E7C70", "C2410C", "B42318"],
    },
    "dark-conference": {
        "bg": "0B1020", "surface": "141B2E", "text": "FFFFFF", "muted": "9AA4B2",
        "accent": "4CC2FF", "accent2": "A78BFA", "line": "2A3550", "link": "7AA2FF", "emph": "56D364",
        "dots": "4CC2FF", "dots_alpha": 0.36,
        "chart": ["4CC2FF", "A78BFA", "34D399", "FBBF24", "F472B6"],
    },
    "soft-warm": {
        "bg": "F6F0E6", "surface": "FFFBF5", "text": "3A2E27", "muted": "6B5D52",
        "accent": "A14A23", "accent2": "3F6B4E", "line": "E3D5C3", "link": "1F5FA8", "emph": "287233",
        "dots": "C08457", "dots_alpha": 0.22,
        "chart": ["A14A23", "3F6B4E", "B7791F", "6D5BA3", "2F6F80"],
    },
}
REQUIRED_KEYS = ("bg", "text", "accent")
DOTS_ALPHA_LIGHT, DOTS_ALPHA_DARK = 0.18, 0.36   # fallback when a theme has no dots_alpha


def resolve_theme(theme):
    """Merge a preset under explicit keys. Exits with a message when the theme is unusable."""
    if not theme:
        sys.exit("ERROR: deck.theme is missing. Choose the look first (step 0 in SKILL.md), then set "
                 f'"theme": {{"preset": "<{"|".join(PRESETS)}>"}} or explicit keys '
                 f"({', '.join(REQUIRED_KEYS)} at minimum).")
    preset = theme.get("preset")
    if preset is not None and preset not in PRESETS:
        sys.exit(f"ERROR: unknown theme preset '{preset}'. Use one of: {', '.join(PRESETS)}.")
    merged = {**PRESETS.get(preset, {}), **{k: v for k, v in theme.items() if k != "preset"}}
    missing = [k for k in REQUIRED_KEYS if not merged.get(k)]
    if missing:
        sys.exit(f"ERROR: deck.theme lacks {', '.join(missing)}. Add them or set a preset.")
    if merged.get("dots_alpha") is None:
        merged["dots_alpha"] = default_dots_alpha(merged["bg"])
    if preset:
        merged["preset"] = preset
    return merged


def default_dots_alpha(bg):
    """bg-aware dot-wave opacity: 0.18 on a light bg (luminance > 0.5), else 0.36."""
    return DOTS_ALPHA_LIGHT if luminance(bg.lstrip("#").upper()) > 0.5 else DOTS_ALPHA_DARK


def _rgb(hex_):
    return [int(hex_[i:i + 2], 16) for i in (0, 2, 4)]


def luminance(hex_):
    chans = []
    for v in _rgb(hex_):
        v /= 255
        chans.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * chans[0] + 0.7152 * chans[1] + 0.0722 * chans[2]


def contrast(a, b):
    """WCAG contrast ratio of two hex colours."""
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def blend(top, alpha, under):
    """Hex of `top` at `alpha` opacity over `under`."""
    return "".join(f"{round(alpha * t + (1 - alpha) * u):02X}"
                   for t, u in zip(_rgb(top), _rgb(under)))
