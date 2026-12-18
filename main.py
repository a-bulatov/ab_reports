from reports import report

def main(pattern):
    x = report(pattern, connection="postgresql://postgres:postgres@localhost:5432/postgres")
    x = x.render(name="Ваня", lastname="Пупкин")
    print(x)


if __name__ == '__main__':
    main("./examples/test_2.md")