# Approach

[Main](../README.md) · [Syntax](syntax.md) · [Spec](../SPEC.md) · [Goals](goals.md) · Approach · [Results](results.md) · [Prior art](prior-art.md) · [License](../LICENSE)

This document explains the design and why each choice was made. The exact rules are in [SPEC.md](../SPEC.md). How each choice was tested, and what changed as a result, is in [results.md](results.md).

## The main idea: the agent's file tools are the query engine

A graph database is fast at following relationships because each node record points straight at its relationships, in both directions. This is called "index-free adjacency": going from a node to its neighbours does not need a search.

graphmd copies that idea into plain files:

- **A link is a file path.** `[[people/alice-chen]]` means "open `people/alice-chen.md`". An agent can follow any relationship with one read, without searching or looking anything up.
- **Every relationship is written in both files it connects.** The file it starts from has a `->` line and the file it points to has a matching `<-` line. So one read of a thing's file shows every relationship it has, in both directions.

With these two rules, every graph operation is a sequence of file reads that starts from one known file:

| Graph operation                    | How an agent does it with basic tools                                       |
| ---------------------------------- | --------------------------------------------------------------------------- |
| Find a thing by name or other name | Read the index in `README.md`, which lists every thing with its other names |
| Properties of a thing              | Read its file                                                               |
| Relationships out of a thing       | Read its file; look for `->` lines                                          |
| Relationships into a thing         | Read its file; look for `<-` lines                                          |
| Follow a path of N steps           | N+1 file reads, one per thing on the path                                   |
| What was true on a date            | Read the file; compare the `from` and `until` dates on each line            |
| Add a fact                         | Edit one line in each of the two files                                      |
| End a fact                         | Strike out the line in both files and add an `until` date                   |

An agent that can search (`grep`) can skip the index and find all mentions of a thing at once. But it does not need to.

## Why each relationship is written twice

This is the most important trade-off in the design.

Every markdown graph format we found (see [prior-art.md](prior-art.md)) writes a relationship once, in the file it starts from. Finding what points *at* a thing then needs a search across the whole store, or a program that builds an index. An agent with only read-file tools cannot do that search. It would have to open every file.

Writing each relationship in both files fixes that, at three costs:

1. **More storage.** About 45% more tokens for our test world than writing each relationship once (12,829 vs 8,839 tokens).
2. **Two edits per change.** Adding or ending a relationship means changing a line in two files.
3. **The two copies can disagree.** If an agent changes only one side, the store is inconsistent.

We accept these costs because of what they buy. A reverse lookup ("which services depend on the auth service?") becomes one read of a small file, instead of a read of every service file. The checker (`tools/graphmd.py check`) finds any line whose mirror is missing or different, and `tools/graphmd.py fix` adds missing mirror lines. The tests measure how often agents get the two-sided edit right without help.

## Why one fact per line

- A line can be read on its own, whether it comes from a read of a line range or from a `grep` result. Its file path gives the subject. The line gives the relationship, the other thing, and the dates.
- An edit tool that replaces one line changes exactly one fact.
- Git diffs show which facts changed.
- A broken line breaks one fact, not the file.

## Why markdown's own symbols carry the meaning

Readers already know what markdown symbols mean, so we use them with that meaning instead of adding new syntax:

| Symbol                    | Meaning in graphmd                                                           | Why                                                             |
| ------------------------- | ---------------------------------------------------------------------------- | --------------------------------------------------------------- |
| `# Title`                 | The thing's name                                                             | Markdown title                                                  |
| `- `                      | One fact                                                                     | A list item                                                     |
| `[[path]]`                | A link to another thing                                                      | Wiki link, as used in Obsidian and other wikis                  |
| `~~text~~`                | This fact is no longer true                                                  | Struck-out text reads as "no longer valid" to people and models |
| `(2022-02-01/2024-09-30)` | Details about the fact, such as when it was true (ISO 8601 dates and ranges) | Brackets read as extra information                              |
| `## Notes`                | Free text, not facts                                                         | A section heading                                               |

Three symbols are new: the arrows `->` and `<-`, which show the direction of a relationship; `=`, which marks another name (`- aka = Sammy`); and `!`, which marks a fact that was never true and comes before the reason. Each is ASCII punctuation, so the format has no words of its own and works in any language.

## Why a seed file

A store starts with one file, `README.md`, that holds:

1. One sentence on what the store is about.
2. The reading rules (about 15 lines).
3. The writing rules (6 numbered rules).
4. The types of thing, one per line, each with its folder.
5. The relationship names, one per line, each with the types it connects and its meaning.
6. The index: one line per thing, with its other names and a one-line summary.

Parts 1 to 5 are the seed. They are the schema, the instructions and the legend at once. Parts 2 and 3 are the same for every store; parts 1, 4 and 5 describe the domain. To start a new store, a person or an agent writes parts 1, 4 and 5 for their domain in a few minutes. Everything else is added as facts arrive.

Because the rules live inside the store, an agent needs no outside instructions. Pointing it at the folder is enough.

## Why the cost of a read stays bounded

- Each thing's file holds only its own facts, so its size depends on how connected the thing is, not on the size of the store.
- The checker warns when a file passes 80 lines. Splitting large files is described in [SPEC.md](../SPEC.md).
- The index is the only file that grows with the store. When it gets long it is split by type and then by first letter, so finding a thing costs a few small reads instead of one large one. This is tested in round 3.
- File names come from names (`Alice Chen` → `people/alice-chen.md`), so an agent that knows a thing's name and type can often open its file without reading the index at all.

## What graphmd does not try to do

- **It is not a query language.** The agent plans the query. Graph databases can answer "all paths of length 4" in one call; an agent with file tools needs one read per step.
- **It does not handle many writers at once.** Two agents editing the same file at the same time can lose a change. Git can help, but the format does not solve this.
- **It does not search by meaning.** If the agent does not know a thing's name or other name, it must scan the index.

## How we test it

We test in rounds. Each round compares graphmd with three other ways to store the same facts, using agents that start with no context. See [tests.md](tests.md) for the method and [results.md](results.md) for what we found and changed.
