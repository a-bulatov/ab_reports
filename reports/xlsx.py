from xltpl.writerx import BookWriter
from .report import Report, ParamsExtension
from pathlib import Path
from jinja2 import ChainableUndefined, Undefined
import openpyxl.cell.cell as cellmod
from io import BytesIO


class XlsxParamsExtension(ParamsExtension):

    @staticmethod
    def content(fragment):
        ret, wht = [], 0
        for x in fragment:
            x = x.strip()
            if x == '{%':
                wht += 1
            elif x == '%}' and wht > 0:
                wht -= 1
            elif wht > 0:
                continue
            else:
                ret.append(x)
        return "\n".join(ret)


# 1. Undefined, который не роняет ни цепочки атрибутов, ни циклы
class NoneUndefined(ChainableUndefined):
    def __iter__(self):
        return iter(())   # {% for x in items %} при отсутствии items — пустой цикл
    def __len__(self):
        return 0


class XlsxReport(Report):

    def __init__(self, pattern, **kwargs):
        if isinstance(pattern, Path):
            writer = BookWriter(pattern)

        writer.jinja_env.add_extension(XlsxParamsExtension)
        writer.jinja_env.undefined = ChainableUndefined

        # 2. Перехват записи значения в ячейку: Undefined -> None
        _orig_bind = cellmod.Cell._bind_value

        def _bind_value_safe(self, value, *args, **kwargs):
            if isinstance(value, Undefined):
                value = None
            return _orig_bind(self, value, *args, **kwargs)

        try:
            cellmod.Cell._bind_value = _bind_value_safe
            writer.render_sheet(payload={})
        finally:
            #cellmod.Cell._bind_value = _orig_bind
            ...

        self._writer = writer
        super().__init__(writer.jinja_env, **kwargs)

    def render_to_file(self, file_name, /, *args, **kwargs):
        if self._params is not None:
            if len(kwargs) > 0:
                self._params.value = kwargs
            elif len(args) > 0:
                self._params.value = args
            kwargs = self._params.jinja_value
        self._writer.render_sheet(payload=kwargs)
        self._writer.save(file_name)

    def _render(self, **kwargs):
        self._writer.render_sheet(payload=kwargs)
        buffer = BytesIO()
        self._writer.save(buffer)
        return buffer.getvalue()




