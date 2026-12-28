"""Интерфейс командной строки генератора отчетов."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from ab_engine import Config
from json import loads
from os import environ as ENV

from . import report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ab_reports",
        description="Генератор отчетов: строит документ по шаблону (md, docx, xlsx).",
    )
    parser.add_argument("template", metavar="ШАБЛОН",
                        help="путь к файлу шаблона отчета (обязательный)")
    parser.add_argument("-o", "--output", metavar="РЕЗУЛЬТАТ",
                        help="путь к файлу с результатом "
                             "(по умолчанию: рядом с шаблоном, с суффиксом _out)")
    parser.add_argument("-cn", "--connection", metavar="БД",
                        help="строка соединения с БД"
                             "(если используется -cf то -cn игнорируется)")
    parser.add_argument("-cf", "--config", metavar="КОНФИГУРАЦМЯ",
                        help="файл конфигурации"
                             "если в файле конфигурации задан report_params, то значения этого атрибута будут переданы как параметры отчета"
                             "если задан reports, то его значения будут установлены общие параметры генератора:"
                             "   connection - строка соединения с БД"
                             "   css_path - путь к файлу css для преобразования markdown в pdf"
                             "   page_size - размер страницы pdf (a4, letter, legal, a5, a3"
                             "   pdf_title - заголовок, который будет вставлен в pdf"
                             "report_params также можно передать в env-параметре REP_PARAMS"
                             "reports также можно передать в env-параметре REP_CONFIG")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    template = Path(args.template)
    if not template.is_file():
        parser.error("файл шаблона не существует: %s" % args.template)

    if args.config:
        cfg = Config(args.config, env_map={"REP_PARAMS":"report_params","REP_CONFIG":"reports"}, can_include={"REP_PARAMS"})
        reports = cfg.reports if cfg.hasattr("reports") else {}
        report_params = cfg.report_params if cfg.hasattr("report_params") else {}
    else:
        reports = ENV.get("REP_CONFIG","{}")
        report_params = ENV.get("REP_PARAMS","{}")
        try:
            reports = loads(reports)
        except:
            reports = {}
        try:
            report_params = loads(report_params)
        except:
            report_params = {}
        if args.connection:
            reports["connection"] = args.connection

    x = report(template, **reports)

    if args.output is not None:
        out = Path(args.output)
    else:
        out = template.with_name(f"{template.stem}_out.{x.suffix}")

    x.render_to_file(out, **report_params)
    print("записано: %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
