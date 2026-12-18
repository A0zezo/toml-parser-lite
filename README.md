# toml-parser-lite

A TOML subset parser for config files: tables, dotted keys, basic strings with escapes, integers, floats, booleans, arrays, inline tables and comments. Anything outside the subset raises `TOMLError` with the line number rather than being guessed at.

## Layout

```
tomlmini/parser.py    loads, TOMLError, _ValueParser
tests/test_parser.py   8 tests
demo.py                the run below
```

## Run it

```
pip install -r requirements.txt
python demo.py
python -m pytest -q
```

## Real output

`python demo.py`:

```
parsed keys: ['debug', 'name', 'retrieval', 'server', 'timeout', 'version']
server.limits: {'rate_per_second': 120, 'burst': 300}
retrieval.weights: {'lexical': 0.3, 'dense': 0.7}
rerank: {'enabled': True, 'depth': 50}
types: {'name': 'str', 'version': 'str', 'debug': 'bool', 'timeout': 'float', 'server': 'dict', 'retrieval': 'dict'}

{
  "model": "bge-small",
  "rerank": {
    "depth": 50,
    "enabled": true
  },
  "top_k": 12,
  "weights": {
    "dense": 0.7,
    "lexical": 0.3
  }
}

'name = "ranker'             -> TOMLError: unterminated string
'top_k = '                   -> TOMLError: missing value
'a = 1'                      -> TOMLError: line 2: duplicate key 'a'
'[server]'                   -> TOMLError: line 4: duplicate key 'port'
```

`python -m pytest -q`:

```
........                                                                 [100%]
8 passed in 0.01s
```

## What the numbers say

- A 19-line config parses into six top-level keys, with `weights.lexical` / `weights.dense` created from dotted keys and `rerank` from an inline table.
- Types come out as written: `timeout = 2.5` is a float, `debug = false` a bool, `top_k = 12` an int.
- Each of the four broken inputs is rejected with a message naming the problem: unterminated string, missing value, duplicate key, duplicate table key.

## Limits

- No multi-line strings, literal (single-quoted) strings, dates or times, arrays of tables (`[[section]]`), or `\u` escapes.
- A float needs a decimal point: `1.5e3` parses, bare `1e3` does not.
- Re-opening a table is an error here. The spec allows it when keys do not collide, so real TOML files written that way will be rejected.
- Inline tables must stay on one line and cannot nest further than the value parser goes.
- Comments are stripped before parsing, so a `#` inside a basic string is safe but a `#` inside a literal string would not be.
