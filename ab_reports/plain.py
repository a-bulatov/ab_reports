from .report import Report, ParamsExtension, Parameters
from jinja2 import Environment
from pathlib import Path
from .md2pdf import convert_md
from typing import BinaryIO

class DotDict:

    def __init__(self, data):
        self._data = data

    def __getitem__(self, item):
        return self._data.get(item)

    def __getattr__(self, item):
        return self._data.get(item)


def dummy(*args):
    return {}

def chartdata(value, *args)->dict:
    """
    Готовит данные для вывода в xychart
    в элементе args ожидается один из следующих вариантов:
    * имя_поля - означает, что поле строковое и null заменяется на пустую строку, а не на 0, а значения обрамляются кавычками
    * =имя_поля - означает, что если значение поля null, то в качестве значения будет подставлено предыдущее значение
    * имя_поля+имя_поля2 - означает, что если значение имя_поля2 не null, то оно будет подставлено как аннотация к значению имя_поля. в имя_поля должны быть числа
    * -имя_поля - обработка поля имя_поля не производится
    """
    if isinstance(value, Parameters):
        value = value.value

    ret = {
        "MIN": {},
        "MAX": {}
    }
    strings=[]
    olds = []
    ignore = []
    appends = {}
    for x in args:
        if x.startswith("="):
            olds.append(x[1:].strip())
        elif x.startswith("-"):
            ignore.append(x[1:].strip())
        elif "+" in x:
            x = x.split("+")
            appends[x[0].strip()] = x[1].strip()
        else:
            strings.append(x[1:].strip())
    prev_val = {}
    for row in value:
        for x in row:
            if x in ignore:
                continue
            v = row[x]
            if x in strings:
                if v is None and x in olds:
                    v = olds.get(x)
                v = "" if v is None else v
            elif v is None and x in appends:
                if v is None and x in olds:
                    v = olds.get(x)
                if v is None:
                    v = 0
            elif v is None:
                if v is None and x in olds:
                    v = olds.get(x)
                if v is None:
                    t = ret.get(x, "")
                    v = "" if '"' in t else 0
            if isinstance(v, (int, float)):
                t = ret["MIN"].get(x, 0)
                ret["MIN"][x] = v if v < t else t
                t = ret["MAX"].get(x, 0)
                ret["MAX"][x] = v if v > t else t
                v = str(v)
                t = appends.get(x)
                if t is not None:
                    t = row.get(t)
                    if t is not None:
                        v = f'{v} "{t}"'
            else:
                v = str(v).replace('"',"''")
                v = f'"{v}"'
            t = ret.get(x,"")
            ret[x] = v if t == "" else f"{t}, {v}"
            v = row[x]
            if v is not None:
                prev_val[x] = v

    return ret

class PlainReport(Report):

    def __init__(self, pattern, **kwargs):
        if isinstance(pattern, Path):
            pattern = pattern.read_text()
        self._ptrn = pattern
        x = Environment(extensions=[ParamsExtension])
        x.filters["chartdata"] = dummy
        x.filters["log"] = dummy
        x = x.from_string(pattern)
        super().__init__(x.environment, **kwargs)
        ...

    def render_to_file(self, file: str | Path | BinaryIO, /, *args, **kwargs):
        x = self.render(*args, **kwargs)
        if not isinstance(file, (str,Path)):
            file = Path(file)
            if not((file.suffix.upper() == ".PDF" or self.suffix.upper()=="PDF")and self._ext.get("file_suffix","").upper() == ".MD"):
                file.write_text(x)
                return
            file.with_suffix(".pdf")
            to_pdf = True
        elif self.suffix.upper() == "PDF":
            to_pdf = True
        else:
            to_pdf = False
        if to_pdf:
            convert_md(x, file, css_path=kwargs.get("css_path"), page_size=kwargs.get("page_size", "a4"), pdf_title=self._ext.get("pdf_title"))
            return 
        if isinstance(file, Path):
            file.write_text(x)


    def _render(self, **kwargs):
        x = Environment(extensions=[ParamsExtension])
        x.filters["chartdata"] = chartdata
        x.filters["log"] = self.log
        x = x.from_string(self._ptrn)
        x = x.render(**kwargs)
        return x
