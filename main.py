from ab_reports import report
from json import dumps
from pathlib import Path


def main(pattern, **kwargs):
    x = report(pattern, connection="postgresql://postgres:postgres@localhost:5432/postgres")
    print(x.suffix)
    print(dumps(x._params.definition, indent=4, ensure_ascii=False))
    print("--------------------------------------------------------")
    x = x.render(**kwargs)
    print(x)

def to_file(pattern, **kwargs):
    x = report(pattern, connection="postgresql://postgres:postgres@localhost:5432/postgres")
    print(x.suffix)
    out = Path("./output")
    out.mkdir(parents=True, exist_ok=True)
    pattern = Path(pattern).stem
    out = out / f"{pattern}.{x.suffix}"
    x.render_to_file(out, **kwargs)
    print("Ok!")

def arr_test():
    main("./examples/array2.md", data =[
        {
            "key": 1,
            "value": "AAA"
        },
        {
            "key": 2,
            "value": "BBB"
        },
        {
            "key": 3,
            "value": "CCC"
        }
    ])


if __name__ == '__main__':
    #main("./examples/test_2.md", name="Ваня", lastname="Пупкин")
    #main("./examples/wizard.md", p1="aaa", p2="bbb", p3="ccc")
    to_file("./examples/gr_sql.md")
    #to_file("./examples/test.docx")
    #to_file("./examples/test.xlsx")
