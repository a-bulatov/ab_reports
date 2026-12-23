from xltpl.writerx import BookWriter
from .report import Report, ParamsExtension
from pathlib import Path
from jinja2 import ChainableUndefined, Undefined
import openpyxl.cell.cell as cellmod
from io import BytesIO
from re import search, DOTALL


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


class XlsxReport(Report):

    def __init__(self, pattern, **kwargs):
        if isinstance(pattern, Path):
            writer = BookWriter(pattern)

        writer.jinja_env.add_extension(XlsxParamsExtension)
        writer.jinja_env.undefined = ChainableUndefined

        # В отличие от docxtpl, xltpl.render_sheet() изменяет состояние книги
        # и может быть вызван только один раз, поэтому секцию params читаем
        # напрямую из ячеек шаблона, а не «холостым» рендерингом.
        writer.jinja_env.globals['_params'] = [self._read_params(writer)]

        self._writer = writer
        super().__init__(writer.jinja_env, **kwargs)

    @staticmethod
    def _read_params(writer):
        """Извлекает текст между {% params %} и {% endparams %} из первой вкладки."""
        result = ''
        rdsheet = writer.sheet_resource_map.sheet_state_list[0].rdsheet
        for rowx in range(1, rdsheet.max_row + 1):
            for colx in range(1, rdsheet.max_column + 1):
                cell = rdsheet._cells.get((rowx, colx))
                if cell is None:
                    continue
                value = cell._value
                if not isinstance(value, str) or '{%' not in value:
                    continue
                m = search(r'{%\s*params\s*%}(.*?){%\s*endparams\s*%}', value, DOTALL)
                if m:
                    result = m.group(1)
        return result.strip()

    @staticmethod
    def _render_with_bind_patch(render):
        """Перехват записи значения в ячейку: Undefined -> None."""
        _orig_bind = cellmod.Cell._bind_value

        def _bind_value_safe(self, value, *args, **kwargs):
            if isinstance(value, Undefined):
                value = None
            return _orig_bind(self, value, *args, **kwargs)

        cellmod.Cell._bind_value = _bind_value_safe
        try:
            return render()
        finally:
            cellmod.Cell._bind_value = _orig_bind

    def render_to_file(self, file_name, /, *args, **kwargs):
        if self._params is not None:
            if len(kwargs) > 0:
                self._params.value = kwargs
            elif len(args) > 0:
                self._params.value = args
            kwargs = self._params.jinja_value
        self._render_with_bind_patch(
            lambda: self._writer.render_sheet(payload=kwargs)
        )
        self._writer.save(file_name)

    def _render(self, **kwargs):
        self._render_with_bind_patch(
            lambda: self._writer.render_sheet(payload=kwargs)
        )
        buffer = BytesIO()
        self._writer.save(buffer)
        return buffer.getvalue()
