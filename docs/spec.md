# graphmd format, version 0.1

This is the format as tested in round 1. Changes made after testing are listed at the end of [results.md](results.md) and folded into this file as new versions.

## A store

A store is a folder:

```
my-store/
  README.md            the seed: rules, types, relationships and the index
  people/
    alice-chen.md      one file per thing
  teams/
    payments.md
  ...
```

- Each subfolder holds one type of thing. The folder name is the type's plural (`people`, `teams`).
- Each thing has one file, `<folder>/<id>.md`. The id is the thing's name in lower case with spaces turned into `-` and accents removed: `Tomás Herrera` → `tomas-herrera`.
- A thing is referred to everywhere by its path without `.md`: `people/tomas-herrera`. This is its **key**.

## README.md

`README.md` has these sections, in this order:

1. `# <Store name>` and one paragraph saying what the store is about.
2. `## How to read this store`: the reading rules (copy them from [../seed/README.md](../seed/README.md)).
3. `## How to change this store`: the writing rules (copy them too).
4. `## Types`: one line per type, `` - `<folder>/` <type name>: <what it is> ``.
5. `## Relationships`: one line per relationship name, `` - `<name>` <from type> -> <to type>: <what it means> ``.
6. `## Index`: one line per thing, grouped under `### <folder>` headings:

   ```
   - [[people/alice-chen]] Alice Chen (aka Ally, @achen) — Staff engineer.
   ```

   The line holds the key, the name, other names in `(aka …)`, and the one-line summary from the thing's file.

When the index grows past about 150 lines, each type's list moves to `<folder>/index.md`, and the README keeps one line per type pointing to it. When a type's index grows past about 200 lines, it is split by first letter into `<folder>/index-a.md`, `<folder>/index-b.md` and so on, and `<folder>/index.md` lists those files.

## A thing's file

```markdown
# Alice Chen
Staff engineer.

- aka: Ally, @achen
- role: staff engineer
- member_of -> [[teams/payments]] (from 2023-06-01)
- ~~member_of -> [[teams/routing]]~~ (from 2021-03-01, until 2023-05-31)
- reports_to -> [[people/deepa-raman]] (from 2023-06-01)

- commanded_by <- [[incidents/inc-2025-033]]
- decided_by <- [[decisions/adr-007]]

## Notes

Prefers written design docs to meetings.
```

- Line 1 is `# <Name>`.
- Line 2 is a one-line summary. It should describe things that rarely change.
- Facts follow as list items. Blank lines between them are allowed.
- Everything after the first `## ` heading is free text. It is not parsed as facts.

## Facts

Every fact is one line that starts with `- `. There are three kinds.

**Property:** `- <key>: <value>`

```
- role: staff engineer
- aka: Ally, @achen
```

`aka` holds other names, separated by commas.

**Relationship:** `- <name> -> [[<key>]]` or `- <name> <- [[<key>]]`

```
- member_of -> [[teams/payments]]      this thing is a member of Payments
- member_of <- [[people/alice-chen]]   Alice Chen is a member of this thing
```

- `->` means this file's thing is the subject: *this* `member_of` *that*.
- `<-` means the linked thing is the subject: *that* `member_of` *this*.
- Names are lower case with `_` between words. Each name must be listed under `## Relationships` in README.md.

**Note:** any other `- ` line, such as `- prefers async code review`. Notes are kept but are not part of the graph.

## Details in brackets

Any fact can end with details in brackets, separated by commas:

```
- member_of -> [[teams/payments]] (from 2023-06-01)
- ~~member_of -> [[teams/routing]]~~ (from 2021-03-01, until 2023-05-31)
- ~~managed_by -> [[people/yuki-sato]]~~ (from 2023-01-01, wrong: entered for the wrong customer)
- works_on -> [[projects/eta-v2]] (role: reviewer)
```

- `from <date>`: the first day the fact was true.
- `until <date>`: the last day the fact was true.
- `wrong: <reason>`: the fact was never true.
- `<key>: <value>`: any other detail.
- Dates are `YYYY-MM-DD`. `YYYY-MM` and `YYYY` are allowed when the day is not known.

## Facts that are no longer true

A fact that has ended, or was wrong, is struck out with `~~` and kept:

```
- ~~member_of -> [[teams/routing]]~~ (from 2021-03-01, until 2023-05-31)
```

A struck-out fact must have `until` or `wrong` in its brackets.

## Mirror lines

Every relationship is written twice:

- In the file of the thing it starts from, with `->` and a link to the other thing.
- In the file of the thing it points to, with `<-` and a link back.

The two lines must have the same name, the same details and the same strike-out. Example, for "Sam Patel was a member of Payments until 2024-09-30":

```
people/sam-patel.md:  - ~~member_of -> [[teams/payments]]~~ (from 2022-02-01, until 2024-09-30)
teams/payments.md:    - ~~member_of <- [[people/sam-patel]]~~ (from 2022-02-01, until 2024-09-30)
```

## Size limits

- A thing's file should stay under about 80 lines. If a thing has many relationships of one kind (a team with 300 members), move them to a file named `<folder>/<id>.<relationship>.md`, for example `teams/platform.member_of.md`, and add a line in the thing's file pointing to it: `- member_of <- see [[teams/platform.member_of]]`. (Not yet tested.)
- See the index rules above.

## Checking a store

```
python3 tools/graphmd.py check <store>   # report problems
python3 tools/graphmd.py fix <store>     # add missing mirror lines and index lines
python3 tools/graphmd.py show <store> people/alice-chen
```

Add `--write-once` to `check` or `fix` for a store that writes each relationship only in the file it starts from (the variant tested in round 1). Missing `<-` lines are then not errors, and `fix` does not add them.

`fix` adds each missing index line where the store keeps its index: under the type's `### <folder>` heading in `README.md`, or in the type's `index.md` or `index-<letter>.md` file once the index is split.

The checker reports:

- links to files that do not exist
- relationships with no mirror line, or with a mirror line that differs
- relationship names and folders not listed in README.md
- things missing from the index, and index lines with no file
- struck-out facts with no `until` or `wrong`
- dates that are not dates
- files longer than 80 lines
- the same other name used by two things
