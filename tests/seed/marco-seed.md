# Marco's memory

What Marco's personal assistant knows about Marco's family, friends, health and plans. Marco is the user.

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

- `people/`: someone in Marco's life, including Marco. Properties: `born`, `role`, `diet`, `allergies`.
- `places/`: a city, town or neighbourhood.
- `orgs/`: a company, shop, school, clinic or hospital.
- `events/`: a trip, visit or meal. Properties: `start`, `end`.

## Relationships

- `parent_of` `people/` -> `people/`: is a parent of.
- `sibling_of` `people/` -> `people/`: is a brother or sister of.
- `partner_of` `people/` -> `people/`: is married to, or lives with as a couple.
- `friend_of` `people/` -> `people/`: is a friend of.
- `lives_in` `people/` -> `places/`: lives there.
- `works_at` `people/` -> `orgs/`: works there. Put the job in the brackets, like `(role: nurse)`.
- `patient_of` `people/` -> `people/`: is a patient of this doctor. Say which kind in the brackets, like `(as: GP)`.
- `goes_to` `people/` -> `orgs/`: goes there regularly, such as a school.
- `located_in` `orgs/` `events/` -> `places/`: is in that place.
- `attends` `people/` -> `events/`: takes part in the event.
- `hosted_by` `events/` -> `people/`: the person who hosts it.

## Details

Optional. One line per key used in brackets, with what it means:

- `role:` the job someone does there.
- `as:` what kind of doctor someone is to the patient.
- `told:` when, and from whom, the store learned the fact.

## Index

One line per entity, under a heading for its type, like `- [[people/ada-park]] Ada Park = Ada: designer.`
