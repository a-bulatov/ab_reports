from .params import Parameters, attr_type
from enum import Enum
from ab_engine import error


class wizardProp(Enum):
    TYPE = "s:type" # тип данных параметра
    PAGES = "a:pages" # массив страниц визарда


class PRM_wizard(Parameters):

    def __init__(self, definition:dict, root=None, **kwargs):
        super().__init__(root, **kwargs)
        self._parse_props(definition, wizardProp)
        x = self._defs.get("pages", None)
        if not isinstance(x, list):
            raise error("RPT_ATTR_NOT_EXISTS", attr="pages")
        self._attrs = {}
        self._defs = [self._create_page(n, x, kwargs) for n, x in enumerate(self._defs["pages"])]

    def _create_page(self, page_num, page_def, ext):
        if not isinstance(page_def, dict):
            raise error("RPT_BAD_DEF", val = page_def)
        page_num = page_def.get("title", page_num + 1)
        properties = page_def.get("properties")
        if properties is None:
            raise error("RPT_ATTR_NOT_EXISTS", attr="properties")
        page = []
        for x in properties:
            atr = self._attrs.get(x)
            if atr is None:
                atr = Parameters.create(properties[x], self._root, **ext)
                self._attrs[x] = atr
            elif properties[x] is None:
                ...
            elif atr.__class__.__name__[4:] != attr_type(properties[x].get("type")):
                raise error("RPT_SIBLING_TYPE", attr=x)
            page.append(x)
        return (page_num, page)


    @property
    def definition(self):
        for x in self._undef:
            self._find_undef(x)
        ret = {"type": self.__class__.__name__[4:]}
        pages = []
        for x in self._defs:
            pages.append({
                "type": "object",
                "title": str(x[0]),
                "properties": {n:self._attrs[n].definition for n in x[1]}
            })
        ret["pages"] = pages
        return ret

    @property
    def value(self):
        return {x:self._attrs[x].value for x in self._attrs}

    @value.setter
    def  value(self, val):
        for x in val:
            if x not in self._attrs:
                continue
            self._attrs[x].value = val[x]

    def _find_ref(self, path):
        path = path.split(".", 1)
        item = self._attrs.get(path[0])
        if item is None:
            raise error("RPT_NOT_FOUND", param=".".join(path))
        if len(path)==1:
            return item.value
        return item._find_ref(path[1])

