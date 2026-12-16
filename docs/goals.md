# Goals and design parameters

## The problem

AI agents need memory that lasts between sessions. Much of what they need to remember is about how entities relate: who owns a service, which services call it, who replaced whom on a team, what changed and when.

Graph databases store this kind of information well. But they need a server or a library and a query language. They also store data in a form people cannot read or edit directly.

Plain markdown notes are easy to read and edit. But the relationships in them are usually written as prose or untyped links, so an agent cannot follow them reliably. Agents also tend to read whole files or whole folders to answer a narrow question, which fills their context window with text they do not need.

We want to find out whether a folder of plain text files can give agents the useful parts of a graph database, while staying easy for people to read and edit, and cheap for agents to read.

## Who reads and writes the files

1. **Agents with only basic file tools.** They can read a whole file, read a range of lines, edit a line and create a file. They cannot search or run commands. This is the weakest setup we design for.
2. **Agents with search or a shell.** They can also use `grep`, `find` and scripts. Most coding agents have these tools.
3. **People**, using a text editor, GitHub or Obsidian.
4. **Small optional programs**, such as a checker that reports broken links. The files must be usable without them.

## Goals

| #   | Goal                                | What it means in practice                                                                                                                                                                                                                                               |
| --- | ----------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1  | It is a graph                       | Entities have types and properties. Relationships are directed, have a name, and can carry properties such as dates. An agent can follow relationships in both directions, across several steps, and find every entity that has a given relationship to another entity. |
| G2  | It is plain text                    | Markdown that looks normal on GitHub and in Obsidian. Clean line-by-line diffs in git. No binary files and no files that only a program can maintain.                                                                                                                   |
| G3  | It can be read without instructions | An agent with no prior context can open any single file and state its facts correctly. The complete rules fit in one short file kept inside the store.                                                                                                                  |
| G4  | It is cheap to read                 | To answer a question, an agent reads only the files on the path to the answer. The cost of one lookup does not grow with the size of the store.                                                                                                                         |
| G5  | It works with basic tools           | Every query can be answered with read-file and read-lines, starting from one known file. Every change can be made with line edits. Search and scripts make it faster but are not required.                                                                              |
| G6  | It is simple to start               | A new store starts from one short seed file that describes the types of entities, the relationships between them and the rules for writing facts.                                                                                                                       |
| G7  | It is safe to change                | Each fact is one line, so adding, ending or correcting a fact touches a small, known set of lines. Old facts are marked as ended rather than deleted, so history is kept.                                                                                               |
| G8  | It can be checked                   | A short program can parse the files into a graph and report broken links, missing lines and unknown relationship names.                                                                                                                                                 |

## Non-goals

- Replacing a graph database for large data sets (millions of edges), many writers at once, transactions or access control.
- Semantic or vector search. Agents can add this on top if they need it.
- A query language. The agent plans and runs the query itself, using its file tools.

## Design parameters

These are the choices we can vary and test.

| Parameter                             | Options considered                                                                                      |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| What one file holds                   | One entity per file; one type per file; one topic per file; everything in one file                      |
| Where a relationship is written       | Once, in the file it starts from; in both files it connects; in a separate file per relationship name   |
| How an entity is referred to          | Wiki link by name (`[[alice-chen]]`); wiki link by path (`[[people/alice-chen]]`); normal markdown link |
| How a relationship is written         | `rel [[x]]`; `rel -> [[x]]`; Cypher style `-[rel]->`; a sentence with a link                            |
| How a relationship carries properties | Words in brackets after the link; `key: value` pairs; footnotes                                         |
| How time is recorded                  | Dates in brackets; struck-out text for facts that are no longer true                                    |
| Where an agent starts                 | A README with the rules and a list of all entities; a separate index; one index per type                |
| Where alternative names (aliases) go  | In the index; in the entity's own file                                                                  |
| Size limits                           | Maximum lines per file; when to split the index                                                         |

## How we measure

| #   | Measure                 | How                                                                                                                      |
| --- | ----------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| M1  | Accuracy                | Share of test questions answered correctly by agents that have no prior context.                                         |
| M2  | Read cost               | Tokens used by the test agent, number of tool calls, and the number of bytes of stored data it read.                     |
| M3  | Growth                  | Read cost for the same questions when the store has about 100 entities and when it has more than 1,000.                  |
| M4  | Correct writes          | After an agent applies a list of updates, the checker reports no errors and the graph holds the expected facts.          |
| M5  | Seeding                 | An agent given only the seed file and some source text builds a store that passes the checker and holds the right facts. |
| M6  | Reading with no context | An agent given one file and nothing else restates every fact in it correctly.                                            |
| M7  | Size                    | Tokens needed to store the same graph, compared with JSON lines and plain prose notes.                                   |

## Targets

We set these before testing so that the results can be judged against them.

- **M1:** At least 90% of questions answered correctly with basic tools, and at least as many as the best baseline format.
- **M2:** With basic tools, answering a question reads less stored data than the JSON lines baseline, where the agent must read the whole file.
- **M3:** When the store grows ten times, the read cost per question grows by less than half.
- **M4:** No checker errors after a set of updates by an agent that has only read the store's own README.
- **M5:** A store built from the seed file passes the checker with no more than a few warnings and holds at least 90% of the expected facts.
- **M6:** Every fact in the file restated correctly, including the direction of each relationship and whether it is still true.
- **M7:** No more than 1.5 times the size of the JSON lines baseline, even though each relationship is stored in both files (see [approach.md](approach.md)).
