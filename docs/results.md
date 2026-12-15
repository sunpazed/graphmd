# Results

What the tests in [tests.md](tests.md) showed, round by round, and what we changed after each round. Raw agent answers are summarised here; the prompts are in [tests/prompts/](../tests/prompts/).

"Agent tokens" is the figure the agent harness reports for a run. An agent that does nothing reports about 29,000, so the figure in brackets is the amount above that baseline. "Data read" is the tokens of stored files (or search output) the agent read, counted with `o200k_base`.

## Round 1: graphmd 0.1 against three other formats, 89 things

### Tests that need no agent

| Check                                                          | Result                                                                                                                                                                                                                                                     |
| -------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Round trip: parse the graphmd store and compare with the world | 89 of 89 things, 252 of 252 relationships with their dates, all properties. Nothing missing, nothing extra.                                                                                                                                                |
| Checker on the generated store                                 | 0 errors, 0 warnings                                                                                                                                                                                                                                       |
| Checker tests ([tests/test_tool.py](../tests/test_tool.py))    | Finds deleted mirror lines (19 of 19), mirrors that differ, broken links, bad dates, struck-out facts with no end date, links between the wrong types of thing, and unindexed files. `fix` restored the deleted mirror lines and gave back the same graph. |

**Size of the same 89 things in each format:**

| Format              | Tokens | Files | Entry file |
| ------------------- | -----: | ----: | ---------: |
| graphmd             | 12,829 | 90    | 2,796      |
| graphmd, write once | 8,839  | 90    | 2,717      |
| JSON lines          | 10,394 | 1     | 10,394     |
| Prose notes         | 7,460  | 90    | 1,694      |

Writing every relationship twice makes graphmd 45% larger than the write-once variant and 23% larger than JSON lines. That is within the target of 1.5 times JSON lines (M7).

**Read-cost model (basic tools, shortest path to each answer, entry file included):**

|                            | graphmd | write once | JSON lines | prose |
| -------------------------- | ------: | ---------: | ---------: | ----: |
| Median tokens per question | 3,103   | 3,906      | 10,394     | 7,460 |
| Worst question             | 5,417   | 6,020      | 10,394     | 7,460 |

For graphmd, most of the cost is the README with its index (2,796 tokens). Each question then adds 100 to 2,600 tokens.

### Read tests with agents

Opus, 12 questions per run, one run per condition.

| Run | Format              | Tools | Correct | Reads or searches | Data read   | Agent tokens | Time  |
| --- | ------------------- | ----- | ------: | ----------------: | ----------: | -----------: | ----: |
| r1  | graphmd             | basic | 12      | 25                | 6,223       | 63,924 (35k) | 158 s |
| r2  | graphmd, write once | basic | 12      | 54                | 7,234       | 78,316 (49k) | 254 s |
| r3  | JSON lines          | basic | 12      | 1                 | 10,394      | 62,317 (33k) | 94 s  |
| r4  | prose               | basic | 12      | 69                | 6,487       | 75,981 (47k) | 235 s |
| r5  | graphmd             | full  | 12      | 14                | about 7,000 | 75,870 (47k) | 259 s |
| r6  | graphmd, write once | full  | 12      | 13                | 6,223       | 83,365 (54k) | 245 s |
| r7  | JSON lines          | full  | 12      | 7                 | 8,652       | 71,250 (42k) | 169 s |
| r8  | prose               | full  | 12      | 6                 | 6,202       | 77,144 (48k) | 204 s |

What this shows:

1. **At this size every format answers every question.** 89 things fit easily in one read, so accuracy does not separate the formats. The growth test in round 2 is needed for that.
2. **With basic tools, writing each relationship in both files halves the number of reads.** graphmd needed 25 reads. The write-once variant needed 54 and prose notes needed 69, because for each backward question the agent had to open every file that might hold the link. The r2 agent wrote: "Questions that follow links backwards were slow because there are no back-links and the README's advice to search the store was not allowed." The r4 agent read 68 of the 89 notes.
3. **JSON lines was the cheapest at this size.** One read of the whole file (10,394 tokens) answered everything, in 94 seconds. graphmd read 40% less stored data but used 25 reads to do it, so its total agent tokens were about the same.
4. **With search, the formats are close.** All four full-tools runs read 6,000 to 9,000 tokens of data in 6 to 14 calls. Search finds backward links in any format, so the two-sided rule matters little when an agent can search.
5. **The README did not say which properties each type has.** Two of the four graphmd agents (r5, r6) did not find the `customer_facing` property and decided which services were customer-facing from customers' `uses` links instead. Their answer to Q5 was right, but for the wrong reason. r1 found the property only by opening service files.

### Reading with no context

Haiku and Sonnet were each given the text of three graphmd files (`teams/payments.md`, `people/sam-patel.md`, `services/eta-predictor.md`) with no README and no explanation.

- Both restated every fact correctly, including the direction of every `<-` line and which facts had ended.
- Both read `~~struck out~~` as "no longer true" and worked out that `until` is the last day a fact held, from the dates of the handovers.
- What they were unsure about:
  - Haiku said the arrows, strike-out and `until` are not defined in the files.
  - Both hedged on whether a fact with no dates and no strike-out is true today.
  - Sonnet noted that for `depends_on`, the reverse reading also makes sense, so only the rule decides the direction. Its words: "For depends_on on the ETA page, the opposite reading would also make sense, so only the rule decides it."
  - Sonnet noticed that the `<-` lines after a blank line look like copies of lines kept elsewhere, which is what they are.
  - Linked things are shown only by their id, so a name with an accent (Tomás) lost it.

This meets M6: every fact restated correctly by both models.

### Changes made after round 1 (version 0.2)

1. The README's Types section now lists each type's properties and, where there are only a few, their values: `services/` service. Properties: language, customer_facing (no or yes), status (retired).
2. For large stores, the index moves out of the README into one index file per type, split by first letter when a type passes 300 things. The README keeps one line per type.
3. The checker now also checks that each relationship's two ends are the types the README declares.
