#!/usr/bin/env python3
"""Render the test world into each storage format.

  python3 tests/build.py <out-dir> [format ...]
  python3 tests/build.py --to <folder> <format>

Formats:
  gm      graphmd: one file per entity, each relationship written in both files
  gm1     graphmd variant: each relationship written once, in the file it starts from
  jsonl   one JSON lines file, as used by the MCP memory server
  prose   one markdown note per entity, relationships as sentences with untyped links
"""

import json
import os
import re
import shutil
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import world  # noqa: E402
from world import E, N, RELS, TYPES  # noqa: E402

REL_ORDER = list(RELS)
FORMATS = ["gm", "gm1", "jsonl", "prose"]


def title(nid):
    return N[nid]["title"]


def type_name(nid):
    return TYPES[nid.split("/")[0]][0]


def sorted_edges(edges):
    """Grouped by relationship name; current facts before ended ones in each group."""
    return sorted(edges, key=lambda e: (REL_ORDER.index(e[1]), e[4] is not None, e[3] or "", e[2]))


# ---------------------------------------------------------------- graphmd

VERSION = "0.4"        # 0.1 = round 1; 0.2 properties per type; 0.3 seed rules, smaller split index; 0.4 = SPEC.md
SPLIT_INDEX = False    # True: one index file per type, split into numbered parts when long
SPLIT_AT = 200         # index lines per file before a type's index is split into parts (SPEC.md: about 200)
KEY_STYLE = "A"        # A: letters as written; B: accents removed from Latin letters; C: all Latin letters
SEED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "seed", "README.md")
INTRO = ("# Larkspur memory\n\nWhat our assistant knows about Larkspur Freight's engineering work: people, teams, "
         "services, data stores, vendors, customers, projects, incidents and decisions.\n\n")

LATIN_EXTRA = {"ø": "o", "ß": "ss", "ł": "l", "đ": "d", "æ": "ae", "œ": "oe", "þ": "th", "ı": "i"}


def fold_latin(text):
    """Remove accents from Latin letters only; letters of other scripts are kept as they are."""
    out = []
    for ch in text:
        if ch in LATIN_EXTRA:
            out.append(LATIN_EXTRA[ch])
        elif "LATIN" in unicodedata.name(ch, ""):
            out.append("".join(c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c)))
        else:
            out.append(ch)
    return "".join(out)


def make_key(name, style="A"):
    """The key rule in SPEC.md: lower case; spaces, '_', dots and characters some systems forbid become '-',
    with several in a row written as one; other punctuation is left out; letters (with their marks) and
    digits are kept."""
    out = []
    for ch in unicodedata.normalize("NFC", name).lower():
        if ch.isspace() or ch in '_./\\:*?"<>|':
            out.append("-")
        elif ch == "-" or unicodedata.category(ch)[0] in "LNM":
            out.append(ch)
    k = re.sub(r"-{2,}", "-", "".join(out)).strip("-")
    return fold_latin(k) if style in ("B", "C") else k


_KEYS = {}


def key(nid):
    """The store key for a world id. World ids are ASCII; a key made from the title replaces the id
    when the id was made from the title (so 'Tomás Herrera' gives 'people/tomás-herrera' in style A)."""
    if nid not in _KEYS:
        folder, slug = nid.split("/", 1)
        n = N[nid]
        if KEY_STYLE == "C" and n.get("latin"):
            k = n["latin"]
        elif n.get("key"):
            k = n["key"] if KEY_STYLE == "A" else make_key(n["key"], KEY_STYLE)
        elif fold_latin(make_key(n["title"])) == slug or n.get("from_title"):
            k = make_key(n["title"], "B" if KEY_STYLE == "C" else KEY_STYLE)
        else:
            k = slug
        _KEYS[nid] = folder + "/" + k
    return _KEYS[nid]


def world_id(k):
    """The world id for a store key (the inverse of key())."""
    for nid in N:
        if key(nid) == k:
            return nid
    return k


def use_world(module, intro):
    """Render another world with the same functions (used by the key test)."""
    global N, E, RELS, TYPES, REL_ORDER, INTRO, world
    world = module
    N, E, RELS, TYPES, INTRO = module.N, module.E, module.RELS, module.TYPES, intro
    REL_ORDER = list(RELS)
    _KEYS.clear()


def details(frm, until, extra=None):
    parts = []
    if frm and until:
        parts.append("%s/%s" % (frm, until))
    elif frm:
        parts.append("%s/.." % frm)
    elif until:
        parts.append("/%s" % until)
    for k, v in (extra or {}).items():
        if k not in ("from", "until"):
            parts.append("%s: %s" % (k, v))
    return " (%s)" % ", ".join(parts) if parts else ""


def edge_line(rel, arrow, other, frm, until):
    body = "%s %s [[%s]]" % (rel, arrow, key(other))
    if until:
        body = "~~%s~~" % body
    return "- " + body + details(frm, until)


def gm_node(nid, mirrored):
    n = N[nid]
    lines = ["# " + n["title"], n["summary"], ""]
    for a in n["aka"]:
        lines.append("- aka = " + a)
    for p in n["props"]:
        extra = p[2] if len(p) > 2 else {}
        lines.append("- %s: %s%s" % (p[0], p[1], details(extra.get("from"), extra.get("until"), extra)))
    for src, rel, dst, frm, until in sorted_edges([e for e in E if e[0] == nid]):
        lines.append(edge_line(rel, "->", dst, frm, until))
    if mirrored:
        incoming = sorted_edges([e for e in E if e[2] == nid])
        if incoming:
            lines.append("")
        for src, rel, dst, frm, until in incoming:
            lines.append(edge_line(rel, "<-", src, frm, until))
    if n["notes"]:
        lines += ["", "## Notes", "", n["notes"]]
    return "\n".join(lines) + "\n"


def gm_index_line(nid):
    n = N[nid]
    return "- [[%s]] %s%s: %s" % (key(nid), n["title"], "".join(" = " + a for a in n["aka"]), n["summary"])


GM1_CHANGES = [  # the seed's rules, changed for a store that writes each relationship once
    ("- Every relationship appears at both endpoints: `->` and `<-`, or `<->` at both. The name, details and "
     "strikethrough status match.\n",
     "- Each relationship appears once, in the file of the entity it starts from. To find what links to an entity, "
     "search the store for its link, such as `[[teams/design]]`.\n"),
    ("  - `- member_of <- [[people/ada-park]]`: relationship from the linked entity to this entity. In "
     "`teams/design.md`, Ada belongs to Design.\n", ""),
    ("  - `- works_with <-> [[people/inês-silva]]`: relationship with the same meaning both ways.\n", ""),
    ("2. Add relationships at both endpoints with opposite arrows, or `<->` at both for symmetric relationships. Keep "
     "the name, details and strikethrough identical. Complete both edits before unrelated work.",
     "2. Add a relationship as a `->` line in the file of the entity it starts from."),
    (" For relationships, update both endpoints. Add a replacement fact if applicable.", " Add a replacement fact if applicable."),
    (" Update both endpoints for relationships; add the correct fact when known.", " Add the correct fact when known."),
]


def seed_rules(mirrored=True):
    """The reading and writing rules, copied from seed/README.md."""
    with open(SEED, encoding="utf-8") as fh:
        text = fh.read()
    rules = text[text.index("## How to read this store"):text.index("## Types")]
    if not mirrored:
        for a, b in GM1_CHANGES:
            assert a in rules, a
            rules = rules.replace(a, b)
    return rules


def type_properties(folder):
    """'`language`, `customer_facing` (no or yes)' from the properties used by this type."""
    values = {}
    for nid, n in N.items():
        if nid.startswith(folder + "/"):
            for p in n["props"]:
                values.setdefault(p[0], set()).add(p[1])
    parts = []
    for k, vals in values.items():
        if len(vals) <= 3 and k not in ("location", "role", "started", "date", "finished", "customer_since", "born"):
            parts.append("`%s` (%s)" % (k, " or ".join(sorted(vals))))
        else:
            parts.append("`%s`" % k)
    return ", ".join(parts)


def type_folders(text):
    """'service, data store or vendor' -> '`services/` `datastores/` `vendors/`'."""
    by_name = {tname: folder for folder, (tname, _) in TYPES.items()}
    words = [w.strip() for w in re.split(r",|\bor\b", text) if w.strip()]
    return " ".join("`%s/`" % by_name[w] for w in words)


def gm_readme(mirrored):
    out = [INTRO + seed_rules(mirrored), "## Types", ""]
    for folder, (tname, desc) in TYPES.items():
        props = type_properties(folder)
        out.append("- `%s/`: %s.%s" % (folder, desc, " Properties: %s." % props if props else ""))
    out += ["", "## Relationships", ""]
    for rel, (frm, to, meaning) in RELS.items():
        out.append("- `%s` %s -> %s: %s." % (rel, type_folders(frm), type_folders(to), meaning))
    out += ["", "## Index", ""]
    if SPLIT_INDEX:
        out.append("The index is split by type. Open the file listed for the type you need.")
        out.append("")
        for folder in TYPES:
            out.append("- `%s/_index.md`" % folder)
        return "\n".join(out).rstrip("\n") + "\n"
    out.append("One line per entity, under a heading for its type: link, name, alternative names after `=`, and summary.")
    out.append("")
    for folder in TYPES:
        out.append("### %s" % folder)
        out.append("")
        out += [gm_index_line(nid) for nid in sorted((x for x in N if x.startswith(folder + "/")), key=key)]
        out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


def write_split_index(root, folder):
    ids = sorted((nid for nid in N if nid.startswith(folder + "/")), key=key)
    head = "# %s\n\nEvery entity in `%s/`, one per line: link, name, alternative names and summary.\n\n" % (folder, folder)
    if len(ids) <= SPLIT_AT:
        with open(os.path.join(root, folder, "_index.md"), "w", encoding="utf-8") as fh:
            fh.write(head + "\n".join(gm_index_line(n) for n in ids) + "\n")
        return
    lines = ["# %s" % folder, "",
             "The index of `%s/` is split into parts by key. A part holds every key from its first key "
             "up to the next part's first key." % folder, ""]
    for i in range(0, len(ids), SPLIT_AT):
        part, members = i // SPLIT_AT + 1, ids[i:i + SPLIT_AT]
        lines.append("- `%s/_index-%d.md` %s" % (folder, part, key(members[0]).split("/", 1)[1]))
        with open(os.path.join(root, folder, "_index-%d.md" % part), "w", encoding="utf-8") as fh:
            fh.write(head + "\n".join(gm_index_line(n) for n in members) + "\n")
    named = [nid for nid in ids if N[nid]["aka"]]
    if named:
        lines += ["", "Alternative names, with the entity each one belongs to:", ""]
        lines += ["- %s = [[%s]]" % (a, key(nid)) for nid in named for a in N[nid]["aka"]]
    with open(os.path.join(root, folder, "_index.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def write_gm(root, mirrored=True):
    for folder in TYPES:
        os.makedirs(os.path.join(root, folder), exist_ok=True)
    with open(os.path.join(root, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(gm_readme(mirrored))
    for nid in N:
        with open(os.path.join(root, key(nid) + ".md"), "w", encoding="utf-8") as fh:
            fh.write(gm_node(nid, mirrored))
    if SPLIT_INDEX:
        for folder in TYPES:
            write_split_index(root, folder)


# ---------------------------------------------------------------- JSON lines (MCP memory server)

SHUFFLE_JSONL = False  # True: mix the order of entities, and of relations, as a store built over time would be


def write_jsonl(root):
    os.makedirs(root, exist_ok=True)
    rows = []
    for nid, n in N.items():
        obs = [n["summary"]]
        if n["aka"]:
            obs.append("Also known as: " + ", ".join(n["aka"]))
        for p in n["props"]:
            extra = p[2] if len(p) > 2 else {}
            obs.append("%s: %s%s" % (p[0], p[1], " (from %s)" % extra["from"] if "from" in extra else ""))
        for src, rel, dst, frm, until in sorted_edges([e for e in E if e[0] == nid]):
            if until:
                obs.append("%s %s from %s until %s (no longer true)" % (rel, title(dst), frm or "an unknown date", until))
            elif frm:
                obs.append("%s %s since %s" % (rel, title(dst), frm))
        if n["notes"]:
            obs.append(n["notes"])
        rows.append({"type": "entity", "name": n["title"], "entityType": type_name(nid), "observations": obs})
    relations = []
    for src, rel, dst, frm, until in E:
        if until is None:
            relations.append({"type": "relation", "from": title(src), "to": title(dst), "relationType": rel})
    if SHUFFLE_JSONL:
        import random
        rnd = random.Random(11)
        rnd.shuffle(rows)
        rnd.shuffle(relations)
    rows += relations
    with open(os.path.join(root, "memory.jsonl"), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")


# ---------------------------------------------------------------- prose notes

VERBS = {
    "member_of": ("is a member of", "was a member of"),
    "leads": ("leads", "led"),
    "reports_to": ("reports to", "reported to"),
    "owned_by": ("is owned by", "was owned by"),
    "depends_on": ("depends on", "depended on"),
    "managed_by": ("has as its account manager", "had as its account manager"),
    "uses": ("uses", "used"),
    "works_on": ("works on", "worked on"),
    "changes": ("changes", "changed"),
    "affected": ("affected", "affected"),
    "caused_by": ("was caused by", "was caused by"),
    "commanded_by": ("was commanded by", "was commanded by"),
    "responded_to": ("responded to", "responded to"),
    "decided_by": ("was decided by", "was decided by"),
    "applies_to": ("applies to", "applied to"),
    "supersedes": ("supersedes", "superseded"),
}


def prose_note(nid):
    n = N[nid]
    first = [n["summary"]]
    if n["aka"]:
        first.append("Also known as %s." % ", ".join(n["aka"]))
    for p in n["props"]:
        extra = p[2] if len(p) > 2 else {}
        when = " since %s" % extra["from"] if "from" in extra else ""
        first.append("%s: %s%s." % (p[0].replace("_", " ").capitalize(), p[1], when))
    sentences = []
    for src, rel, dst, frm, until in sorted_edges([e for e in E if e[0] == nid]):
        verb = VERBS[rel][1 if until else 0]
        when = ""
        if until:
            when = " from %s until %s" % (frm, until) if frm else " until %s" % until
        elif frm:
            when = " since %s" % frm
        sentences.append("%s %s [[%s]]%s." % (n["title"], verb, title(dst), when))
    parts = ["# " + n["title"], "", " ".join(first)]
    if sentences:
        parts += ["", " ".join(sentences)]
    if n["notes"]:
        parts += ["", n["notes"]]
    return "\n".join(parts) + "\n"


def write_prose(root):
    os.makedirs(root, exist_ok=True)
    idx = ["# Index", "", "All notes in this folder, by type.", ""]
    for folder, (tname, _) in TYPES.items():
        idx.append("## %s" % folder.capitalize())
        idx.append("")
        for nid in [x for x in N if x.startswith(folder + "/")]:
            n = N[nid]
            aka = " Also known as %s." % ", ".join(n["aka"]) if n["aka"] else ""
            idx.append("- [[%s]] (%s) — %s%s" % (n["title"], tname, n["summary"], aka))
        idx.append("")
    with open(os.path.join(root, "index.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(idx).rstrip("\n") + "\n")
    for nid in N:
        with open(os.path.join(root, N[nid]["title"] + ".md"), "w", encoding="utf-8") as fh:
            fh.write(prose_note(nid))


WRITERS = {
    "gm": lambda root: write_gm(root, True),
    "gm1": lambda root: write_gm(root, False),
    "jsonl": write_jsonl,
    "prose": write_prose,
}

ENTRY = {"gm": "README.md", "gm1": "README.md", "jsonl": "memory.jsonl", "prose": "index.md"}


def build(out_dir, formats=FORMATS):
    world.check_world()
    _KEYS.clear()
    for fmt in formats:
        root = os.path.join(out_dir, fmt)
        if os.path.exists(root):
            shutil.rmtree(root)
        WRITERS[fmt](root)
    return {fmt: os.path.join(out_dir, fmt) for fmt in formats}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__.strip())
        sys.exit(2)
    if sys.argv[1] == "--to":  # build one format straight into a folder
        world.check_world()
        WRITERS[sys.argv[3]](sys.argv[2])
        sys.exit(0)
    paths = build(sys.argv[1], sys.argv[2:] or FORMATS)
    for fmt, p in paths.items():
        print("%-6s %s" % (fmt, p))
