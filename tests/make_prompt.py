#!/usr/bin/env python3
"""Fill in a prompt template for an agent test and print it.

  python3 tests/make_prompt.py read <format> <store-root> basic|full [question ids]
  python3 tests/make_prompt.py write <format> <store-root>
  python3 tests/make_prompt.py write-901 <format> <store-root>    (the four updates and a new person)
  python3 tests/make_prompt.py seed <store-root> <source-file>
  python3 tests/make_prompt.py seed-spec <store-root> <spec-file> <source-file>

The store root must be a copy outside this repository, so that the test agent
cannot find the design documents.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build import ENTRY  # noqa: E402
from questions import QUESTIONS  # noqa: E402

SET_A = [q["id"] for q in QUESTIONS if q["id"].startswith("Q")]


def read_prompt(fmt, root, tools, ids):
    with open(os.path.join(HERE, "prompts", "read.md")) as fh:
        template = fh.read()
    with open(os.path.join(HERE, "prompts", "tools-%s.md" % tools)) as fh:
        tool_rules = fh.read().rstrip("\n")
    qs = [q for q in QUESTIONS if q["id"] in ids]
    questions = "\n".join("%d. %s" % (i, q["text"]) for i, q in enumerate(qs, 1))
    return template.format(root=root, entry=ENTRY[fmt], tool_rules=tool_rules, questions=questions)


def write_prompt(fmt, root, name="write"):
    with open(os.path.join(HERE, "prompts", name + ".md")) as fh:
        template = fh.read()
    with open(os.path.join(HERE, "prompts", "tools-edit-basic.md")) as fh:
        tool_rules = fh.read().rstrip("\n")
    return template.format(root=root, entry=ENTRY[fmt], tool_rules=tool_rules)


def seed_prompt(root, source):
    with open(os.path.join(HERE, "prompts", "seed.md")) as fh:
        template = fh.read()
    with open(os.path.join(HERE, "prompts", "tools-edit-basic.md")) as fh:
        tool_rules = fh.read().rstrip("\n")
    with open(source) as fh:
        notes = fh.read().rstrip("\n")
    return template.format(root=root, tool_rules=tool_rules, notes=notes)


def seed_spec_prompt(root, spec, source):
    with open(os.path.join(HERE, "prompts", "seed-spec.md")) as fh:
        template = fh.read()
    with open(os.path.join(HERE, "prompts", "tools-edit-basic.md")) as fh:
        tool_rules = fh.read().rstrip("\n")
    with open(source) as fh:
        notes = fh.read().rstrip("\n")
    return template.format(root=root, spec=spec, tool_rules=tool_rules, notes=notes)


if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "read":
        _, _, fmt, root, tools, *ids = sys.argv
        print(read_prompt(fmt, root, tools, ids or SET_A))
    elif len(sys.argv) == 4 and sys.argv[1] in ("write", "write-901"):
        print(write_prompt(sys.argv[2], sys.argv[3], sys.argv[1]))
    elif len(sys.argv) == 5 and sys.argv[1] == "seed-spec":
        print(seed_spec_prompt(sys.argv[2], sys.argv[3], sys.argv[4]))
    elif len(sys.argv) == 4 and sys.argv[1] == "seed":
        print(seed_prompt(sys.argv[2], sys.argv[3]))
    else:
        print(__doc__.strip())
        sys.exit(2)
