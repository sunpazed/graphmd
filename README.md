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
- `->` is a relationship from this thing to another. `<-` is a relationship from another thing to this one.
- Every relationship is written in both files, so one read shows a thing's links in both directions.
- `[[teams/payments]]` is the path of the linked file, so following a link never needs a search.
- Struck-out facts are no longer true. They are kept, with the dates they were true.

A store's `README.md` holds the rules, the list of types, the list of relationship names and an index of every thing. It is also the seed: a new store starts as a copy of [seed/README.md](seed/README.md) with the types and relationships of its domain filled in.

## What we found

See [docs/results.md](docs/results.md) for the full results. In short:

<!-- results summary: filled in after the final round -->

## Repository layout

| Path                                     | What it is                                                                |
| ---------------------------------------- | ------------------------------------------------------------------------- |
| [docs/goals.md](docs/goals.md)           | The problem, goals, design parameters and targets                         |
| [docs/prior-art.md](docs/prior-art.md)   | RelateDB, db.md, Basic Memory, IWE, the MCP memory server, Zep and others |
| [docs/approach.md](docs/approach.md)     | The design and the reasons for each choice                                |
| [SPEC.md](SPEC.md)                       | The format, exactly: one file, version 0.4                                |
| [docs/spec-0.1.md](docs/spec-0.1.md)     | Version 0.1 of the format, as tested in round 1                           |
| [docs/tests.md](docs/tests.md)           | How the design was tested                                                 |
| [docs/results.md](docs/results.md)       | What the tests showed, round by round, and what changed                   |
| [seed/README.md](seed/README.md)         | The file a new store starts from                                          |
| [examples/larkspur/](examples/larkspur/) | An example store: 89 things and 252 relationships at a fictional company  |
| [tools/graphmd.py](tools/graphmd.py)     | Checker and repair tool (Python standard library only)                    |
| [tests/](tests/)                         | Test world, format generators, questions, prompts and scoring scripts     |
| [AGENTS.md](AGENTS.md)                   | Instructions for AI agents working with a store or in this repository     |

## Using it

Start a store:

```sh
mkdir my-memory && cp seed/README.md my-memory/README.md
# Edit the title, the Types and the Relationships sections for your domain.
```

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
