"""Parse a config file, show the structure, then show what a broken one does."""
import json

from tomlmini import TOMLError, loads

config = """
# service configuration
name = "ranker"
version = "0.4.1"
debug = false
timeout = 2.5

[server]
host = "0.0.0.0"
port = 8080
workers = 4
tags = ["api", "internal"]

[server.limits]
rate_per_second = 120
burst = 300

[retrieval]
model = "bge-small"
top_k = 12
weights.lexical = 0.3
weights.dense = 0.7
rerank = { enabled = true, depth = 50 }
"""

data = loads(config)
print("parsed keys:", sorted(data))
print("server.limits:", data["server"]["limits"])
print("retrieval.weights:", data["retrieval"]["weights"])
print("rerank:", data["retrieval"]["rerank"])
print("types:", {key: type(value).__name__ for key, value in data.items()})
print()
print(json.dumps(data["retrieval"], indent=2, sort_keys=True))

broken = [
    'name = "ranker\n',
    "top_k = \n",
    "a = 1\na = 2\n",
    "[server]\nport = 8080\n[server]\nport = 9090\n",
]
print()
for text in broken:
    try:
        loads(text)
        print(f"{text!r} -> parsed (unexpected)")
    except TOMLError as exc:
        print(f"{text.splitlines()[0]!r:28} -> TOMLError: {exc}")
