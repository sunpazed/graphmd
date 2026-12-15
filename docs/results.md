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
| graphmd             | 12,829 |    90 |      2,796 |
| graphmd, write once |  8,839 |    90 |      2,717 |
| JSON lines          | 10,394 |     1 |     10,394 |
| Prose notes         |  7,460 |    90 |      1,694 |

Writing every relationship twice makes graphmd 45% larger than the write-once variant and 23% larger than JSON lines. That is within the target of 1.5 times JSON lines (M7).

**Read-cost model (basic tools, shortest path to each answer, entry file included):**

|                            | graphmd | write once | JSON lines | prose |
| -------------------------- | ------: | ---------: | ---------: | ----: |
| Median tokens per question |   3,103 |      3,906 |     10,394 | 7,460 |
| Worst question             |   5,417 |      6,020 |     10,394 | 7,460 |

For graphmd, most of the cost is the README with its index (2,796 tokens). Each question then adds 100 to 2,600 tokens.

### Read tests with agents

Opus, 12 questions per run, one run per condition.

| Run | Format              | Tools | Correct | Reads or searches |   Data read | Agent tokens |  Time |
| --- | ------------------- | ----- | ------: | ----------------: | ----------: | -----------: | ----: |
| r1  | graphmd             | basic |      12 |                25 |       6,223 | 63,924 (35k) | 158 s |
| r2  | graphmd, write once | basic |      12 |                54 |       7,234 | 78,316 (49k) | 254 s |
| r3  | JSON lines          | basic |      12 |                 1 |      10,394 | 62,317 (33k) |  94 s |
| r4  | prose               | basic |      12 |                69 |       6,487 | 75,981 (47k) | 235 s |
| r5  | graphmd             | full  |      12 |                14 | about 7,000 | 75,870 (47k) | 259 s |
| r6  | graphmd, write once | full  |      12 |                13 |       6,223 | 83,365 (54k) | 245 s |
| r7  | JSON lines          | full  |      12 |                 7 |       8,652 | 71,250 (42k) | 169 s |
| r8  | prose               | full  |      12 |                 6 |       6,202 | 77,144 (48k) | 204 s |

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

## Between rounds 1 and 2: version 0.4

Version 0.3 changed only the generator: the README took its rules from the seed, and large indexes were split sooner. Version 0.4 is [SPEC.md](../SPEC.md), a single file that defines the format without reference to this repository, a programming language or a human language. The changes from 0.1 that affect the files:

- Date ranges follow ISO 8601: `(2022-02-01/2024-09-30)`, `(2024-10-01/..)` for no end, and an empty side for a day that is not known.
- Other names are `- aka = Sammy`. The `=` marks the line, and the word before it is optional and can be in any language.
- A fact that was never true is marked `! <reason>` instead of `wrong: <reason>`.
- Keys keep the letters of the name, in any script: `Tomás Herrera` is `people/tomás-herrera`.
- README lines are recognised by their shape, so their headings can be in any language.
- A long index is split into numbered parts by key, with no counts.

### Tests that need no agent

| Check                            | Result                                                                  |
| -------------------------------- | ----------------------------------------------------------------------- |
| Round trip of the 89-thing store | 89 of 89 things, 252 of 252 relationships, all properties, 0 problems   |
| Checker on the 901-thing store   | 0 errors, 0 warnings, in both the two-sided and the write-once versions |
| Checker tests                    | 11 groups of checks pass                                                |

| Format              | Tokens | Entry file | Median read cost per question |
| ------------------- | -----: | ---------: | ----------------------------: |
| graphmd 0.4         | 13,010 |      3,063 |                         3,365 |
| graphmd, write once |  9,095 |      3,002 |                         4,183 |
| JSON lines          | 10,394 |     10,394 |                        10,394 |
| Prose notes         |  7,460 |      1,694 |                         7,460 |

The 0.4 store is 181 tokens larger than in round 1. Most of the difference is the longer rules copied from the template into the README.

### Key test: three ways of making keys from names

[tests/keys_world.py](../tests/keys_world.py) is a company of 31 things whose names are in Latin letters with accents, Greek, Cyrillic, Chinese, Japanese, Korean, Arabic, Devanagari and Vietnamese. The same store was built three times, once for each way of making keys:

| Option | Rule                               | Tomás Herrera   | Ελένη Παππά   | 田中太郎      |
| ------ | ---------------------------------- | --------------- | ------------- | ------------- |
| A      | Letters as written                 | `tomás-herrera` | `ελένη-παππά` | `田中太郎`    |
| B      | Accents removed from Latin letters | `tomas-herrera` | `ελένη-παππά` | `田中太郎`    |
| C      | Everything in Latin letters        | `tomas-herrera` | `eleni-pappa` | `tanaka-taro` |

Each store's README stated its own rule, with two example names that were not in the store. Agents had only Read, Edit and Write. The 12 read questions spell names the way people type them: "Tomas Herrera", "Sao Paulo", "Dmitry Volkov", "田中太郎". The write test has 6 updates that add three people (Joaquín Pérez, 佐藤花子 and Øystein Berg), move one, add a project and correct a fact that was never true.

**Read test** (12 questions):

| Option | Model  | Correct | Reads | Failed reads | Time | Agent tokens |
| ------ | ------ | ------: | ----: | -----------: | ---: | -----------: |
| A      | Opus   |      12 |    15 |            0 | 32 s |       20,423 |
| B      | Opus   |      12 |    15 |            0 | 44 s |       22,078 |
| C      | Opus   |      12 |    15 |            0 | 34 s |       20,595 |
| A      | Sonnet |      12 |    15 |            0 | 26 s |       19,980 |
| B      | Sonnet |      12 |    14 |            0 | 25 s |       19,734 |
| C      | Sonnet |      12 |    15 |            0 | 26 s |       20,125 |

**Write test** (11 expected facts, 3 new keys), scored by [tests/keys_test.py](../tests/keys_test.py) with the checker as changed after this test:

| Option | Model  | Facts | Keys | Duplicates | Broken links | Tool calls |  Time | Agent tokens |
| ------ | ------ | ----: | ---: | ---------: | -----------: | ---------: | ----: | -----------: |
| A      | Opus   |    11 |    3 |          0 |            0 |         45 | 185 s |       45,669 |
| B      | Opus   |    11 |    3 |          0 |            0 |         52 | 172 s |       45,167 |
| C      | Opus   |    11 |    3 |          0 |            0 |         51 | 141 s |       40,783 |
| A      | Sonnet |    11 |    3 |          0 |            0 |         35 |  61 s |       29,568 |
| B      | Sonnet |    11 |    3 |          0 |            0 |         34 |  56 s |       28,627 |
| C      | Sonnet |    11 |    3 |          0 |            0 |         34 |  59 s |       28,972 |

What this shows:

1. **At this size the three options give the same results.** Every agent read the README first and took each file path from the index. None made a key from a name, so the key rule mattered only when creating a file, and every agent followed its store's rule.
2. **Agents matched names across spellings and scripts.** "Zoe Muller" was found as `zoë-müller`, "Dmitry Volkov" as `дмитрий-волков` and "Eleni Pappa" as `ελένη-παππά`, even though the index gave no Latin spelling for the last two.
3. **Option C makes agents choose a spelling in Latin letters.** Both agents wrote 佐藤花子 as `sato-hanako`, family name first, copying the existing `tanaka-taro`. One said `oe` would also have been a reasonable way to write ø. In a store with nothing to copy, two agents could choose differently and create two files for one person. This test does not measure that.
4. **In one option C run, the answers used the spelling from the keys.** Sonnet answered "Ines Silva" and "Wang Fang" instead of "Inês Silva" and "王芳".
5. **Every new file name and link was in Unicode composed form (NFC).**
6. **Opus read 10 to 17 extra files to learn the store's habits.** It was looking for the order of struck-out lines and an example of a fact marked `!`, and took about three times as long as Sonnet. All three Opus runs moved newly struck-out lines below current ones. No facts were lost, but the spec does not say whether line order matters.

The result supports option A, which SPEC.md already uses: it works as well for agents and keeps names readable in their own language. A difference between the options is most likely in a large store where an agent cannot scan every name in the index, and must sometimes make a key from a name.

### A fact that was never true

All six write runs recorded update 6 ("Søren Lund never worked on the Atlas project") as:

```
- ~~works_on -> [[projects/atlas]]~~ (2024-01-01/.. ! recorded by mistake)
```

Version 0.4 as drafted wanted `, ` before the `!`, and did not allow `/..` on a struck-out fact. The checker therefore read the brackets as text, read both lines as notes, and reported no errors: the correction left the graph without any warning. Three agents said there was no example to follow.

Changes made:

1. `!` and its reason may follow a space as well as `, `.
2. A fact marked `!` keeps the dates it was recorded with, even an open end.
3. The template's rule for facts that were never true now shows an example with dates.
4. The checker warns about a line that looks like a relationship but cannot be read as one.

With these changes the six stores, unchanged, score 11 of 11 facts with no checker errors.

### Reading with no context, version 0.4

Haiku and Sonnet were each given the 0.4 text of the three files from round 1, with no README: once with `- aka = Sammy` and once with `- = Sammy`.

- All four runs restated every fact correctly, including the direction of each `<-` line and which facts had ended. All four read `2024-10-01/..` as "from that day, with no end".
- Both models read `aka =` as another name without doubt. Both also read `=` alone as another name, but Haiku said it was "not certain `=` means exactly 'same as'".
- What they were unsure of: `owned_by <-` reads backwards if taken word by word (both Sonnet runs); whether facts with no dates are true now (all four); whether `..` means "true today" or only "no end recorded", and whether the end date is included (both Haiku runs). The README answers each of these.

This meets M6 for version 0.4.

### File names on macOS

- macOS keeps a file name in the Unicode form it was written in, but opens it by either form. A link in composed form (NFC) to a file whose name is decomposed works on macOS and fails on Linux. The checker warns about names that are not NFC.
- Git on macOS stores names in composed form (`core.precomposeunicode` is on by default), so a store committed from a Mac checks out correctly elsewhere.
- macOS ignores case in file names: `Ada.md` and `ada.md` are one file. This is why keys are lower case.
