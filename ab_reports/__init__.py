from pathlib import Path
from .report import Report
from .params import Parameters
from .plain import PlainReport
from .docx import DocxReport
from .xlsx import XlsxReport
from .sql_param import PRM_sql
from .wizard_param import PRM_wizard
from .array_param import PRM_array
from ab_engine import load_errors

__all__ = [
    "report",
    "parameters",
]

load_errors(Path(__file__).parent / "error.yaml")

def report(pattern:str|Path, **kwargs)->Report:
    pattern = Path(pattern)
    kwargs["file_suffix"] = pattern.suffix
    match pattern.suffix.upper():
        case ".DOCX":
            return DocxReport(pattern, **kwargs)
        case ".XLSX":
            return XlsxReport(pattern, **kwargs)
        case _:
            return PlainReport(pattern, **kwargs)

def parameters(definition:dict, **kwargs):
    return Parameters.create(definition, None, **kwargs)
