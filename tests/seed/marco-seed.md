# Marco's memory

What Marco's personal assistant knows about Marco's family, friends, health and plans. Marco is the user.

## How to read this store

- Each thing has one file. The folder is its type and the file name is its id: `people/ada-park.md`.
- `[[people/ada-park]]` is a link to that file. Add `.md` to get the file name.
- In a thing's file, each line that starts with `- ` is one fact about that thing.
  - `- role: designer` is a property. `aka` lists other names.
  - `- member_of -> [[teams/design]]` is a relationship from this thing to another thing.
  - `- member_of <- [[people/ada-park]]` is a relationship from another thing to this thing. In `teams/design.md` it means "Ada Park is a member of the Design team".
- Every relationship is written in both files, with `->` in one and `<-` in the other. So a thing's file lists all its relationships, in both directions.
- Brackets at the end of a line give details: `(from 2023-06-01, until 2024-09-30)` are the first and last days the fact was true.
- A fact that is no longer true is struck out, like `- ~~member_of -> [[teams/research]]~~ (from 2021-03-01, until 2023-05-31)`. Facts are never deleted. A fact that is not struck out is true now.
- Text under `## Notes` is free text.

## How to change this store

1. Write one fact per line.
2. To add a relationship, add the `->` line to the file of the thing it starts from, and the matching `<-` line to the other thing's file. Both lines have the same name, brackets and strike-out; only the arrow and the link differ.
3. When a fact stops being true, strike it out and add `until` with the last day it was true, in both files. Then add the new fact.
4. If a fact was never true, strike it out and add `wrong: <reason>` in the brackets.
5. To add a thing, create its file with a `# Name` line and a one-line summary, then add a line for it to the index below.
6. Before using a new type or relationship name, add it to the lists below. Dates are YYYY-MM-DD.

## Types

- `people/` person: someone in Marco's life, including Marco. Properties: born, role, diet, allergies.
- `places/` place: a city, town or neighbourhood.
- `orgs/` organisation: a company, shop, school, clinic or hospital.
- `events/` event: a trip, visit or meal. Properties: start, end.

## Relationships

- `parent_of` person -> person: is a parent of
- `sibling_of` person -> person: is a brother or sister of
- `partner_of` person -> person: is married to or lives with as a couple
- `friend_of` person -> person: is a friend of
- `lives_in` person -> place: lives there
- `works_at` person -> organisation: works there; put the job in the brackets, like `(role: nurse)`
- `patient_of` person -> person: is a patient of this doctor; say which kind in the brackets, like `(as: GP)`
- `goes_to` person -> organisation: goes there regularly, such as a school
- `located_in` organisation or event -> place: is in that place
- `attends` person -> event: takes part in the event
- `hosted_by` event -> person: the person who hosts it

## Index

One line per thing, under a heading for its folder, like `- [[people/ada-park]] Ada Park (aka Ada) — Designer.`
