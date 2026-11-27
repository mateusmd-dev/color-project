"""Utilitários de cor."""

from __future__ import annotations

import re
from typing import Optional, Tuple

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def normalize_hex(value: object) -> Optional[str]:
    """Converte 'abc', '#abc' ou '#aabbcc' em '#AABBCC'. Retorna None se inválido."""
    if not isinstance(value, str):
        return None
    match = _HEX_RE.match(value.strip())
    if match is None:
        return None
    digits = match.group(1)
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    return "#" + digits.upper()


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    digits = hex_color.lstrip("#")
    return (int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16))


def relative_luminance(hex_color: str) -> float:
    """Luminância relativa segundo a WCAG 2.x (0 = preto, 1 = branco)."""

    def channel(value: int) -> float:
        c = value / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(v) for v in hex_to_rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def readable_text_color(background_hex: str) -> str:
    """Preto ou branco, o que tiver melhor contraste sobre o fundo informado."""
    return "#000000" if relative_luminance(background_hex) > 0.179 else "#FFFFFF"
