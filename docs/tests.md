# Tests

[Main](../README.md) · [Syntax](syntax.md) · [Spec](../SPEC.md) · [Goals](goals.md) · [Approach](approach.md) · [Results](results.md) · [Prior art](prior-art.md) · [License](../LICENSE)

How we test graphmd against the goals in [goals.md](goals.md). Results are in [results.md](results.md).

## Test data

**The Larkspur world** ([tests/world.py](../tests/world.py)) is a fictional logistics company: 89 things (29 people, 7 teams, 17 services, 6 data stores, 4 vendors, 6 customers, 6 projects, 8 incidents, 6 decisions) and 252 relationships of 16 kinds. It includes:

- people who changed team and manager, with dates
- a service whose owner changed
- a customer whose account manager changed
- dependencies that ended
- a decision that replaced an older one
- other names ("the gateway", "ETA model", "Dee")

**The larger world** ([tests/scale.py](../tests/scale.py)) adds 24 unrelated "divisions" of filler (teams, people, services, incidents, customers) to reach 901 things and 1,972 relationships. The filler never links to the original 89 things, so every question has the same answer in both worlds. Any change in cost comes from size alone.

**Marco's notes** ([tests/seed/marco-source.md](../tests/seed/marco-source.md)) are 14 short notes a person might give a personal assistant: family, work, doctors, plans and one correction. They test seeding a store in a domain unlike the Larkspur one.

## Formats compared

All four are generated from the same world by [tests/build.py](../tests/build.py), so they hold the same facts.

| Name                | What it is                                                                                                                                                                                | Entry file     |
| ------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------- |
| graphmd             | One file per thing; each relationship written in both files (`->` and `<-`)                                                                                                               | `README.md`    |
| graphmd, write once | The same, but each relationship is written only in the file it starts from                                                                                                                | `README.md`    |
| JSON lines          | One file in the format of the MCP memory server: entities with observations, and current relations. Past facts are kept as observation text, since that format has no dates on relations. | `memory.jsonl` |
| Prose notes         | One markdown note per thing, named after it, with relationships written as sentences and untyped `[[links]]`, plus an `index.md`. This is a typical "folder of markdown" memory.          | `index.md`     |

## Tests that need no agent

[tests/static.py](../tests/static.py):

- **Round trip.** Parse the graphmd store with [tools/graphmd.py](../tools/graphmd.py) and compare every relationship, date and property with the world.
- **Checker.** The checker must report no problems on a generated store.
- **Size.** Total tokens of each format.
- **Read-cost model.** For each question, the tokens an agent with basic tools must read on the shortest path to the answer. For formats without back links, a backward step means reading every file that could hold the link.

Token counts use the `o200k_base` encoding from `tiktoken`, because Claude's tokenizer is not available offline. Counts for Claude will differ, but the formats are compared with the same tokenizer.

## Tests with agents

Every agent test uses a new agent that has no context from this project:

- The store is copied to a folder outside this repository, so the agent cannot find the design documents.
- The agent folder name (`larkspur-memory`) is the same for every format.
- The prompt names the store's main file and the rules for tools, and nothing about the format.
- Read tests use read-only copies.

The exact prompt templates are in [tests/prompts/](../tests/prompts/), and [tests/make_prompt.py](../tests/make_prompt.py) fills them in.

### Tool conditions

- **Basic tools:** the agent may only use Read, which reads a whole file or a range of lines (plus Edit and Write for write tests). No search, no shell and no directory listing, so it must find every file from what it has already read. The project includes an agent definition with only these tools ([.claude/agents/basic-tools-tester.md](../.claude/agents/basic-tools-tester.md)). Agent definitions load when a session starts, so in the session that ran these tests the limit was given in the prompt instead. Each agent's reported list of tool calls was checked to confirm it stuck to the limit.
- **Full tools:** Read, Grep, Glob and read-only shell commands.

### Test types

| Test                           | Measures                                       | What the agent gets                                                                                               | How it is scored                                                                                                             |
| ------------------------------ | ---------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| Read                           | M1, M2, M3                                     | A store and 12 questions ([tests/questions.py](../tests/questions.py))                                            | Each answer against the answer key computed from the world. For questions with a list answer, the list must be exact.        |
| No context                     | M6                                             | The text of three graphmd files and nothing else, not even the README                                             | Every fact restated, with the right direction and the right "still true or not"                                              |
| Write                          | M4                                             | A store and four updates: a team move, a new incident, a correction and a replaced dependency                     | [tests/write_check.py](../tests/write_check.py): 18 expected changes, checker errors, and unrelated facts changed by mistake |
| Seed                           | M5                                             | A store holding only a seed README for a new domain, plus Marco's notes                                           | Checker errors, and the 41 facts in [tests/seed/marco-expected.md](../tests/seed/marco-expected.md)                          |
| Seed from the spec             | M5, and the spec on its own                    | An empty folder, `SPEC.md` and Marco's notes                                                                      | As for Seed                                                                                                                  |
| Questions about a seeded store | M1 for a store an agent built                  | A store from a Seed test and the 6 questions in [tests/seed/marco-questions.md](../tests/seed/marco-questions.md) | Each answer against the expected answer                                                                                      |
| Keys                           | Ways of making keys from names in many scripts | The store of [tests/keys_world.py](../tests/keys_world.py), built three ways, with 12 questions or 6 updates      | [tests/keys_test.py](../tests/keys_test.py): answers, expected facts, keys, duplicate files and broken links                 |

### Question set

The 12 questions in set A cover:

- other names (Q1, Q3)
- following relationships backwards (Q2, Q5, Q7, Q10, Q12)
- history (Q1, Q6, Q11)
- several steps (Q4, Q5, Q7, Q8, Q9, Q12)
- a "no" answer (Q9)
- finding a path (Q8)
- counting (Q7)

Set B (H1 to H6) is held back for the last round, to check that changes made between rounds did not just fit set A.

### What we record for each agent run

- Answers, scored against the key.
- Number of tool calls.
- Tokens of stored data read, computed from the agent's list of reads with [tests/read_cost.py](../tests/read_cost.py).
- Agent tokens as reported by the harness. An agent that does nothing reports about 29,000 tokens (its instructions and tool definitions), so we also give the figure above that baseline.
- Time taken.
- The agent's own description of the format, and what confused it.

## Real data

The tests above use generated worlds. The real-data test uses 21 summaries from two days of a product and engineering team's meetings. The notes are private and stay out of this repository, in folders that git ignores.

1. **Build.** An Opus agent gets SPEC.md, an empty folder and the summaries, with only Read, Edit and Write. It chooses its own types and relationship names. Then the checker runs on the store, and its size is compared with the source.
2. **Answer key.** A separate Opus agent reads the summaries and writes 12 questions with expected answers and sources. The builder never sees them.
3. **Query** (not run yet). New agents answer the questions with only Read: Opus and Sonnet from the store, and Opus from the raw summaries as a baseline.

## Limits of these tests

- Most conditions were run once, so small differences between runs are not meaningful. We report counts, not percentages, where the numbers are small.
- The test world is generated, so it is tidier than real memory. Real stores will have duplicated things, missing dates and inconsistent names.
- The questions were written by the same person who designed the format. Set B and the seed test are partial checks on this.
- The agents are Claude models: Opus 5.5 for most runs, and the Haiku and Sonnet models offered by the agent tool for the smaller-model runs. Other models may read the format differently.
