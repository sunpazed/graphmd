#!/usr/bin/env python3
"""Count the tokens of stored data an agent read, from its list of reads.

  uv run --with tiktoken python tests/read_cost.py <store-root> <file>[:<first>-<last>] ...

Each argument is a path relative to the store root, optionally with a line
range (1-based, inclusive). Prints the total. Uses the o200k_base encoding as
a stand-in for Claude's tokenizer.
"""

import os
import sys

try:
    import tiktoken
    _enc = tiktoken.get_encoding("o200k_base")

    def tokens(text):
        return len(_enc.encode(text))
except ImportError:  # pragma: no cover
    def tokens(text):
        return len(text) // 4


def cost(root, items):
    total = 0
    for item in items:
        path, _, rng = item.partition(":")
        with open(os.path.join(root, path), encoding="utf-8") as fh:
            lines = fh.read().split("\n")
        if rng:
            first, _, last = rng.partition("-")
            lines = lines[int(first) - 1:int(last or first)]
        total += tokens("\n".join(lines))
    return total


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__.strip())
        sys.exit(2)
    print(cost(sys.argv[1], sys.argv[2:]))
