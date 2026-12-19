from pathlib import Path
from .report import Report
from .plain import PlainReport
from .sql_param import PRM_sql
from ab_engine import load_errors

__all__ = [
    "report"
]

load_errors(Path(__file__).parent / "error.yaml")

def report(pattern:str|Path, **kwargs)->Report:
    pattern = Path(pattern)
    kwargs["file_suffix"] = pattern.suffix
    match pattern.suffix.upper():
        case ".DOCX":
            ...
        case ".XLSX":
            ...
        case _:
            return PlainReport(pattern, **kwargs)


"""
def report_b2b(pattern:bytes, format:str)->bytes:
    if format.startswith("."):
        format = format[1:]
    with TemporaryDirectory() as tmp:
        f_in = Path(tmp) / f"pattern.{format}"
        f_out = Path(tmp) / f"report.{format}"
        f_in.write_bytes(pattern)
        report_f2f(f_in, f_out)
        x = f_out.read_bytes()
        return x
"""