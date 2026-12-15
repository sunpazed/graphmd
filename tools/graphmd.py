#!/usr/bin/env python3
"""graphmd: parse, check and query a graphmd store.

A store is a folder with a README.md (rules, types, relationships, index)
and one markdown file per thing, at <type-folder>/<id>.md.

Usage:
  graphmd.py check <store>            report problems (exit 1 on errors)
  graphmd.py stats <store>            counts of things, facts and relationships
  graphmd.py show <store> <id>        facts about one thing, both directions
  graphmd.py fix <store>              add missing mirror lines and index lines

Add --write-once to check or fix a store that writes each relationship only in
the file it starts from. Its missing <- lines are then not errors, and fix does
not add them.

Only the Python standard library is used. Works on Python 3.9+.
"""

import os
import re
import sys
from collections import defaultdict

LINK = r"\[\[(?P<target>[^\]|#]+)(?:\|[^\]]*)?\]\]"
EDGE_RE = re.compile(r"^(?P<rel>[a-z][a-z0-9_]*)\s+(?P<arrow>->|<-)\s+" + LINK + r"$")
PROP_RE = re.compile(r"^(?P<key>[a-z][a-z0-9_ ]*?):\s+(?P<value>.+)$")
TAIL_RE = re.compile(r"^(?P<body>.*?)\s*\((?P<details>[^()]*)\)\s*$")
DATE_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
INDEX_RE = re.compile(r"^- " + LINK + r"\s*(?P<rest>.*)$")
POINTER_RE = re.compile(r"^- `(?P<target>[^`]+)`")          # - `people/index.md`: 29 people
OTHER_NAME_RE = re.compile(r"^- [^\[]*" + LINK)              # - Ally, @achen: [[people/alice-chen]] Alice Chen
SKIP_FILES = {"README.md", "index.md"}


class Fact:
    """One `- ` line in a thing's file."""

    def __init__(self, node, line_no, text):
        self.node = node
        self.line_no = line_no
        self.text = text
        self.kind = "note"  # edge | prop | note
        self.rel = self.arrow = self.target = None
        self.key = self.value = None
        self.ended = "~~" in text
        self.details = {}
        body = text[2:].strip()
        m = TAIL_RE.match(body)
        if m and m.group("body"):
            body = m.group("body")
            self.details = parse_details(m.group("details"))
        body = body.replace("~~", "").strip()
        m = EDGE_RE.match(body)
        if m:
            self.kind = "edge"
            self.rel, self.arrow, self.target = m.group("rel"), m.group("arrow"), m.group("target").strip()
            return
        m = PROP_RE.match(body)
        if m:
            self.kind = "prop"
            self.key, self.value = m.group("key").strip(), m.group("value").strip()
            return
        self.value = body

    @property
    def wrong(self):
        return "wrong" in self.details

    @property
    def current(self):
        return not self.ended

    def mirror_key(self):
        """What the matching line in the other file must contain."""
        return (self.rel, self.ended, tuple(sorted(self.details.items())))


def parse_details(text):
    """'from 2023-06-01, until 2024-09-30, wrong: typo' -> dict."""
    out = {}
    for part in [p.strip() for p in text.split(",") if p.strip()]:
        m = re.match(r"^(from|until)\s+(\S+)$", part)
        if m:
            out[m.group(1)] = m.group(2)
            continue
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip()] = v.strip()
        else:
            out[part] = True
    return out


class Node:
    def __init__(self, node_id, path):
        self.id = node_id
        self.type_folder = node_id.split("/")[0]
        self.path = path
        self.title = None
        self.summary = []
        self.facts = []
        self.notes = []
        self.line_count = 0

    def props(self, key, current_only=True):
        return [f.value for f in self.facts
                if f.kind == "prop" and f.key == key and (f.current or not current_only)]


class Store:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.nodes = {}
        self.types = {}          # folder -> description
        self.rels = {}           # relationship name -> description
        self.index = {}          # id -> (line_no, text)
        self.index_files = []
        self.type_names = {}     # type name ("data store") -> folder ("datastores")
        self.rel_ends = {}       # relationship -> (allowed source folders, allowed target folders)
        self.problems = []
        self._load()

    def _type_list(self, text):
        """'service, data store or vendor' -> {'services', 'datastores', 'vendors'}; None if unknown words."""
        words = [w.strip().lower() for w in re.split(r",|\bor\b", text) if w.strip()]
        folders = set()
        for w in words:
            w = re.sub(r"\s*\(.*\)$", "", w)
            folder = self.type_names.get(w) or self.type_names.get(w.rstrip("s"))
            if not folder:
                return None  # free text we cannot map: do not check this side
            folders.add(folder)
        return folders

    # ---------- loading ----------
    def _load(self):
        readme = os.path.join(self.root, "README.md")
        if os.path.exists(readme):
            self._load_readme(readme)
        else:
            self.problem("error", "README.md", 0, "store has no README.md")
        for folder in sorted(os.listdir(self.root)):
            fpath = os.path.join(self.root, folder)
            if folder.startswith(".") or not os.path.isdir(fpath):
                continue
            for name in sorted(os.listdir(fpath)):
                if not name.endswith(".md"):
                    continue
                if name in SKIP_FILES or name.startswith("index-"):
                    self._load_index_file(os.path.join(fpath, name))
                    continue
                node_id = folder + "/" + name[:-3]
                self._load_node(node_id, os.path.join(fpath, name))

    def _sections(self, path):
        section = None
        with open(path, encoding="utf-8") as fh:
            for i, line in enumerate(fh, 1):
                line = line.rstrip("\n")
                if line.startswith("## "):
                    section = line[3:].strip().lower()
                yield i, section, line

    def _load_readme(self, path):
        for i, section, line in self._sections(path):
            if section is None:
                continue
            if section.startswith("types"):
                m = re.match(r"^- `([^`/]+)/?`\s*(.*)$", line)
                if m:
                    self.types[m.group(1)] = m.group(2)
                    name = m.group(2).split(":")[0].strip().lower()
                    if name:
                        self.type_names[name] = m.group(1)
            elif section.startswith("relationships"):
                m = re.match(r"^- `([a-z][a-z0-9_]*)`\s*(.*)$", line)
                if m:
                    self.rels[m.group(1)] = m.group(2)
                    ends = re.match(r"^(.+?)\s+->\s+(.+?)(?::|$)", m.group(2))
                    if ends:
                        self.rel_ends[m.group(1)] = (self._type_list(ends.group(1)), self._type_list(ends.group(2)))
            elif section.startswith("index"):
                self._index_line(path, i, line)

    def _load_index_file(self, path):
        self.index_files.append(path)
        with open(path, encoding="utf-8") as fh:
            for i, line in enumerate(fh, 1):
                self._index_line(path, i, line.rstrip("\n"))

    def _index_line(self, path, i, line):
        m = INDEX_RE.match(line)
        if not m:
            return
        target = m.group("target").strip()
        rel = os.path.relpath(path, self.root)
        if target in self.index:
            self.problem("warning", rel, i, "[[%s]] is listed in the index more than once" % target)
        self.index[target] = (rel, i, m.group("rest"))

    def _load_node(self, node_id, path):
        node = Node(node_id, path)
        in_notes = False
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().split("\n")
        node.line_count = len([l for l in lines if l.strip()])
        for i, line in enumerate(lines, 1):
            if line.startswith("# ") and node.title is None:
                node.title = line[2:].strip()
            elif line.startswith("## "):
                in_notes = True
            elif in_notes:
                node.notes.append(line)
            elif line.startswith("- "):
                node.facts.append(Fact(node, i, line))
            elif line.strip() and node.title is not None:
                node.summary.append(line.strip())
        self.nodes[node_id] = node

    def problem(self, level, where, line_no, msg):
        self.problems.append((level, where, line_no, msg))

    # ---------- graph views ----------
    def edges(self, include_ended=True):
        """Relationships as (src, rel, dst, fact), read from the `->` lines."""
        for node in self.nodes.values():
            for f in node.facts:
                if f.kind == "edge" and f.arrow == "->" and (include_ended or f.current):
                    yield node.id, f.rel, f.target, f
        # Relationships that only exist as a `<-` line still count.
        for node in self.nodes.values():
            for f in node.facts:
                if f.kind == "edge" and f.arrow == "<-" and not self._has_forward(f.target, f.rel, node.id, f):
                    if include_ended or f.current:
                        yield f.target, f.rel, node.id, f

    def _has_forward(self, src, rel, dst, back):
        src_node = self.nodes.get(src)
        if not src_node:
            return False
        return any(f.kind == "edge" and f.arrow == "->" and f.rel == rel and f.target == dst
                   for f in src_node.facts)

    def out(self, node_id, rel=None, current=True):
        return [(r, d, f) for s, r, d, f in self.edges(not current) if s == node_id and (rel is None or r == rel)]

    def into(self, node_id, rel=None, current=True):
        return [(r, s, f) for s, r, d, f in self.edges(not current) if d == node_id and (rel is None or r == rel)]

    # ---------- checks ----------
    def check(self, mirrored=True):
        rel_path = lambda n: os.path.relpath(n.path, self.root)
        forward = defaultdict(list)   # (src, dst) -> facts with ->
        backward = defaultdict(list)  # (src, dst) -> facts with <-
        aliases = defaultdict(list)
        for node in self.nodes.values():
            where = rel_path(node)
            if node.title is None:
                self.problem("error", where, 1, "no '# Title' line")
            if self.types and node.type_folder not in self.types:
                self.problem("warning", where, 1, "folder '%s/' is not listed under Types in README.md" % node.type_folder)
            if node.id not in self.index:
                self.problem("warning", where, 1, "not listed in the index")
            if node.line_count > 80:
                self.problem("warning", where, 1, "file has %d lines; consider splitting it" % node.line_count)
            for f in node.facts:
                for key in ("from", "until"):
                    if key in f.details and not DATE_RE.match(str(f.details[key])):
                        self.problem("error", where, f.line_no, "'%s %s' is not a date like 2024-06-30" % (key, f.details[key]))
                if f.ended and "until" not in f.details and not f.wrong:
                    self.problem("warning", where, f.line_no, "struck-out fact has no 'until' date or 'wrong' note")
                if f.kind == "prop" and f.key == "aka" and f.current:
                    for a in f.value.split(","):
                        aliases[a.strip().lower()].append(node.id)
                if f.kind != "edge":
                    continue
                if self.rels and f.rel not in self.rels:
                    self.problem("warning", where, f.line_no, "relationship '%s' is not listed in README.md" % f.rel)
                if f.target not in self.nodes:
                    self.problem("error", where, f.line_no, "link [[%s]] has no file %s.md" % (f.target, f.target))
                    continue
                if f.rel in self.rel_ends and f.arrow == "->":
                    srcs, dsts = self.rel_ends[f.rel]
                    tgt_folder = f.target.split("/")[0]
                    if srcs and node.type_folder not in srcs:
                        self.problem("warning", where, f.line_no, "'%s' should start from %s, not %s"
                                     % (f.rel, " or ".join(sorted(srcs)), node.type_folder))
                    if dsts and tgt_folder not in dsts:
                        self.problem("warning", where, f.line_no, "'%s' should point to %s, not %s"
                                     % (f.rel, " or ".join(sorted(dsts)), tgt_folder))
                if f.arrow == "->":
                    forward[(node.id, f.target)].append(f)
                else:
                    backward[(f.target, node.id)].append(f)
        # Every -> needs a matching <- in the other file, and the other way round.
        # A store that writes each relationship once (mirrored=False) skips this check.
        if not mirrored:
            forward, backward = {}, {}
        for (src, dst), facts in forward.items():
            for f in facts:
                if not any(b.rel == f.rel and b.mirror_key() == f.mirror_key() for b in backward.get((src, dst), [])):
                    other = [b for b in backward.get((src, dst), []) if b.rel == f.rel]
                    msg = ("line differs from its mirror in %s.md line %d" % (dst, other[0].line_no)) if other else \
                          ("missing mirror line in %s.md: '- %s <- [[%s]]'" % (dst, f.rel, src))
                    self.problem("error", rel_path(f.node), f.line_no, msg)
        for (src, dst), facts in backward.items():
            for b in facts:
                if not any(f.rel == b.rel for f in forward.get((src, dst), [])):
                    self.problem("error", rel_path(b.node), b.line_no,
                                 "missing mirror line in %s.md: '- %s -> [[%s]]'" % (src, b.rel, dst))
        for target, (where, line_no, _) in self.index.items():
            if target not in self.nodes:
                self.problem("error", where, line_no, "index lists [[%s]] but there is no file %s.md" % (target, target))
        for alias, ids in aliases.items():
            if len(ids) > 1:
                self.problem("warning", "", 0, "alias '%s' is used by %s" % (alias, ", ".join(sorted(ids))))
        return self.problems

    # ---------- repair ----------
    def fix(self, mirrored=True):
        """Add missing mirror lines and index lines. Returns a list of changes."""
        changes = []
        for node in list(self.nodes.values()):
            for f in node.facts:
                if not mirrored or f.kind != "edge" or f.target not in self.nodes:
                    continue
                other = self.nodes[f.target]
                want_arrow = "<-" if f.arrow == "->" else "->"
                if any(g.kind == "edge" and g.arrow == want_arrow and g.rel == f.rel and g.target == node.id
                       for g in other.facts):
                    continue
                line = mirror_line(f, node.id)
                append_fact(other.path, line)
                other.facts.append(Fact(other, -1, line))
                changes.append("%s.md: %s" % (other.id, line))
        for n in sorted((n for n in self.nodes.values() if n.id not in self.index), key=lambda n: n.id):
            path, line = self._add_to_index(n)
            changes.append("%s: %s" % (os.path.relpath(path, self.root), line))
        return changes

    def _add_to_index(self, node):
        """Add an index line for a thing in the file where this store keeps its type's index.

        - Small store: under the `### <folder>` heading in README.md, added if missing.
        - Index split by type: in `<folder>/index.md`, created (with a line in README.md) if missing.
        - Index split by letter: in `<folder>/index-<letter>.md`, created (with a line in
          `<folder>/index.md`) if missing. Other names also go under `## Other names` there.
        Returns the file changed and the line added."""
        folder, name = node.id.split("/", 1)
        title = node.title or node.id
        aka = node.props("aka")
        line = "- [[%s]] %s" % (node.id, title)
        if aka:
            line += " (aka %s)" % ", ".join(aka)
        if node.summary:
            line += " — " + node.summary[0]
        readme = os.path.join(self.root, "README.md")
        type_index = os.path.join(self.root, folder, "index.md")
        letter_index = os.path.join(self.root, folder, "index-%s.md" % name[0])
        by_letter = any(f.startswith("index-") for f in os.listdir(os.path.join(self.root, folder)))
        if by_letter:
            if not os.path.exists(letter_index):
                new_index_file(letter_index, folder)
                insert_sorted(type_index, "- `%s/index-%s.md`: things whose file name starts with %s"
                              % (folder, name[0], name[0]), "%s/index-%s.md" % (folder, name[0]),
                              POINTER_RE, section="Files")
            if aka and has_section(type_index, "Other names"):
                insert_sorted(type_index, "- %s: [[%s]] %s" % (", ".join(aka), node.id, title), node.id,
                              OTHER_NAME_RE, section="Other names")
            target = letter_index
        elif os.path.exists(type_index):
            target = type_index
        elif self.index_files:  # other types keep their index in their own folder, so this one does too
            new_index_file(type_index, folder)
            insert_sorted(readme, "- `%s/index.md`: %s" % (folder, folder), "%s/index.md" % folder,
                          POINTER_RE, section="Index")
            self.index_files.append(type_index)
            target = type_index
        else:
            insert_sorted(readme, line, node.id, INDEX_RE, section="Index", sub="### " + folder)
            return readme, line
        insert_sorted(target, line, node.id, INDEX_RE)
        return target, line


def mirror_line(f, this_id):
    arrow = "<-" if f.arrow == "->" else "->"
    body = "%s %s [[%s]]" % (f.rel, arrow, this_id)
    if f.ended:
        body = "~~%s~~" % body
    if f.details:
        parts = []
        for k, v in f.details.items():
            if k in ("from", "until"):
                parts.append("%s %s" % (k, v))
            elif v is True:
                parts.append(k)
            else:
                parts.append("%s: %s" % (k, v))
        body += " (%s)" % ", ".join(parts)
    return "- " + body


def append_fact(path, line):
    """Insert a fact after the last `- ` line before any `## ` heading."""
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    insert_at = None
    for i, l in enumerate(lines):
        if l.startswith("## "):
            break
        if l.startswith("- "):
            insert_at = i + 1
    if insert_at is None:
        insert_at = len(lines)
        while insert_at > 0 and lines[insert_at - 1] == "":
            insert_at -= 1
    lines.insert(insert_at, line)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def new_index_file(path, folder):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("# %s index\n\nEvery thing in `%s/`, one per line: link, name, other names and summary.\n"
                 % (folder, folder))


def has_section(path, section):
    with open(path, encoding="utf-8") as fh:
        return any(l.strip().lower() == "## " + section.lower() for l in fh)


def insert_sorted(path, line, key, pattern, section=None, sub=None):
    """Insert a line among the lines that match `pattern`, in the order of their `target` group.
    If those lines are not in order, add it after the last of them.

    With `section`, only inside that `## ` section (the whole file if it has no such section).
    With `sub`, only under that `### ` heading inside it, which is added at the end if missing."""
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().rstrip("\n").split("\n")
    start, end = 0, len(lines)
    if section:
        head = next((i for i, l in enumerate(lines) if l.strip().lower() == "## " + section.lower()), None)
        if head is not None:
            start = head + 1
            end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    if sub:
        head = next((i for i in range(start, end) if lines[i].strip() == sub), None)
        if head is None:
            while end > start and not lines[end - 1].strip():
                end -= 1
            lines[end:end] = ["", sub, "", line]
        else:
            start = head + 1
            end = next((i for i in range(start, end) if lines[i].startswith("#")), end)
    if not sub or head is not None:
        entries = [(i, m.group("target")) for i in range(start, end) for m in [pattern.match(lines[i])] if m]
        in_order = [t for _, t in entries] == sorted(t for _, t in entries)
        later = [i for i, target in entries if target > key] if in_order else []
        if later:
            at = later[0]
        elif entries:
            at = entries[-1][0] + 1
        else:  # first entry: after the last text in the block, with a blank line before it
            at = end
            while at > start and not lines[at - 1].strip():
                at -= 1
            if at > 0 and lines[at - 1].strip():
                lines.insert(at, "")
                at += 1
        lines.insert(at, line)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main(argv):
    mirrored = "--write-once" not in argv
    argv = [a for a in argv if a != "--write-once"]
    if len(argv) < 3 or argv[1] not in ("check", "stats", "show", "fix"):
        print(__doc__.strip())
        return 2
    store = Store(argv[2])
    cmd = argv[1]
    if cmd == "check":
        problems = store.check(mirrored)
        for level, where, line_no, msg in problems:
            loc = "%s:%d" % (where, line_no) if line_no else where
            print("%-7s %s  %s" % (level, loc, msg))
        errors = sum(1 for p in problems if p[0] == "error")
        print("%d errors, %d warnings, %d things" % (errors, len(problems) - errors, len(store.nodes)))
        return 1 if errors else 0
    if cmd == "stats":
        edges = list(store.edges())
        print("things: %d" % len(store.nodes))
        print("relationships: %d (%d current)" % (len(edges), sum(1 for e in edges if e[3].current)))
        print("properties: %d" % sum(1 for n in store.nodes.values() for f in n.facts if f.kind == "prop"))
        by_rel = defaultdict(int)
        for e in edges:
            by_rel[e[1]] += 1
        for rel, n in sorted(by_rel.items()):
            print("  %-14s %d" % (rel, n))
        return 0
    if cmd == "show":
        node = store.nodes.get(argv[3])
        if not node:
            print("no such thing: %s" % argv[3])
            return 1
        print("# %s  (%s)" % (node.title, node.id))
        for r, d, f in store.out(node.id, current=False):
            print("  %s%s -> %s %s" % ("(ended) " if f.ended else "", r, d, f.details or ""))
        for r, s, f in store.into(node.id, current=False):
            print("  %s%s <- %s %s" % ("(ended) " if f.ended else "", r, s, f.details or ""))
        return 0
    if cmd == "fix":
        for c in store.fix(mirrored):
            print("added  " + c)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
