from .params import HiddenParam
from concurrent.futures import ThreadPoolExecutor
import asyncio
from ab_engine.db import sql, DB, ROW, JSON, TUPLE, PAGE
from ab_engine.db.driver import reencode, in_arr_str
from ab_engine import error
from datetime import datetime
from json import dumps
from enum import Enum
from uuid import UUID
from decimal import Decimal


class sqlProp(Enum):
    TYPE = "s:type" # тип данных параметра
    QUERY = "s:query" # запрос
    MODE = "s:mode" # режим


class sqlMode(Enum):
    TABLE = "table" # обычный запрос возвращающий список словарей, где каждый словарь это одна запись из БД и ключ это имя поля, а значение # значение поля
    ONE   = "one"   # в качестве значения вернется первое поле первой строки ответа на запрос
    ROW   = "row"   #  первая строка результата вернется как словарь
    JSON  = "json"  # первое поле первой строки ответа на запрос разоброано в json
    ENUM  = "enum"  # будет составлен список из значений первого столбца результирующей таблицы, при этом дубли не войдути в список.
    KEYVAL= "keyval" # из первого поля результирующей таблицы будет взят ключ, из второго # значение


class SQLIterator:

    def __init__(self, sql: "PRM_sql"):
        self._sql = sql
        self._buf = []
        self._buf_ptr = 0
        self._offset = 0

    def __iter__(self):
        self._offset = 0
        with ThreadPoolExecutor(max_workers=1) as executor:
            executor.submit(asyncio.run, self.read_buf())
        return self

    def __next__(self) -> dict:
        if len(self._buf) <= self._buf_ptr:
            raise StopIteration
        self._sql._value = self._buf[self._buf_ptr]
        self._buf_ptr += 1
        if len(self._buf) <= self._buf_ptr:
            with ThreadPoolExecutor(max_workers=1) as executor:
                executor.submit(asyncio.run, self.read_buf())
        return self._sql._value

    async def read_buf(self):
        self._buf_ptr = 0
        qry = self._sql._parsed_query()
        self._buf = await sql(qry, DB(self._sql._conn), PAGE(self._sql._iter_sise, self._offset))
        self._offset += self._sql._iter_sise

class PRM_sql(HiddenParam):

    def __init__(self, definition:dict, root=None, **kwargs):
        super().__init__(root, **kwargs)
        self._parse_props(definition, sqlProp)
        self._conn = kwargs.get("connection", "")
        self._iter_sise = kwargs.get("iterator_page_size", 1000)
        self._name = None
        if "mode" in self._defs:
            self._mode = sqlMode[self._defs.pop("mode").upper()]
        else:
            self._mode = sqlMode.TABLE

    @staticmethod
    def var_to_sql(var, str_after=" "):
        if var is None:
            return " NULL"
        elif isinstance(var, float):
            var = Decimal(var)
            if not var.is_finite():
                raise error("RPT_NOT_NUMERIC", var=var)
            return f" {var}"
        elif isinstance(var, (int, bool)):
            return f" {var}"
        elif isinstance(var, str):
            if "\\" in var:
                var = var.replace("\\", "\\\\")
                return reencode("E'" + var + "'")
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
                ret = await sql(qry, ROW, db)
                if isinstance(ret, dict):
                    self._name = tuple(ret.keys())[0]
                    ret = ret[self._name]
                else:
                    ret = None
            elif self._mode == sqlMode.ROW:
                ret = await sql(qry, ROW, db)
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

    def _find_ref(self, path):
        val = self._value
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

    @property
    def jinja_value(self):
        """
        значение для передачи в отчет jinja2
        :return:
        """
        if self._mode == sqlMode.TABLE:
            return SQLIterator(self)
        x = self.value
        if (self._root is None)and(self._mode == sqlMode.ONE):
            return {self._name : self._value}
        return x