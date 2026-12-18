from enum import Enum
from collections import OrderedDict
from abc import abstractmethod
from concurrent.futures import ThreadPoolExecutor
import asyncio
from ab_engine.db import sql, DB, ONE, JSON, TUPLE
from ab_engine.db.driver import reencode
from datetime import datetime
from json import dumps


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


sqlProp = Enum(
    "sqldProp",
    [(m.name, m.value) for m in basePropertyes] + [
        ("QUERY", "s:query"), # запрос
        ("MODE", "s:mode") # режим
    ]
)


class sqlMode(Enum):
    TABLE = "table" # обычный запрос возвращающий список словарей, где каждый словарь это одна запись из БД и ключ это имя поля, а значение # значение поля
    ONE   = "one" # в качестве значения вернется первое поле первой строки ответа на запрос
    JSON  = "json" # первое поле первой строки ответа на запрос разоброано в json
    ENUM  = "enum" # будет составлен список из значений первого столбца результирующей таблицы, при этом дубли не войдути в список.
    KEYVAL= "keyval" # из первого поля результирующей таблицы будет взят ключ, из второго # значение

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
            raise TypeError("Parameters это абстрактный класс")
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
            raise ValueError("Нельзя передавать в значение ... или функцию")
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
                        raise Exception("")
                elif p[0] == "d":
                    if not isinstance(v, dict):
                        raise Exception("")
                elif p[0] == "d|a":
                    if not isinstance(v, dict):
                        raise Exception("")
                elif p[0] == "b":
                    v = str(v).upper()
                    v = v[0] in "TYД1"
            except Exception as e:
                raise ValueError(f"Value error on {v}")
            self._defs[p[1]] = v
        if len(props) > 0:
            raise ValueError(f"Обнаружены лишние атрибуты: {props}")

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
            raise Exception("Корневой параметр не определен")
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


class Scalar(Parameters):

    def __init__(self, root=None, **kwargs):
        if type(self) is Parameters:
            raise TypeError("Scalar это абстрактный класс")
        super().__init__(root, **kwargs)

    @property
    def definition(self):
        ret = super().definition
        if self._value is not ...:
            ret["default"] = self.value
        return ret

    def _find_ref(self, path):
        raise AttributeError("Поиск внутри скалярных значений невозможен")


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

class PRM_sql(Parameters):

    def __init__(self, definition:dict, root=None, **kwargs):
        super().__init__(root, **kwargs)
        self._parse_props(definition, sqlProp)
        self._conn = kwargs.get("connection", "")
        if "mode" in self._defs:
            self._mode = sqlMode[self._defs.pop("mode").upper()]
        else:
            self._mode = sqlMode.TABLE

    @staticmethod
    def var_to_sql(var, str_after=" "):
        if var is None:
            return " NULL"
        elif isinstance(var, (int, float, bool)):
            return f" {var}"
        elif isinstance(var, str):
            var = var.replace("'", "''")
            return reencode(var)
        elif isinstance(var, (list, tuple)):
            if str_after[:6].lower() == '::json' or str_after[0] != ':':
                var = dumps(var, ensure_ascii=False).replace("'", "''")
                return reencode(var)
            else:
                var = ','.join(['NULL' if x is None else in_arr_str(x) for x in var])
                var = var.replace("'", "''")
                return reencode(f"{{{var}}}")
        elif isinstance(var, set):
            var = ','.join('NULL' if x is None else in_arr_str(x) for x in var)
            return reencode(f"{{{var}}}")
        elif isinstance(var, dict):
            var = dumps(var, ensure_ascii=False).replace("'", "''")
            return reencode(var)
        elif hasattr(datetime, var.__class__.__name__) or isinstance(var, UUID):
            return f" '{var}'"
        else:
            return f" {var}"

    def _parsed_query(self):
        """подставляет параметры в текст запроса"""
        query = self._defs["query"]
        qs = None
        for x in query.split("@"):
            if qs is None:
                qs = x
                continue
            n, p = '', 0
            if qs.endswith("\\"):
                qs = qs[:-1]
                qs += f"@{x}"
                continue
            while p < len(x) and not(x[p].isspace() or x[p] in "(:,)"):
                n += x[p]
                p += 1
            n = self._root._find_ref(n)
            x = x[p:]
            qs += f"{self.var_to_sql(n, x)}{x}"
        return qs if qs else query

    async def _run(self, qry):
        try:
            db = DB(self._conn)
            ret = None
            if self._mode == sqlMode.ONE:
                ret = await sql(qry, ONE, db)
            elif self._mode == sqlMode.TABLE:
                ret = await sql(qry, db)
            elif self._mode == sqlMode.JSON:
                ret = await sql(qry, JSON, db)
            elif self._mode == sqlMode.ENUM:
                ret = await sql(qry, TUPLE, db)
                ret = [x[0] for x in ret]
            elif self._mode == sqlMode.KEYVAL:
                ret = await sql(qry, TUPLE, db)
                if not ret:
                    ret = {}
                elif len(ret[0]) < 2:
                    ret = {}
                elif len(ret[0]) == 2:
                    ret = {x[0]:x[1] for x in ret}
                else:
                    kv = {}
                    for x in ret:
                        if x[1] is None:
                            kv[x[0]] = None
                            continue
                        t = str(x[2]).upper()
                        if t[0] == "I":
                            kv[x[0]] = int(x[1])
                        elif t[0] == "F":
                            kv[x[0]] = float(x[1])
                        elif t[0] == "B":
                            kv[x[0]] = str(x[1]+".").strip().upper() in "1TДY"
                        else:
                            kv[x[0]] = str(x[1])
                    ret = kv
            self._value = ret
        except Exception as e:
            self._value = e

    @property
    def value(self):
        if self._value is ...:
            qry = self._parsed_query()
            with ThreadPoolExecutor(max_workers=1) as executor:
                executor.submit(asyncio.run, self._run(qry))
        if isinstance(self._value, Exception):
            e = self._value
            self._value = ...
            raise e
        return self._value

    @value.setter
    def value(self, val):
        ...


class PRM_object(Parameters):

    def __init__(self, definition:dict, root, **kwargs):
        if root is None:
            root = self
        super().__init__(root)
        self._parse_props(definition, objectProp)
        if "properties" not in self._defs:
            raise Exception("В параметре objects должен присутствовать атрибут properties")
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
            if isinstance(self._value[x], PRM_sql):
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

