import pytest

from tomlmini import TOMLError, loads


def test_scalars():
    data = loads('name = "ahmed"\nage = 22\nscore = 9.5\nactive = true\n')
    assert data == {"name": "ahmed", "age": 22, "score": 9.5, "active": True}


def test_tables_and_nesting():
    text = """
[server]
host = "localhost"
port = 8080

[server.limits]
rate = 100
"""
    data = loads(text)
    assert data["server"]["host"] == "localhost"
    assert data["server"]["limits"]["rate"] == 100


def test_arrays_and_inline_tables():
    text = 'tags = ["a", "b", "c"]\npoints = [1, 2.5, true]\nopts = {level = 2, name = "x"}\n'
    data = loads(text)
    assert data["tags"] == ["a", "b", "c"]
    assert data["points"] == [1, 2.5, True]
    assert data["opts"] == {"level": 2, "name": "x"}


def test_dotted_keys_create_tables():
    assert loads('a.b.c = 1\n') == {"a": {"b": {"c": 1}}}


def test_comments_and_blank_lines_are_ignored():
    text = '# a comment\nkey = 1  # trailing comment\n\nother = "x # not a comment"\n'
    data = loads(text)
    assert data["key"] == 1
    assert data["other"] == "x # not a comment"


def test_string_escapes():
    assert loads('s = "line\\nbreak \\"quoted\\" tab\\there"')["s"] == 'line\nbreak "quoted" tab\there'


def test_errors():
    for bad in ('key = \n', 'key = "unterminated\n', 'key = [1, 2\n', '[table\n',
                'a = 1\na = 2\n', 'a.b = 1\na.b = 2\n', 'a = 1\n[a]\n', 'x = @\n',
                'a = {k = 1, k = 2}\n'):
        with pytest.raises(TOMLError):
            loads(bad)
    with pytest.raises(TypeError):
        loads(None)


def test_negative_numbers_and_exponents():
    data = loads('a = -5\nb = -2.5\nc = 1.5e3\n')
    assert data == {"a": -5, "b": -2.5, "c": 1500.0}
