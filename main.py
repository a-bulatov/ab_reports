from reports import report


def main(pattern, **kwargs):
    x = report(pattern, connection="postgresql://postgres:postgres@localhost:5432/postgres")
    print(x.suffix)
    x = x.render(**kwargs)
    print(x)


if __name__ == '__main__':
    #main("./examples/test_2.md", name="Ваня", lastname="Пупкин")
    main("./examples/lists.md")