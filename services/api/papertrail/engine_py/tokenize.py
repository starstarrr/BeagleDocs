"""Tokenizer matching engine/src/tokenize.cpp."""

from __future__ import annotations


def is_cjk(cp: int) -> bool:
    return (
        0x3400 <= cp <= 0x9FFF
        or 0xF900 <= cp <= 0xFAFF
        or 0x3040 <= cp <= 0x30FF
        or 0xAC00 <= cp <= 0xD7AF
    )


def _is_separator(cp: int) -> bool:
    if cp < 0:
        return True
    if cp < 0x80:
        c = chr(cp)
        return not (c.isascii() and c.isalnum())
    return (
        cp <= 0xBF
        or cp in (0xD7, 0xF7)
        or 0x2000 <= cp <= 0x206F
        or 0x3000 <= cp <= 0x303F
        or 0xFE30 <= cp <= 0xFE4F
        or 0xFF00 <= cp <= 0xFF0F
        or 0xFF1A <= cp <= 0xFF20
        or 0xFF3B <= cp <= 0xFF40
        or 0xFF5B <= cp <= 0xFF65
    )


def _decode(data: bytes) -> list[int]:
    """UTF-8 decode where each malformed byte becomes -1 (a separator), like the C++ decoder."""
    out: list[int] = []
    i, n = 0, len(data)
    while i < n:
        b0 = data[i]
        if b0 < 0x80:
            out.append(b0)
            i += 1
            continue
        if b0 & 0xE0 == 0xC0:
            length, cp = 2, b0 & 0x1F
        elif b0 & 0xF0 == 0xE0:
            length, cp = 3, b0 & 0x0F
        elif b0 & 0xF8 == 0xF0:
            length, cp = 4, b0 & 0x07
        else:
            out.append(-1)
            i += 1
            continue
        if i + length > n:
            out.append(-1)
            i += 1
            continue
        ok = True
        for k in range(1, length):
            b = data[i + k]
            if b & 0xC0 != 0x80:
                ok = False
                break
            cp = (cp << 6) | (b & 0x3F)
        if ok and (
            (length == 2 and cp < 0x80)
            or (length == 3 and cp < 0x800)
            or (length == 4 and cp < 0x10000)
            or 0xD800 <= cp <= 0xDFFF
            or cp > 0x10FFFF
        ):
            ok = False
        if not ok:
            out.append(-1)
            i += 1
            continue
        out.append(cp)
        i += length
    return out


def tokenize(text: str | bytes) -> list[str]:
    data = text.encode("utf-8", "surrogatepass") if isinstance(text, str) else text
    tokens: list[str] = []
    current: list[str] = []
    for cp in _decode(data):
        if _is_separator(cp):
            if current:
                tokens.append("".join(current))
                current = []
        elif is_cjk(cp):
            if current:
                tokens.append("".join(current))
                current = []
            tokens.append(chr(cp))
        elif cp < 0x80:
            current.append(chr(cp).lower())
        else:
            current.append(chr(cp))
    if current:
        tokens.append("".join(current))
    return tokens
