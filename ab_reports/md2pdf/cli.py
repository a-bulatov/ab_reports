"""Интерфейс командной строки для md2pdf."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .converter import convert


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="md2pdf",
        description="Преобразует файл Markdown в PDF (поддерживает таблицы и Mermaid).",
    )
    parser.add_argument("input", metavar="INPUT.md",
                        help="путь к исходному файлу Markdown (обязательный)")
    parser.add_argument("-o", "--output", metavar="OUTPUT.pdf",
                        help="путь к создаваемому PDF "
                             "(по умолчанию: как у входного файла, с расширением .pdf)")
    parser.add_argument("--css", metavar="STYLE.css",
                        help="путь к CSS-таблице стилей для оформления результата "
                             "(по умолчанию: встроенная таблица стилей)")
    parser.add_argument("--page-size", metavar="SIZE", default="a4",
                        help="размер страницы: a4, letter, legal, a5, a3 (по умолчанию: a4)")
    parser.add_argument("--version", action="version",
                        version="md2pdf %s" % __version__)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not Path(args.input).is_file():
        parser.error("входной файл не существует: %s" % args.input)
    if args.css is not None and not Path(args.css).is_file():
        parser.error("CSS-файл не существует: %s" % args.css)

    try:
        out = convert(args.input, args.output, args.css, args.page_size)
    except Exception as exc:  # noqa: BLE001 - показать понятное сообщение
        print("ошибка: %s" % exc, file=sys.stderr)
        return 1

    print("записано: %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
