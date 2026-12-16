# graphmd: Syntax

[Main](introducing-graphmd.md) · Syntax · [Spec](../SPEC.md) · [Goals](goals.md) · [Approach](approach.md) · [Results](results.md) · [Prior art](prior-art.md) · [License](../LICENSE)

This page explains graphmd's syntax for people, with worked examples. It describes version 0.7. [SPEC.md](../SPEC.md) is the complete and exact definition: where the two differ, SPEC.md is right.

- [Overview](#overview)
  - [Philosophy](#philosophy)
  - [A store](#a-store)
- [Things](#things)
  - [Files and keys](#files-and-keys)
  - [Name, summary and free text](#name-summary-and-free-text)
- [Facts](#facts)
  - [Properties](#properties)
  - [Other names](#other-names)
  - [Relationships](#relationships)
  - [Both ends](#both-ends)
  - [Notes](#notes)
- [Details](#details)
  - [Dates](#dates)
  - [Other details](#other-details)
  - [Brackets that are part of the text](#brackets-that-are-part-of-the-text)
- [History](#history)
  - [When a fact ends](#when-a-fact-ends)
  - [A value that changes](#a-value-that-changes)
  - [Something that happened on one day](#something-that-happened-on-one-day)
  - [A fact that was never true](#a-fact-that-was-never-true)
- [The README](#the-readme)
  - [Types, relationships and details](#types-relationships-and-details)
  - [The index](#the-index)
- [Growing](#growing)
  - [A long index](#a-long-index)
  - [A thing with many links](#a-thing-with-many-links)
- [Other cases](#other-cases)
  - [Two things that are the same](#two-things-that-are-the-same)
  - [Two things that may be the same](#two-things-that-may-be-the-same)
  - [Files outside the store](#files-outside-the-store)
  - [Other languages and scripts](#other-languages-and-scripts)
  - [Checking a store](#checking-a-store)
- [Examples](#examples)
  - [A team's memory](#a-teams-memory)
  - [A personal memory](#a-personal-memory)

## Overview

### Philosophy

graphmd is meant to be as easy to read as possible. A file should read as a list of notes about one thing, and a person who has never heard of graphmd should understand most of it.

The syntax is a few marks of punctuation, each chosen to look like what it means:

| You write               | It means                           |
| ----------------------- | ---------------------------------- |
| `# Sam Patel`           | This file is about Sam Patel       |
| `- `                    | One fact                           |
| `role: senior engineer` | A property and its value           |
| `= Sammy`               | Another name                       |
| `[[teams/platform]]`    | A link to another thing            |
| `->` `<-` `<->`         | Which way a relationship reads     |
| `(2024-10-01/..)`       | When the fact is true              |
| `~~struck out~~`        | No longer true                     |
| `!`                     | Never true, followed by the reason |

graphmd has no words of its own. Words such as `aka`, `member_of` and `role` are chosen by each store, in any language.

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

- `README.md` explains the store. It holds the rules, the types of thing, the names of relationships, and an index of every thing.
- Each folder holds one type of thing. Folders do not go inside other folders.
- Each thing has one file.

## Things

### Files and keys

A thing's file is named after the thing. Its folder and file name, without `.md`, is its **key**: `people/sam-patel`. The key never changes, even if the name does.

To link to a thing, put its key in double square brackets: `[[people/sam-patel]]`. Because the link is the file's path, following it never needs a search.

To make a key from a name:

- Write it in lower case.
- Replace spaces, `_`, `.` and the characters some systems do not allow in file names (`/ \ : * ? " < > |`) with `-`. Write several `-` in a row as one.
- Leave out other punctuation, such as commas, apostrophes and brackets.
- Keep letters and digits as they are, with their accents, in any script.

| Name            | Key                      |
| --------------- | ------------------------ |
| Sam Patel       | `people/sam-patel`       |
| Tomás Herrera   | `people/tomás-herrera`   |
| Dan's team (EU) | `teams/dans-team-eu`     |
| acme.com        | `organisations/acme-com` |
| 田中太郎        | `人物/田中太郎`          |

If two things would get the same key, add a word that tells them apart: `people/sam-patel-london`.

### Name, summary and free text

`people/sam-patel.md`:

```markdown
# Sam Patel
Senior engineer.

- role: senior engineer
- member_of -> [[teams/platform]] (2024-10-01/..)

## Notes

Sam prefers questions in the team's chat channel.
```

- Line 1, after `# `, is the thing's name.
- Line 2 is a one-line summary. The index repeats it, so keep it short and choose something that rarely changes.
- Each line that starts with `- ` is a fact. Blank lines between facts are fine, and their order means nothing.
- Everything below the first `## ` heading is free text. People and agents read it, but it is not part of the graph: a link there is not a relationship. Anything someone is likely to ask about belongs in a fact instead.

## Facts

Every fact is one line that starts with `- `. Because each fact has its own line, you add, end or correct a fact by changing one line.

### Properties

```
- role: senior engineer
- born: 1990
- chat: #team-platform
```

A property is a word, then `: `, then a value. The word has no spaces, so join words with `_`: `customer_since: 2021`.

If the value would be another thing in the store, write a relationship instead, so that both things show it. Write `- member_of -> [[teams/platform]]`, not `- team: Platform`.

### Other names

```
- aka = Sammy
- aka = S. Patel
```

` = ` marks another name for the thing, one per line. The word before it is optional and can be in any language: `- = Sammy` and `- 別名 = サム` mean the same. The word helps readers who have not met graphmd before.

Other names are how someone finds a thing by a nickname, a former name, a title or an identifier from another system.

### Relationships

A relationship has a name and links two things:

```
- member_of -> [[teams/platform]]
```

Read it as a sentence. In Sam's file, this line says "Sam Patel is a member of the Platform team".

The arrow shows which thing comes first in that sentence:

| Arrow | In the file of | Line                                     | Reads as                                      |
| ----- | -------------- | ---------------------------------------- | --------------------------------------------- |
| `->`  | Sam Patel      | `- member_of -> [[teams/platform]]`      | Sam Patel is a member of the Platform team    |
| `<-`  | Platform team  | `- member_of <- [[people/sam-patel]]`    | Sam Patel is a member of the Platform team    |
| `<->` | Sam Patel      | `- works_with <-> [[people/alice-chen]]` | Sam Patel and Alice Chen work with each other |

- `->` means the thing whose file you are reading comes first.
- `<-` means the linked thing comes first.
- `<->` means the relationship reads the same both ways, so neither comes first.

A relationship name is one word with no spaces. The store chooses its relationship names and lists each one in its README, with what it means.

### Both ends

Every relationship is written in both of the files it links.

`people/sam-patel.md`:

```
- member_of -> [[teams/platform]] (2024-10-01/..)
```

`teams/platform.md`:

```
- member_of <- [[people/sam-patel]] (2024-10-01/..)
```

The two lines are the same apart from the arrow and the link: the same name, the same details and the same strike-out. So the Platform team's file lists all of its members, and nobody has to search the store to find them.

A relationship that reads the same both ways has `<->` in both files:

```
people/sam-patel.md     - works_with <-> [[people/alice-chen]]
people/alice-chen.md    - works_with <-> [[people/sam-patel]]
```

Those two lines are the whole relationship. There is no reverse relationship to add.

### Notes

A `- ` line that matches none of these patterns is a note. It is kept as text, not treated as a mistake:

```
- Prefers meetings in the morning.
```

## Details

Brackets at the end of a fact add details about it, separated by `, `:

```
- member_of -> [[teams/platform]] (2024-10-01/.., role: lead)
```

This says Sam has been a member of the Platform team since 1 October 2024, as its lead.

### Dates

Dates are optional. A fact with no dates is true now, and the store does not say since when. Dates are written `YYYY-MM-DD`. When the day or the month is not known, write `YYYY-MM` or `YYYY`.

| You write                 | It means                                                           |
| ------------------------- | ------------------------------------------------------------------ |
| `(2022-02-01/2024-09-30)` | True from 1 February 2022 to 30 September 2024, both days included |
| `(2024-10-01/..)`         | True from 1 October 2024, with no end planned                      |
| `(2026-12-24/)`           | True from 24 December 2026, until a day the store does not know    |
| `(/2024-09-30)`           | True until 30 September 2024, from a day the store does not know   |
| `(2026-11-03)`            | Happened on 3 November 2026                                        |
| `(2025-03/2025-11)`       | True from March to November 2025                                   |
| `(2015/..)`               | True since 2015                                                    |

A fact that starts in the future is not true yet. In Alice's file, `- member_of -> [[teams/platform]] (2027-01-04/..)`, read in December 2026, is a plan: Alice joins the Platform team in January.

### Other details

Any other detail is a word, `: ` and a value. The store chooses the word and lists it in its README:

```
- works_on -> [[projects/eta-v2]] (2025-03/.., role: reviewer)
- lives_in -> [[places/porto]] (2025-03/.., told: Marco 2026-11-02)
```

A detail such as `told:` records when, and from whom, the store learned the fact. It is optional.

After a link, plain words in the brackets are a remark about the fact:

```
- knows -> [[people/alice-chen]] (2015/.., met at university)
```

Details are separated by `, `, so a detail's value cannot contain one. Reword it instead.

### Brackets that are part of the text

On a line that is not a relationship, brackets hold details only if everything in them is a date, a word with a value, or `!`. Otherwise they are part of the line:

```
- title: Engineer (Payments)
```

Sam's title is "Engineer (Payments)".

## History

Nothing is deleted. A file keeps what used to be true, so the store can say what was true on any date.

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

1. Strike out the old fact with `~~`, and give its last day.
2. Add the new fact.
3. Do the same at the other ends. In `teams/payments.md`, strike out `- member_of <- [[people/sam-patel]]` and give the same last day. In `teams/platform.md`, add `- member_of <- [[people/sam-patel]] (2024-10-01/..)`.

That is four line changes in three files. If the day the fact ended is not known, end the range with `/`: `(2022-02-01/)`.

### A value that changes

A property is handled the same way:

```
- ~~role: engineer~~ (2022-02-01/2024-09-30)
- role: senior engineer (2024-10-01/..)
```

### Something that happened on one day

```
- met -> [[people/ruth-abara]] (2026-11-03)
```

A single date means it happened on that day. It stays true as a record of what happened, so it is not struck out when the day has passed.

An event that lasts several days gets its own dates, in its own file:

```markdown
# Christmas 2026 in Porto
Marco's family Christmas at his flat in Porto.

- dates: 2026-12-23/2026-12-27
- attended <- [[people/marco]]
```

The link to it needs no dates of its own: `- attended -> [[events/christmas-2026-in-porto]]`.

### A fact that was never true

If a fact was recorded by mistake, do not delete it. Strike it out and add `!` and the reason at the end of its brackets, in both files:

```
- ~~managed_by -> [[people/yuki-sato]]~~ (2023-01-01/.. ! entered for the wrong customer)
- ~~born: 2021~~ (! wrong year, it was 2020)
```

Everything after `!` is the reason, commas included. Then add the right fact, if there is one.

A spelling mistake is different: it is not a change in what is true, so fix it in place.

## The README

A store's `README.md` is the first file anyone reads. It holds, in the store's own language:

1. The store's name, and a sentence on what it holds.
2. The rules for reading and changing the store. These are copied from the template at the end of [SPEC.md](../SPEC.md), and can be translated.
3. A line for each type of thing.
4. A line for each relationship name.
5. Optionally, a line for each word used in details.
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

These types, names and meanings are examples. Each store chooses its own, in its own language; only the shape of each line is fixed.

- A type line gives the folder and what a thing of that type is. It can list the words a property takes, so that every writer uses the same ones.
- A relationship line gives the name, the types it joins and its meaning. `<->` between the types marks one that reads the same both ways.
- A detail line gives the word and what it means.

Readers and programs recognise these lines by their shape, not by their headings, so the headings can be in any language.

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

Each line has the link, the name, each other name after its own ` = `, and after `: ` the summary. A name should not contain `: `, so that the summary is easy to find.

To find a thing, make its key from its name and open the file. Use the index when that file does not exist, or when you only know another name for the thing.

## Growing

Files stay small enough to read at once: about 80 lines for a thing, and about 200 lines for an index.

### A long index

When the README's index passes about 150 lines, each type's lines move to a file in the type's folder, `people/_index.md`. The README then keeps one line per type:

```
- `people/_index.md`
- `teams/_index.md`
```

When a type's index passes about 200 lines, it is split into parts by key, and `people/_index.md` lists the parts:

```
- `people/_index-1.md` alice-chen
- `people/_index-2.md` hannah-brooks

- Ally = [[people/alice-chen]]
- Sammy = [[people/sam-patel]]
```

Part 1 holds every key from `alice-chen` up to the start of part 2. The list of other names below finds a thing by another name without opening the parts. Index files start with `_`, which no key does, so they never clash with a thing, and they are listed first in their folder.

### A thing with many links

When one kind of link makes a file long, move those lines to a continuation file named after the key and the relationship. `teams/platform.md` then has the line:

```
- [[teams/platform.member_of]]
```

and `teams/platform.member_of.md` holds the lines:

```markdown
# Platform team
More member_of lines for [[teams/platform]].

- member_of <- [[people/sam-patel]] (2024-10-01/..)
- member_of <- [[people/ruth-abara]] (2025-01-06/..)
```

The lines count as facts about the Platform team. Links from other files still point to `[[teams/platform]]`.

## Other cases

### Two things that are the same

If a store has two files for one thing, merge them:

1. Choose the one to keep.
2. Move every fact to it, and change the other end of each relationship to link to it.
3. Add the other thing's names as other names.
4. Reduce the other file to its name line and a pointer, and remove its index line:

```markdown
# Sammy Patel
- same_as = [[people/sam-patel]]
```

### Two things that may be the same

If you are not sure, keep both and link them with a relationship the README declares, with the reason as a remark:

```
- maybe_same_as <-> [[people/alice-chen]] (both lead the billing work)
```

Merge them once it is confirmed.

### Files outside the store

A link points to a thing in the store. To refer to a file outside it, give the file's path, from the store's folder, as a property:

```
- source: ../docs/billing-runbook.md
- source: ../docs/billing-runbook.md#how-to-restart-it
```

The second line points to one section of the file: `#`, then the section's heading in lower case with `-` between the words. A store that maps files kept elsewhere uses a `source:` line on each thing, and the file stays the full record.

### Other languages and scripts

Every word in a store can be in any language: names, types, relationship names, properties and headings. Only the punctuation stays the same:

```markdown
# 田中太郎
エンジニア。

- 別名 = タロウ
- 役割: エンジニア
- 所属 -> [[チーム/決済]] (2024-10-01/..)
```

In Arabic or Hebrew text, an editor may show `->` pointing the other way. The meaning comes from the characters as stored: `->` still means the thing whose file this is comes first.

### Checking a store

A store can be checked by reading its files. In a valid store:

- every link points to a file that exists
- every relationship line has its matching line in the other file
- every type and relationship name is listed in the README
- every thing has one index line
- dates are real dates, and none starts after it ends
- every fact marked `!` is struck out

`tools/graphmd.py check <store>` reports anything that breaks these rules, and `tools/graphmd.py fix <store>` adds missing second lines and index lines. Nothing needs the program: the same checks can be done by hand. [SPEC.md](../SPEC.md) lists every rule.

## Examples

Two small stores, with every file in full. Between them they use every part of the syntax above. Both pass `tools/graphmd.py check` with no errors or warnings. In each README, one line stands in for the rules that a real store copies from the template at the end of [SPEC.md](../SPEC.md).

### A team's memory

What an engineering team knows about its people, teams and projects.

```
company-memory/
  README.md
  people/
    _index.md
    alice-chen.md
    sam-patel.md
    sammy.md
    tomás-herrera.md
  projects/
    _index.md
    eta-v2.md
  teams/
    _index.md
    payments.md
    platform.md
    platform.member_of.md
```

`README.md`:

```markdown
# Company memory

What the engineering team knows about its people, teams and projects. The team's agents keep it, and anyone on the team can read it.

## How to read and change this store

<The rules from the template at the end of SPEC.md, copied here.>

## Types

- `people/`: a person. Properties: `role`, `level` (junior, senior, lead), `title`.
- `teams/`: a team. Properties: `chat`.
- `projects/`: a piece of work with an end. Properties: `status` (planned, active, done), `source`.

## Relationships

- `member_of` `people/` -> `teams/`: is a member of the team. From the team: has member.
- `reports_to` `people/` -> `people/`: reports to. From the manager: manages.
- `works_on` `people/` -> `projects/`: works on the project. From the project: has contributor.
- `owned_by` `projects/` -> `teams/`: is owned by the team. From the team: owns.
- `works_with` `people/` <-> `people/`: works with.

## Details

- `role:` the job someone does there.

## Index

- `people/_index.md`
- `projects/_index.md`
- `teams/_index.md`
```

`people/_index.md`:

```markdown
# People

- [[people/alice-chen]] Alice Chen = Ally: engineer on the Payments team.
- [[people/sam-patel]] Sam Patel = Sammy = S. Patel: senior engineer.
- [[people/tomás-herrera]] Tomás Herrera = Tom: head of the Platform team.
```

`people/sam-patel.md`:

```markdown
# Sam Patel
Senior engineer.

- aka = Sammy
- aka = S. Patel
- ~~role: engineer~~ (2022-02-01/2024-09-30)
- role: senior engineer (2024-10-01/..)
- level: senior
- title: Engineer (Platform)
- member_of -> [[teams/platform]] (2024-10-01/..)
- ~~member_of -> [[teams/payments]]~~ (2022-02-01/2024-09-30)
- reports_to -> [[people/tomás-herrera]] (2024-10-01/..)
- ~~reports_to -> [[people/alice-chen]]~~ (2024-10-01/.. ! entered for the wrong person)
- works_on -> [[projects/eta-v2]] (2025-03/.., role: reviewer)
- works_with <-> [[people/alice-chen]] (2023-06-01/.., shared the ledger work)
- Prefers questions in the team's chat channel.

## Notes

Sam moved to Platform to work on the services other teams share.
```

`people/alice-chen.md`:

```markdown
# Alice Chen
Engineer on the Payments team.

- aka = Ally
- role: engineer
- level: senior
- member_of -> [[teams/payments]] (2023-06-01/2027-01-03)
- member_of -> [[teams/platform]] (2027-01-04/..)
- works_with <-> [[people/sam-patel]] (2023-06-01/.., shared the ledger work)
- ~~reports_to <- [[people/sam-patel]]~~ (2024-10-01/.. ! entered for the wrong person)
```

`people/tomás-herrera.md`:

```markdown
# Tomás Herrera
Head of the Platform team.

- aka = Tom
- role: head of team
- level: lead
- member_of -> [[teams/platform]] (2019/..)
- ~~member_of -> [[teams/payments]]~~ (/2018-12-31)
- reports_to <- [[people/sam-patel]] (2024-10-01/..)
```

`people/sammy.md`:

```markdown
# Sammy
- same_as = [[people/sam-patel]]
```

`teams/_index.md`:

```markdown
# Teams

- [[teams/payments]] Payments team = Pay team: billing, invoicing and the ledger.
- [[teams/platform]] Platform team: shared services that other teams build on.
```

`teams/payments.md`:

```markdown
# Payments team
Billing, invoicing and the ledger.

- aka = Pay team
- chat: #team-payments
- member_of <- [[people/alice-chen]] (2023-06-01/2027-01-03)
- ~~member_of <- [[people/sam-patel]]~~ (2022-02-01/2024-09-30)
- ~~member_of <- [[people/tomás-herrera]]~~ (/2018-12-31)
```

`teams/platform.md`:

```markdown
# Platform team
Shared services that other teams build on.

- chat: #team-platform
- owned_by <- [[projects/eta-v2]]
- [[teams/platform.member_of]]
```

`teams/platform.member_of.md`:

```markdown
# Platform team
More member_of lines for [[teams/platform]].

- member_of <- [[people/tomás-herrera]] (2019/..)
- member_of <- [[people/sam-patel]] (2024-10-01/..)
- member_of <- [[people/alice-chen]] (2027-01-04/..)
```

`projects/_index.md`:

```markdown
# Projects

- [[projects/eta-v2]] ETA v2: the second version of the delivery time estimates.
```

`projects/eta-v2.md`:

```markdown
# ETA v2
The second version of the delivery time estimates.

- ~~status: planned~~ (2025-01/2025-02)
- status: active (2025-03/..)
- source: ../docs/eta-v2-design.md
- source: ../docs/eta-v2-design.md#rollout-plan
- owned_by -> [[teams/platform]]
- works_on <- [[people/sam-patel]] (2025-03/.., role: reviewer)
```

What it shows:

- **Facts that changed.** Sam's role and team changed on 1 October 2024. The old lines are struck out with their last day, in Sam's file and in the Payments team's file.
- **A plan.** Alice moves from Payments to Platform in January 2027. Her Payments membership has an end date that has not come yet, and her Platform membership starts in the future. After 3 January 2027 the checker will warn that the Payments line has ended but is not struck out, which is the next change the store needs.
- **Dates that are partly known.** Tomás joined Platform in 2019, so only the year is given. He left Payments on 31 December 2018, after joining on a day the store does not know: `(/2018-12-31)`. The project's status changed between months: `(2025-01/2025-02)`.
- **A mistake kept as a record.** "Sam reports to Alice" was entered by mistake. It is struck out and marked `!`, with the reason, in both files.
- **A relationship that reads the same both ways.** Sam and Alice work with each other: `<->` in both files, with the same remark.
- **Details.** Sam is a reviewer on ETA v2: `role: reviewer`, a word the README lists under Details.
- **Brackets that are part of the text.** Sam's title is "Engineer (Platform)".
- **A note and free text.** "Prefers questions in the team's chat channel." is a note. The paragraph under `## Notes` is free text.
- **Growing.** Each type's index is in its own `_index.md` file, and the Platform team's members are in a continuation file. A store this small would not need either; they are here to show the form.
- **A merged thing.** `people/sammy.md` was a second file for Sam. It now points to `people/sam-patel` and has no index line, and Sam's file lists "Sammy" as another name.
- **Files outside the store.** ETA v2 names its design document, and the section of it that holds the rollout plan.

### A personal memory

What an assistant knows about one person's family, friends and plans.

```
marco-memory/
  README.md
  events/
    christmas-2026-in-porto.md
  people/
    bia.md
    ines.md
    inês-silva.md
    joana-silva.md
    marco.md
  places/
    alfama.md
    lisbon.md
    porto.md
```

`README.md`:

```markdown
# Marco's memory

What Marco's assistant knows about his family, his friends and their plans. Marco reads it too.

## How to read and change this store

<The rules from the template at the end of SPEC.md, copied here.>

## Types

- `people/`: a person. Properties: `born`, `job`.
- `places/`: a city, a district or a home.
- `events/`: something that happens on given days. Properties: `dates`.

## Relationships

- `lives_in` `people/` -> `places/`: lives in. From the place: has resident.
- `located_in` `places/` -> `places/`: is inside. From the larger place: contains.
- `married_to` `people/` <-> `people/`: is married to.
- `met` `people/` -> `people/`: met, on the day given. From the other person: was met by.
- `hosts` `people/` -> `events/`: hosts the event. From the event: is hosted by.
- `attends` `people/` -> `events/`: goes to the event. From the event: has guest.
- `maybe_same_as` `people/` <-> `people/`: may be the same person, not yet confirmed.

## Details

- `told:` when, and from whom, the assistant learned the fact.

## Index

### people

- [[people/bia]] Bia = Beatriz: Marco and Joana's daughter.
- [[people/ines]] Ines: a friend from Marco's running club.
- [[people/inês-silva]] Inês Silva: Joana's sister.
- [[people/joana-silva]] Joana Silva = Jo: Marco's wife.
- [[people/marco]] Marco: the person this store belongs to.

### places

- [[places/alfama]] Alfama: a district of Lisbon.
- [[places/lisbon]] Lisbon: the capital of Portugal.
- [[places/porto]] Porto: a city in the north of Portugal.

### events

- [[events/christmas-2026-in-porto]] Christmas 2026 in Porto: the family Christmas at Marco's flat.
```

`people/marco.md`:

```markdown
# Marco
The person this store belongs to.

- job: architect
- ~~lives_in -> [[places/alfama]]~~ (2019/2025-02, told: Marco 2026-11-02)
- lives_in -> [[places/porto]] (2025-03/.., told: Marco 2026-11-02)
- married_to <-> [[people/joana-silva]] (2018-06-09/..)
- met -> [[people/ines]] (2026-11-03, at the running club)
- hosts -> [[events/christmas-2026-in-porto]]

## Notes

Marco wants a reminder a week before each family birthday.
```

`people/joana-silva.md`:

```markdown
# Joana Silva
Marco's wife.

- aka = Jo
- job: nurse
- married_to <-> [[people/marco]] (2018-06-09/..)
- lives_in -> [[places/porto]] (2025-03/..)
- attends -> [[events/christmas-2026-in-porto]]
```

`people/bia.md`:

```markdown
# Bia
Marco and Joana's daughter.

- = Beatriz
- ~~born: 2021~~ (! wrong year, it was 2020)
- born: 2020
- lives_in -> [[places/porto]] (2025-03/..)
- attends -> [[events/christmas-2026-in-porto]]
```

`people/inês-silva.md`:

```markdown
# Inês Silva
Joana's sister.

- lives_in -> [[places/porto]]
- attends -> [[events/christmas-2026-in-porto]] (2026-12-24/)
- maybe_same_as <-> [[people/ines]] (both are called Ines and live in Porto)
```

`people/ines.md`:

```markdown
# Ines
A friend from Marco's running club.

- met <- [[people/marco]] (2026-11-03, at the running club)
- maybe_same_as <-> [[people/inês-silva]] (both are called Ines and live in Porto)
```

`places/alfama.md`:

```markdown
# Alfama
A district of Lisbon.

- located_in -> [[places/lisbon]]
- ~~lives_in <- [[people/marco]]~~ (2019/2025-02, told: Marco 2026-11-02)
```

`places/lisbon.md`:

```markdown
# Lisbon
The capital of Portugal.

- located_in <- [[places/alfama]]
```

`places/porto.md`:

```markdown
# Porto
A city in the north of Portugal.

- lives_in <- [[people/marco]] (2025-03/.., told: Marco 2026-11-02)
- lives_in <- [[people/joana-silva]] (2025-03/..)
- lives_in <- [[people/bia]] (2025-03/..)
- lives_in <- [[people/inês-silva]]
```

`events/christmas-2026-in-porto.md`:

```markdown
# Christmas 2026 in Porto
The family Christmas at Marco's flat.

- dates: 2026-12-23/2026-12-27
- hosts <- [[people/marco]]
- attends <- [[people/joana-silva]]
- attends <- [[people/bia]]
- attends <- [[people/inês-silva]] (2026-12-24/)
```

What it shows:

- **The owner is a thing like any other.** Marco is known only by his first name, so his key is `people/marco`.
- **Another name without a word.** Bia's file has `- = Beatriz`.
- **A corrected value.** Bia's birth year was recorded as 2021 by mistake. It is struck out and marked `!`, and the right year is added.
- **Something that happened on one day.** Marco met Ines at the running club on 3 November 2026. The fact is not struck out once the day has passed.
- **An event with its own dates.** Christmas runs from 23 to 27 December, written on the event. Guests link to it without dates, except Inês, who arrives on the 24th and has not said when she will leave: `(2026-12-24/)`.
- **Where a fact came from.** Marco's moves carry `told: Marco 2026-11-02`, a word the README lists under Details.
- **Places inside places.** Marco lived in Alfama, which is in Lisbon. To answer "who has lived in Lisbon?", read Lisbon's file, follow its `<-` line to Alfama, and read Alfama's residents.
- **Two people who may be the same.** Ines from the running club and Inês Silva are linked with `maybe_same_as` and the reason, until someone confirms it.
- **The index in the README,** grouped by type, as in any small store, and keys that keep their accents: `people/inês-silva`.
