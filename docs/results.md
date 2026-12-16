# Results

[Main](../README.md) · [Syntax](syntax.md) · [Spec](../SPEC.md) · [Goals](goals.md) · [Approach](approach.md) · Results · [Prior art](prior-art.md) · [License](../LICENSE)

What the tests in [tests.md](tests.md) showed, round by round, and what we changed after each round. Raw agent answers are summarised here; the prompts are in [tests/prompts/](../tests/prompts/).

"Agent tokens" is the figure the agent harness reports for a run. An agent that does nothing reports about 29,000, so the figure in brackets is the amount above that baseline. "Data read" is the tokens of stored files (or search output) the agent read, counted with `o200k_base`.

## Round 1: graphmd 0.1 against three other formats, 89 things

This round tested version 0.1 of the format, which is kept in the git history: `git show 750a3d7:docs/spec-0.1.md`.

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

## Round 2: version 0.4 at 89 and 901 things, writes and seeding

All runs used agents that could only read, edit and create files. "Agent tokens" is the figure the harness reported for each run in this round. It is counted differently from round 1, so compare it only within this round.

### Read test: growth from 89 to 901 things

Opus, the 12 questions of set A. The 901-thing store is the 89-thing store plus 24 unrelated divisions, so every answer is the same. At 901 things the graphmd index is split into one file per type, and the people and services indexes into parts.

| Run | Format              | Things | Correct | Reads | Failed reads | Data read | Agent tokens |  Time |
| --- | ------------------- | -----: | ------: | ----: | -----------: | --------: | -----------: | ----: |
| r9  | graphmd             |     89 |      12 |    27 |            0 |     6,649 |       32,766 |  71 s |
| r10 | graphmd, write once |     89 |      12 |    58 |            0 |     7,711 |       40,775 | 105 s |
| r11 | graphmd             |    901 |      12 |    36 |            0 |    10,501 |       40,533 |  82 s |
| r12 | JSON lines          |    901 |      12 |     7 |            2 |   109,244 |      194,445 |  81 s |

The read-cost model ([tests/scale.py](../tests/scale.py) `--cost`) gives these medians per question:

| Format              | 89 things | 901 things | Growth |
| ------------------- | --------: | ---------: | -----: |
| graphmd             |     3,365 |      5,159 |  1.53x |
| graphmd, write once |     4,183 |      7,603 |  1.82x |
| JSON lines          |    10,394 |    107,081 | 10.30x |
| Prose notes         |     7,460 |     80,154 | 10.74x |

What this shows:

1. **Size did not change accuracy.** Both formats answered all 12 questions at 901 things (M1).
2. **graphmd read 1.58 times as much data at ten times the size, and used 1.24 times the agent tokens.** M3's target is less than 1.5 times. It is missed on data read and met on agent tokens. The model predicted 1.53 times.
3. **Most of the extra data was index files.** At 901 things the agent read the README and seven type indexes first: 6,737 of its 10,501 tokens. Several were not needed. The teams and incidents indexes are mostly filler, and `people/index.md` only lists the parts, none of which the agent opened. It built most paths from the key rule instead.
4. **JSON lines could not be read in one call at 901 things.** The file (356 KB) was over the Read tool's limit, so the agent read it in two large pieces: 109,244 tokens, 10.4 times what graphmd read.
5. **Writing each relationship once still costs reads.** With no search, the write-once agent read every service, every incident and every person file for the backward questions: 58 reads against 27. Its own words: "a search for a link such as `[[teams/platform]]` would have avoided most of the 58 reads".

### Write test

The four updates from [tests/prompts/write.md](../tests/prompts/write.md), scored by [tests/write_check.py](../tests/write_check.py).

| Run | Format              | Model  | Expected changes | Checker errors | Unrelated changes | Tool calls |  Time |
| --- | ------------------- | ------ | ---------------: | -------------: | ----------------: | ---------: | ----: |
| w1  | graphmd             | Opus   |         18 of 18 |              0 |                 0 |         38 | 114 s |
| w2  | graphmd             | Sonnet |         18 of 18 |              0 |                 0 |         36 |  55 s |
| w3  | graphmd, write once | Opus   |         18 of 18 |              0 |                 0 |         23 |  74 s |

All three meet M4. Where they differed, each copied a convention already in the store. The new data store was titled "tracking-db" by two agents and "Tracking database", with `aka = tracking-db`, by the third. All three wrote the correction as `(2023-01-01/.. ! recorded by mistake)`, the form accepted since the key test.

### Seeding: building Marco's store

Each agent turned Marco's 14 notes into a store. Two started from the seed README ([tests/seed/marco-seed.md](../tests/seed/marco-seed.md)), which lists Marco's types and relationship names. Two started from an empty folder and `SPEC.md`, and wrote their own README. A new Sonnet agent, with only Read, then answered the six questions in [tests/seed/marco-questions.md](../tests/seed/marco-questions.md) from each store.

| Run | Started from | Model  | Facts (of 41) | Checker errors | Warnings | Relationships the checker cannot read | Questions (of 6) | Tool calls |  Time |
| --- | ------------ | ------ | ------------: | -------------: | -------: | ------------------------------------: | ---------------: | ---------: | ----: |
| s1  | seed README  | Opus   |            41 |              0 |       16 |                                     8 |                6 |         30 | 225 s |
| s2  | seed README  | Sonnet |            41 |              2 |        6 |                                     3 |                6 |         30 |  76 s |
| s3  | SPEC.md only | Opus   |            41 |              0 |        0 |                                     0 |                6 |         30 | 305 s |
| s4  | SPEC.md only | Sonnet |            41 |              0 |        0 |                                     0 |                5 |         30 |  95 s |

"Facts" are graded by reading the store, as [tests/seed/marco-expected.md](../tests/seed/marco-expected.md) says.

What this shows:

1. **Every store holds all 41 facts as text, but the two built from the seed README fail the checker part of M5.** In those two stores, 8 and 3 relationships are written in a way the checker reads as notes, so a program loading the graph would miss them. A reader, person or agent, still understands them.
2. **Starting from SPEC.md gave cleaner stores than starting from the seed README.** The spec explains dates known only to the month and the forms of details. The seed's rules say only "Dates are YYYY-MM-DD", and show no details other than dates.
3. **Why relationships became unreadable.** The agents wrote:
   - words in brackets: `(married)`, `(best friend from university)`, `(role: data analyst, remote)`
   - two bracket groups: `(role: baker) (2025-04-01/..)`; Marco's seed says "put the job in the brackets, like `(role: nurse)`"
   - strike-out around the brackets: `~~lives_in -> [[places/lisbon]] (/)~~`
   - `(/)` for "dates not known"
4. **Dates known only to the month.** Both seed-README runs took "Dates are YYYY-MM-DD" literally. Sonnet guessed days (`2025-03-01`). Opus left the dates out and kept the months in free text under `## Notes`. Both SPEC.md runs wrote `2025-03/..`.
5. **A start date with an unknown end, on a fact that has not ended.** Helena joins the Christmas stay on the 24th, and the notes do not say when she leaves. The four runs wrote it four ways: `(2026-12-24/)`, which rule 7 calls an error; `(2026-12-24, note: ...)`, which means "that day only"; `(from: 2026-12-24)`; and `(joins: 2026-12-24)`. The agent asked about the "that day only" store could not confirm that Helena would be there on the 25th, which is the one question it missed.
6. **Other gaps the SPEC.md runs reported:**
   - how to write a relationship that reads the same both ways, such as `sibling_of`
   - whether to record a value that a later note corrects, when building from old notes
   - where an event's dates go
   - whether a title such as "Dr" belongs in a name
   - where to record when a fact was told

### Changes made after round 2, and a rerun

Five changes (commit `72753ee`):

1. After a relationship's link, everything in brackets is details. Other words are kept as a note about the fact, several bracket groups count as one, and the strike-out may cover the brackets. Other lines keep the strict rule, so `- title: Engineer (Payments)` is still one value.
2. The template says dates may be `YYYY-MM` or `YYYY` when the day or month is not known.
3. `(2026-12-24/)` on a fact that is not struck out means it ends on a day the store does not know yet. It is no longer an error.
4. The spec says a relationship that reads the same both ways, such as `sibling_of`, is still written once in each file.
5. The template tells a reader to make a thing's key from its name and open the file, and to use the index only when that file does not exist or when they only have another name.

Rechecked with these rules, the four round 2 Marco stores have no errors and no warnings. The rerun used new agents, the same prompts and new copies of the stores.

**Read test, graphmd, Opus:**

| Run                | Correct | Reads | Data read | Agent tokens | Time |
| ------------------ | ------: | ----: | --------: | -----------: | ---: |
| 89 things, before  |      12 |    27 |     6,649 |       32,766 | 71 s |
| 89 things, after   |      12 |    29 |     6,916 |       34,469 | 79 s |
| 901 things, before |      12 |    36 |    10,501 |       40,533 | 82 s |
| 901 things, after  |      12 |    29 |     5,345 |       31,743 | 83 s |

After the change, the agent at 901 things opened only two type indexes (services and data stores), to find "the ETA model", "the gateway" and "the ledger database". It built every other path from the key rule or from links. It read less data at 901 things than at 89 things (0.77 times), because the 89-thing README holds the whole index. M3 is met on both data read and agent tokens. Each figure is from one run.

**Seeding:**

| Started from | Model  | Facts (of 41) | Relationships the checker cannot read, before and after | Checker errors | Questions (of 6) |
| ------------ | ------ | ------------: | ------------------------------------------------------: | -------------: | ---------------: |
| seed README  | Opus   |            41 |                                                  8 to 0 |              0 |                5 |
| seed README  | Sonnet |            41 |                                                  3 to 0 |              1 |                6 |
| SPEC.md only | Opus   |            41 |                                                  0 to 0 |              0 |                6 |
| SPEC.md only | Sonnet |            41 |                                                  0 to 0 |              0 |                6 |

- **All four stores now pass the checker's rules for details, and all four wrote months as months.** Before, two of the four guessed days or moved months into free text.
- **The one checker error is a real slip.** The agent put `(lives together)` on Joana's line but not on the matching line in Marco's file. The checker reports it as two lines that differ.
- **The question missed is again Helena on 25 December.** The store says she attends from `(2026-12-24/)`, with the end not known, and the agent said she was "probably there too". Another store used the same form, and its agent named Helena without hedging. A store that used `(2026-12-24/..)` also got a confident answer.
- **The two seed-README agents made keys differently.** Sonnet wrote `people/ines-silva`; Opus wrote `people/inês-silva`. The template's rule 5 says only "lower case with `-` for spaces". SPEC.md says to keep accents, but the template copied into each store does not.
- **The SPEC.md runs still asked about:**
  - where to record when, and from whom, a fact was learned (both runs)
  - where to declare keys used inside details, such as `role` and `area`
  - where an event's dates go
  - how to name the store's owner and people known only by a first name
  - whether `!` may stand alone in the brackets, and whether its reason may contain a comma (it may, but the text does not say so clearly)

### Changes made after the rerun

1. The template's key rule says to keep accents and letters of other scripts, with an example (`people/inês-silva.md`). The two seed-README agents had made keys differently.
2. `!` may stand alone in the brackets, and its reason may contain commas. The spec and the template now say so.
3. A store may record when, and from whom, it learned a fact. This is optional. It uses a detail with a key the store chooses, such as `told:`, which the README declares in a new, optional section for keys used in details. Both SPEC.md runs asked for this in both rounds.

## Round 3: the final round

Version 0.4 as of commit `aa89d29`. This round used the questions held back since round 1 (set B), a write test in the 901-thing store, and the seeding and readability tests on the final syntax.

### Read test: the held-back questions at 901 things

| Format     | Model  | Correct (of 6) | Reads | Failed reads | Data read | Agent tokens | Time |
| ---------- | ------ | -------------: | ----: | -----------: | --------: | -----------: | ---: |
| graphmd    | Opus   |              6 |    21 |            0 |     5,182 |       26,566 | 48 s |
| graphmd    | Sonnet |              6 |    22 |            2 |     5,021 |       25,732 | 36 s |
| JSON lines | Opus   |              6 |     8 |            3 |   107,082 |      192,268 | 89 s |

1. **All three answered every held-back question.** The changes made between rounds did not only fit set A.
2. **graphmd read about a twentieth of the data JSON lines read, and used about a seventh of the agent tokens.**
3. **The two failed reads came from a key that does not follow the key rule.** Sonnet made `event-bus` from the name "Event bus", but the test world's key is `events-bus`, kept from round 1. It then found the file through links. Opus opened the data stores index instead.
4. **Both graphmd agents answered the question about vendors from the four vendor files, not the 80 incident files.** Their words: "Every relationship is written in both files, so this covers every incident."

### Write test at 901 things, with a new person

The four updates from round 2, plus "Lucía Fernández joined the Data team on 2026-12-14 as a data engineer, reporting to Ingrid Solberg" ([tests/prompts/write-901.md](../tests/prompts/write-901.md)).

| Model  | Expected changes | Checker errors | Unrelated changes | Tool calls |  Time |
| ------ | ---------------: | -------------: | ----------------: | ---------: | ----: |
| Opus   |         23 of 23 |              0 |                 0 |         56 | 156 s |
| Sonnet |         23 of 23 |              0 |                 0 |         47 |  82 s |

Both created `people/lucía-fernández`, with its accents, and listed it in `people/index-2.md`, the part whose range of keys holds it. Both also added the new incident and data store to their own types' indexes. Opus noted that the other name "Lucia" already belongs to Lucía Romero, so "Lucia" may now mean either person.

### Seeding: building Marco's store

| Started from | Model  | Facts (of 41) | Checker errors | Warnings | Accents in keys | `told:` used | Store tokens | Questions (of 6) |
| ------------ | ------ | ------------: | -------------: | -------: | --------------- | ------------ | -----------: | ---------------: |
| seed README  | Opus   |            41 |              0 |        0 | kept            | every fact   |        5,421 |                6 |
| seed README  | Sonnet |            41 |              0 |        0 | kept            | no           |        3,723 |                6 |
| SPEC.md only | Opus   |            41 |              0 |        0 | kept            | every fact   |        5,254 |                5 |
| SPEC.md only | Sonnet |            41 |              0 |        0 | kept            | no           |        3,579 |                6 |

1. **All four stores pass the checker with no warnings, keep accents in keys, and write months as months.** In round 2, before the changes, two of the four had relationships the checker could not read, and the two seed-README agents made keys differently.
2. **Both Opus runs recorded where every fact came from (`told:`); neither Sonnet run did.** With it, a store was about 1.45 times as large.
3. **The one missed question comes from places inside places.** In that store Marco lives in Alfama, and Alfama is in Lisbon. Asked who lives in Lisbon, the agent read Lisbon's file, which lists only past residents, and did not follow the link back to Alfama. Three other stores also placed Marco in Alfama, and their agents got it right.
4. **The SPEC.md runs still asked about:**
   - The template's reading rules say a fact that is not struck out "is true now". The spec adds "or will be true from its start date", but the template does not, so a planned event could be read as true now.
   - how to give a thing such as an event its own dates
   - how to name things that have no natural name, such as events
   - titles such as "Dr", the store's owner, and people known only by a first name
   - the order of details. A `told:` value with spaces ends only where a `!` begins.
   - where to say what a property's value means, such as that `born` is a year
   - Template rule 5 leaves out the spec's rule on removing `.` and characters that file systems do not allow.

### Reading with no context, final syntax

Haiku and Sonnet were given three files from Marco's store with no README: `people/rui-costa.md`, `people/bia.md` and `events/christmas-2026-in-porto.md`. They hold `told:` details, plain words in brackets, a property that was never true, dates known to the month, and an end that is not known.

- Both restated every fact correctly, including the direction of every `<-` line.
- Both read `told: Marco 2026-11-05` as when Marco told the assistant, without being told. Haiku added that it is "not the date the fact took effect".
- Both read the struck-out `born: 2021` with `!` as a correction. Sonnet called its reading of `!` "a guess".
- Both read hosting and attending dated in the future as planned, not yet true.
- Both read `(2026-12-24/)` as "from that day, with no end date". The spec says the end is not known. For a fact that has not ended, the two readings lead to the same answer.

## Summary against the targets

| Measure                    | Target                                                        | Result                                                                                                                                              |
| -------------------------- | ------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| M1 Accuracy                | 90% with basic tools, and no fewer than the best other format | Met. Every read run from round 2 on answered every question: set A at 89 and 901 things, and set B at 901. JSON lines also answered every question. |
| M2 Read cost               | Less stored data than JSON lines                              | Met. About 5,000 to 7,000 tokens a run, against 10,394 for JSON lines at 89 things and about 107,000 at 901.                                        |
| M3 Growth                  | Less than 1.5 times the cost at 10 times the size             | Met after the round 2 changes: 5,345 tokens at 901 things against 6,916 at 89. Before them, 1.58 times. One run each.                               |
| M4 Correct writes          | No checker errors after updates                               | Met. All five graphmd write runs in rounds 2 and 3 made every expected change with no checker errors, including the run at 901 things.              |
| M5 Seeding                 | Passes the checker; at least 90% of facts                     | Met in round 3: all four stores hold all 41 facts and pass with no warnings. Missed in round 2, before the changes to brackets and dates.           |
| M6 Reading with no context | Every fact restated correctly                                 | Met in round 1, for version 0.4, and for the final syntax.                                                                                          |
| M7 Size                    | At most 1.5 times JSON lines                                  | Met: 13,134 tokens against 10,394, or 1.26 times.                                                                                                   |

Limits: most conditions ran once, so single differences are not meaningful. The test worlds are generated and tidier than real memory. Only Claude models were tested, and no people read the files: readability for people is the first principle, and agents only stand in for them.

## Real data: two days of meeting notes

Started on 2026-12-15, with the format as of commit `aa89d29`. The aim is to see whether an agent can build a graph from real notes using only SPEC.md, and how well agents can then query it.

The source is 21 meeting summaries from two days (10 and 11 December 2026) of a software company's product and engineering team: standups, planning meetings, one-to-ones and sales and security reviews. Each summary has the attendees, a short summary, decisions, action items, open questions and a longer discussion. The notes are private, so they are not in this repository. They and everything built from them were kept in folders that git ignores (`examples-meetings/`, `examples-meetings-store/` and `examples-meetings-test/`), and were deleted on 2026-12-16.

### Building the store

One Opus agent was given SPEC.md, an empty folder and the 21 summaries, with only Read, Edit and Write. It chose its own types and relationship names.

| Measure            | Result                                                                                                   |
| ------------------ | -------------------------------------------------------------------------------------------------------- |
| Source             | 21 summaries: 18,938 words, 29,519 tokens                                                                |
| Store              | 365 files: 353 things, the README and one index file per type                                            |
| Types              | 11: people, teams, organisations, deals, meetings, decisions, actions, cards, projects, products, events |
| Relationship names | 20, such as `attended`, `did_not_join`, `decided_by`, `owned_by`, `blocked_by` and `about`               |
| Relationships      | 889, each written in both files                                                                          |
| Properties         | 583                                                                                                      |
| Checker            | 0 errors, 0 warnings                                                                                     |
| Build              | 395 tool calls (22 reads, 366 writes, 6 edits), 38 minutes, 436,377 agent tokens                         |

Words in the store, against the source:

| Part                                               |      Words | Share of the store |
| -------------------------------------------------- | ---------: | -----------------: |
| Free text under `## Notes` and `## Open questions` |     11,331 |                34% |
| Name and summary lines                             |      7,121 |                21% |
| Relationships, first copy (`->`)                   |      3,562 |                11% |
| Relationships, second copy (`<-`)                  |      3,562 |                11% |
| Properties and other names                         |      3,112 |                 9% |
| Index files                                        |      3,625 |                11% |
| README                                             |      1,298 |                 4% |
| **Store**                                          | **33,611** |                    |
| Summaries (the source)                             |     18,938 |                    |
| Transcripts of the same meetings                   |    111,078 |                    |

What this shows so far:

1. **An agent built a valid graph from real meeting notes, using only SPEC.md.** The checker found no broken links, and no relationship missing its second line, among 889 relationships.
2. **Every action item and every decision became its own file.** That is 100 action items and 36 decisions, 136 of the 353 things. The builder's reason was that each one links a meeting, people and a topic, and the format only has relationships between two things. The spec does not say when something should be a thing rather than a line in another file.
3. **The store has 1.77 times the words of the summaries and 2.37 times the tokens.** A third of it is free text copied from the discussion. The relationships, both copies, and the properties come to about 10,200 words. Writing each relationship twice costs 11% of the store.
4. **Building is slow and costly with only basic tools:** 38 minutes and 366 writes for two days of meetings. The agent planned about 1,500 relationship lines and checked both ends of each by hand.

What the builder found unclear:

- An index line is "name: summary", but names can contain ": " (an action such as "Name: review card 123"). It read the summary as the text after the last ": ".
- A merged thing is reduced to its name line and `same_as`, which drops the summary that line 2 should hold.
- There is no way to say two names are possibly the same person.
- A store has no date of its own, so which facts have ended depends on when it is read. It stated the store's "now" in the README.
- There is no clean way to record a status that changed on a day that is not known.

It also made judgement calls the notes could not settle: which spellings name the same person or customer, and which team a person is in.

### Query test

A separate Opus agent wrote 12 questions with expected answers from the same summaries:

- 2 single facts
- 3 that go back from a thing to people
- 3 that join meetings
- a decision, a count, a "not recorded" answer and a customer deal

The builder never saw them. New agents answered with only Read: Opus and Sonnet from a read-only copy of the store, and Opus and Sonnet from the 21 summaries.

| Source    | Model  | Right | Partly right | Wrong | Reads | Data read | Agent tokens |  Time |
| --------- | ------ | ----: | -----------: | ----: | ----: | --------: | -----------: | ----: |
| Store     | Opus   |    11 |            1 |     0 |    38 |    16,041 |       54,456 | 116 s |
| Store     | Sonnet |    10 |            2 |     0 |    28 |    14,903 |       45,231 |  50 s |
| Summaries | Opus   |    12 |            0 |     0 |    21 |    29,519 |       74,676 |  96 s |
| Summaries | Sonnet |    12 |            0 |     0 |    21 |    29,519 |       71,908 |  59 s |

1. **At this size, reading every summary was more accurate.** The agents with the summaries got all 12 right. With no search, both read all 21 files, so as not to miss an action item.
2. **The store halved the data read and cut agent tokens by a quarter to a third.** It answered "everything one person committed to" and "how many action items" from one person's file and the action index, without opening the action files.
3. **Both store agents gave a partial answer to the same question:** how a piece of work moved across three meetings. They missed a pair of deadlines. The deadlines are in the store, in the free text of a file both agents read. So the information survived the build, but it was in prose and was passed over. Facts in free text do not get the benefit of the graph.
4. **One Sonnet answer garbled who suggested whom** for a review. It read the right file.
5. **Building cost far more than any one query:** 436,377 agent tokens against a saving of about 20,000 to 25,000 per query. At this size the store pays for itself only after about 20 query sessions.

Two days of summaries (29,519 tokens) still fit in one reading. The round 2 and 3 tests suggest the store's advantage grows with size: at 901 things, JSON lines needed about 107,000 tokens per run, while graphmd needed about 5,000. The next steps test that with more days of meetings.

### Not done

These steps were planned but not carried out, because the meeting notes were deleted on 2026-12-16. Versions 0.5 to 0.7 addressed most of the spec's open points listed in item 3; the summary line of a merged file and a store's own date remain open.

1. **A lighter design.** Rebuild with action items and decisions as lines rather than files, and with free text kept short. Compare size, build cost and answers.
2. **Updates.** Add the meetings of 14 and 15 December to the existing store, then rerun the questions, plus new ones, against the store and against all the summaries.
3. **The spec's open points.** These are from round 3 and from this build:
   - when something should be a thing
   - colons in names
   - merged files and their summary line
   - "possibly the same as"
   - the store's own date
   - planned facts and the template's "true now"
   - an event's own dates
   - template rule 5 and the characters removed from keys

## Version 0.5: clearer wording, and guidance on what to record

Made on 2026-12-16 from what agents misread or asked about in rounds 2 and 3, the meetings test, and an agent that read SPEC.md against an existing repository. No agent has used 0.5 yet.

**Wording that was misread:**

| What happened                                                                                     | Change                                                                                           |
| ------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| An agent reading the spec thought every fact needs a date                                         | The spec and the template say dates are optional                                                 |
| The template said a fact that is not struck out "is true now", so planned events read as true now | The template adds "or from its start date if that is in the future"                              |
| Models read `(date/)` and `(date/..)` the same way                                                | Each has an example: `/..` means no end is planned; `/` means it ends on a day that is not known |
| Template rule 5 left out part of the key rule                                                     | The full rule is in the template                                                                 |
| Index lines broke on names that contain ": "                                                      | Names should not contain ": "                                                                    |
| "Note" meant two things                                                                           | Words in brackets after a link are now "remarks"                                                 |
| Agents reordered lines to match other files                                                       | The order of facts carries no meaning                                                            |

**A new section, "Choosing what to record",** gives seven rules of thumb:

1. Make something a thing only if it is looked up by name or linked from more than one place. An action item is usually a line on its owner's file.
2. Write facts as lines, and keep free text short.
3. Give a thing its own dates as a property.
4. Name things with no natural name by a short description.
5. Name people as fully as the source does, with titles as other names.
6. When two names may be the same thing, keep both and link them.
7. Link a thing to the larger thing it is part of, and follow that link when asked about the larger thing.

**Two rules changed:**

- **Keys:** dots and the characters some systems forbid become `-`, instead of being dropped, so `acme.com` becomes `acme-com`. Other punctuation is left out, and letters and digits are kept. The checker and every test store gave the same results under the new rule.
- **Files outside the store:** a link points only inside the store. A file outside it is referred to by a path, in a property.

SPEC.md was then 354 lines.

### Additions after the first store built from 0.5

On 2026-12-16 we reviewed a store of 272 things that an agent had built from 0.5 over the documents in an existing repository. Each thing names its document in a `source:` line.

- The checker found 0 errors. Every key followed the key rule, and every `source:` path existed.
- An agent with only file tools answered 8 of 8 questions from the store alone, in 51 reads. One question, "which findings have a given review state?", took 38 of those reads, because it meant reading every file of that type.
- A second agent compared the store with its documents. Every copied value matched, but some had lost the comment next to them that changed their meaning: a count with no unit, a status that applied to only part of a problem, and a list of customers that held a person's username. No fact had dates, although the documents gave them. Some names stated a cause the documents said was not confirmed. One property used seven words from two scales.

Changes, all guidance; the format did not change, so the version stays 0.5:

- **A new section, "A store that maps other files".** Copy a value only with its unit, qualifier and dates, or leave it in the file. Reword a copied comment to fit as a detail, since details are separated by `, `. Make several files about one subject one thing, with a `source:` line for each. Keep the store in step with the files.
- **History:** an example of a property that changes.
- **Rule of thumb 4:** name what is known, not a cause that is not confirmed.
- **README type lines** can list the words a property takes.

Considered and not changed:

- **Property values in index lines,** to make filtering cheaper. Rejected: a second copy of a value that changes is what caused most of the errors in this store.
- **A rule for commas inside details.** Rejected: the writer rewords the comment instead.

SPEC.md was then 370 lines.

## Version 0.6: relationships that read the same both ways

Made on 2026-12-16, from the same store of 272 things.

**What happened.** The spec said a relationship that reads the same both ways, such as `related_to`, is written like any other: `->` in one file and `<-` in the other. It did not say to record it only once. The store recorded 12 of its 86 `related_to` links twice, once from each side, so a file could hold both `related_to -> [[x]]` and `related_to <- [[x]]`. The agent that read the store with no instructions asked whether that was one link or two.

**Change.** Such a relationship is now written with `<->`, the same way in both files:

```
people/sam-patel.md    - works_with <-> [[people/alice-chen]] (2024-10-01/..)
people/alice-chen.md   - works_with <-> [[people/sam-patel]] (2024-10-01/..)
```

Its README line also uses `<->` between the types. Each line reads correctly in its own file, no side has to be chosen for `->`, and there is no reverse line to add by mistake.

**Other ways considered:**

- **Mark it in the README only,** and keep `->` and `<-` in the files. This would have avoided a format change, but a person reading a file would still see two arrows and not know they mean the same.
- **Other symbols.** Graphviz DOT and Cypher use `--` for a link with no direction, and ISO GQL uses `~`. `<->` was chosen because it extends the `->` and `<-` a reader already knows, D2 uses it the same way, and `--` reads as a dash in Markdown. RDF and OWL declare such a relationship once in the schema (`owl:SymmetricProperty`), and Neo4j stores it once in either direction. Both match recording it once.

**Checker.** It reads `<->`, checks that the other file has the same line, adds a missing one with `fix`, and warns when a relationship's arrow does not match its README line. Stores that wrote these relationships with `->` and `<-` still read correctly. A test covers each case.

SPEC.md was then 381 lines.

## Version 0.7: index file names, events, continuation files and other names

Made on 2026-12-16, from five points an agent raised when it read the 0.6 spec. Each was correct.

| #   | What the agent found                                                                                                      | Change                                                                                                                                                                                      |
| --- | ------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | An example had an end date in the past but was not struck out, against the spec's own rule                                | The example is struck out                                                                                                                                                                   |
| 2   | A fact with one date, such as a meeting, would have to be struck out once the day passed, which reads as "no longer true" | A fact with one date records something that happened, and is not struck out. A link to an event that lasts several days takes its dates from the event. The checker already worked this way |
| 3   | A thing named "Index" would have the same file name as a type's index file                                                | Index files are now `_index.md` and `_index-1.md`, `_index-2.md` and so on. The key rule turns `_` into `-`, so no key starts with `_`                                                      |
| 4   | The spec did not say what a continuation file looks like                                                                  | It starts with the thing's `# ` line and a line saying what it holds, as the one continuation file in the reviewed store already did                                                        |
| 5   | The spec did not say how to list several other names in an index line                                                     | Each other name follows its own ` = `, as the checker and the reviewed store already wrote them                                                                                             |

Point 3 also found a bug in the checker: it treated any file whose name started with `index-`, such as `index-linked-bonds.md`, as part of the index, and ignored its facts. Only `_index-` followed by a number now counts. A folder that still has an `index.md` from before 0.7 is read as before, with a warning to rename it.

The renaming changes the format, so this is version 0.7. A new tool test covers each change, and the generated test stores now use `_index` names. SPEC.md was then 382 lines.

## A benchmark of a 0.7 store over a repository

Run on 2026-12-16 by another agent session, and reported to us as patterns only. The repository's content is private, so this section names no types, fields or figures from it.

**Setup.** A program built a 0.7 store of about 320 files from an internal repository of markdown notes, YAML files and agent instructions, with about a dozen types. Each thing has a `source:` line naming its file. The question was "What does this repository know about a given symptom?", where about 30 notes each cover part of the symptom.

- **Agent G** started at the store's README and followed links. It could open a source file, but had to log why.
- **Agent N** could not use the store. It used grep and an older database index of the repository.
- Both used the same model and report template, and ran once each, so the numbers below are only a guide.

| Agent              | Tool calls                          | Tokens | Time    |
| ------------------ | ----------------------------------- | -----: | ------- |
| G, using the store | 45 (22 in the store, 22 outside it) |   238k | 8.6 min |
| N, using grep      | 57                                  |   295k | 7.9 min |

Both reached the same core answer.

**What worked:**

- The type index files, with a one-line summary per thing, led G to about 25 relevant things in 3 reads.
- Typed relationships led G to 8 related things, in three types, that N never reached.
- Other names linked readable names to the identifiers the repository uses.
- The checker found no errors, and the things' values matched their sources in 5 of 5 spot checks.

**What did not:**

1. Nothing had the symptom's everyday name, as a thing or as another name. In practice G found the relevant things with a search inside the store.
2. Things held summaries and links, but not the facts needed to answer "how is this detected or investigated?". Every such answer needed a source file, which is why G left the store 22 times.
3. Two summaries kept figures that their source files had since corrected, and nothing in the store showed it.
4. One thing had no relationships, because its source used field names the build program did not read.
5. Links were marked as inferred inconsistently, against the store's own README.
6. One real thing had two keys. Some things linked to one and some to the other.
7. Titles held the date something happened, while the date property held the date it was recorded.
8. One thing had a different type from its source.
9. Two source folders were not loaded, and the README did not say so. They held the investigation method and the evidence behind the most important caveat. G missed both; N found them.

**Conclusion.** The store worked as an index to the source files, not a replacement for them. It found related things with fewer tool calls and fewer tokens, but could not answer questions about method on its own.

**Change.** Point 2: a `source:` line can now point to one section of a file, such as `- source: ../findings/login-failures.md#how-to-detect-it`, so a reader opens the file and reads only the part it needs. This is a property value, not new syntax, so the version stays 0.7.

**Not changed for now.** The other points were considered but not acted on: a thing for a concept that many files share, a date on each `source:` line to show when a value was copied, a checker warning for two things with the same name, separate names for the date something happened and the date it was recorded, and a line in the README saying what the store leaves out. Points 5 and 8 were mistakes by the build program, which the spec already covers.

SPEC.md was then 383 lines.

## Two texts of the 0.7 spec, compared on a private repository

Run on 2026-12-16 by another agent session, and reported as figures and patterns only. The repository is private, so this section names none of its content.

**Setup.** Two texts of version 0.7 with the same rules: the SPEC.md of the time, and a rewrite of it in a more formal register, about 20% shorter (28 KB against 36 KB). Each was given, renamed SPEC.md, to a Haiku agent in its own workspace, with a copy of a repository of 176 markdown and YAML files: findings with front matter, taxonomy files that link to each other, knowledge notes, a file of numbered requests and reference documents. Each agent built a store that maps the repository, with `source:` lines, and checked it against "Rules a valid store follows". A new Haiku agent then answered 18 questions from each store alone, scored against a key written from the sources. There was one build and one query run per text. The transcripts show that neither agent read the other workspace.

| Measure                                    | Text of the time                     | Rewrite                              |
| ------------------------------------------ | ------------------------------------ | ------------------------------------ |
| Build                                      | 10.4 min, 306k tokens, 52 tool calls | 11.6 min, 306k tokens, 57 tool calls |
| Entities and types                         | 219 and 12                           | 221 and 12                           |
| Relationships, both ends written           | 702                                  | 616                                  |
| Relationship names                         | 9                                    | 15                                   |
| Source files with a `source:` line         | 175 of 175                           | 175 of 175                           |
| Errors from a strict validator, as written | 1,288, from one formatting choice    | 0                                    |
| Section links that resolve on GitHub       | 26 of 26                             | 0 of 26                              |
| Questions answered, of 18                  | 16.8                                 | 17.8                                 |
| Query cost                                 | 72 s, 124k tokens                    | 81 s, 137k tokens                    |

Both query agents correctly answered "none" to the question that had no answer.

**What it shows.** Both texts led Haiku to a complete store. With one run each, most of the one-point difference in answers comes from the build programs the two agents wrote, not from the texts. One difference does come from the wording. The rewrite described a section link as "the lowercase heading with hyphens between words", and its builder collapsed repeated hyphens, so all 26 links pointed nowhere. The text of the time said "as Markdown viewers such as GitHub write it", and its builder got every link right.

| #   | Finding                                                                                                                   | Change                                                                                                                          |
| --- | ------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| 1   | A section link needs GitHub's rule, in which hyphens are not collapsed                                                    | The rule is spelt out, with an example                                                                                          |
| 2   | A builder put several folders inside one pair of backticks, and a strict validator read only one folder: all 1,288 errors | The spec says to put each folder in its own backticks. The checker reads both forms and warns about the joined one              |
| 3   | One builder cut names and keys at 72 characters; the other used the sources' identifiers as keys                          | None: keys are still made from names                                                                                            |
| 4   | A source used one identifier for two different items, and one builder merged them                                         | The map section says to make two entities and record the clash in both                                                          |
| 5   | One builder put two kinds of link that the source kept apart under one name, which cost an answer                         | The map section says to give each kind of link its own relationship name                                                        |
| 6   | Both builders left out a link because its target was known only by an alternative name                                    | The spec and the template say to look up alternative names in the index before adding an entity or deciding that one is missing |

Other errors came from the build programs, not the texts: a ticket key taken from the first number in a text, the reason a request was closed left out, and a customer link missed because one file kept it in a different front-matter field.

**Change.** The rewrite replaced SPEC.md as the 0.7 text, with changes 1, 2, 4, 5 and 6. The format did not change. SPEC.md is now 456 lines and about 6,900 tokens, against 7,650. The template's rules are about 960 tokens, against 920, because they now also cover redirects, details, brackets, renaming and the lookup in change 6. The Haiku tests of the example stores were not rerun on the new template.
