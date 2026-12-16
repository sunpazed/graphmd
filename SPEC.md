# graphmd

Version 0.7, draft. This file is the whole specification. It needs no other file, program or tool.

graphmd is a way to write a graph (entities, and named relationships between them) as a folder of plain text files. It is meant as long-term memory for AI agents, and as notes that people can read and edit.

graphmd is to a graph database what Markdown is to a PDF. A PDF fixes exactly how a document looks, but needs software to make and to read. Markdown is a few conventions for plain text that people read as it is, and that programs can turn into other formats. In the same way, a graph database answers complex queries quickly, but needs software and keeps its data in a form people cannot read. graphmd is a few conventions for text files that people and agents read as they are, and that a program can load into a database if it is ever needed.

## Example

Two files from a store about a company. `people/sam-patel.md`:

```markdown
# Sam Patel
Senior engineer.

- aka = Sammy
- role: senior engineer
- member_of -> [[teams/platform]] (2024-10-01/..)
- ~~member_of -> [[teams/payments]]~~ (2022-02-01/2024-09-30)
- reports_to -> [[people/tomás-herrera]] (2024-10-01/..)
```

`teams/payments.md`:

```markdown
# Payments team
Billing, invoicing and the ledger.

- aka = Pay team
- chat: #team-payments
- member_of <- [[people/alice-chen]] (2023-06-01/..)
- ~~member_of <- [[people/sam-patel]]~~ (2022-02-01/2024-09-30)
- owned_by <- [[services/billing-api]]
```

Sam Patel, also called Sammy, has been a member of the Platform team since 1 October 2024. Sam was a member of the Payments team from 1 February 2022 to 30 September 2024. That line is struck out because it is no longer true. The same fact is written in both files: with `->` in Sam's file, and with `<-` in the team's file.

## Principles

1. **Readable first.** A person who has never seen this specification can read any file and understand most of it. When readability conflicts with another goal, readability wins.
2. **Plain text only.** A store is a folder of UTF-8 text files. Anything a program builds from the files, such as a database or a search index, can be deleted and rebuilt from them.
3. **One entity, one file.** A file's path is the identity of the entity it describes, and a link is that path.
4. **One fact, one line.** A line is the unit of reading and of editing.
5. **Both ends.** Every relationship is written in both files it connects, so one file shows all of an entity's relationships.
6. **Nothing is deleted.** A fact that stops being true is struck out and kept, with the dates it was true if they are known.
7. **The store explains itself.** Its `README.md` holds the rules, the types, the relationship names and the index.
8. **Small reads.** Each file stays small enough to read at once, however large the store grows.
9. **Symbols for structure, words for content.** The format itself uses only ASCII punctuation. Every word in a store belongs to the store, in any language and script.
10. **Lenient reading, careful writing.** A line that does not match a pattern is kept as text, not treated as an error. Writers follow the rules exactly.

## Concepts

| Term         | Meaning                                                                                                          |
| ------------ | ---------------------------------------------------------------------------------------------------------------- |
| Store        | A folder that holds one graph.                                                                                   |
| Entity       | Anything the store records: a person, a team, a place, an event. One file each.                                  |
| Type         | A kind of entity. Each type has one folder.                                                                      |
| Key          | An entity's folder and file name, without `.md`: `people/sam-patel`. It identifies the entity and never changes. |
| Name         | The entity's `# ` line. An entity can also have alternative names.                                               |
| Fact         | One line in an entity's file that starts with `- `, above the first `## ` heading.                               |
| Property     | A fact that gives a value: `- role: senior engineer`.                                                            |
| Relationship | A named fact that links two entities, usually in one direction: `- member_of -> [[teams/platform]]`.             |
| Details      | Brackets at the end of a fact: when it was true, and anything else about it.                                     |
| Note         | Text that is kept but is not part of the graph.                                                                  |
| Index        | A list of every entity, used to find entities by name.                                                           |

## A store

```
company-memory/
  README.md          rules, types, relationship names and the index
  people/
    sam-patel.md     one file per entity
  teams/
    payments.md
```

Each folder holds one type of entity. Each entity's file is `<folder>/<name>.md`. Folders do not nest. A file whose name starts with `_`, such as `people/_index.md`, holds part of the index, not an entity (see [Growing](#growing)). No key starts with `_`.

## An entity's file

1. Line 1 is `# ` and the entity's name.
2. Line 2 is a one-line summary that rarely needs to change.
3. Facts follow, one per line. Blank lines between them are allowed.
4. Everything below the first `## ` heading is free text, under any heading the writer chooses. It is not read as facts.

The order of facts carries no meaning. Writers often list current facts before ended ones, but readers should not rely on it.

## Facts

| Line                                     | Kind                                                                                        |
| ---------------------------------------- | ------------------------------------------------------------------------------------------- |
| `- role: senior engineer`                | Property. The key is one word with no spaces, then `: `, then the value.                    |
| `- aka = Sammy`                          | An alternative name for this entity. One per line.                                          |
| `- same_as = [[people/sam-patel]]`       | This entity is the same as the linked entity, which holds its facts (see Merge, below).     |
| `- member_of -> [[teams/platform]]`      | Relationship from this entity to the linked entity: Sam is a member of Platform.            |
| `- member_of <- [[people/sam-patel]]`    | Relationship from the linked entity to this entity: Sam is a member of this team.           |
| `- works_with <-> [[people/alice-chen]]` | Relationship that reads the same both ways: Sam works with Alice, and Alice works with Sam. |
| `- [[teams/platform.member_of]]`         | More facts about this entity are in that file (see [Growing](#growing)).                    |
| Any other `- ` line                      | A note.                                                                                     |

- A relationship name is one word with no spaces.
- `->` always means the entity whose file this is comes first in the sentence. `<-` means the linked entity comes first. `<->` means the relationship reads the same both ways, so neither comes first.
- In `- aka = Sammy` and `- same_as = [[people/sam-patel]]`, the ` = ` marks the line, and the word before it is optional. It can be in any language, or left out: `- = Sammy`. A word helps people and agents who have not read this specification.
- If the value of a property would be another entity in the store, use a relationship instead, so that both ends show it.
- A link points to an entity in the store. To refer to a file outside the store, give its path, relative to the store's folder, as a property: `- source: ../docs/slow-calls.md`. See [A store that maps other files](#a-store-that-maps-other-files).

## Details

A fact can end with details in brackets, separated by `, `:

```
- member_of -> [[teams/platform]] (2024-10-01/..)
- ~~member_of -> [[teams/payments]]~~ (2022-02-01/2024-09-30)
- ~~works_on -> [[projects/eta-v2]]~~ (2025-03/2025-11, role: reviewer)
- met -> [[people/ruth-abara]] (2026-11-03)
- knows -> [[people/alice-chen]] (2015/.., met at university)
- ~~managed_by -> [[people/yuki-sato]]~~ (2023-01-01/.. ! entered for the wrong customer)
```

| Detail                  | Meaning                                                                                                                                                                                                                                            |
| ----------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `2022-02-01/2024-09-30` | True from the first day to the last day, both included.                                                                                                                                                                                            |
| `2024-10-01/..`         | True from that day on. It has not ended, and no end is planned.                                                                                                                                                                                    |
| `2022-02-01/`           | True from that day until a day that is not known. On a struck-out fact, it ended on that day. On a fact that is not struck out, it will end on that day: a guest who arrives on the 24th and has not said when they will leave is `(2026-12-24/)`. |
| `/2024-09-30`           | True until that day, from a day that is not known.                                                                                                                                                                                                 |
| `2026-11-03`            | Happened on that day, such as a meeting. It stays true as a record, so it is not struck out when the day has passed.                                                                                                                               |
| `! <reason>`            | The fact was never true. It comes last, after a space or `, `, or alone in the brackets. Everything after `!` is the reason, commas included.                                                                                                      |
| `<key>: <value>`        | Any other detail, in the store's own words.                                                                                                                                                                                                        |
| Other words             | A remark about the fact, such as `met at university`. Only after a relationship's link.                                                                                                                                                            |

Dates are optional. Add them when you want to say when a fact was true. Dates and ranges follow ISO 8601: `YYYY-MM-DD`, and two dates joined by `/`. `..` marks a range with no end, and an empty side marks a day that is not known. When the day or month is not known, use `YYYY-MM` or `YYYY`. A fact with no dates that is not struck out is true now, and the store does not say since when.

**Where a fact came from.** A store may record when, and from whom, it learned a fact. Doing so is optional. Use a detail with a key in the store's own language, declare the key in the README, and use it the same way on every fact that has it: `- lives_in -> [[places/porto]] (2025-03/.., told: Marco 2026-11-02)`. Like any other detail, it is written on both lines of a relationship.

After a relationship's link, everything in brackets is details. Several bracket groups count as one, and the strike-out may cover the brackets. On any other line, brackets hold details only if everything inside them is a date, a range, `!` or `<key>: <value>`. Otherwise they are part of the line's text, as in `- title: Engineer (Payments)`.

## History

A fact is never deleted. When it stops being true, it is struck out and its end date is added:

```
- ~~member_of -> [[teams/payments]]~~ (2022-02-01/2024-09-30)
```

A property that changes is handled the same way. The old value is struck out, and the new value is added:

```
- ~~status: open~~ (2026-07-01/2026-07-22)
- status: fixed (2026-07-23/..)
```

- A fact that is not struck out is true now, or will be true from its start date. If its range ends with `/`, it ends on a day the store does not know yet: `(2026-12-24/)`.
- A struck-out fact is no longer true. If the day it ended is not known, its range ends with `/`: `(2022-02-01/)`.
- A fact with one date records something that happened on that day. It is not struck out when the day has passed.
- A struck-out fact marked `!` was never true. It keeps the dates it was recorded with, even an open end.
- Correcting the spelling of a fact is not a change in what is true. Fix it in place.

## Both ends

Every relationship is written twice:

- in the file of the entity it starts from, with `->` and a link to the other entity
- in the file of the other entity, with `<-` and a link back

The two lines have the same name, the same details and the same strike-out. Only the arrow and the link differ:

```
people/sam-patel.md   - ~~member_of -> [[teams/payments]]~~ (2022-02-01/2024-09-30)
teams/payments.md     - ~~member_of <- [[people/sam-patel]]~~ (2022-02-01/2024-09-30)
```

So the answer to "who is a member of Payments?" is in the Payments file. Nobody needs to search the store for it.

A relationship that reads the same both ways, such as `works_with`, has no direction. It is written with `<->` in both files:

```
people/sam-patel.md    - works_with <-> [[people/alice-chen]] (2024-10-01/..)
people/alice-chen.md   - works_with <-> [[people/sam-patel]] (2024-10-01/..)
```

These two lines are the whole relationship. There is no reverse relationship to add. Its README line also uses `<->`: ``- `works_with` `people/` <-> `people/`: works with.``

## The README

A store's `README.md` is its entry point. It holds, in the store's own language and under headings the store chooses:

1. `# ` and the store's name, and a sentence on what it holds.
2. The rules for reading and changing the store, copied from the [template](#starting-a-store) and translated if needed.
3. One line per type: ``- `people/`: a person. Properties: `role`, `email`.`` A property can list the words it takes, so that every writer uses the same ones: ``Properties: `role`, `level` (junior, senior, lead).``
4. One line per relationship name, with the types it joins and its meaning: ``- `member_of` `people/` -> `teams/`: is a member of the team. From the team: has member.`` When a side can be more than one type, list them with spaces: `` `services/` `datastores/` ``. A relationship that reads the same both ways has `<->` between the types.
5. Optionally, one line per key used in details, with what it means: ``- `told:` when, and from whom, the store learned the fact.``
6. The index: one line per entity, grouped under a heading for each type: `- [[people/sam-patel]] Sam Patel = Sammy = S. Patel: senior engineer.` After the link comes the name, then each alternative name after its own ` = `, and after `: ` the summary. A name should not contain `: `, so that the summary is easy to find. When the index is split, this part holds one line per type instead (see [Growing](#growing)).

A reader or a program recognises these lines by their shape, not by their headings. A type line starts with a folder in backticks, a detail key line with a key and `:` in backticks, a relationship line with a name in backticks, and an index line with a link.

## Choosing what to record

The format does not decide what becomes an entity, what becomes a line and what stays as free text. These rules of thumb keep a store small, and its facts easy to find.

1. **Make something an entity if you will look it up by name, or link to it from more than one place:** a person, a team, a customer, a project, a card. Otherwise make it a line on the entity it belongs to. An action item is usually one line on its owner's file, linked to what it is about: `- to_do -> [[projects/eta-v2]] (due: 2026-12-11, review the rollout plan)`. Make it an entity of its own only if it needs its own history, or links to several entities.
2. **Write facts as lines, and keep free text short.** If a sentence says who did what, what is true or when, write it as a fact. Free text is for context nobody is likely to ask about. A fact left in free text cannot be found by following links.
3. **Give an entity its own dates as a property:** `- dates: 2026-12-23/2026-12-27` for an event, `- born: 2020` for a person. Dates on a relationship say when the relationship was true, not the dates of the entity itself. A link to an event needs no dates of its own: `- attended -> [[events/christmas-2026-in-porto]]`.
4. **Name an entity that has no natural name with a short description of what it is:** "Christmas 2026 in Porto", "Move billing to the new ledger". Its key comes from that name like any other. Name what is known. If the cause of a problem is not confirmed, name the problem, "Logins fail after the update", not the suspected cause, "Cache bug breaks logins". Put the cause in a fact, which can be dated, and struck out if it proves wrong.
5. **Name people as fully as the source does.** If only a first name is known, use it: `people/marco`. Put titles and short forms in alternative names: `- aka = Dr Inês Silva`. When a fuller name turns up later, change the `# ` line and keep the key. The person a store belongs to is an entity like any other, and the README can say who it is.
6. **When two names may be the same entity, keep both and say so.** Link them with a relationship the README declares, such as `- maybe_same_as <-> [[people/alice-chen]]` in `people/ally.md`, with the reason as a remark. Merge them once it is confirmed.
7. **Link an entity to the larger entity it is part of:** `- located_in -> [[places/lisbon]]`. A question about the larger entity then takes a second step. To answer "who lives in Lisbon?", read Lisbon's file and follow its `<-` lines to the places inside it.

## A store that maps other files

A store can be a map over files kept elsewhere, such as the documents in a repository. Each entity names the file it was taken from: `- source: ../findings/login-failures.md`. That file stays the full record. Where the two disagree, the file is right.

1. **Copy a value only if readers will look for it, compare it or filter by it.** Read the text and comments around it first. Copy its unit, qualifier and dates with it, as details: `- users: 4000 (unit: monthly active)`, `- status: fixed (2026-07-23/.., scope: first release only)`. If a value cannot be copied with its meaning, leave it in the file.
2. **Reword a copied comment so that it reads as a short detail.** Details are separated by `, `, so a detail's value cannot contain one.
3. **Several files about one entity make one entity,** with a `source:` line for each file.
4. **Point to the section that holds the detail** when one part of a long file answers questions the store does not: `- source: ../findings/login-failures.md#how-to-detect-it`. After `#` comes the section's heading in lower case, with `-` between the words, as Markdown viewers such as GitHub write it. A reader opens the file and reads only that section.
5. **Keep the store in step with the files.** When a file changes, change its entity in the same edit. A program that compares the store's values with the files can find the ones that differ.

## Working with basic tools

An agent needs only four actions:

- read a file
- read some lines of a file
- change, add or remove one line
- create a file

No search and no commands are needed. Search makes some steps faster.

**Reading**

| To                                            | Do this                                                                                                                                                                                                                                                              |
| --------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Find an entity by name                        | Read the index and look for the name or an alternative name. The link gives the key. If you know the type, you can make the key from the name (see [Languages and scripts](#languages-and-scripts)) and open the file directly. If it does not exist, use the index. |
| Learn about an entity                         | Read its file.                                                                                                                                                                                                                                                       |
| See what an entity links to                   | Read its `->` and `<->` lines.                                                                                                                                                                                                                                       |
| See what links to an entity                   | Read its `<-` and `<->` lines.                                                                                                                                                                                                                                       |
| Follow a path of several steps                | Read one file per step.                                                                                                                                                                                                                                              |
| Find out what was true on a date              | Read the lines whose dates include that date, struck out or not. Skip lines marked `!`.                                                                                                                                                                              |
| Find every entity with a given property value | Read the type's index, then every file of that type. This is the one question that gets slower as the store grows.                                                                                                                                                   |

**Changing**

| To                                   | Do this                                                                                                                                                                                                                                                                       |
| ------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Add an entity                        | Choose its key, create its file with a name line and a summary, and add its index line.                                                                                                                                                                                       |
| Add a relationship                   | Add the `->` line to the file it starts from, and the `<-` line to the other file. If it reads the same both ways, add a `<->` line to both files.                                                                                                                            |
| Record that a fact ended             | Strike it out and add the end date, in both files if it is a relationship. Then add the new fact, if there is one.                                                                                                                                                            |
| Correct a fact that was never true   | Strike it out and add `! <reason>`, in both files if it is a relationship. Then add the right fact.                                                                                                                                                                           |
| Change a property                    | Strike out the old line with its end date and add the new line.                                                                                                                                                                                                               |
| Rename an entity                     | Change its `# ` line and add the old name as an alternative name. The key does not change.                                                                                                                                                                                    |
| Merge two entities that are the same | Choose the one to keep. Move every fact to it, and change the other end of each relationship to link to it. Add the other entity's names as alternative names. Reduce the other file to its name line and `- same_as = [[<key of the one kept>]]`, and remove its index line. |
| Remove an entity                     | Do not. Only an entity created by mistake, which nothing links to, may be deleted along with its index line.                                                                                                                                                                  |

Make both ends of a relationship change before doing anything else. If a change is interrupted, the two lines will differ, and the rules below will show where.

**Helpers.** Everything above can be done by hand with the four actions. People and agents may also write their own helpers, in any language, to check the rules, add missing lines, build indexes or search. Helpers read and write the same files. The files stay the record, and anything a helper builds from them can be deleted and rebuilt.

## Rules a valid store follows

A store must follow these rules. Each one can be checked by reading the files.

1. Every entity's file, and every continuation file, starts with a `# ` line.
2. Every link points to a file that exists. A link inside backticks is an example, not a link.
3. Every relationship line has its matching line in the other file: same name, same details, same strike-out, and the opposite arrow, or `<->` in both.
4. The README declares every type folder and relationship name the store uses, and each relationship joins the types its declaration gives.
5. Every entity has exactly one index line, except an entity merged into another. Every index line links to a file that exists.
6. Dates are valid, and no start date is after its end date.
7. Every fact marked `!` is struck out. A struck-out fact has an open end (`/..`) only if it is marked `!`.
8. No two keys differ only in case or in Unicode form (see below).

A store should also follow these:

- A fact whose end date has passed is struck out (this depends on today's date). A fact with one date is not, because it records something that happened.
- No two entities share an alternative name.
- A relationship is written with `<->` if, and only if, the README declares it with `<->`.
- Each file is short enough to read at once: about 80 lines for an entity, and about 200 lines for an index.

## Growing

**An entity with many links of one kind.** Move them to a continuation file named `<key>.<relationship>.md`, such as `teams/platform.member_of.md`. Put `- [[teams/platform.member_of]]` in the entity's own file. The continuation file starts with the entity's `# ` line, then a line that says what the file holds, in the store's language: `More member_of lines for [[teams/platform]].` The facts follow, and count as lines of the entity. Links from other files still point to the entity's key, `[[teams/platform]]`. A key never contains a `.`, so a continuation file is never mistaken for an entity.

**A long index.** When the README's index passes about 150 lines, move each type's lines to `<folder>/_index.md`. The README then keeps one line per type: ``- `people/_index.md` ``. Index files start with `_`, which no key does, so an entity named "Index" never clashes with one. They are also listed first in their folder.

When a type's index passes about 200 lines, split it into parts by key order: `people/_index-1.md`, `people/_index-2.md`, and so on. `people/_index.md` then lists each part with the first key it holds; a part holds every key from its own first key up to the next part's. It also lists every alternative name of that type, with its link, so an entity can be found by an alternative name without opening the parts:

```
- `people/_index-1.md` alice-chen
- `people/_index-2.md` hannah-brooks

- Ally = [[people/alice-chen]]
- Sammy = [[people/sam-patel]]
```

A new entity goes in the part whose keys it falls between. When a part passes about 200 lines, split it in two and add a line for the new part. No index file holds counts or totals, because nobody would keep them up to date.

## Languages and scripts

Names, alternative names, summaries, property names and values, relationship names, folder names, headings and notes can be in any language and script. Only the punctuation of the format is fixed.

**Keys.** Make a key from the entity's name:

- Write it in lower case, if the script has case.
- Replace spaces, `_`, `.` and the characters that some systems do not allow in file names (`/ \ : * ? " < > |`) with `-`, and write several `-` in a row as one.
- Leave out other punctuation, such as `,` `'` `(` `)` and `!`.
- Keep letters and digits as they are, including accents and letters of other scripts.

| Name          | Key                      |
| ------------- | ------------------------ |
| Sam Patel     | `people/sam-patel`       |
| Tomás Herrera | `people/tomás-herrera`   |
| acme.com      | `organisations/acme-com` |
| Ελένη Παππά   | `people/ελένη-παππά`     |
| 田中太郎      | `人物/田中太郎`          |

If the key is already taken, add a word that tells the two entities apart: `people/sam-patel-london`.

Save file names and links in Unicode composed form (NFC), so that `á` is always one character. Some systems ignore case or Unicode form in file names. Lower-case keys in one form ensure that two different keys never name the same file.

**Words in the format.** The words `aka` and `same_as` in the examples are optional and can be replaced by words in the store's language, such as `- 別名 = タロウ`.

**Relationship names.** A name is one word with no spaces, in any script, or a symbol: `member_of`, `所属`, `μέλος_του`, `∈`. Its meaning is given by its line in the README, which may give the meaning in more than one language. A word in the store's main language is easier to read than a symbol.

**Right-to-left scripts.** In Arabic or Hebrew text, an editor may show `->` pointing the other way. The meaning is fixed by the characters as stored: `->` means the entity whose file this is comes first in the sentence.

**Dates** use the Gregorian `YYYY-MM-DD` form, which reads the same in every language.

## Starting a store

Create a folder and copy the block below into `README.md`. Replace the parts in `<>`, and the example type and relationship lines, with your own. Translate the rules if the store uses another language. Everything else is added as facts arrive.

```markdown
# <Name of this store>

<What this store holds and who uses it, in one or two sentences.>

## How to read this store

- Each entity has one file. The folder is its type. The path without `.md` is its key: `people/ada-park.md` has the key `people/ada-park`.
- `[[people/ada-park]]` is a link to that file.
- To find an entity, make its key from its name and type (rule 5 below) and open the file. Use the index only when that file does not exist, or when you only have an alternative name for the entity.
- Each line that starts with `- `, above a file's first `## ` heading, is one fact:
  - `- role: designer` is a property. A property such as `- source: ../docs/plan.md` names a file outside the store; the path starts from this store's folder.
  - `- aka = Ada` is an alternative name for the entity. The word before `=` is optional: `- = Ada`.
  - `- member_of -> [[teams/design]]` is a relationship from this entity to another entity.
  - `- member_of <- [[people/ada-park]]` is a relationship from another entity to this entity. In `teams/design.md` it means "Ada Park is a member of the design team".
  - `- works_with <-> [[people/inês-silva]]` is a relationship that reads the same both ways.
  - `- [[teams/design.member_of]]` means more of this entity's facts are in that file. Read them as part of this file.
- Every relationship is written in both files: with `->` in one and `<-` in the other, or with `<->` in both.
- Brackets at the end of a fact give details: when it was true, and anything else about it, like `(2023-06-01/.., role: lead)`. Dates are optional. `(2023-06-01/2024-09-30)` means true from the first day to the last, both included. `(2023-06-01/..)` means true from that day on, with no end planned. An empty side means a day that is not known: `(2023-06-01/)` means it ends, or ended, on a day that is not known. A single date, like `(2026-11-03)`, means it happened on that day.
- A fact that is not struck out is true now, or from its start date if that is in the future. A struck-out fact, `~~like this~~`, is no longer true. If its brackets hold `!`, it was never true, and the text after `!` says why.
- Text below a file's first `## ` heading is free text.

## How to change this store

1. Write one fact per line. Never delete a fact.
2. To add a relationship, add the `->` line to the file of the entity it starts from, and the matching `<-` line to the other file. The two lines are the same except for the arrow and the link. If the relationship reads the same both ways, add a `<->` line to both files.
3. When a fact stops being true, strike it out and add its last day, like `(2023-06-01/2024-09-30)`, in both files. Then add the new fact.
4. If a fact was never true, strike it out and add `! <reason>` at the end of its brackets, in both files: `(2024-01-01/.. ! recorded by mistake)`, or `(! recorded by mistake)` if it has no dates.
5. To add an entity, create its file with a `# Name` line and a one-line summary, and add a line for it to the index. Its file name is its name in lower case, with `-` in place of spaces, `_`, dots and the characters `/ \ : * ? " < > |`, and without other punctuation. Keep accents and letters of other scripts: Ada Park is `people/ada-park.md` and Inês Silva is `people/inês-silva.md`.
6. Before using a new type or relationship name, add it below. Dates are YYYY-MM-DD. When the day or month is not known, write YYYY-MM or YYYY.

## Types

- `people/`: a person. Properties: `role`.
- `teams/`: a team.

## Relationships

- `member_of` `people/` -> `teams/`: is a member of the team. From the team: has member.
- `works_with` `people/` <-> `people/`: works with.

## Details

Optional. One line per key used in brackets, with what it means:

- `role:` the job someone does there.
- `told:` when, and from whom, the store learned the fact.

## Index

One line per entity, under a heading for its type, like `- [[people/ada-park]] Ada Park = Ada = A. Park: designer.` Each alternative name follows its own ` = `.
```
