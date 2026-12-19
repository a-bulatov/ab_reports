from enum import Enum
from collections import OrderedDict
from abc import abstractmethod
from ab_engine import error


class basePropertyes(Enum):
    TYPE = "s:type" # тип данных параметра: "object", "array", "string", "number", "integer", "boolean", "wizard", "sql"
    TITLE = "s:title" # заголовок для вывода пользователю
    DESCRIPTION = "s:description" # описание параметра.
    DEFAULT = ":default" # значение по умолчанию.
    EXAMPLES = "a:examples" # массив примеров валидных данных.
    READONLY = "b:readOnly" # Булевый флаг только для чтения
    REQUIRED = "b:required" # Булевый флаг указывающий на обязательность к заполнению
    HIDDEN = "b:hidden" # Булевый флаг, указывающий на то, что параметр не отображается на фронте
    ENUM = "d|a:enum" # Список допустимых значений.


objectProp = Enum(
    "objectProp",
    [(m.name, m.value) for m in basePropertyes if m.name!="REQUIRED"] + [
        ("PROPERTYES","d:properties"),              # словарь описания дочерних полей и их подсхем.
        ("DEPENDENTREQUIRED","d:dependentRequired"), # Условная обязательность полей или применение подсхемы при наличии определенного ключа.
        ("REQUIRED", "a:required") # массив имен обязательных параметров (перекрывает required параметра).
    ]
)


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


numberProp = Enum(
    "numberProp",
    [(m.name, m.value) for m in basePropertyes] + [
        ("MINIMUM", "f:minimum"), # минимальное значение (включительно).
        ("MAXIMUM", "f:maximum"), # максимальное значение (включительно).
        ("MULTIPLEOF", "i:multipleOf"), # Число должно делиться на указанное значение без остатка
    ]
)


integerProp = Enum(
    "integerProp",
    [(m.name, m.value) for m in basePropertyes] + [
        ("MINIMUM", "i:minimum"), # минимальное значение (включительно).
        ("MAXIMUM", "i:maximum"), # максимальное значение (включительно).
        ("MULTIPLEOF", "i:multipleOf"), # Число должно делиться на указанное значение без остатка
    ]
)


wizardProp = Enum(
    "wizardProp",
    [(m.name, m.value) for m in basePropertyes] + [
        ("POAGES", "a:pages") # массив страниц визарда
    ]
)

stringProp = Enum(
    "stringPropertyes",
    [(m.name, m.value) for m in basePropertyes] + [
        ("MINLENGTH", "i:minLength"), # минимальная длина строки в символах
        ("MAXLENGTH", "i:maxLength"), # максимальная длина строки в символах.
        ("PATTERN", "s:pattern"), # Регулярное выражение (ECMA#262).
        ("FORMAT", "s:format"), # Семантический формат (например: "email", "date#time", "uuid", "uri", "ipv4"). !!! Определиться с форматами !!!
        ("CONTENTENCODING", "s:contentEncoding"), # способ кодирования при передаче. поддерживаем только base64
        ("CONTENTMEDIATYPE", "s:contentMediaType") # Кодировка и MIME#тип содержимого строки (например "image/png")
    ]
)


class Parameters:

    @classmethod
    def create(cls, definition:dict, root=None, **kwargs)->Parameters:
        t =  f"PRM_{definition['type']}"
        for x in cls.__subclasses__():
            if x.__name__ == t:
                return x(definition, root=root, **kwargs)
            for s in x.__subclasses__():
                if s.__name__ == t:
                    return s(definition, root=root, **kwargs)

    def __init__(self, root=None, **kwargs):
        if type(self) is Parameters:
            raise error("RPT_IS_ABSTRACT", cls="Parameters")
        self._root = root
        self._defs = {"default": ...}
        self._value = ...
        self._undef = {}

    @property
    def value(self):
        """
        значение для передачи на фронт
        :return:
        """
        if self._value is ...:
            self._value = self._find_undef("default") if "default" in self._undef else self._defs["default"]
        if self._value is ...:
            ret = None
        elif callable(self._value):
            ret = self._value(...)
        elif isinstance(self._value, dict):
            ret = {}
            for x in self._value:
                ret[x] = self._value[x](...) if callable(self._value[x]) else self._value[x]
        elif isinstance(self._value, list):
            ret = []
            for x in self._value:
                ret.append(self._value[x](...) if callable(self._value[x]) else self._value[x])
        else:
            ret = self._value
        return ret

    @value.setter
    def value(self, x):
        if x is ... or callable(x):
            raise error("RPT_NOT_ELIPSIS_OR_FUNC")
        if isinstance(self._value, dict):
            for n in x:
                if callable(self._value[n]._value):
                    self._value[n](x[n])
                else:
                    self._value[n] = x[n]
        else:
            self._value = x

    def _parse_props(self, props:dict, pattern:Enum):
        for x in pattern:
            p = x.value.split(":")
            if p[1] in props:
                v = props.pop(p[1])
            else:
                continue
            if p[1] == "type":
                continue
            try:
                if str(v).startswith("@"):
                    self._undef[p[1]] = v
                elif p[0] == "i":
                    v = int(v)
                elif p[0] == "s":
                    v = str(v)
                elif p[0] == "f":
                    v = float(v)
                elif p[0] == "a":
                    if not isinstance(v, list):
                        raise error("RPT_BAD_VALUE", v=v)
                elif p[0] == "d":
                    if not isinstance(v, dict):
                        raise error("RPT_BAD_VALUE", v=v)
                elif p[0] == "d|a":
                    if not isinstance(v, dict):
                        raise error("RPT_BAD_VALUE", v=v)
                elif p[0] == "b":
                    v = str(v).upper()
                    v = v[0] in "TYД1"
            except Exception as e:
                raise error("RPT_BAD_VALUE", v=v)
            self._defs[p[1]] = v
        if len(props) > 0:
            raise error("RPT_EXTRA_ATTRS", props=props)

    @property
    def definition(self):
        for x in self._undef:
            self._find_undef(x)
        ret = {"type": self.__class__.__name__[4:]}
        for x in self._defs:
            if x == "required":
                continue
            v = self._defs[x]
            if v is ...:
                continue
            ret[x] = v
        return ret

    def _find_undef(self, name=None):
        if self._root is None:
            raise error("RPT_ROOT_NOT_EXISTS")
        if name is None:
            for x in self._undef:
                self._find_undef(x)
            return
        v = self._root._find_ref(self._undef[name])
        if v is ...:
            return
        self._defs[name] = v
        return v

    @abstractmethod
    def _find_ref(self, path):
        ...

    def recalc(self, value, page=None):
        if value:
            self.value = value
            self._find_undef()
        return self.definition


    @property
    def jinja_value(self):
        """
        значение для передачи в отчет jinja2
        :return:
        """
        return self.value


class HiddenParam(Parameters):
    ...


class Scalar(Parameters):

    def __init__(self, root=None, **kwargs):
        if type(self) is Parameters:
            raise error("RPT_IS_ABSTRACT", cls="Scalar")
        super().__init__(root, **kwargs)

    @property
    def definition(self):
        ret = super().definition
        if self._value is not ...:
            ret["default"] = self.value
        return ret

    def _find_ref(self, path):
        raise  error("RPT_SEARCH_IN_SCALAR")


class PRM_string(Scalar):

    def __init__(self, definition:dict, root=None, **kwargs):
        super().__init__(root, **kwargs)
        self._parse_props(definition, stringProp)


class PRM_number(Scalar):

    def __init__(self, definition:dict, root=None, **kwargs):
        super().__init__(root, **kwargs)
        self._parse_props(definition, numberProp)


class PRM_integer(Scalar):

    def __init__(self, definition:dict, root=None, **kwargs):
        super().__init__(root, **kwargs)
        self._parse_props(definition, integerProp)


class PRM_boolean(Scalar):

    def __init__(self, definition:dict, root=None, **kwargs):
        super().__init__(root, **kwargs)
        self._parse_props(definition, basePropertyes)


class PRM_object(Parameters):

    def __init__(self, definition:dict, root, **kwargs):
        if root is None:
            root = self
        super().__init__(root)
        self._parse_props(definition, objectProp)
        if "properties" not in self._defs:
            raise error("RPT_ATTR_STRUCT", param="objects", attr="properties")
        childs = self._defs["properties"]
        if "required" in self._defs:
            for x in self._defs["required"]:
                childs[x]["required"] = True
            del self._defs["required"]
        del self._defs["properties"]
        self._value = OrderedDict()
        for x in childs:
            self._value[x] = Parameters.create(childs[x], root, **kwargs)


    def __getitem__(self, item):
        return self._value[item].value

    @property
    def value(self):
        v = {}
        for x in self._value:
            if isinstance(self._value[x], HiddenParam):
                continue
            v[x] = self._value[x].value
        return v

    @value.setter
    def value(self, val):
        for x in val:
            self._value[x].value = val[x]

    @property
    def jinja_value(self):
        v = {}
        for x in self._value:
            v[x] = self._value[x].jinja_value
        return v

    @property
    def definition(self):
        ret = super().definition
        props = OrderedDict()
        req = []
        for x in self._value:
            if isinstance(self._value[x], PRM_sql):
                continue
            d = self._value[x]._defs
            if "required" in d:
                if d["required"]:
                    req.append(x)
            props[x] = self._value[x].definition
        ret["properties"] = props
        if req:
            ret["required"] = req
        return ret

    def _find_ref(self, path):
        path = path.split(".", 1)
        x = self._value.get(path[0])
        if x is None:
            raise Exception(f"Путь ...{'.'.join(path)} не найден")
        if len(path) == 1:
            return x.value
        return x._find_ref(path[1])

