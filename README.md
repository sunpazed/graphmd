# graphmd

Main · [Syntax](docs/syntax.md) · [Spec](SPEC.md) · [Goals](docs/goals.md) · [Approach](docs/approach.md) · [Results](docs/results.md) · [Prior art](docs/prior-art.md) · [License](LICENSE)

## Get it

[SPEC.md](SPEC.md): version 0.7, draft, December 2026. One file of about 460 lines, about 6,900 tokens.

## Introduction

graphmd is a plain text format for representing a graph as a directory of files. It is designed to serve as long-term memory for AI agents while remaining accessible to people who want to read, understand, and edit its contents.

graphmd consists of two parts:

1. A plain text format for representing entities, named relationships between them, and the periods during which facts are true.
2. A concise set of rules, included in every store, that enables agents to read and modify the graph using only standard file operations.

The [specification](SPEC.md) defines the format and its rules. A lightweight checker is available, but its use is entirely optional.

The primary design goal is human readability. Someone with no prior knowledge of graphmd should be able to open any file in a store and understand most of its contents.

graphmd is to a graph database what Markdown is to a PDF. A PDF provides precise control over document presentation but requires software to create and render it. Markdown, by contrast, uses simple plain text conventions that remain readable in their original form.

Similarly, a graph database provides efficient querying and traversal but requires specialised software to access its contents. graphmd uses a small set of conventions for representing graph data in plain text, allowing people and agents to work with it directly. If a graph database is needed, the same data can be loaded into one.

The simplest way to illustrate graphmd is to examine two files from a store.

`people/sam-patel.md`:

```markdown
# Sam Patel
Senior engineer.

- aka = Sammy
- role: senior engineer
- member_of -> [[teams/platform]] (2024-10-01/..)
- ~~member_of -> [[teams/payments]]~~ (2022-02-01/2024-09-30)
- reports_to -> [[people/tomás-herrera]] (2024-10-01/..)
```

`teams/payments.md`:

```markdown
# Payments team
Billing, invoicing and the ledger.

- aka = Pay team
- member_of <- [[people/alice-chen]] (2023-06-01/..)
- ~~member_of <- [[people/sam-patel]]~~ (2022-02-01/2024-09-30)
- owned_by <- [[services/billing-api]]
```

These files describe Sam Patel, also known as Sammy, who has been a member of the Platform team since 1 October 2024. Sam was previously a member of the Payments team from 1 February 2022 to 30 September 2024. The strikethrough indicates that this relationship is no longer active, while the dates preserve its history.

The relationship between Sam and the Payments team is recorded in both files. The arrows express the same direction, from Sam to the team, regardless of which file the relationship appears in. This allows readers to discover the relationship from either file without searching the rest of the store.

graphmd is free software, available under the terms of a BSD-style open source license. See [LICENSE](LICENSE) for details.

## Goals

graphmd is designed for four kinds of readers and writers:

1. Agents with only basic file tools: reading files or individual lines, editing lines, and creating files. This is the minimum set of capabilities graphmd requires.
2. Agents with additional capabilities, such as search and command execution, as provided by most coding agents.
3. People using a text editor, GitHub, or Obsidian.
4. Lightweight, optional programs, such as checkers, which can be implemented within a project or directly in code-mode.

graphmd has eight design goals:

- **It represents a graph.** Entities have types and properties. Relationships have names and can carry dates and other details. Agents can traverse relationships in both directions and across multiple steps.
- **It is plain text.** Files use Markdown that renders naturally on GitHub and in Obsidian, with clear, line-by-line diffs in Git.
- **It is self-explanatory.** An agent with no prior knowledge of graphmd should be able to open an individual file and interpret its facts correctly. The complete rules fit in a single, short file within the store.
- **It is inexpensive to read.** An agent can follow relationships and read only the files relevant to a lookup. The cost of a targeted lookup depends on the files traversed rather than the total size of the store.
- **It works with basic tools.** All graph operations can be performed through file reads and line edits. Search, code-mode, and scripts can improve efficiency but are not required.
- **It is easy to initialise.** A new store begins with a single, short file defining its types, relationships, and operating rules.
- **It is safe to modify.** Each fact occupies a single line, and historical facts are retained rather than overwritten. Updates are therefore localised to a small number of identifiable lines.
- **It is easy to validate.** A lightweight program can parse a store as a graph and identify structural inconsistencies, broken links, and missing reciprocal relationship entries.

graphmd is not intended to replace a graph database for workloads involving millions of relationships, concurrent writers, transactions, or access control. It does not provide semantic search or a query language. These capabilities are outside the scope of the format but can be implemented independently by agents or supporting software as needed.

[goals.md](docs/goals.md) provides more detail, a quantified measure, and a target for each goal. This is evidenced in [What we found](#what-we-found).

## Philosophy

graphmd prioritises human readability and ease of navigation for agents. When readability conflicts with another design goal, readability takes precedence.

The format draws on conventions and concepts already familiar to people and agents:

- **Markdown**, for headings, list items, and strikethrough.
- **Wiki-style linking**, as used in Obsidian, for `[[links]]`.
- **N-Triples**, for representing each fact on a separate line.
- **ISO 8601**, for date and interval notation, including open-ended intervals (`2024-10-01/..`) and intervals with an unspecified end date (`2022-02-01/`).
- **Graph databases**, for direct navigation between related entities in both directions, allowing relationships to be discovered and traversed without searching the store.
- **Temporal knowledge graphs**, for preserving historical facts rather than deleting them when they cease to be true.
- **File-based memory systems**, for progressive discovery, where an agent reads a small index first and opens additional files only as needed.

The structural syntax uses only ASCII punctuation, chosen to convey its meaning visually:

- `->` indicates an outgoing relationship from the entity described in the current file.
- `<-` indicates an incoming relationship to that entity.
- `<->` indicates a symmetric relationship with the same meaning in both directions.
- `~~strikethrough~~` indicates a fact that is no longer true.
- `=` introduces an alternative name.
- `!` marks a fact that was never true, followed by the reason.

graphmd defines no reserved vocabulary. All type, property, relationship, and detail names are defined by the store and may use any language or writing system. This also applies to entity names and file paths: `Tomás Herrera` can be represented by `people/tomás-herrera`, and `田中太郎` by `people/田中太郎`.

### Why use it

- **People and agents work with the same files.** A store consists of plain text files that anyone can read and edit in a text editor, on GitHub, or in Obsidian. In testing, models given individual files without instructions correctly interpreted every fact, including relationship direction and whether each fact was still true.
- **It requires no specialised software.** Agents equipped with only basic file-reading and editing tools can traverse relationships, answer questions, and record changes. In tests using generated data, agents limited to these tools answered every question correctly and made every expected change.
- **Relationships are directly accessible in both directions.** Each relationship is recorded in both participating files, allowing a team's file to answer "Who is on this team?" without searching the store. When relationships were recorded only once, an agent without search capabilities required 58 file reads instead of 27 to answer the same questions.
- **Read costs remain low as the store grows.** In testing, agents read approximately 5,000 tokens of stored data to answer a set of questions in a store containing 901 entities—fewer tokens than in a store containing 89 entities. The same data stored in a single JSON Lines file required approximately 107,000 tokens, as the agent had to read the entire file.
- **It preserves history.** A fact that ceases to be true is struck out while retaining its dates. Incorrect facts are explicitly marked as never having been true rather than deleted. This allows readers to determine what was true at a given date, while Git records when individual facts were modified.
- **It is language-independent.** The structural syntax consists entirely of ASCII punctuation. Entity names, types, properties, relationships, and details can be expressed in any language or writing system.
- **It is easy to validate.** Structural rules apply to individual lines or pairs of corresponding lines, making it possible to validate a store with a lightweight program. The included checker identifies broken links and missing corresponding relationship entries.

### The cost of using a graph

- **Storage overhead.** Recording each relationship in both participating files increases storage requirements. In testing, a graphmd store was 1.26 times the size of the equivalent data in JSON Lines.
- **Reading the rules.** An agent reads the store's README at the beginning of each session, consuming approximately 960 tokens of rules, plus the index. The read costs reported above include this overhead. The full specification, approximately 6,900 tokens, is only needed when creating a store from scratch.
- **Two edits per relationship change.** Creating or ending a relationship requires updating two files. If a writer omits one update, the store becomes inconsistent until the discrepancy is detected and corrected.
- **Initial construction can be slow.** In testing, one agent took 38 minutes and 366 file writes to construct a store from two days of meeting summaries. The resulting store contained 1.77 times as many words as the original summaries, partly because the agent retained portions of the original prose as notes.
- **No query language.** Agents plan and execute queries through file reads and relationship traversal. A query such as "Find every service with a given property" requires reading every entity file of that type.
- **Single-writer operation.** Concurrent modifications to the same file can result in lost updates. The format provides no transaction or concurrency control mechanisms.
- **Writer judgement remains important.** The specification provides guidelines for deciding what becomes an entity, what becomes a structured fact, what remains free text, and when to copy values between files. These decisions remain with the writer, so different writers may structure the same source material differently. In the meeting summaries test, both agents using the store missed two deadlines recorded in free-text notes. In another test involving repository documentation, some copied values lost accompanying comments that were essential to their interpretation.
- **No semantic search.** Without additional search capabilities, an agent needs to know an entity's name or an alternative name recorded in the index to locate it.

### When to use it

graphmd is well suited to memory that:

- Is maintained, read, and corrected by both people and agents.
- Grows beyond what an agent can read in a single pass.
- Records relationships between entities and how those relationships change over time.
- Needs to remain in plain text files under version control, without a dedicated server.
- Provides a structured graph over existing documents, such as repository documentation, with each entity referencing its corresponding source document.

It is less suitable for:

- Small collections of notes that an agent can read in their entirety.
- Data that requires concurrent writes from multiple agents.
- Workloads that involve frequent aggregation, filtering, or querying across thousands of entities.

The following comparison places graphmd alongside other common approaches to storing agent memory:

|                                                        | graphmd                                 | Graph database                    | One JSON lines file                      | Folder of prose notes           |
| ------------------------------------------------------ | --------------------------------------- | --------------------------------- | ---------------------------------------- | ------------------------------- |
| People can read and edit it                            | Yes, in any text editor                 | No, it needs its own software     | With difficulty: one long line per entry | Yes                             |
| Needs software to use                                  | No                                      | Yes, a server or library          | No                                       | No                              |
| Find what links to an entity, with file reads only     | One read                                | Not possible without its software | Read the whole file                      | Read every note                 |
| Records when each fact was true                        | Yes                                     | Only if the design adds it        | Not on relationships                     | Only in prose                   |
| Stored data read per set of questions, at 901 entities | About 5,000 tokens                      | Not tested                        | About 107,000 tokens                     | About 80,000 tokens (estimated) |
| Size, against JSON lines                               | 1.26 times                              | Not tested                        | 1                                        | 0.72 times                      |
| Complex queries                                        | Planned by the agent, one read per step | One query                         | Read everything                          | Read everything                 |

## Requirements

No specialised software is required. A graphmd store is a directory of UTF-8 plain text files that can be maintained using any text editor.

An agent requires four basic file operations: reading a file, reading a range of lines, editing a line, and creating a file. Search can improve efficiency but is not required.

The optional checker, `tools/graphmd.py`, requires `python` and has no external dependencies. It detects broken links, missing corresponding relationship entries, and invalid or inconsistent dates. It can also restore missing relationship and index entries.

## What we found

We evaluated graphmd using Claude agents with no prior knowledge of the format, most of which were limited to basic file operations. Version 0.4 met all seven evaluation targets established before testing. Detailed results for each run are available in [results.md](docs/results.md).

- **Accuracy.** Agents correctly answered every question in every read test across stores containing 89 and 901 entities, including questions withheld until the final round of testing.
- **Low read costs.** In a store containing 901 entities, an agent read approximately 5,000 tokens of stored data to answer a set of questions — around 5% of the tokens required to answer the same questions using equivalent data in JSON Lines.
- **Read costs independent of store size in testing.** Increasing the number of entities tenfold did not increase the read cost for the same set of questions.
- **Basic tools are sufficient.** Agents made every expected change across both participating files in every write test. They also constructed valid stores using the specification alone as their instructions.
- **Readable without instructions.** Models given individual files without the store's README correctly interpreted every fact.
- **Applicable to real-world data.** Stores constructed from meeting notes and repository documentation passed validation without errors. In an enterprise knowledge test, graphmd enabled an agent to discover related entities that grep-based searches missed, while requiring much fewer tool calls.

The evaluation also identified several trade-offs:

- **Storage overhead.** A graphmd store was 1.26 times the size of the equivalent data in JSON Lines, reflecting the duplication of relationship entries.
- **Construction cost.** One agent took 38 minutes to construct a store from two days of meeting notes.
- **An index, not a replacement for source material.** For small sources that fit within a single read, reading the original material was equally or more accurate. When a store represents a graph over existing documents, agents still need to consult those documents for additional detail.

# Status

graphmd is a research project. The format remains a draft and will evolve as further testing identifies limitations and gaps in the specification.

All evaluations to date have used Claude models and, with the exception of meeting notes and documentation from one repository, generated data.

Although human readability is the primary design goal, it has not yet been evaluated with human participants. We plan to conduct readability tests with people unfamiliar with graphmd, using sample stores to assess how accurately they interpret the contents without prior instruction.

# About

## Repository layout

| Path                                   | What it is                                                                            |
| -------------------------------------- | ------------------------------------------------------------------------------------- |
| [docs/syntax.md](docs/syntax.md)       | The syntax explained for people, with short examples                                  |
| [docs/goals.md](docs/goals.md)         | The problem, the goals, the design parameters, and a measure and target for each goal |
| [docs/prior-art.md](docs/prior-art.md) | RelateDB, db.md, Basic Memory, IWE, the MCP memory server, Zep and others             |
| [docs/approach.md](docs/approach.md)   | The design and the reasons for each choice                                            |
| [SPEC.md](SPEC.md)                     | The format, exactly: one file, version 0.7                                            |
| [docs/tests.md](docs/tests.md)         | How the design was tested                                                             |
| [docs/results.md](docs/results.md)     | What the tests showed, round by round, and what changed                               |
| [seed/README.md](seed/README.md)       | The file a new store starts from                                                      |
| [examples/](examples/)                 | Three example stores: a team's memory, a personal memory, and an 89-entity test store |
| [tools/graphmd.py](tools/graphmd.py)   | Checker and repair tool (Python standard library only)                                |
| [tests/](tests/)                       | Test world, format generators, questions, prompts and scoring scripts                 |
| [LICENSE](LICENSE)                     | BSD 3-Clause License                                                                  |
| [AGENTS.md](AGENTS.md)                 | Instructions for AI agents working with a store or in this repository                 |

## How to use it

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
