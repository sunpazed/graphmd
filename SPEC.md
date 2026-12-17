# graphmd

Version 0.8, draft. This is the complete specification; no other file, program or tool is required.

graphmd represents a graph of entities and named relationships as a directory of plain text files. It serves as long-term memory for AI agents while remaining readable and editable by people.

## Example

Two files from a company store. `people/sam-patel.md`:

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

Sam Patel, also called Sammy, has belonged to Platform since 1 October 2024. Sam's Payments membership ran from 1 February 2022 through 30 September 2024. It is struck out because it ended. Both files record that membership, with `->` in Sam's file and `<-` in Payments' file.

## Principles

1. **Readability first.** Readers unfamiliar with graphmd should understand most of any file. Readability takes precedence over other goals.
2. **Plain text is the record.** A store contains UTF-8 text files. Derived databases and search indexes must be disposable and rebuildable from them.
3. **One entity, one file.** The file's path identifies the entity and provides its link.
4. **One fact, one line.** Read and edit facts as individual lines.
5. **Both ends.** Record each relationship at both endpoints so an entity's file exposes its relationships in either direction.
6. **Preserve history.** Retain ended facts with strikethrough and their dates, when known.
7. **Self-contained stores.** Each `README.md` contains the rules, vocabulary and index.
8. **Small reads.** Keep files small enough to read in one pass as the store grows.
9. **Symbols for structure; words for content.** Structural punctuation is ASCII. The store defines its vocabulary in any language or script.
10. **Lenient reading, careful writing.** Preserve unrecognised lines as text, not parsing errors. Writers follow the specified patterns exactly.

## Concepts

| Term         | Meaning                                                                  |
| ------------ | ------------------------------------------------------------------------ |
| Store        | A folder containing one graph.                                           |
| Entity       | A recorded person, team, place, event or other thing, with its own file. |
| Type         | A kind of entity, represented by one folder.                             |
| Key          | Permanent path without `.md`, such as `people/sam-patel`.                |
| Name         | The text after `# ` on an entity's first line.                           |
| Fact         | A recognised `- ` line before the first `## ` heading.                   |
| Property     | A fact assigning a value, such as `- role: senior engineer`.             |
| Relationship | A named connection between entities.                                     |
| Details      | Trailing parentheses describing a fact's dates or other context.         |
| Note         | Preserved text that is not part of the graph.                            |
| Index        | Entries used to find entities by name or alternative name.               |

## A store

```text
company-memory/
  README.md          rules, vocabulary and index
  people/
    sam-patel.md     one file per entity
  teams/
    payments.md
```

Each type has one folder. Folders do not nest. Entity files use `<folder>/<name>.md`. The path without `.md` is the entity's key and never changes, even after a rename.

Filenames beginning with `_` are reserved for indexes, such as `people/_index.md`. Entity keys do not begin with `_` or contain `.`. See [Growing](#growing) for index and continuation files, and [Languages and scripts](#languages-and-scripts) for key generation.

## An entity's file

1. Line 1: `# ` followed by the entity's name.
2. Line 2: a short, one-line summary that rarely changes.
3. Facts: one per line; blank lines are allowed.
4. From the first `## ` heading onwards: free text under headings chosen by the writer. Do not interpret it as graph facts.

Fact order has no meaning. Readers must not assume current facts precede historical facts.

## Facts

Recognise these forms before the first `## ` heading:

| Line                                     | Meaning                                                    |
| ---------------------------------------- | ---------------------------------------------------------- |
| `- role: senior engineer`                | Property: name, `: `, value.                               |
| `- aka = Sammy`                          | Alternative name, one per line.                            |
| `- same_as = [[people/sam-patel]]`       | Redirect to the entity that holds these facts.             |
| `- member_of -> [[teams/platform]]`      | Relationship from this entity to the linked entity.        |
| `- member_of <- [[people/sam-patel]]`    | Relationship from the linked entity to this entity.        |
| `- works_with <-> [[people/alice-chen]]` | Symmetric relationship, with the same meaning both ways.   |
| `- [[teams/platform.member_of]]`         | Continuation file containing more facts about this entity. |
| Any other `- ` line                      | Note, not a graph fact.                                    |

Property and relationship names contain no spaces. For `->`, the current entity comes first in the relationship's sentence; for `<-`, the linked entity comes first. With `<->`, neither comes first.

The ` = ` operator, not `aka` or `same_as`, identifies alternative-name and redirect lines. Its preceding word is optional and may use any language: `- = Sammy`. A descriptive word helps unfamiliar readers. A text value gives an alternative name; a linked value redirects to the entity holding the facts.

Use a relationship instead of a property when the value is another entity in the store, so both endpoints record the connection.

Entity links use `[[<key>]]`. External files use a property with a path relative to the store's root: `- source: ../docs/slow-calls.md`. See [A store that maps other files](#a-store-that-maps-other-files).

## Details

A fact may end with any number of details in parentheses. Separate details with a comma and a space (`, `). Values and remarks cannot contain that sequence unless enclosed in double quotes, as in `quote: "we use it, mostly for alerts"`; otherwise rephrase them. The reason after `!` includes all remaining text, including commas.

```text
- member_of -> [[teams/platform]] (2024-10-01/..)
- ~~works_on -> [[projects/eta-v2]]~~ (2025-03/2025-11, role: reviewer)
- knows -> [[people/alice-chen]] (2015/.., met at university)
```

### Dates

Dates are optional. An unstruck fact without dates is true now; its start date is unspecified.

Dates and intervals follow ISO 8601 notation: Gregorian `YYYY-MM-DD` dates and `/`-separated boundaries. Use `YYYY-MM` when the day is unknown, or `YYYY` when both month and day are unknown.

| Detail                  | Meaning                                               |
| ----------------------- | ----------------------------------------------------- |
| `2022-02-01/2024-09-30` | True from the first date through the last, inclusive. |
| `2024-10-01/..`         | True from that date; not ended and no end planned.    |
| `2022-02-01/`           | Known start; unknown end date.                        |
| `/2024-09-30`           | Unknown start; true through the end date, inclusive.  |
| `2026-11-03`            | An occurrence on that date, retained as history.      |

Do not conflate `..` with an empty boundary. With `start/`, an unstruck fact will end on an unknown date; a struck-out fact already ended on an unknown date. For example, `(2026-12-24/)` can describe a guest whose arrival is known but whose departure is not.

A future start date means the fact is not yet true. A single-date fact remains a record of what happened; do not strike it out merely because that date has passed.

### Named details, remarks and corrections

- `<name>: <value>` gives a named detail in the store's vocabulary.
- Free-text remarks, such as `met at university`, are allowed only in details after a relationship's link.
- `! <reason>` marks a fact that was never true. It comes last: alone in the parentheses, after a space, or after `, `. Everything after `!` is the reason. The fact must also be struck out.

**Provenance is optional.** To record when and from whom a fact was learned, choose a detail name, declare it in the README and use it consistently:

```text
- lives_in -> [[places/porto]] (2025-03/.., told: Marco 2026-11-02)
```

Copy this detail to both relationship entries, like all other details.

### Parentheses as text

After a relationship's link, all parenthesised content is details. Multiple groups count as one, and strikethrough may include the parentheses.

On non-relationship lines, interpret trailing parentheses as details only when all their content consists of dates, ranges, named details or `! <reason>`. Otherwise, retain the parentheses as text: in `- title: Engineer (Payments)`, the value is `Engineer (Payments)`.

## History

Never delete a fact. When it ends, strike it out and record the last date it was true:

```text
- ~~member_of -> [[teams/payments]]~~ (2022-02-01/2024-09-30)
```

For a changed property, end the old value and add the new one:

```text
- ~~status: open~~ (2026-07-01/2026-07-22)
- status: fixed (2026-07-23/..)
```

Strikethrough marks an ended fact. If its end date is unknown, leave the boundary empty: `(2022-02-01/)`. Single-date occurrences remain historical records without strikethrough.

If a fact was never true, strike it out and append `! <reason>` to its details. Keep the originally recorded dates, including an open end:

```text
- ~~managed_by -> [[people/yuki-sato]]~~ (2023-01-01/.. ! entered for the wrong customer)
```

Add the correct fact when known. Apply relationship changes at both ends.

Fix spelling errors in place when they do not change what the fact means.

## Both ends

Record every directed relationship twice: `->` at its source and `<-` at its target, each linking to the other entity.

The pair must have the same relationship name, details and strikethrough status. Only the arrow and link differ:

```text
people/sam-patel.md   - ~~member_of -> [[teams/payments]]~~ (2022-02-01/2024-09-30)
teams/payments.md     - ~~member_of <- [[people/sam-patel]]~~ (2022-02-01/2024-09-30)
```

The Payments file therefore exposes its members without a store-wide search.

Symmetric relationships use `<->` at both ends:

```text
people/sam-patel.md    - works_with <-> [[people/alice-chen]] (2024-10-01/..)
people/alice-chen.md   - works_with <-> [[people/sam-patel]] (2024-10-01/..)
```

These two lines represent one relationship. Do not add a separate reverse relationship. Its README declaration also uses `<->`:

```text
- `works_with` `people/` <-> `people/`: works with.
```

## The README

`README.md` is the store's entry point. Use the store's language and chosen headings. Include:

1. A `# ` name line and a brief description of the store.
2. Reading and editing rules copied from the [template](#starting-a-store), translated if needed.
3. One definition per type: ``- `people/`: a person. Properties: `role`, `email`.`` Properties may list allowed values for consistency: ``Properties: `role`, `level` (junior, senior, lead).``
4. One definition per relationship name, giving endpoint types and meaning: ``- `member_of` `people/` -> `teams/`: is a member of the team. From the team: has member.`` List multiple allowed types on either side, each folder in its own backticks and separated by spaces: `` `services/` `datastores/` ``, not `` `services/ datastores/` ``. Use `<->` for symmetric relationships.
5. Optional definitions for detail names: ``- `told:` when, and from whom, the store learned the fact.``
6. An index grouped by type, with one line per entity:

```text
- [[people/sam-patel]] Sam Patel = Sammy = S. Patel: senior engineer.
```

An index entry contains the link, name, each alternative name after its own ` = `, then `: ` and the summary. Names should not contain `: ` or ` = `; when a source's name does, replace them and keep the original in a property. A split index leaves one reference per type in the README; see [Growing](#growing).

Recognise definitions by syntax, not headings: type definitions begin with a backticked folder; relationship definitions with a backticked name; detail definitions with a backticked name ending in `:`; index entries with a link. Headings and vocabulary may be translated.

## Choosing what to record

These guidelines govern modelling choices, not syntax:

1. **Create an entity when it needs lookup by name or links from multiple places.** Otherwise, record it on the entity it belongs to. An action item usually belongs on its owner's file: `- to_do -> [[projects/eta-v2]] (due: 2026-12-11, review the rollout plan)`. Give it a separate entity only when it needs its own history or links to several entities.
2. **Keep queryable information in facts.** Record who did what, what is true and when as fact lines. Keep free text short and limited to context readers are unlikely to query; links cannot expose facts left in prose.
3. **Record an entity's own dates as properties.** Use `- dates: 2026-12-23/2026-12-27` for an event or `- born: 2020` for a person. Relationship dates describe the relationship, not its endpoints. `- attended -> [[events/christmas-2026-in-porto]]` need not repeat the event's dates.
4. **Name unnamed entities descriptively and only from known information.** Examples: "Christmas 2026 in Porto" and "Move billing to the new ledger". An entity without a short natural name, such as an action item, may be named from its context, such as its meeting and line, when its summary line describes it. Derive keys normally. Name an unconfirmed problem "Logins fail after the update", not "Cache bug breaks logins". Record suspected causes as facts that can be dated and marked incorrect.
5. **Use the fullest person name the source provides.** A first name alone is sufficient: `people/marco`. Record titles and short forms as alternatives: `- aka = Dr Inês Silva`. A later fuller name changes the name line, not the key. The store's owner is also an entity; the README may identify them.
6. **Keep uncertain identities separate.** Declare and use a relationship such as `- maybe_same_as <-> [[people/alice-chen]]` in `people/ally.md`, with the reason as a remark. Merge only after confirming they are the same entity.
7. **Link entities to their containing entities.** For example, `- located_in -> [[places/lisbon]]` lets readers follow Lisbon's incoming links to places within it, then continue to their residents when answering "Who lives in Lisbon?".

## A store that maps other files

A store may index external documents. Each entity records its source using a store-relative path: `- source: ../findings/login-failures.md`. The source remains the full record and takes precedence when it disagrees with the store.

1. **Copy values only when readers will look them up, compare them or filter by them.** Read surrounding text and comments first. Preserve units, qualifiers and dates: `- users: 4000 (unit: monthly active)`; `- status: fixed (2026-07-23/.., scope: first release only)`. Leave a value in its source if it cannot be copied without losing meaning.
2. **Condense copied comments into details.** Reword them to avoid `, ` within a detail value.
3. **Use one entity for multiple sources about the same thing,** with a `source:` line for each file.
4. **Link to a relevant section of a long source:** `- source: ../findings/login-failures.md#how-to-detect-it`. The fragment after `#` is the heading as GitHub writes it: lowercase, with punctuation other than `-` and `_` removed and each space replaced by `-`. Cite a line or a range as GitHub does: `#L27` or `#L27-L35`. Unlike keys, consecutive hyphens in a heading fragment are not collapsed: `## Step 2 — Restart the service` becomes `#step-2--restart-the-service`. A repeated heading receives a numeric suffix, `-1`, `-2` and so on. Readers can open that section rather than the whole file.
5. **Keep items separate when a source reuses an identifier.** If a source uses one identifier for two different items, create two entities and record the clash in both. Do not merge them.
6. **Preserve the source's kinds of link.** When a source distinguishes kinds of link, give each kind its own relationship name rather than one generic name.
7. **Update source and store together.** When a document changes, update its entity in the same edit. Helpers may compare the two to detect stale values.

## Working with basic tools

Only four actions are needed: read a file; read a range of lines; add, edit or remove a line; and create a file. Search and command execution are optional.

### Reading

- **Find an entity:** use the index to resolve its name or an alternative name. When its type is known, derive a key and try opening it directly; fall back to the index if absent.
- **Read an entity:** open its file and any referenced continuation files.
- **Follow outgoing relationships:** read `->` and `<->` lines.
- **Follow incoming relationships:** read `<-` and `<->` lines.
- **Follow a path:** read the entity at each step.
- **Query a past date:** use facts whose dates include it, struck out or not; exclude all facts marked `!`.
- **Find every entity with a property value:** read the type's index and every entity file of that type. This scan grows with the type's size.

### Changing

- **Add an entity:** first look up its name in the index, including alternative names, to avoid a duplicate. Then choose its key, create its name and summary lines, and add its index entry. Apply the same lookup before concluding that a referenced entity does not exist.
- **Add a relationship:** write matching `->` and `<-` entries at the endpoints, or `<->` at both for a symmetric relationship.
- **End a fact:** strike it out and add its last true date, or leave the end boundary empty if unknown. Update both endpoints for relationships; add a replacement fact if applicable.
- **Correct a never-true fact:** strike it out, preserve its dates and append `! <reason>`. Update both endpoints for relationships; add the correct fact when known.
- **Change a property:** retain the old line with strikethrough and an end date, then add the new value.
- **Rename an entity:** change its `# ` line and retain the old name as an alternative name. Keep its key unchanged and update its index entry.
- **Delete an entity:** do not, unless it was created by mistake and nothing links to it. In that case, also remove its index entry.

Complete both endpoint edits of a relationship before unrelated work. Interrupted edits can leave mismatches that validation detects.

### Merging entities

When two files represent the same entity:

1. Choose the file and key to retain.
2. Move all facts to it and update each relationship's other endpoint to reference the retained key.
3. Preserve the other entity's names as alternative names.
4. Reduce the other file to its name line and a redirect, and remove its index entry:

```markdown
# Sammy Patel
- same_as = [[people/sam-patel]]
```

### Helpers

All operations can use the four basic actions. Optional helpers in any language may validate stores, add missing entries, build indexes or search. They read and write the same files; derived data remains disposable and rebuildable.

## Rules a valid store follows

**Required:**

1. Every entity and continuation file starts with a `# ` line.
2. Every link targets an existing file. Links inside backticks are examples, not links.
3. Every relationship has a matching entry at its other endpoint: same name, details and strikethrough status; opposite arrow, or `<->` at both ends.
4. The README declares every type folder and relationship name in use. Relationship endpoints match the declared types.
5. Every entity has exactly one index entry, except an entity merged into another. Every index entry targets an existing file.
6. Dates are valid; no start date is after its end date.
7. Every fact marked `!` is struck out. An open-ended range (`/..`) on a struck-out fact is allowed only with `!`.
8. No two keys differ only in case or Unicode normalisation.

**Recommended:**

- Strike out facts whose end dates have passed. This check depends on the current date; single-date occurrences are exempt.
- Prefer alternative names unique to one entity. A shared one, such as a common first name, is allowed; readers resolve it by context.
- Use `<->` if and only if the README declares the relationship with `<->`.
- Keep files readable in one pass: approximately 80 lines per entity and 200 per index.

## Growing

### An entity with many relationships of one kind

When an entity file exceeds approximately 80 lines, move its largest group of one relationship's entries to `<key>.<relationship>.md`, one group at a time, such as `teams/platform.member_of.md`. In the entity file, add:

```text
- [[teams/platform.member_of]]
```

The continuation starts with the entity's name line, then a one-line description in the store's language, followed by the facts:

```markdown
# Platform team
More member_of lines for [[teams/platform]].

- member_of <- [[people/sam-patel]] (2024-10-01/..)
```

A continuation may hold `->`, `<-` and `<->` entries and free text after `## `. Treat all of it as belonging to the original entity, not a new entity. Other entities still link to `[[teams/platform]]`. Entity keys never contain `.`, distinguishing them from continuation paths.

### A long index

When the README's index exceeds approximately 150 lines, move each type's entries to `<folder>/_index.md`. Leave one reference per type in the README:

```text
- `people/_index.md`
- `teams/_index.md`
```

The `_` prefix reserves index filenames, avoids collisions with entities such as "Index", and groups indexes first in folder listings.

When a type's index exceeds approximately 200 lines, split it by key order into `_index-1.md`, `_index-2.md`, and so on. The type's `_index.md` lists each part and its first key, plus every alternative name and its entity link:

```text
- `people/_index-1.md` alice-chen
- `people/_index-2.md` hannah-brooks

- Ally = [[people/alice-chen]]
- Sammy = [[people/sam-patel]]
```

Each part covers its first key up to, but excluding, the next part's first key; the final part covers the remaining keys. Alternative-name entries allow lookup without opening the parts.

Insert new entities into the appropriate key range. Split any part exceeding approximately 200 lines into two and add the new part's reference. Do not store counts or totals in indexes; they would require ongoing maintenance.

## Languages and scripts

Names, alternatives, summaries, folders, properties, relationships, details, headings and notes may use any language or script. Only structural punctuation is fixed.

### Keys

Derive the filename from the entity's name, then prefix its type folder:

1. Convert letters to lowercase where applicable.
2. Replace spaces, `_`, `.`, and `/ \ : * ? " < > |` with `-`. Collapse consecutive hyphens.
3. Remove other punctuation, retaining hyphens.
4. Preserve letters, digits and accents in any script.

| Name          | Key                      |
| ------------- | ------------------------ |
| Sam Patel     | `people/sam-patel`       |
| Tomás Herrera | `people/tomás-herrera`   |
| acme.com      | `organisations/acme-com` |
| Ελένη Παππά   | `people/ελένη-παππά`     |
| 田中太郎      | `人物/田中太郎`          |

If a key is taken, append a distinguishing word: `people/sam-patel-london`.

Store filenames and links in Unicode composed form (NFC), so `á` uses its composed representation. Some filesystems ignore case or Unicode form; use lowercase, normalised keys and enforce key uniqueness accordingly.

### Vocabulary and direction

`aka` and `same_as` are example labels, not reserved words. Translate or omit them: `- 別名 = タロウ`.

Relationship names contain no spaces and may be words or symbols: `member_of`, `所属`, `μέλος_του`, `∈`. Define their meanings in the README, optionally in multiple languages. Prefer words in the store's main language for readability.

In right-to-left text, editors may display arrows differently. Interpret their stored characters, not their visual direction: `->` always places the current entity first in the relationship's sentence. Gregorian date notation remains unchanged across languages.

## Starting a store

Create a folder and copy this template into `README.md`. Replace `<...>` placeholders and the example type and relationship definitions. Translate the rules as needed; add entities and facts as they arrive.

```markdown
# <Store name>

<What the store holds and who uses it, in one or two sentences.>

## How to read this store

- Each entity has one file. Its folder is its type; its path without `.md` is its permanent key. `[[people/ada-park]]` links to `people/ada-park.md`.
- To find an entity, derive its key from its name and type (editing rule 5). Use the index if the file does not exist or only an alternative name is known.
- Recognise these `- ` lines before the first `## ` heading:
  - `- role: designer`: property. `- source: ../docs/plan.md` references an external file relative to this store's folder.
  - `- aka = Ada`: alternative name. The label is optional: `- = Ada`.
  - `- same_as = [[people/ada-park]]`: redirect to the entity holding the facts; its label is also optional.
  - `- member_of -> [[teams/design]]`: relationship from this entity to the linked entity.
  - `- member_of <- [[people/ada-park]]`: relationship from the linked entity to this entity. In `teams/design.md`, Ada belongs to Design.
  - `- works_with <-> [[people/inês-silva]]`: relationship with the same meaning both ways.
  - `- [[teams/design.member_of]]`: continuation file; read its facts as part of this entity.
- Other lines, and everything from the first `## ` heading onwards, are text, not graph facts. Fact order has no meaning.
- Every relationship appears at both endpoints: `->` and `<-`, or `<->` at both. The name, details and strikethrough status match.
- Trailing parentheses contain optional details separated by `, `: `(2023-06-01/.., role: lead)`. Enclose a value containing `, ` in double quotes, or rephrase it; a reason after `!` may include it unquoted. Remarks are allowed only after relationship links. On other lines, parentheses are details only when all entries are dates, ranges, named details or `! <reason>`; otherwise they are text.
- Dates use `YYYY-MM-DD`, `YYYY-MM` or `YYYY`, according to known precision. `start/end` includes both boundaries; `start/..` has no planned end; an empty boundary is unknown. `start/` means it ends, or ended, on an unknown date. A single date records an occurrence, not an interval.
- An unstruck fact is true now, or from a future start date; without dates, its start is unspecified. Strikethrough means it ended. With `! <reason>`, it was never true; all text after `!`, including commas, is the reason. Single-date occurrences remain true as historical records; do not strike them out merely because their date has passed.

## How to change this store

1. Write one fact per line. Never delete a fact. Correct spelling in place only when meaning is unchanged.
2. Add relationships at both endpoints with opposite arrows, or `<->` at both for symmetric relationships. Keep the name, details and strikethrough identical. Complete both edits before unrelated work.
3. When a fact ends, strike it out and record its last true date: `(2023-06-01/2024-09-30)`. Leave the end empty if unknown. For relationships, update both endpoints. Add a replacement fact if applicable.
4. If a fact was never true, strike it out and append `! <reason>` to its parentheses, preserving its dates: `(2024-01-01/.. ! recorded by mistake)` or `(! recorded by mistake)`. Update both endpoints for relationships; add the correct fact when known.
5. Before adding an entity, or concluding that one does not exist, look up its name in the index, including alternative names. To add an entity, create its `# Name` line and one-line summary, then add its index entry. Use a lowercase filename, replacing spaces, `_`, `.`, and `/ \ : * ? " < > |` with `-`; collapse consecutive hyphens and remove other punctuation. Preserve accents and scripts: `people/ada-park.md`, `people/inês-silva.md`. Use NFC filenames and links. Add a distinguishing word if the key is taken. Renaming changes the name, not the key; retain the old name as an alternative and update the index.
6. Declare new types and relationships below before using them. Relationship names and property names contain no spaces. Use a relationship, not a property, when its value is another entity in the store.

## Types

- `people/`: a person. Properties: `role`.
- `teams/`: a team.

## Relationships

- `member_of` `people/` -> `teams/`: is a member of the team. From the team: has member.
- `works_with` `people/` <-> `people/`: works with.

## Details

Optional definitions for named details:

- `role:` the job someone does there.
- `told:` when, and from whom, the store learned the fact.

## Index

One entry per entity, grouped by type. Example: `- [[people/ada-park]] Ada Park = Ada = A. Park: designer.` Each alternative name follows its own ` = `; the summary follows `: `.
```
