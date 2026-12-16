# Instructions for agents

## Working with a graphmd store

Read the store's `README.md` first. It holds the rules for reading and changing the store, its types and relationship names, and its index. The full format is in [SPEC.md](SPEC.md).

- To find an entity, make its key from its name and open the file. Use the index when that file does not exist, or when you only have an alternative name.
- Write every relationship in both files, with `->` in one and `<-` in the other, and the same details. A relationship that reads the same both ways has `<->` in both.
- Never delete a fact. Strike it out and add its end date, or `! <reason>` if it was never true.
- If you can run commands, check the store afterwards with `python3 tools/graphmd.py check <store>`.

## Working in this repository

This repository is a research project about the format. The docs record what was tested and found, round by round.

| Path               | What it is                                                                            |
| ------------------ | ------------------------------------------------------------------------------------- |
| `SPEC.md`          | The format. `seed/README.md` must stay identical to its template; a test checks this. |
| `docs/results.md`  | What each round showed and what changed. Add new results here.                        |
| `docs/tests.md`    | How the tests work.                                                                   |
| `tools/graphmd.py` | The checker. Python standard library only.                                            |
| `tests/`           | The test worlds, the store generator, questions, prompts and scorers.                 |

Before committing a change, run:

```sh
python3 tests/test_tool.py
uv run --with tiktoken python tests/static.py /tmp/graphmd-build
```

Rules:

- **`examples-meetings/`, `examples-meetings-store/` and `examples-meetings-test/` hold real meeting notes.** Git ignores them. Never commit them, quote them in committed files, or publish them. Stage files by name, not with `git add -A`.
- **Agent tests run in a temporary folder outside the repository**, so test agents cannot read the design documents. They use only the tools the test allows.
- **Docs are written in plain language.** Markdown tables are padded so their columns line up as plain text.
