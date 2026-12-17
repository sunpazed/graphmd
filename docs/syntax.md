# graphmd: Syntax

[Main](../README.md) · Syntax · [Spec](../SPEC.md) · [Goals](goals.md) · [Approach](approach.md) · [Results](results.md) · [Prior art](prior-art.md) · [License](../LICENSE)

This page explains graphmd's syntax, with worked examples. It describes version 0.8. [SPEC.md](../SPEC.md) is the complete and exact definition: where the two differ, SPEC.md takes precedence.

- [Overview](#overview)
  - [Philosophy](#philosophy)
  - [A store](#a-store)
- [Entities](#entities)
  - [Files and keys](#files-and-keys)
  - [Name, summary and free text](#name-summary-and-free-text)
- [Facts](#facts)
  - [Properties](#properties)
  - [Alternative names](#alternative-names)
  - [Relationships](#relationships)
  - [Both ends](#both-ends)
  - [Notes](#notes)
- [Details](#details)
  - [Dates](#dates)
  - [Other details](#other-details)
  - [Parentheses as part of the text](#parentheses-as-part-of-the-text)
- [History](#history)
  - [When a fact ends](#when-a-fact-ends)
  - [A value that changes](#a-value-that-changes)
  - [Events and single dates](#events-and-single-dates)
  - [A fact that was never true](#a-fact-that-was-never-true)
- [The README](#the-readme)
  - [Types, relationships and details](#types-relationships-and-details)
  - [The index](#the-index)
- [Growing a store](#growing-a-store)
  - [Splitting an index](#splitting-an-index)
  - [Entities with many relationships](#entities-with-many-relationships)
- [Other cases](#other-cases)
  - [Two entities that are the same](#two-entities-that-are-the-same)
  - [Two entities that may be the same](#two-entities-that-may-be-the-same)
  - [Files outside the store](#files-outside-the-store)
  - [Other languages and scripts](#other-languages-and-scripts)
  - [Checking a store](#checking-a-store)
- [Examples](#examples)
  - [A team change](#a-team-change)
  - [A family event](#a-family-event)
  - [A correction and a source](#a-correction-and-a-source)

## Overview

### Philosophy

graphmd is designed to be human-readable. Each file should read naturally as a collection of notes about a single subject, with its content remaining largely understandable to readers with no prior knowledge of graphmd.
The syntax is a few marks of punctuation, each chosen to look like what it means:

| You write               | It means                           |
| ----------------------- | ---------------------------------- |
| `# Sam Patel`           | This file is about Sam Patel       |
| `- `                    | One fact                           |
| `role: senior engineer` | A property and its value           |
| `= Sammy`               | An alternative name                |
| `[[teams/platform]]`    | A link to another entity           |
| `->` `<-` `<->`         | Which way a relationship reads     |
| `(2024-10-01/..)`       | When the fact is true              |
| `~~struck out~~`        | No longer true                     |
| `!`                     | Never true, followed by the reason |

graphmd does not define its own vocabulary. Terms such as `aka`, `member_of`, and `role` are defined by each store and can be expressed in any language.

### A store

A store is a folder:

```
company-memory/
  README.md
  people/
    alice-chen.md
    sam-patel.md
    tomás-herrera.md
  teams/
    payments.md
    platform.md
```

- `README.md` explains the store. It holds the rules, the types of entity, the names of relationships, and an index of every entity.
- Each folder holds one type of entity. Folders do not go inside other folders.
- Each entity has one file.

## Entities

### Files and keys

Each entity is represented by a file named after it. The file's relative path, without the `.md` extension, is its **key**: `people/sam-patel`. A key is permanent and does not change, even if the entity's name changes.

To link to an entity, enclose its key in double square brackets: `[[people/sam-patel]]`. Because the key corresponds directly to the file's path, following a link requires no search.

To derive a key from an entity's name:

- Convert letters to lowercase where applicable.
- Replace spaces, underscores (`_`), periods (`.`), and characters restricted by some file systems (`/ \ : * ? " < > |`) with hyphens (`-`). Collapse consecutive hyphens into a single hyphen.
- Remove all other punctuation, such as commas, apostrophes, and brackets, except hyphens.
- Preserve letters, digits, and diacritics in any writing system.

| Name            | Key                      |
| --------------- | ------------------------ |
| Sam Patel       | `people/sam-patel`       |
| Tomás Herrera   | `people/tomás-herrera`   |
| Dan's team (EU) | `teams/dans-team-eu`     |
| acme.com        | `organisations/acme-com` |
| 田中太郎        | `人物/田中太郎`          |

If two entities would get the same key, add a word that tells them apart: `people/sam-patel-london`.

### Name, summary and free text

Here's an example of Sam Patel:

`people/sam-patel.md`:

```markdown
# Sam Patel
Senior engineer.

- role: senior engineer
- member_of -> [[teams/platform]] (2024-10-01/..)

## Notes

Sam prefers questions in the team's chat channel.
```

- The first line begins with `# ` and contains the entity's name.
- The second line contains a one-line summary. This summary is also included in the index, so it should be concise and describe something that rarely changes.
- Each line beginning with `- ` before the first level-two heading represents a fact. Blank lines between facts are permitted, and the order of facts has no semantic meaning.
- Everything from the first `## ` heading onwards is treated as free text. It provides additional context for people and agents but is not part of the structured graph. Links within this section do not define relationships. Information that readers are likely to query should be represented as structured facts instead.

## Facts

Each fact occupies a single line beginning with `- `. This allows individual facts to be added, ended, or corrected through line-level edits.

### Properties

```
- role: senior engineer
- born: 1990
- chat: #team-platform
```

A property consists of a name, followed by `: ` and a value. Property names cannot contain spaces. Use underscores (`_`) to separate words in compound names: `customer_since: 2021`.

If a property's value refers to another entity in the store, use a relationship instead. This makes the connection explicit and accessible from both entities' files. For example, write `- member_of -> [[teams/platform]]` rather than `- team: Platform`.

### Alternative names

```
- aka = Sammy
- aka = S. Patel
```

The ` = ` operator introduces an alternative name for an entity, with one name per line. The word preceding the operator is optional and can be written in any language. Both `- = Sammy` and `- 別名 = サム` use the same syntax. Including a descriptive word makes the line easier to understand for readers unfamiliar with graphmd.

Alternative names allow entities to be located by nicknames, former names, titles, or identifiers from external systems.

### Relationships

A relationship has a name and connects two entities:

```
- member_of -> [[teams/platform]]
```

A relationship can be read as a sentence. In Sam's file, this line reads as "Sam Patel is a member of the Platform team".

The arrow indicates the direction in which the relationship should be read:

| Arrow | Entity file   | Line                                     | Reads as                                      |
| ----- | ------------- | ---------------------------------------- | --------------------------------------------- |
| `->`  | Sam Patel     | `- member_of -> [[teams/platform]]`      | Sam Patel is a member of the Platform team    |
| `<-`  | Platform team | `- member_of <- [[people/sam-patel]]`    | Sam Patel is a member of the Platform team    |
| `<->` | Sam Patel     | `- works_with <-> [[people/alice-chen]]` | Sam Patel and Alice Chen work with each other |

- `->` represents an **outgoing relationship**, from the entity described in the current file to the linked entity.
- `<-` represents an **incoming relationship**, from the linked entity to the entity described in the current file.
- `<->` represents a **symmetric relationship**, whose meaning is the same in both directions.

A relationship name is a single word without spaces. Each store defines its own relationship names and documents their meanings in its README.

### Both ends

Every relationship is recorded in both files it connects.

`people/sam-patel.md`:

```
- member_of -> [[teams/platform]] (2024-10-01/..)
```

`teams/platform.md`:

```
- member_of <- [[people/sam-patel]] (2024-10-01/..)
```

The two lines differ only in the arrow and the link. The relationship name, details, and strikethrough status remain identical. This allows the Platform team's file to list all its members directly, without requiring readers to search the store.

A symmetric relationship uses `<->` in both files:

```
people/sam-patel.md     - works_with <-> [[people/alice-chen]]
people/alice-chen.md    - works_with <-> [[people/sam-patel]]
```

Together, the two lines represent a single relationship. No separate reverse relationship is needed.

### Notes

A `- ` line that matches none of these patterns is a note, and is read as ordinary text:

```
- Prefers meetings in the morning.
```

## Details

Details provide additional information about a fact. They appear in parentheses at the end of the line. A fact can have any number of details, each separated by a comma and a space (`, `), similar to a CSV record:

```
- member_of -> [[teams/platform]] (2024-10-01/.., role: lead)
```

This line states that Sam has been a member of the Platform team since 1 October 2024, in the role of lead.

### Dates

Dates are optional. A fact without dates is considered currently true, with no specified start date. Dates use the `YYYY-MM-DD` format. When the day is unknown, use `YYYY-MM`; when both the month and day are unknown, use `YYYY`.

A single date represents a point in time. Two dates separated by `/` represent an interval with inclusive boundaries. The notation `..` indicates an open-ended interval, while an omitted date indicates an unknown boundary.

| You write                 | Meaning                                                   |
| ------------------------- | --------------------------------------------------------- |
| `(2022-02-01/2024-09-30)` | True from 1 February 2022 to 30 September 2024, inclusive |
| `(2024-10-01/..)`         | True from 1 October 2024, with no planned end date        |
| `(2026-12-24/)`           | True from 24 December 2026, with an unknown end date      |
| `(/2024-09-30)`           | True until 30 September 2024, with an unknown start date  |
| `(2026-11-03)`            | Occurred on 3 November 2026                               |
| `(2025-03/2025-11)`       | True from March to November 2025, inclusive               |
| `(2015/..)`               | True since 2015, with no planned end date                 |

A fact with a future start date is not yet true and represents a planned or expected fact. For example, when read in December 2026, the line `- member_of -> [[teams/platform]] (2027-01-04/..)` in Alice's file indicates that Alice is expected to join the Platform team on 4 January 2027.

### Other details

A named detail consists of a name, followed by `: ` and a value. Each store defines its own detail names and documents their meanings in its README.

```
- works_on -> [[projects/eta-v2]] (2025-03/.., role: reviewer)
- lives_in -> [[places/porto]] (2025-03/.., told: Marco 2026-11-02)
```

A detail such as `told:` records the provenance of a fact: when the information was obtained and from whom. Recording provenance is optional.

In a relationship, parentheses following the link may also contain free-text remarks about the fact:

```
- knows -> [[people/alice-chen]] (2015/.., met at university)
```

All details are separated by a comma and a space (`, `). A detail value or free-text remark must not contain this sequence unless the value is enclosed in double quotes, as in `quote: "we use it, mostly for alerts"`. Otherwise, rephrase the content.

### Parentheses as part of the text

On a non-relationship line, trailing parentheses are interpreted as details only if every comma-separated entry is a date, a date range, a named detail, or `!`. Otherwise, the parentheses and their contents are treated as part of the value.

```
- desk: Floor 3 (east wing)
```

The value of Sam's `desk` property is "Floor 3 (east wing)". The parentheses are part of the value, not a separate detail.

## History

Facts are retained rather than deleted. Each file preserves both current and historical facts, allowing the store to represent what was true at a given point in time.

### When a fact ends

**Worked example.** Sam moves from the Payments team to the Platform team on 1 October 2024.

Before, in `people/sam-patel.md`:

```
- member_of -> [[teams/payments]] (2022-02-01/..)
```

After:

```
- ~~member_of -> [[teams/payments]]~~ (2022-02-01/2024-09-30)
- member_of -> [[teams/platform]] (2024-10-01/..)
```

1. Mark the previous fact with strikethrough (`~~`) and set its end date to the last day it was true.
2. Add the new fact with its start date.
3. Apply the corresponding changes at the other ends of both relationships. In `teams/payments.md`, strike out `- member_of <- [[people/sam-patel]]` and set the same end date. In `teams/platform.md`, add `- member_of <- [[people/sam-patel]] (2024-10-01/..)`.

This requires four line changes across three files.

If the date on which a fact ceased to be true is unknown, leave the end date empty after the `/`, as in `(2022-02-01/)`. The strikethrough indicates that the fact is no longer true, even when its exact end date is unknown.

### A value that changes

A property is handled the same way:

```
- ~~role: engineer~~ (2022-02-01/2024-09-30)
- role: senior engineer (2024-10-01/..)
```

### Events and single dates

```
- met -> [[people/ruth-abara]] (2026-11-03)
```

A single date records when something occurred. The fact remains true as a historical record and is therefore not struck out simply because the date has passed.

An event that spans multiple days can be represented as a separate entity, with its duration recorded in its own file:

```markdown
# Christmas 2026 in Porto
Marco's family Christmas at his flat in Porto.

- dates: 2026-12-23/2026-12-27
- attended <- [[people/marco]]
```

A relationship to the event does not need to repeat its dates, as they are already recorded in the event's file:

```
- attended -> [[events/christmas-2026-in-porto]]
```

### A fact that was never true

If a fact was recorded incorrectly, retain it rather than deleting it. Mark it with strikethrough (`~~`) and append `!` followed by the reason inside the trailing parentheses. For relationships, apply the same correction in both participating files.

```
- ~~managed_by -> [[people/yuki-sato]]~~ (2023-01-01/.. ! entered for the wrong customer)
- ~~born: 2021~~ (! wrong year, it was 2020)
```

The `!` marker distinguishes a fact that was never true from one that was previously true but has since ended.

Everything after `!` is interpreted as the reason, including commas. If the correct fact is known, add it as a new line.

Typographical errors are different: they do not change the meaning of a fact and should be corrected in place.

## The README

A store's `README.md` is the entry point for both people and agents. It contains the following, written in the store's chosen language:

1. The store's name and a brief description of its contents.
2. The rules for reading and modifying the store, copied from the template at the end of [SPEC.md](../SPEC.md). These rules may be translated.
3. A definition for each entity type.
4. A definition for each relationship name.
5. Optional definitions for named details.
6. The index.

### Types, relationships and details

```markdown
## Types

- `people/`: a person. Properties: `role`, `level` (junior, senior, lead).
- `teams/`: a team. Properties: `chat`.

## Relationships

- `member_of` `people/` -> `teams/`: is a member of the team. From the team: has member.
- `works_with` `people/` <-> `people/`: works with.

## Details

- `role:` the job someone does there.
- `told:` when, and from whom, the store learned the fact.
```

The types, names, and meanings above are examples. Each store defines its own vocabulary, which may be written in any language. Only the syntax of the definitions is fixed.

- A **type definition** specifies the folder and describes the entities it contains. It may also document properties and their allowed values to ensure consistency across the store.
- A **relationship definition** specifies the relationship name, the entity types it connects, and its meaning. The `<->` notation identifies a symmetric relationship, with the same meaning in both directions.
- A **detail definition** specifies the name and meaning of a named detail.

Definitions are identified by their syntax, not by their section headings. This allows both the vocabulary and the headings to be written in any language without affecting how the store is interpreted.

### The index

```markdown
## Index

### people

- [[people/alice-chen]] Alice Chen = Ally: engineer on the Payments team.
- [[people/sam-patel]] Sam Patel = Sammy = S. Patel: senior engineer.

### teams

- [[teams/payments]] Payments team = Pay team: billing, invoicing and the ledger.
- [[teams/platform]] Platform team: shared services that other teams build on.
```

Each line has the link, the name, each alternative name after its own ` = `, and after `: ` the summary. A name should not contain `: ` or ` = `, so that the index entry can be read unambiguously.

To find an entity, make its key from its name and open the file. Use the index when that file does not exist, or when you only know an alternative name for the entity.

## Growing a store

Files should remain small enough to read in a single pass. As a guideline, aim for approximately 80 lines per entity file and 200 lines per index file.

### Splitting an index

When the index in `README.md` exceeds approximately 150 lines, move each entity type's index entries into a dedicated index file within its corresponding folder. The README then contains a reference to each type-specific index:

```
- `people/_index.md`
- `teams/_index.md`
```

When a type-specific index exceeds approximately 200 lines, split it into parts ordered by entity key. The main index, `people/_index.md`, lists each part alongside its starting key:

```
- `people/_index-1.md` alice-chen
- `people/_index-2.md` hannah-brooks

- Ally = [[people/alice-chen]]
- Sammy = [[people/sam-patel]]
```

The first part contains all keys from `alice-chen` up to, but not including, `hannah-brooks`. This allows readers to identify the relevant index part without opening every part.

Alternative names remain in the main type-specific index, allowing readers to locate entities by their alternative names without opening individual index parts.

Index filenames begin with `_`, a character that entity keys cannot begin with. This prevents naming conflicts and keeps index files grouped at the beginning of their directory listings.

### Entities with many relationships

When relationships of a particular name cause an entity file to grow too large, move those relationship entries into a continuation file. Its filename consists of the entity key followed by a period and the relationship name.

The original file, `teams/platform.md`, contains a reference to the continuation file:

```
- [[teams/platform.member_of]]
```

The continuation file, `teams/platform.member_of.md`, contains the relationship entries:

```markdown
# Platform team
More member_of lines for [[teams/platform]].

- member_of <- [[people/sam-patel]] (2024-10-01/..)
- member_of <- [[people/ruth-abara]] (2025-01-06/..)
```

Facts in a continuation file are treated as facts belonging to the original entity. A continuation file does not represent a separate entity.

Relationships from other files continue to reference the original entity key, `[[teams/platform]]`, rather than the continuation file.

## Other cases

### Two entities that are the same

If two files represent the same entity, merge them:

1. Choose which file and key to retain.
2. Transfer all facts to the retained file and update the corresponding entries at the other end of each relationship to reference the retained key.
3. Record the other entity's names as alternative names in the retained file.
4. Replace the contents of the other file with its name and a reference to the retained entity. Remove its entry from the index.

```markdown
# Sammy Patel
- same_as = [[people/sam-patel]]
```

The original file remains as a redirect, preserving access through its existing key.

### Two entities that may be the same

When it is uncertain whether two files represent the same entity, retain both and connect them using a relationship defined in the store's README. Include the reason for the possible match as a remark:

```
- maybe_same_as <-> [[people/alice-chen]] (both lead the billing work)
```

Merge the entities once their shared identity has been confirmed.

### Files outside the store

A graphmd link references an entity within the store. To reference an external file, use a property containing the file's path relative to the store's root directory:

```
- source: ../docs/billing-runbook.md
- source: ../docs/billing-runbook.md#how-to-restart-it
```

The second example references a specific section within the external file. The section identifier follows `#` and is the heading as GitHub writes it: lowercase, with punctuation other than `-` and `_` removed and each space replaced by a hyphen. Unlike keys, consecutive hyphens are not collapsed, so `## Step 2 — Restart the service` becomes `#step-2--restart-the-service`. A line or a range is cited as GitHub does: `#L27` or `#L27-L35`.

A store that represents a graph over existing documents can use a `source:` property on each entity to reference its corresponding document. The graph provides structured information and relationships, while the original document remains the full record.

### Other languages and scripts

All vocabulary in a store can be written in any language or script, including entity names, types, relationship names, properties, details, and headings. Only the structural punctuation is fixed:

```markdown
# 田中太郎
エンジニア。

- 別名 = タロウ
- 役割: エンジニア
- 所属 -> [[チーム/決済]] (2024-10-01/..)
```

In right-to-left text, such as Arabic or Hebrew, an editor may display an arrow differently. Relationship direction is determined by the underlying character sequence, not its visual presentation. The `->` operator always represents an outgoing relationship from the entity described in the current file.

### Checking a store

A store can be validated directly by inspecting its files. In a valid store:

- Every link resolves to an existing file.
- Every relationship entry has a corresponding entry at the other end of the relationship.
- Every entity type and relationship name is defined in the README.
- Every entity has exactly one index entry.
- All dates are valid calendar dates, and no date range begins after it ends.
- Every fact marked with `!` is also struck out.

The optional checker, `tools/graphmd.py`, provides four commands:

- `tools/graphmd.py check <store>` reports violations of these rules.
- `tools/graphmd.py fix <store>` adds missing corresponding relationship entries and index entries.
- `tools/graphmd.py stats <store>` reports the number of entities, properties and relationships.
- `tools/graphmd.py show <store> <key>` lists an entity's relationships in both directions.

The checker is not required to maintain a valid store. All validation rules can be checked manually or implemented independently. The complete set of rules is defined in [SPEC.md](../SPEC.md).

## Examples

Three small examples, each shortened from a store in the [examples](../examples/) folder. That folder has complete stores to read through: a team's memory, a personal memory, and a generated store of 89 entities.

### A team change

`people/sam-patel.md`:

```markdown
# Sam Patel
Senior engineer.

- aka = Sammy
- ~~member_of -> [[teams/payments]]~~ (2022-02-01/2024-09-30)
- member_of -> [[teams/platform]] (2024-10-01/..)
- works_with <-> [[people/alice-chen]] (2023-06-01/.., shared the ledger work)
```

`teams/payments.md`:

```markdown
# Payments team
Billing, invoicing and the ledger.

- chat: #team-payments
- ~~member_of <- [[people/sam-patel]]~~ (2022-02-01/2024-09-30)
```

Sam Patel, also called Sammy, was on the Payments team until 30 September 2024, and has been on the Platform team since 1 October 2024. Sam and Alice Chen have worked with each other since June 2023. The Payments team's file has the same struck-out line, so the team's past members can be read there, without a search.

### A family event

`events/christmas-2026-in-porto.md`:

```markdown
# Christmas 2026 in Porto
The family Christmas at Marco's flat.

- dates: 2026-12-23/2026-12-27
- hosts <- [[people/marco]]
- attends <- [[people/inês-silva]] (2026-12-24/)
```

`people/marco.md`:

```markdown
# Marco
The person this store belongs to.

- hosts -> [[events/christmas-2026-in-porto]]
- met -> [[people/ines]] (2026-11-03, at the running club)
```

Christmas runs from 23 to 27 December, and Marco hosts it. Inês Silva arrives on the 24th and has not said when she will leave. Marco met Ines at the running club on 3 November 2026. That stays true, so it is never struck out.

### A correction and a source

`projects/eta-v2.md`:

```markdown
# ETA v2
The second version of the delivery time estimates.

- ~~status: planned~~ (2025-01/2025-02)
- status: active (2025-03/..)
- ~~owned_by -> [[teams/payments]]~~ (2025-01/.. ! entered for the wrong team)
- owned_by -> [[teams/platform]]
- source: ../docs/eta-v2-design.md#rollout-plan
```

ETA v2 was planned in January and February 2025, and has been active since March. It was recorded as owned by the Payments team by mistake; the Platform team owns it. The two team files hold the matching lines. The rollout plan is in one section of a design document outside the store.
