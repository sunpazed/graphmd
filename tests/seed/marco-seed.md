# Marco's memory

What Marco's personal assistant knows about Marco's family, friends, health and plans. Marco is the user.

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
