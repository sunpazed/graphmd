# Prior art

[Main](../README.md) · [Syntax](syntax.md) · [Spec](../SPEC.md) · [Goals](goals.md) · [Approach](approach.md) · [Results](results.md) · Prior art · [License](../LICENSE)

As of December 2026.

## Systems built for agent memory

### RelateDB ("relate") — [relatedb.ai](https://relatedb.ai/)

An embedded graph database written in Rust, queried with Cypher. It runs inside the host process with no server, and has a CLI, an MCP server and bindings for nine languages.

- **Storage.** The on-disk format can be Parquet (the default, binary), one `graph.json` file, or a folder of markdown notes. In the markdown option each node is a note at `<Label>/<name>.md`. Relationships are wiki links in the YAML front matter, and relationship properties use a longer map form:

  ```yaml
  ---
  type: Person
  name: Ada
  KNOWS:
    - "[[Person/Grace]]"
  WORKS_ON:
    - since: 2024
      target: "[[Project/relate]]"
  ---
  ```

  Edges are stored only on the source note. The engine loads the whole graph into memory, and the notes are rewritten at each checkpoint. People cannot edit the notes while a process has the store open.
- **Context limits.** When it detects an agent (for example through the `CLAUDECODE` environment variable), it caps results at 100 rows and prints them in TOON, a compact table format. Its documentation index (`llms.txt`) lists the approximate token count of every page, so an agent can decide what to read.
- **Time.** No built-in history. The docs describe a modelling pattern: facts as nodes with `validFrom`, `validTo`, `recordedAt` and `closedAt`, linked by `SUPERSEDES`.

**What we take:** typed paths as node names (`Person/Grace`); storing an edge with its source; printing sizes so an agent can decide what to read; never deleting facts, only closing them.
**What we leave:** the need for an engine and a query language. In relate, the markdown files are an export of the database. We want the files to be the database.

### db.md — [spec](https://docs.rs/crate/dbmd-cli/0.3.7/source/SPEC.md)

"A folder of markdown files with the agent as the engine." A root `DB.md` holds the store's instructions, policies and schemas. Each file is a node with required front matter (`type`, `created`, `updated`, `summary`).

- Links must use the full path: `[[records/contacts/sarah-chen]]`. A short form is a validation error.
- Relationships are untyped wiki links. The front matter key (`company: [[records/companies/northstar]]`) acts as an implicit relationship name. There are no edge properties.
- Backlinks come from the `dbmd` CLI, which uses ripgrep and per-folder `index.jsonl` files.
- Each folder has an `index.md` capped at 500 entries, "so each level fits in a context window". An append-only `log.md` records changes.

**What we take:** full-path links that can be found with a plain text search; a root file that describes the store; indexes small enough to read in one go.
**What we leave:** untyped relationships, the absence of edge properties, and reliance on a CLI to find backlinks.

### Basic Memory — [knowledge format](https://docs.basicmemory.com/concepts/knowledge-format)

One markdown note per entity, with two kinds of list item:

```markdown
- [decision] Using JWT tokens for stateless authentication #security
- depends_on [[User Database Schema]]
```

The first is an "observation" with a category; the second is a typed relation. A server indexes the notes into SQLite and offers graph traversal (`build_context`), search and paging over MCP. Observations can carry valid time (`@effective[2026-06-10,2026-07-27)`). Relations cannot carry properties or dates.

**What we take:** a relationship as a list item made of a name and a link, which reads naturally and parses easily.
**What we leave:** the need for a server to find backlinks or follow relations, and relations without dates.

### IWE — [README](https://github.com/iwe-org/iwe)

Treats a folder of markdown as a graph with two kinds of edge, decided by where the link sits: a link alone on its own line means "contains"; a link inside a sentence means "refers to". A CLI and an MCP server provide search, backlinks and token-limited retrieval.

**What we take:** using markdown's own structure to carry meaning, so that no new syntax is needed.
**What we leave:** having only two edge types.

### Karpathy's "LLM wiki" — [gist](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)

An idea, not a format. The agent maintains a wiki of markdown pages. `index.md` lists every page with a link and a one-line summary, and the agent reads it first. `log.md` is an append-only record of changes. A `CLAUDE.md` or `AGENTS.md` file holds the conventions. The gist says this works "at moderate scale (~100 sources, ~hundreds of pages)".

**What we take:** read a small index first, then open only the pages you need; keep the conventions in a file inside the store.
**What we leave:** untyped links and history kept only in prose.

### MCP memory server — [README](https://raw.githubusercontent.com/modelcontextprotocol/servers/main/src/memory/README.md)

The reference "knowledge graph memory" server. It stores everything in one JSON lines file:

```json
{"type":"entity","name":"John_Smith","entityType":"person","observations":["Speaks fluent Spanish"]}
{"type":"relation","from":"John_Smith","to":"Anthropic","relationType":"works_at"}
```

Relations have no properties and no dates. Reading the graph usually means reading the whole file.

**What we take:** this is our main baseline, because it is the most common "graph memory" that agents use today.

### Zep and Graphiti — [paper](https://arxiv.org/abs/2501.13956), [Zep's critique of markdown memory](https://www.getzep.com/blog/markdown-is-not-agent-memory/)

A temporal knowledge graph served by a database. Each fact is an edge with a validity interval and a link to its source. When a new fact contradicts an old one, the old edge is closed, not deleted.

Zep's blog post argues that markdown memory works for one agent and one user, but fails because:

1. Agents write the memory and people rarely review it.
2. Picking the right file from names and descriptions gets less reliable as the store grows.
3. Overwriting a fact loses history, and appending a new one leaves a contradiction.
4. Git records line changes, not when a fact was true or where it came from.
5. Many agents writing at once cause conflicts.

**What we take:** points 3 and 4 are design requirements. Every relationship needs "true from" and "true until" dates and a way to record that it ended or was wrong, without deleting it. Point 2 is why we measure growth (M3). Point 5 is out of scope.

## Text formats for graphs

| Format                   | Example                                          | Notes                                                                                                                                                                |
| ------------------------ | ------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| N-Triples / Turtle (RDF) | `:alice :memberOf :payments .`                   | One fact per line in N-Triples, which is easy to search. Properties on an edge need extra nodes. Hard for people to read at scale.                                   |
| Graphviz DOT             | `alice -> payments [label="member_of"];`         | Made for drawing graphs. Readable, but not meant for storing facts.                                                                                                  |
| Cypher patterns          | `(alice)-[:MEMBER_OF {since: 2023}]->(payments)` | Well known to language models and very clear about direction. More punctuation than we need.                                                                         |
| JSON lines               | see the MCP memory server above                  | Repeats every key on every line, so it uses many tokens.                                                                                                             |
| TOON                     | `rows[3]{name}:` followed by one value per line  | Saves 30–40% of tokens on uniform tables. [Independent tests](https://arxiv.org/abs/2603.03306) found the accuracy gains reported by its authors do not always hold. |
| Obsidian + Dataview      | `[[Payments]]`, `team:: [[Payments]]`            | Readable and widely used. Backlinks are computed by the app, not stored in the files.                                                                                |
| GNU recutils             | `Name: Alice` blocks separated by blank lines    | A plain text database with a schema and query tools. Records span several lines.                                                                                     |

## What is missing

Every system above that has typed relationships needs a program (a server, a CLI or a database engine) to answer "what points at this thing?" or to follow relationships across files. The files alone do not hold enough to answer those questions without searching the whole store.

No system we found lets an agent that only has read-file, read-lines and edit-line tools follow relationships in both directions, filter them by date, and update them safely. That is the gap this project tests.
