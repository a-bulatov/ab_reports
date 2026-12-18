from .report import Report, ParamsExtension
from jinja2 import Environment
from pathlib import Path


class PlainReport(Report):

    def __init__(self, pattern, **kwargs):
        if isinstance(pattern, Path):
            pattern = pattern.read_text()
        self._ptrn = pattern
        x = Environment(extensions=[ParamsExtension])
        x = x.from_string(pattern)
        super().__init__(x.environment.globals['_params'][0], **kwargs)

    def render_to_file(self, file_name, /, *args, **kwargs):
        x = self.render(*args, **kwargs)
        if not isinstance(file_name, Path):
            file_name = Path(file_name)
        file_name.write_text(x)

    def _render(self, **kwargs):
        x = Environment(extensions=[ParamsExtension])
        x = x.from_string(self._ptrn)
        x = x.render(**kwargs)
        return x
