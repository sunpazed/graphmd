# Goals and design parameters

[Main](../README.md) · [Syntax](syntax.md) · [Spec](../SPEC.md) · Goals · [Approach](approach.md) · [Results](results.md) · [Prior art](prior-art.md) · [License](../LICENSE)

## The problem

AI agents need memory that persists across sessions. Much of it concerns entities, their
relationships and their history: who owns a service, which services call it, who
replaced whom on a team, and what changed when.

Graph databases handle this information well, but require a server or library and a
query language. Their data is not intended for people to read or edit directly.

Plain Markdown notes are easy to read and edit, but relationships expressed as prose or
untyped links are difficult for agents to follow reliably. An agent may read whole files
or folders to answer a narrow question, filling its context window with unrelated text.

graphmd asks whether a folder of plain text files can provide the useful parts of a
graph database while remaining easy for people to read and edit, and inexpensive for
agents to read.

**Readability comes first.** A person unfamiliar with graphmd should understand most of
any file. When readability conflicts with another goal, readability wins.

## Who reads and writes the files

1. **Agents with basic file tools only.** They can read a file, read a range of lines,
   edit a line and create a file. They cannot search or run commands. This is the
   minimum capability set graphmd must support.
2. **Agents with search or a shell.** They can also use `grep`, `find` and scripts, as
   most coding agents can.
3. **People.** They read and edit files in a text editor, on GitHub or in Obsidian.
4. **Small optional programs.** Checkers and other helpers can work with the files, but
   the store must remain usable without them.

## Goals

### G1. It is a graph

Entities have types and properties. Relationships are named, directed or symmetric, and
can carry details such as dates. An agent can follow relationships in either direction,
across multiple steps, and find every entity connected to another by a given
relationship.

### G2. It is plain text

Use Markdown that reads naturally on GitHub and in Obsidian, with clear line-by-line Git
diffs. No binary files or files that only a program can maintain.

### G3. It can be read without instructions

An agent with no prior context can open any single file and restate its facts correctly.
The complete rules fit in one short file within the store.

### G4. It is cheap to read

An agent reads only the files on the path to an answer. The goal is for the read cost of
a lookup to remain stable as the store grows.

### G5. It works with basic tools

Starting from one known file, an agent can answer every query using only file and
line-range reads, and make every change through line edits and file creation. Search and
scripts can improve efficiency but are not required.

### G6. It is simple to start

A new store starts from one short seed file defining its entity types, relationships and
rules for recording facts.

### G7. It is safe to change

Each fact occupies one line, so adding, ending or correcting a fact affects a small,
known set of lines. Ended facts are marked rather than deleted, preserving history.

### G8. It can be checked

A short program can parse the files as a graph and report broken links, missing entries
and undeclared relationship names.

## Non-goals

- Replacing a graph database for millions of relationships, many simultaneous writers,
  transactions or access control.
- Semantic or vector search. Agents can add these separately.
- A query language. The agent plans and executes queries using its file tools.

## Design parameters

These design choices can be varied and tested.

| Parameter                   | Options considered                                                                            |
| --------------------------- | --------------------------------------------------------------------------------------------- |
| File contents               | One entity; one type; one topic; the whole store.                                             |
| Relationship placement      | Source file only; both endpoint files; one file per relationship name.                        |
| Entity references           | Name links (`[[alice-chen]]`); path links (`[[people/alice-chen]]`); standard Markdown links. |
| Relationship syntax         | `rel [[x]]`; `rel -> [[x]]`; Cypher-style `-[rel]->`; a sentence containing a link.           |
| Relationship details        | Text in parentheses after the link; `key: value` pairs; footnotes.                            |
| Time                        | Dates in parentheses; strikethrough for ended facts.                                          |
| Entry point                 | README with rules and an entity list; a separate index; one index per type.                   |
| Alternative names (aliases) | The index; the entity's own file.                                                             |
| Size limits                 | Maximum lines per file; thresholds for splitting indexes.                                     |

## How we measure

Each measure has a target. The targets were set before testing, so results can be assessed against them.

### M1. Accuracy

Proportion of test questions answered correctly by agents with no
prior context.

**Target:** At least 90% of questions answered correctly with basic tools, with accuracy at least as high as the best baseline format.

### M2. Read cost

Tokens used by the test agent, tool-call count and bytes of stored data read.

**Target:** With basic tools, answering a question reads less stored data than the JSON Lines baseline, where the agent must read the whole file.

### M3. Growth 

Read cost for the same questions at about 100 entities and at more than 1,000.

**Target:** A tenfold increase in store size increases read cost per question by less than 50%.

### M4. Correct writes

After an agent applies the requested updates, the checker reports no errors and the graph contains the expected facts.

**Target:** No checker errors after updates by an agent using only the store's README as instructions.

### M5. Seeding

Given only a seed file and source text, an agent builds a store that passes the checker and contains the expected facts.

**Target:** A store built from the seed file passes the checker with no more than a few warnings and contains at least 90% of the expected facts.

### M6. Reading with no context

Given one file and nothing else, an agent correctly restates every fact in it.

**Target:** Every fact is restated correctly, including each relationship's direction and whether the fact is still true.

### M7. Size

Tokens needed to store the same graph in graphmd, JSON Lines and plain prose notes.

**Target:** No more than 1.5 times the token count of the JSON Lines baseline, despite recording each relationship in both files. See [approach.md](approach.md).
