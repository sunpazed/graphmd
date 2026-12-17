# Instructions for agents

## Working with a graphmd store

Read the store's `README.md` first. It holds the rules for reading and changing the store, its types and relationship names, and its index. The full format is in [SPEC.md](SPEC.md).

- To find an entity, make its key from its name and open the file. Use the index when that file does not exist, or when you only have an alternative name.
- Read an entity's continuation files too: a line such as `- [[teams/platform.member_of]]` means more of its facts are in that file.
- Before adding an entity, or deciding that a referenced entity does not exist, look up its name in the index, including alternative names.
- Write every relationship in both files, with `->` in one and `<-` in the other, and the same details. A relationship that reads the same both ways has `<->` in both.
- Never delete a fact. Strike it out and add its end date, or `! <reason>` if it was never true. A fact with a single date records an occurrence and is not struck out when the date passes.
- If you can run commands, check the store afterwards with `python3 tools/graphmd.py check <store>`.

## Working in this repository

This repository is a research project about the format. The docs record what was tested and found, round by round.

| Path               | What it is                                                                                                  |
| ------------------ | ----------------------------------------------------------------------------------------------------------- |
| `SPEC.md`          | The format, version 0.8. Its last section is the template copied into every store's README.                 |
| `seed/README.md`   | The template, word for word; a test checks this.                                                            |
| `README.md`        | The introduction (goals, philosophy, pros and cons, results), then the repository layout and how to use it. |
| `docs/syntax.md`   | The syntax for people, with short examples taken from `examples/`.                                          |
| `docs/goals.md`    | The goals, and a measure and target for each.                                                               |
| `docs/results.md`  | What each round and benchmark showed, and what changed. Add new results here.                               |
| `docs/tests.md`    | How the tests work.                                                                                         |
| `examples/`        | Three example stores. Every one must pass the checker; a test checks this.                                  |
| `tools/graphmd.py` | The checker: `check`, `fix`, `stats` and `show`. Python standard library only.                              |
| `tests/`           | The test worlds, the store generator, questions, prompts and scorers.                                       |

When the template in `SPEC.md` changes, update everything that copies or quotes it:

- `seed/README.md`: the whole template.
- `tests/seed/marco-seed.md`, `examples/company-memory/README.md` and `examples/marco-memory/README.md`: the sections from "How to read this store" up to "Types".
- `examples/larkspur/README.md`: copy it from the `gm/` store that `tests/static.py` builds.
- `tests/build.py` (`GM1_CHANGES`) and `tests/keys_test.py` (`TEMPLATE_KEY_RULE`), if a line they quote has changed.

Before committing a change, run:

```sh
python3 tests/test_tool.py
uv run --with tiktoken python tests/static.py /tmp/graphmd-build
```

Rules:

- **Private data never enters git.** Keep real notes or documents only in folders that `.gitignore` lists; the `examples-meetings*/` names remain reserved for this. Never commit such data, quote it in committed files, or publish it. Stage files by name, not with `git add -A`.
- **Results from private repositories are recorded as figures and patterns only:** no names, identifiers, field names or domain data.
- **Agent tests run in a temporary folder outside the repository**, so test agents cannot read the design documents. They use only the tools the test allows.
- **Docs use a formal, precise technical register,** with British spelling. Use the spec's terms: "entity", "alternative name", "relationship", "strikethrough". Check every figure against `docs/results.md`. Markdown tables are padded so their columns line up as plain text.
- **`docs/results.md`, `approach.md`, `tests.md` and `prior-art.md` record their time.** Add to them; do not rewrite past rounds. Mark a figure that has since changed as past ("was then") rather than deleting it.
