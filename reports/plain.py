from fontTools.svgLib import path

from .report import Report, ParamsExtension
from jinja2 import Environment
from pathlib import Path
from .md2pdf import convert_md


class PlainReport(Report):

    def __init__(self, pattern, **kwargs):
        if isinstance(pattern, Path):
            pattern = pattern.read_text()
        self._ptrn = pattern
        x = Environment(extensions=[ParamsExtension])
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
        x = x.from_string(self._ptrn)
        x = x.render(**kwargs)
        return x
