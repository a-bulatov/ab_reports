from jinja2 import nodes, Environment
from jinja2.ext import Extension
from yaml import safe_load
from json5 import loads
from .params import Parameters
from abc import abstractmethod
from ab_engine import error, Config


class Report:

    def __init__(self, params:Environment, **kwargs):
        try:
            params = params.globals['_params'][0]
        except:
            raise error("RPT_NO_PARAMS")
        params = params.strip()
        if len(params) > 0 and params[0] == "{":
            params = loads(params)
        else:
            params = safe_load(params)
        if "params" in params:
            if "root" in kwargs:
                del kwargs["root"]
            defs = params.pop("params")
            params.update(kwargs)
            self._params = Parameters.create(defs, **params)
        else:
            self._params = None
        if "suffix" not in params:
            params["suffix"] = params.get("file_suffix")
        if str(params.get("suffix"," ")).startswith("."):
            params["suffix"] = params["suffix"][1:]
        self._ext = params

    @property
    def suffix(self):
        return self._ext.get("suffix")

    def schema(self, params=None, page=None):
        if self._params is None:
            return {}
        return self._params.recalc(params, page)

    def render(self, *args, **kwargs):
        if self._params is not None:
            if len(kwargs) > 0:
                self._params.value = kwargs
            elif len(args) > 0:
                self._params.value = args
            kwargs = self._params.jinja_value
        return self._render(**kwargs)

    @abstractmethod
    def render_to_file(self,file_name, /, *args, **kwargs):
        ...

    @abstractmethod
    def _render(self, **kwargs):
        ...

    @staticmethod
    def log(*args):
        if Config.initialized:
            x = " ".join([str(x) for x in args])
            Config().log(x,"debug")
        else:
            print(*args, flush=True)
        return args[0]


class ParamsExtension(Extension):
    tags = {"params"}

    def parse(self, parser):
        lineno = next(parser.stream).lineno       # тег 'params'
        parser.stream.expect("block_end")         # %} открывающего тега

        chunks = []
        while True:
            tok = next(parser.stream)
            if tok.type == "eof":
                parser.fail("expected '{% endparams %}'")
            if tok.type == "block_begin" and \
                    parser.stream.current.test("name:endparams"):
                next(parser.stream)               # съедаем 'endparams',
                break                             # но не его '%}'!
            chunks.append(tok.value)

        parser.environment.globals.setdefault("_params", []).append(self.content(chunks))

        return nodes.Output([], lineno=lineno).set_lineno(lineno)

    @staticmethod
    def content(chunks):
        return "".join(chunks).strip("\n")