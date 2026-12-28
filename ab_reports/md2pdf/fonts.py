"""Работа со шрифтами на чистом Python.

Загружает встроенные TrueType-шрифты с помощью ``fontTools`` (чистый Python, без
C-расширений) и предоставляет метрики, нужные движку компоновки: идентификаторы
глифов, ширины продвижения и вертикальные метрики.

Встроенные шрифты — семейство Liberation (Sans + Mono), распространяемое по
лицензии SIL Open Font License 1.1 (см. ``fonts/LICENSE.txt``). Они покрывают
латиницу, кириллицу и греческий алфавит, поэтому конвертер отображает
не-ASCII-текст «из коробки».
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from fontTools.ttLib import TTFont

FONT_DIR = Path(__file__).resolve().parent / "fonts"

# семейство -> (начертание, стиль) -> имя файла
_FAMILY_FILES: dict[str, dict[tuple[str, str], str]] = {
    "sans": {
        ("normal", "normal"): "LiberationSans-Regular.ttf",
        ("bold", "normal"): "LiberationSans-Bold.ttf",
        ("normal", "italic"): "LiberationSans-Italic.ttf",
        ("bold", "italic"): "LiberationSans-BoldItalic.ttf",
    },
    "mono": {
        ("normal", "normal"): "LiberationMono-Regular.ttf",
        ("bold", "normal"): "LiberationMono-Bold.ttf",
        ("normal", "italic"): "LiberationMono-Italic.ttf",
        ("bold", "italic"): "LiberationMono-BoldItalic.ttf",
    },
}

# "serif" не встроен; он прозрачно заменяется на "sans".


@dataclass
class Font:
    """Загруженный TrueType-шрифт с заранее вычисленными метриками."""

    family: str
    weight: str
    style: str
    path: Path
    raw: bytes
    units_per_em: int
    ascender: int
    descender: int
    line_gap: int
    cmap: dict[int, int]      # кодовая точка Unicode -> идентификатор глифа
    reverse: dict[int, int]   # идентификатор глифа -> кодовая точка (по возможности)
    advances: dict[int, int]  # идентификатор глифа -> ширина продвижения в единицах шрифта
    notdef: int = 0

    # -- метрики ---------------------------------------------------------
    def width(self, text: str, size: float) -> float:
        """Ширина ``text`` в пунктах при отображении шрифтом ``size`` pt."""
        scale = size / self.units_per_em
        total = 0
        for ch in text:
            total += self.advances.get(self.cmap.get(ord(ch), self.notdef), 0)
        return total * scale

    def glyph_width(self, gid: int, size: float) -> float:
        return self.advances.get(gid, 0) * (size / self.units_per_em)

    def line_height(self) -> float:
        """Естественная высота строки как кратное em (т.е. размера шрифта)."""
        return (self.ascender - self.descender + self.line_gap) / self.units_per_em


class FontManager:
    """Преобразует логические тройки (семейство, начертание, стиль) в :class:`Font`.

    Шрифты загружаются лениво и кешируются. ``serif`` заменяется на ``sans``.
    """

    def __init__(self) -> None:
        self._cache: dict[tuple[str, str, str], Font] = {}

    def resolve(self, family: str, weight: str, style: str) -> Font:
        family = family if family in ("sans", "mono") else "sans"
        weight = "bold" if weight == "bold" else "normal"
        style = "italic" if style == "italic" else "normal"
        key = (family, weight, style)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        font = self._load(family, weight, style)
        self._cache[key] = font
        return font

    def _load(self, family: str, weight: str, style: str) -> Font:
        try:
            name = _FAMILY_FILES[family][(weight, style)]
        except KeyError:
            # Любой отсутствующий вариант заменяется обычным начертанием того же семейства.
            name = _FAMILY_FILES[family][("normal", "normal")]
        path = FONT_DIR / name
        raw = path.read_bytes()
        tt = TTFont(path)

        units = tt["head"].unitsPerEm
        hhea = tt["hhea"]
        best = tt.getBestCmap() or {}

        # кодовая точка -> идентификатор глифа
        cmap: dict[int, int] = {}
        reverse: dict[int, int] = {}
        for cp, glyph_name in best.items():
            gid = tt.getGlyphID(glyph_name)
            cmap[cp] = gid
            reverse.setdefault(gid, cp)

        metrics = tt["hmtx"].metrics
        advances: dict[int, int] = {}
        notdef_advance = 0
        for glyph_name, (advance, _lsb) in metrics.items():
            gid = tt.getGlyphID(glyph_name)
            advances[gid] = advance
            if glyph_name == ".notdef":
                notdef_advance = advance

        tt.close()

        return Font(
            family=family,
            weight=weight,
            style=style,
            path=path,
            raw=raw,
            units_per_em=units,
            ascender=hhea.ascent,
            descender=hhea.descent,
            line_gap=hhea.lineGap,
            cmap=cmap,
            reverse=reverse,
            advances=advances,
            notdef=advances.get(0, notdef_advance),
        )
