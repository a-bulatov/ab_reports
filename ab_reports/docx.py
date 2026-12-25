from .report import Report, ParamsExtension
from jinja2 import Environment
from pathlib import Path
from docxtpl import DocxTemplate
from html import unescape
from io import BytesIO

class DocxParamsExtension(ParamsExtension):

    @staticmethod
    def content(fragment):
        fragment = "".join(fragment).strip("\n")
        lines = []
        cur = []
        started = False   # был ли открывающий <w:p> текущего абзаца
        in_text = False   # внутри <w:t>
        i, n = 0, len(fragment)
        while i < n:
            lt = fragment.find("<", i)
            if lt == -1:
                if in_text:                      # текст до конца фрагмента
                    cur.append(unescape(fragment[i:]))
                break
            if in_text:                          # конец текстового узла
                cur.append(unescape(fragment[i:lt]))
                in_text = False
            j = lt + 1
            closing = j < n and fragment[j] == "/"
            if closing:
                j += 1
            k = j
            while k < n and fragment[k] not in " >/":
                k += 1
            name = fragment[j:k]                 # имя тега без префикса '/' и атрибутов
            gt = fragment.find(">", k)
            if gt == -1:
                gt = n                           # оборванный тег — до конца фрагмента
            i = gt + 1
            if name == "w:t" and not closing:
                in_text = True
            elif name == "w:p":
                if closing:
                    if started or cur:
                        lines.append("".join(cur))
                    cur, started = [], False
                else:
                    started = True
            elif not closing and name == "w:tab":
                cur.append("\t")
            elif not closing and name == "w:br":
                cur.append("\n")
        if started or cur:                       # последний абзац без закрывающего </w:p>
            lines.append("".join(cur))
        return "\n".join(lines)

class DocxReport(Report):

    def __init__(self, pattern, **kwargs):
        if isinstance(pattern, Path):
            pattern = DocxTemplate(str(pattern))
        self._ptrn = pattern
        x = Environment(extensions=[DocxParamsExtension])
        pattern.render(jinja_env=x, context={})
        super().__init__(x, **kwargs)

    def render_to_file(self, file_name, /, *args, **kwargs):
        if self._params is not None:
            if len(kwargs) > 0:
                self._params.value = kwargs
            elif len(args) > 0:
                self._params.value = args
            kwargs = self._params.jinja_value
        x = Environment(extensions=[DocxParamsExtension])
        self._ptrn.render(jinja_env=x, context=kwargs)
        self._ptrn.save(file_name)

    def _render(self, **kwargs):
        x = Environment(extensions=[DocxParamsExtension])
        self._ptrn.render(jinja_env=x, context=kwargs)
        buffer = BytesIO()
        self._ptrn.save(buffer)
        return buffer.getvalue()

"""
from fastapi import Response

report = DocxReport("report.docx")
content = report.render(name = "Иван")
return Response(
    content=content,
    media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    headers={"Content-Disposition": 'attachment; filename="result.docx"'},
)
"""