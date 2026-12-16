# graphmd

graphmd is a way to store a graph (entities, and named relationships between them) as a folder of plain markdown files. It is meant to be the long-term memory of an AI agent. The goal is a store that:

- people can read and edit
- an agent can follow in both directions using only "read a file" and "edit a line"
- costs about the same to query whether it holds a hundred entities or a thousand

This repository is a research project. It contains the design, a small reference checker, a test harness, and the results of testing the design with AI agents that had no prior context.

## What it looks like

One file per entity. The folder is its type; the path is its id.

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
- `->` is a relationship from this entity to another. `<-` is a relationship from another entity to this one. `<->` is a relationship that reads the same both ways, such as `works_with`.
- Every relationship is written in both files, so one read shows an entity's links in both directions.
- `[[teams/payments]]` is the path of the linked file, so following a link never needs a search.
- Struck-out facts are no longer true. They are kept, with the dates they were true.

A store's `README.md` holds the rules, the list of types, the list of relationship names and an index of every entity. It is also the seed: a new store starts as a copy of [seed/README.md](seed/README.md) with the types and relationships of its domain filled in.

[docs/syntax.md](docs/syntax.md) explains the syntax with short examples, and [examples/](examples/) holds three complete stores.

## What we found

See [docs/results.md](docs/results.md) for the full results. In short:

- **Agents answer as well from graphmd as from the other formats, and read far less.** Every read run from round 2 on answered every question, including six held back until the last round. graphmd agents read 5,000 to 7,000 tokens of stored data per run. JSON lines needed 10,394 tokens at 89 entities and about 107,000 at 901.
- **The cost of a read did not grow with the store.** At 901 entities an agent read less than at 89, once the README told it to open an entity's file from its name and use the index only as a fallback.
- **Writing each relationship in both files is what makes basic tools enough.** Without it, an agent with no search read 58 files instead of 27 for the same questions. Agents updated both files correctly in every write run, and the checker caught the one slip made while building a store.
- **Agents with no instructions read the files correctly.** Haiku and Sonnet, given files without the README, restated every fact, its direction and whether it was still true.
- **An agent can build a store from SPEC.md alone.** Its stores were as good as those built from a prepared seed. Most of the spec's changes came from what agents wrote when building stores, such as words in brackets and dates known only to the month.
- **The format is 1.26 times the size of JSON lines,** because each relationship is written twice. Recording where each fact came from, which is optional, adds about half again.

These tests used Claude models and generated test data, and most conditions ran once. They tested version 0.4; versions 0.5 to 0.7 changed the format after them. No person has yet read a store to check how readable it is.

**In progress: real data.** An agent built a store of 353 entities from two days of real meeting summaries, using only SPEC.md, and the checker found no errors. The store has 1.77 times the words of the summaries. On 12 questions, agents answering from the store got 10 or 11 right and the rest partly right, and read half as much data. Agents that read all the summaries, which still fit in one reading at two days, got all 12 right. See [docs/results.md](docs/results.md), "Real data".

**A store over a repository's documents.** An agent built a store of 272 entities from version 0.5, as a map over the documents in an existing repository, with a `source:` line on each entity. The checker found no errors, and an agent with only file tools answered 8 of 8 questions in 51 reads. A review against the documents found copied values that had lost the comment qualifying them. This led to the guidance in 0.5 on copying values, `<->` in 0.6, and the changes in 0.7. See [docs/results.md](docs/results.md).

**A benchmark of a 0.7 store against grep.** A program built a store of about 320 files over a private repository. Asked the same question, an agent using the store and an agent using grep reached the same answer. The store agent used 45 tool calls and 238k tokens, against 57 and 295k, and found 8 related items that grep missed. It also left the store 22 times, for facts held only in the source files: the store worked as an index to them, not a replacement.

**Two texts of the 0.7 spec.** Haiku built a complete store from each of two texts with the same rules, and answered 16.8 and 17.8 of 18 questions from them, in one run each. The comparison led to the current text, which is shorter, and to five fixes: section links as GitHub writes them, one folder per pair of backticks, items that share a source identifier, kinds of link, and looking up alternative names.

## Repository layout

| Path                                                       | What it is                                                                                         |
| ---------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| [docs/introducing-graphmd.md](docs/introducing-graphmd.md) | An introduction: goals, philosophy, pros and cons, and results so far                              |
| [docs/syntax.md](docs/syntax.md)                           | The syntax explained for people, with short examples                                               |
| [docs/goals.md](docs/goals.md)                             | The problem, the goals, the design parameters, and a measure and target for each goal              |
| [docs/prior-art.md](docs/prior-art.md)                     | RelateDB, db.md, Basic Memory, IWE, the MCP memory server, Zep and others                          |
| [docs/approach.md](docs/approach.md)                       | The design and the reasons for each choice                                                         |
| [SPEC.md](SPEC.md)                                         | The format, exactly: one file, version 0.7                                                         |
| [docs/tests.md](docs/tests.md)                             | How the design was tested                                                                          |
| [docs/results.md](docs/results.md)                         | What the tests showed, round by round, and what changed                                            |
| [seed/README.md](seed/README.md)                           | The file a new store starts from                                                                   |
| [examples/](examples/)                                     | Three example stores: a team's memory, a personal memory, and an 89-entity test store              |
| [tools/graphmd.py](tools/graphmd.py)                       | Checker and repair tool (Python standard library only)                                             |
| [tests/](tests/)                                           | Test world, format generators, questions, prompts and scoring scripts                              |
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

Check a store, add any missing relationship entries and index entries, count its contents, and show one entity's relationships:

```sh
python3 tools/graphmd.py check my-memory
python3 tools/graphmd.py fix my-memory
python3 tools/graphmd.py stats my-memory
python3 tools/graphmd.py show my-memory people/sam-patel
```

Run the tests that need no agent:

```sh
python3 tests/test_tool.py
uv run --with tiktoken python tests/static.py /tmp/graphmd-build
```

## License

graphmd is free software, available under the terms of a BSD-style open source license. See [LICENSE](LICENSE).
