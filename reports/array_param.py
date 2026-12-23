from ab_engine import error
from .params import Parameters, basePropertyes
from enum import Enum

arrayProp = Enum(
    "arrayProp",
    [(m.name, m.value) for m in basePropertyes] + [
        ("ITEMS", "d:items"), # cхема для элементов массива. если задана, то такие элементы можно добавлять в массив
        ("PREFIXITEMS", "a:prefixItems"), # массив схем для элементов на конкретных позициях.
        ("MINITEMS", "i:minItems"), # минимальная длина массива
        ("MAXITEMS", "i:maxItems"), # максимальная длина массива.
        ("UNIQUEITEMS", "b:uniqueItems") # требование уникальности всех элементов (true/false).
    ]
)


class PRM_array(Parameters):

    def __init__(self, definition:dict, root=None, **kwargs):
        super().__init__(root, **kwargs)
        self._parse_props(definition, arrayProp)
        self._ptr = 0

    @property
    def definition(self):
        for x in self._undef:
            self._find_undef(x)
        ret = {"type": self.__class__.__name__[4:]}
        for x in self._defs:
            if x == "default":
                v = self.value
            else:
                v = self._defs[x]
            if v is ...:
                continue
            ret[x] = v
        return ret

    @property
    def value(self):
        if self._value is ...:
            self._value = self._find_undef("default") if "default" in self._undef else self._defs["default"]
        if self._value is ...:
            ret = []
        return self._value

    @value.setter
    def value(self, val):
        if not isinstance(val, list):
            raise error("RPT_BAD_VALUE", v=val)
        self._value = val # в идеале валидировать все пункты!

    def _find_ref(self, path):
        val = self.value
        for x in path.split("."):
            if isinstance(val, list):
                if not str(x).isnumeric():
                    raise error("RPT_NOT_NUMERIC", var=x)
                val = val[int(x)]
            elif isinstance(val, dict):
                val = val[x]
            else:
                raise error("RPT_SEARCH_IN_SCALAR")
        return val

    def __iter__(self):
        self._ptr = -1
        return self

    def __next__(self) -> dict:
        self._ptr += 1
        if self._ptr >= len(self.value):
            raise StopIteration
        return self.value[self._ptr]

    @property
    def jinja_value(self):
        return self

        

