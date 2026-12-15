# graphmd

Main · [Spec](../SPEC.md) · [Approach](approach.md) · [Results](results.md) · [Prior art](prior-art.md) · [License](../LICENSE)

## Get it

[SPEC.md](../SPEC.md): version 0.4, draft, December 2026. One file of about 340 lines.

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

## Philosophy

graphmd is meant to be as easy to read, and as easy for an agent to follow, as possible. Readability comes first. When it conflicts with another goal, readability wins.

The format borrows from things readers already know:

- **Markdown**, for headings, list items and struck-out text.
- **Wikis such as Obsidian**, for `[[links]]`.
- **The N-Triples format**, for one fact per line.
- **ISO 8601**, for dates and ranges, including a range with no end (`2024-10-01/..`) and an end that is not known (`2022-02-01/`).
- **Graph databases**, where each record points straight to its neighbours in both directions, so following a link needs no search. That idea is why every relationship is written in both files it connects.
- **Temporal knowledge graphs**, where a fact that stops being true is closed, not deleted.
- **Agent memory projects that use a folder of notes,** where an agent reads a small index first and then opens only what it needs. [Prior art](prior-art.md) covers each of these.

The syntax is made only of ASCII punctuation, chosen to look like what it means:

- `->` points from the thing whose file this is.
- `~~struck out~~` reads as no longer true.
- `=` gives another name.
- `!` marks a fact that was never true, followed by the reason.

graphmd has no words of its own. Every word in a store, including type names and relationship names, belongs to the store and can be in any language or script. `Tomás Herrera` is `people/tomás-herrera`, and `田中太郎` is `people/田中太郎`.

## Overview

**One thing, one file. One fact, one line.** A file's path is the identity of the thing it describes, and a link is that path. A line is the unit of reading and of editing, so an edit that replaces one line changes one fact.

**Every relationship is written twice.** It appears with `->` in the file it starts from and with `<-` in the other file. Writing it twice costs space and a second edit. It means one read of a team's file shows who is in the team, without searching the whole store. An agent with no search can answer "what points at this?" with one read.

**Nothing is deleted.** A fact that stops being true is struck out and keeps its dates. A fact that was never true is struck out and marked `!` with the reason. A store can say what was true on any date.

**The store explains itself.** Its `README.md` holds the rules for reading and changing it, its types, its relationship names and an index of every thing. Pointing an agent at the folder is enough.

**Reads stay small as the store grows.** Each file holds one thing's facts, so its size depends on how many links it has, not on the size of the store. The index is the only file that grows, and it is split by type, then into parts, when it gets long.

**Reading is lenient; writing is careful.** A line that does not match a pattern is kept as text, not treated as an error. Writers follow the rules exactly, and a checker reports what they missed.

## Requirements

None, beyond a text editor. A store is a folder of UTF-8 text files.

An agent needs four actions: read a file, read some lines of a file, change a line, and create a file. Search makes some steps faster, but nothing needs it.

The checker, `tools/graphmd.py`, needs Python 3.9 or later and nothing else. It reports broken links, relationships with no second line, and dates that make no sense. It can add missing second lines and index lines.

## What we found

graphmd was tested in three rounds with Claude agents that had no prior context and, in most tests, only the four basic actions. The full results are in [results.md](results.md).

- **Accuracy:** agents answered every test question from a 901-thing store, including six questions held back until the last round.
- **Reading:** per set of questions, agents read 5,000 to 7,000 tokens of stored data. Reading a JSON lines file of the same facts took 10,394 tokens at 89 things and about 107,000 at 901.
- **Growth:** at 901 things an agent read less than at 89, once the store's rules told it to open a thing's file from its name and use the index only as a fallback.
- **Writing:** agents made every expected change, in both files, in every write test.
- **Reading with no instructions:** agents restated every fact in a file correctly, including its direction and whether it was still true.
- **Building from the spec alone:** an agent can build a store from `SPEC.md` and some notes. The stores matched those built from a prepared starting file.
- **Size:** a store is 1.26 times the size of the same facts in JSON lines.

The first test on real data built a store of 353 things from two days of a team's meeting summaries, using only `SPEC.md`. The checker found no errors. At that size, agents answering from the store read half as much as agents reading every summary, but got two answers partly right where the others got none wrong. The summaries still fitted in one reading. Testing with more days of meetings is next.

## Status

graphmd is a research project. The format is a draft and will change as tests find gaps. All tests so far used Claude models and, apart from the meeting notes, generated data. No person has yet been asked to read a store and say how readable it is, even though that is the first goal. We plan to ask people who have not seen the project to read sample stores.
