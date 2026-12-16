# graphmd

graphmd is a way to store a graph (things, and named relationships between them) as a folder of plain markdown files. It is meant to be the long-term memory of an AI agent. The goal is a store that:

- people can read and edit
- an agent can follow in both directions using only "read a file" and "edit a line"
- costs about the same to query whether it holds a hundred things or a thousand

This repository is a research project. It contains the design, a small reference checker, a test harness, and the results of testing the design with AI agents that had no prior context.

## What it looks like

One file per thing. The folder is its type; the path is its id.

`teams/payments.md`:

```markdown
# Payments team
Billing, invoicing and the ledger.

- aka = pay team
- slack: #team-payments

- member_of <- [[people/alice-chen]] (2023-06-01/..)
- ~~member_of <- [[people/sam-patel]]~~ (2022-02-01/2024-09-30)
- leads <- [[people/deepa-raman]] (2022-01-01/..)
- owned_by <- [[services/billing-api]]
```

`people/sam-patel.md`:

```markdown
# Sam Patel
Senior engineer.

- role: senior engineer
- member_of -> [[teams/platform]] (2024-10-01/..)
- ~~member_of -> [[teams/payments]]~~ (2022-02-01/2024-09-30)
- reports_to -> [[people/tomás-herrera]] (2024-10-01/..)
```

- Each `- ` line is one fact.
- `->` is a relationship from this thing to another. `<-` is a relationship from another thing to this one. `<->` is a relationship that reads the same both ways, such as `works_with`.
- Every relationship is written in both files, so one read shows a thing's links in both directions.
- `[[teams/payments]]` is the path of the linked file, so following a link never needs a search.
- Struck-out facts are no longer true. They are kept, with the dates they were true.

A store's `README.md` holds the rules, the list of types, the list of relationship names and an index of every thing. It is also the seed: a new store starts as a copy of [seed/README.md](seed/README.md) with the types and relationships of its domain filled in.

## What we found

See [docs/results.md](docs/results.md) for the full results. In short:

- **Agents answer as well from graphmd as from the other formats, and read far less.** Every read run from round 2 on answered every question, including six held back until the last round. graphmd agents read 5,000 to 7,000 tokens of stored data per run. JSON lines needed 10,394 tokens at 89 things and about 107,000 at 901.
- **The cost of a read did not grow with the store.** At 901 things an agent read less than at 89, once the README told it to open a thing's file from its name and use the index only as a fallback.
- **Writing each relationship in both files is what makes basic tools enough.** Without it, an agent with no search read 58 files instead of 27 for the same questions. Agents updated both files correctly in every write run, and the checker caught the one slip made while building a store.
- **Agents with no instructions read the files correctly.** Haiku and Sonnet, given files without the README, restated every fact, its direction and whether it was still true.
- **An agent can build a store from SPEC.md alone.** Its stores were as good as those built from a prepared seed. Most of the spec's changes came from what agents wrote when building stores, such as words in brackets and dates known only to the month.
- **The format is 1.26 times the size of JSON lines,** because each relationship is written twice. Recording where each fact came from, which is optional, adds about half again.

These tests used Claude models and generated test data, and most conditions ran once. They tested version 0.4; versions 0.5 to 0.7 changed the format after them. No person has yet read a store to check how readable it is.

**In progress: real data.** An agent built a store of 353 things from two days of real meeting summaries, using only SPEC.md, and the checker found no errors. The store has 1.77 times the words of the summaries. On 12 questions, agents answering from the store got 10 or 11 right and the rest partly right, and read half as much data. Agents that read all the summaries, which still fit in one reading at two days, got all 12 right. See [docs/results.md](docs/results.md), "Real data".

**A store over a repository's documents.** An agent built a store of 272 things from version 0.5, as a map over the documents in an existing repository, with a `source:` line on each thing. The checker found no errors, and an agent with only file tools answered 8 of 8 questions in 51 reads. A review against the documents found copied values that had lost the comment qualifying them. This led to the guidance in 0.5 on copying values, `<->` in 0.6, and the changes in 0.7. See [docs/results.md](docs/results.md).

## Repository layout

| Path                                                       | What it is                                                                                         |
| ---------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| [docs/goals.md](docs/goals.md)                             | The problem, goals, design parameters and targets                                                  |
| [docs/prior-art.md](docs/prior-art.md)                     | RelateDB, db.md, Basic Memory, IWE, the MCP memory server, Zep and others                          |
| [docs/approach.md](docs/approach.md)                       | The design and the reasons for each choice                                                         |
| [SPEC.md](SPEC.md)                                         | The format, exactly: one file, version 0.7                                                         |
| [docs/spec-0.1.md](docs/spec-0.1.md)                       | Version 0.1 of the format, as tested in round 1                                                    |
| [docs/tests.md](docs/tests.md)                             | How the design was tested                                                                          |
| [docs/results.md](docs/results.md)                         | What the tests showed, round by round, and what changed                                            |
| [seed/README.md](seed/README.md)                           | The file a new store starts from                                                                   |
| [examples/larkspur/](examples/larkspur/)                   | An example store: 89 things and 252 relationships at a fictional company                           |
| [tools/graphmd.py](tools/graphmd.py)                       | Checker and repair tool (Python standard library only)                                             |
| [tests/](tests/)                                           | Test world, format generators, questions, prompts and scoring scripts                              |
| [docs/introducing-graphmd.md](docs/introducing-graphmd.md) | An introduction: overview, philosophy and results so far                                           |
| [docs/syntax.md](docs/syntax.md)                           | The syntax explained for people, with worked examples                                              |
| [LICENSE](LICENSE)                                         | BSD 3-Clause License                                                                               |
| [AGENTS.md](AGENTS.md)                                     | Instructions for AI agents working with a store or in this repository                              |
| `examples-meetings*/`                                      | Real meeting notes, the store built from them and the test materials. Local only: git ignores them |

## Using it

Start a store:

```sh
mkdir my-memory && cp seed/README.md my-memory/README.md
# Edit the title, the Types and the Relationships sections for your domain.
```

Or give an agent `SPEC.md` and ask it to create a store in its own folder. Its "Choosing what to record" and "A store that maps other files" sections cover the decisions the format leaves open.

Check a store, and add any missing mirror lines and index lines:

```sh
python3 tools/graphmd.py check my-memory
python3 tools/graphmd.py fix my-memory
python3 tools/graphmd.py show my-memory people/sam-patel
```

Run the tests that need no agent:

```sh
python3 tests/test_tool.py
uv run --with tiktoken python tests/static.py /tmp/graphmd-build
```

## License

graphmd is free software, available under the terms of a BSD-style open source license. See [LICENSE](LICENSE).
