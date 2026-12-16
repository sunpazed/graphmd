# Examples

Three example stores in the graphmd format. Each is a folder with its own `README.md`, which holds the rules, the types, the relationship names and the index. Start there. [docs/syntax.md](../docs/syntax.md) explains the syntax.

| Store                             | Size                           | What it shows                                                                                                                                                                              |
| --------------------------------- | ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| [company-memory](company-memory/) | 7 entities                     | Facts that change over time, a planned move, partly known dates, mistakes marked `!`, `<->`, details and remarks, `_index.md` files, a continuation file, a merged entity, `source:` lines |
| [marco-memory](marco-memory/)     | 9 entities                     | A person's own memory: alternative names, a corrected value, a one-day meeting, an event with its own dates, an unknown end, `told:`, places inside places, `maybe_same_as`                |
| [larkspur](larkspur/)             | 89 entities, 252 relationships | A fictional company, generated for the tests in [docs/tests.md](../docs/tests.md)                                                                                                          |

Each store passes `python3 tools/graphmd.py check examples/<store>` with no errors, and `tests/test_tool.py` checks this.
