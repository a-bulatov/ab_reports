"""md2pdf — конвертер Markdown в PDF на чистом Python.

Поддерживает таблицы и диаграммы Mermaid, не использует компилируемых
расширений, подпроцессов и сетевого доступа.
"""
from __future__ import annotations

__version__ = "1.0.0"

from .converter import convert, convert_md

__all__ = ["convert", "convert_md", "__version__"]
