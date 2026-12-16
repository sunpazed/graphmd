# graphmd

Main · [Spec](../SPEC.md) · [Goals](goals.md) · [Approach](approach.md) · [Results](results.md) · [Prior art](prior-art.md) · [License](../LICENSE)

## Get it

[SPEC.md](../SPEC.md): version 0.7, draft, December 2026. One file of about 380 lines, about 7,600 tokens.

## Introduction

graphmd is a way to write a graph as a folder of plain text files. It is meant as long-term memory for AI agents, and as notes that people can read and edit.

graphmd is two things:

1. A plain text format for things, the named relationships between them, and when each fact was true.
2. A short set of rules, copied into every store, that let an agent read and change the graph with nothing but file tools.

The [spec](../SPEC.md) gives the details. A small checker exists, but nothing needs it.

The main design goal is that a store is as easy to read as possible. A person who has never heard of graphmd should be able to open any file and understand most of it. graphmd is to a graph database what Markdown is to a PDF. A PDF fixes exactly how a document looks, but needs software to make and to read. Markdown is a few conventions for plain text that people read as it is. A graph database answers complex queries quickly, but needs software, and keeps its data in a form people cannot read. graphmd is a few conventions for text files that people and agents read as they are, and that a program can load into a database if one is ever needed.

The easiest way to see what that means is to look at two files from a store.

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

These files say that Sam Patel, also called Sammy, has been on the Platform team since 1 October 2024. Sam was on the Payments team from February 2022 to the end of September 2024. That line is struck out because it is no longer true. The same fact is written in both files, with the arrow pointing from Sam to the team.

graphmd is free software, available under the terms of a BSD-style open source license. See [LICENSE](../LICENSE) for details.

## Goals

graphmd is designed for four kinds of reader and writer:

1. Agents with only basic file tools: read a file, read some lines, change a line, create a file. This is the weakest setup it has to work with.
2. Agents that can also search or run commands, as most coding agents can.
3. People, using a text editor, GitHub or Obsidian.
4. Small optional programs, such as a checker, that can be self-coded in a project or inline in code-mode.

We set eight goals:

- **It is a graph.** Things have types and properties. Relationships have names, and can carry dates and other details. An agent can follow them in both directions and across several steps.
- **It is plain text.** Markdown that reads normally on GitHub and in Obsidian, with clean line-by-line diffs in git.
- **It can be read without instructions.** An agent with no context can open any one file and state its facts correctly. The full rules fit in one short file inside the store.
- **It is cheap to read.** An agent reads only the files on the path to an answer, so the cost of a lookup does not grow with the store.
- **It works with basic tools.** Every graph-like operation can be made with file reads and line edits. Search, code-mode and scripts make it faster, but are not required.
- **It is simple to start.** A new store starts from a single short file that describes its types, its relationships and the rules.
- **It is safe to change.** Each fact is one line, and facts that change are retained as history, so a update only needs to address a few known lines.
- **It can be easily checked.** A short program can read a store as a graph and report broken links and missing lines.

graphmd does not try to replace a graph database for millions of links, many writers at once, transactions or access control. It has no search by meaning and no query language. These are concepts outside of its goals, but can be implemented at the agents discretion.

[goals.md](goals.md) provides more detail, a quantified measure, and a target for each goal. This is evidenced in [What we found](#what-we-found).

## Philosophy

graphmd is meant to be as easy to read, and as easy for an agent to follow, as possible. Readability comes first. When it conflicts with another goal, readability wins.

The format borrows from things readers (humans and agents) already know:

- **Markdown**, for headings, list items and struck-out text.
- **Wikis such as Obsidian**, for `[[links]]`.
- **The N-Triples format**, for one fact per line.
- **ISO 8601**, for dates and ranges, including a range with no end (`2024-10-01/..`) and an end that is not known (`2022-02-01/`).
- **Graph databases**, where each record points straight to its neighbours in both directions, so finding and following concepts without search is inexpensive.
- **Temporal knowledge graphs**, where a fact that stops being true is marked as history, and not deleted.
- **Memory systems that use a folder of notes**, where an agent reads a small index first and then opens only what it needs. 

The syntax is made only of ASCII punctuation, chosen to look like what it means:

- `->` points from the thing whose file this is.
- `<->` joins two things that are related in the same way to each other.
- `~~struck out~~` reads as no longer true.
- `=` gives another name.
- `!` marks a fact that was never true, followed by the reason.

graphmd has no "words" of its own. Every "word" in a store, including type names and relationship names, belongs to the store and can be in any language or script. `Tomás Herrera` is `people/tomás-herrera`, and `田中太郎` is `people/田中太郎`.

### Why use it

- **People and agents read the same files.** A store is plain text that anyone can open, read and correct in a text editor, on GitHub or in Obsidian. Models given single files with no instructions at all restated every fact, including its direction and whether it was still true.
- **It needs no software.** An agent that can only read a file, read some lines, change a line and create a file can follow links, answer questions and record changes. In the tests on generated data, agents with only those tools answered every question and made every expected change.
- **Following a link backwards takes one read.** Each relationship is written in both files, so a team's file answers "who is on this team?". When each relationship was written only once, an agent with no search needed 58 reads instead of 27 for the same questions.
- **In the tests, the cost of a question did not grow with the store.** At 901 things, agents read about 5,000 tokens of stored data to answer a set of questions. That is less than at 89 things. The same facts in one JSON lines file took about 107,000 tokens, because the agent had to read the whole file.
- **It keeps history.** A fact that ends is struck out and keeps its dates. A mistake is marked as never true rather than deleted. A store can say what was true on a given date, and git shows which fact changed and when.
- **It works in any language.** The syntax is punctuation only. Names, types and relationship names can be in any script.
- **Mistakes are easy to find.** Each rule is about one line, or a pair of lines, so a short program can check a store. The included checker reports broken links and relationships with a missing second line.

### The cost of using a graph

- **Space.** Writing each relationship twice makes a store 1.26 times the size of the same facts in JSON lines.
- **Reading the rules.** An agent reads the store's README at the start of each session: about 850 tokens of rules, plus the index. The read costs above include this. The full spec, about 7,600 tokens, is needed only to build a store from nothing.
- **Two edits per change.** Every new or ended relationship changes two files. If a writer forgets one, the store disagrees with itself until the checker finds it.
- **Building from raw notes is slow.** One agent took 38 minutes and 366 file writes to turn two days of meeting summaries into a store. The store had 1.77 times the words of the summaries, partly because the builder copied prose into notes.
- **Small sources do not need it.** When everything fits in one reading, an agent can read the source directly. Agents that read every one of the two days of meeting summaries answered all 12 test questions. Agents using the store got 10 or 11 right and the rest partly right, while reading half as much.
- **No query language.** The agent plans each query and reads one file per step. A question such as "every service with a given property" needs a read of every file of that type.
- **One writer at a time.** Two agents changing the same file at once can lose a change, and there are no transactions.
- **Judgement still matters.** The spec gives rules of thumb for what becomes a thing, what becomes a line and what stays as free text, and for copying values from other files. Writers still decide, so two writers can shape the same notes differently. In the meetings test, both agents using the store missed a pair of deadlines that sat in a file's notes. In a store built over a repository's documents, some copied values had lost the comment that changed their meaning.
- **No search by meaning.** An agent needs a thing's name, or another name listed in the index.

### When to use it

graphmd suits memory that:

- people will read and correct, as well as agents
- will grow past what an agent can read in one go
- records who relates to what, and since when
- should live in plain files under version control, with no server
- maps documents you already have, such as a repository's notes, with a line on each thing naming its document

It suits less well:

- a small set of notes an agent can read whole
- data that many agents write at the same time
- questions that need counts and filters across thousands of things

Compared with other common ways to store an agent's memory:

|                                                      | graphmd                                 | Graph database                    | One JSON lines file                      | Folder of prose notes           |
| ---------------------------------------------------- | --------------------------------------- | --------------------------------- | ---------------------------------------- | ------------------------------- |
| People can read and edit it                          | Yes, in any text editor                 | No, it needs its own software     | With difficulty: one long line per entry | Yes                             |
| Needs software to use                                | No                                      | Yes, a server or library          | No                                       | No                              |
| Find what links to a thing, with file reads only     | One read                                | Not possible without its software | Read the whole file                      | Read every note                 |
| Records when each fact was true                      | Yes                                     | Only if the design adds it        | Not on relationships                     | Only in prose                   |
| Stored data read per set of questions, at 901 things | About 5,000 tokens                      | Not tested                        | About 107,000 tokens                     | About 80,000 tokens (estimated) |
| Size, against JSON lines                             | 1.26 times                              | Not tested                        | 1                                        | 0.72 times                      |
| Complex queries                                      | Planned by the agent, one read per step | One query                         | Read everything                          | Read everything                 |

## Overview

**One thing, one file. One fact, one line.** A file's path is the identity of the thing it describes, and a link is that path. A line is the unit of reading and of editing, so an edit that replaces one line changes one fact.

**Every relationship is written twice.** It appears with `->` in the file it starts from and with `<-` in the other file. A relationship that reads the same both ways, such as "works with", appears with `<->` in both. Writing it twice costs space and a second edit. It means one read of a team's file shows who is in the team, without searching the whole store. An agent with no search can answer "what points at this?" with one read.

**Nothing is deleted.** A fact that stops being true is struck out and keeps its dates. A fact that was never true is struck out and marked `!` with the reason. A store can say what was true on any date.

**The store explains itself.** Its `README.md` holds the rules for reading and changing it, its types, its relationship names and an index of every thing. Pointing an agent at the folder is enough.

**Reads stay small as the store grows.** Each file holds one thing's facts, so its size depends on how many links it has, not on the size of the store. The index is the only file that grows, and it is split by type, then into parts, when it gets long.

**Reading is lenient; writing is careful.** A line that does not match a pattern is kept as text, not treated as an error. Writers follow the rules exactly, and a checker reports what they missed.

## Requirements

None, beyond a text editor. A store is a folder of UTF-8 text files.

An agent needs four actions: read a file, read some lines of a file, change a line, and create a file. Search makes some steps faster, but nothing needs it.

The checker, `tools/graphmd.py`, needs Python 3.9 or later and nothing else. It reports broken links, relationships with no second line, and dates that make no sense. It can add missing second lines and index lines.

## What we found

We tested graphmd in three rounds on generated stores of 89 and 901 things at a fictional company, using Claude agents (Haiku, Sonnet and Opus) with no prior context. Rounds 1 to 3 tested versions 0.1 to 0.4. In most runs the agent could only read a file, read some lines, edit a line and create a file. Most conditions ran once, so small differences mean little. Every run is in [results.md](results.md).

### Against the targets

We set a target for each measure before testing. Version 0.4 met all seven.

| Measure                 | Target                                                 | Result                                                                                                                                                 |
| ----------------------- | ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Accuracy                | At least 90% of questions right, with basic tools      | 100% in every read run from round 2 on: 12 of 12 questions at 89 and at 901 things, and 6 of 6 held-back questions at 901 things, with Opus and Sonnet |
| Read cost               | Less stored data read than JSON lines                  | 5,000 to 7,000 tokens a run, against 10,394 for JSON lines at 89 things and about 107,000 at 901                                                       |
| Growth                  | Less than 1.5 times the read cost at 10 times the size | 0.77 times: 5,345 tokens at 901 things against 6,916 at 89                                                                                             |
| Writes                  | No checker errors after an agent's updates             | 5 of 5 runs made every expected change (18 of 18, or 23 of 23 at 901 things), with no checker errors and no unrelated changes                          |
| Building a store        | Passes the checker, with at least 90% of the facts     | 4 of 4 stores held all 41 facts, with no errors or warnings. Agents then answered 23 of 24 questions from them                                         |
| Reading with no context | Every fact restated correctly                          | Haiku and Sonnet restated every fact in all three tests, including each relationship's direction and whether it had ended                              |
| Size                    | At most 1.5 times JSON lines                           | 1.26 times: 13,134 tokens against 10,394                                                                                                               |

The growth target was met only after round 2. Before it, the agent at 901 things read 1.58 times as much as at 89, mostly index files it did not need. Once the README told agents to make a thing's key from its name and open the file directly, it read less at 901 things than at 89.

### Against other formats

Opus, the same questions in each format, with basic tools. "Data read" is the tokens of stored files the agent read.

| Store and questions               | Format                              | Right | Reads | Data read |
| --------------------------------- | ----------------------------------- | ----: | ----: | --------: |
| 89 things, 12 questions           | graphmd                             |    12 |    25 |     6,223 |
|                                   | graphmd, relationships written once |    12 |    54 |     7,234 |
|                                   | JSON lines                          |    12 |     1 |    10,394 |
|                                   | Prose notes                         |    12 |    69 |     6,487 |
| 901 things, 12 questions          | graphmd                             |    12 |    29 |     5,345 |
|                                   | JSON lines                          |    12 |     7 |   109,244 |
| 901 things, 6 held-back questions | graphmd                             |     6 |    21 |     5,182 |
|                                   | JSON lines                          |     6 |     8 |   107,082 |

- **At 89 things, every format answered every question.** JSON lines was quickest: one read of the whole file, 94 seconds against 158 for graphmd, and about the same agent tokens.
- **At 901 things, graphmd read about a twentieth of the data JSON lines read, and used about a seventh of the agent tokens:** 26,566 against 192,268 on the held-back questions. The JSON lines file was too large to read in one call.
- **Writing each relationship in both files is what lets basic tools follow links backwards.** With each relationship written once, the agent needed 54 reads instead of 25, and 58 instead of 27 in a second run. Prose notes needed 69. With search, the four formats were close: 6 to 14 calls and 6,000 to 9,000 tokens of data.

### Real data

**Meeting notes (version 0.4).** One Opus agent, given only `SPEC.md`, built a store from 21 summaries of two days of a team's meetings (29,519 tokens):

- 353 things and 889 relationships, with no checker errors
- 38 minutes, 395 tool calls and 436,377 agent tokens
- 1.77 times the words of the summaries, a third of it free text copied from the discussion

New agents then answered 12 questions, from the store or from the summaries:

| Source    | Model  | Right | Partly right | Reads | Data read |
| --------- | ------ | ----: | -----------: | ----: | --------: |
| Store     | Opus   |    11 |            1 |    38 |    16,041 |
| Store     | Sonnet |    10 |            2 |    28 |    14,903 |
| Summaries | Opus   |    12 |            0 |    21 |    29,519 |
| Summaries | Sonnet |    12 |            0 |    21 |    29,519 |

The store halved the data read. Both store agents gave the same partial answer: they missed two deadlines that sat in a file's free text. Building cost about 20 times what the store saves on one set of questions, so at two days of notes it repays the build only after about 20 sessions.

**A store over a repository's documents (version 0.5).** An agent built a store of 272 things, with a line on each thing naming its document. The checker found no errors. An agent with only file tools answered 8 of 8 questions in 51 reads, 38 of them for the one question that filtered by a property. A review against the documents found that the copied values matched, but some had lost the comment that changed their meaning.

**A benchmark of a store built by a program (version 0.7).** A store of about 320 files over a repository's documents, against grep and an older index of the same repository. Same model, same question, one run each:

| Agent           | Tool calls | Tokens | Time    |
| --------------- | ---------: | -----: | ------- |
| Using the store |         45 |   238k | 8.6 min |
| Using grep      |         57 |   295k | 7.9 min |

Both reached the same answer. The store agent found 8 related things that grep never reached, but left the store 22 times for facts that only the source files held.

## Status

graphmd is a research project. The format is a draft and will change as tests find gaps. All tests so far used Claude models and, apart from the meeting notes and one repository's documents, generated data. No person has yet been asked to read a store and say how readable it is, even though that is the first goal. We plan to ask people who have not seen the project to read sample stores.
