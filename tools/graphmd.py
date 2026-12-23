#!/usr/bin/env python3
"""graphmd: parse, check and repair a graphmd store (format version 0.8, see SPEC.md).

A store is a folder with a README.md (rules, types, relationship names, index)
and one markdown file per entity, at <type-folder>/<key>.md.

Usage:
  graphmd.py check <store>            report problems (exit 1 on errors)
  graphmd.py stats <store>            counts of entities, facts and relationships
  graphmd.py show <store> <key>       facts about one entity, both directions
  graphmd.py fix <store>              add missing mirror lines and index lines

  graphmd.py add entity <store> <type> <name> --summary TEXT [--aka NAME] [--prop key=value] [--key KEY] [--force]
  graphmd.py add link <store> <from> <rel> <to> [--from DATE] [--until DATE] [--details TEXT]
  graphmd.py edit end <store> <from> <rel> <to> [--until DATE]       strike out at both ends
  graphmd.py edit correct <store> <from> <rel> <to> --reason TEXT    mark as never true, at both ends
  graphmd.py edit set <store> <key> <prop> <value> [--from DATE] [--old VALUE] [--add]
  graphmd.py edit rename <store> <key> <new name>
  graphmd.py query <store> [--name TEXT] [--type FOLDER] [--prop key[=value]] [--rel NAME]
                           [--to KEY] [--from KEY] [--transitive] [--depth N] [--within KEYS|-] [--why]
                           [--during PERIOD | --on DATE] [--throughout | --started | --ended]
                           [--to-prop key[=value]] [--from-prop key[=value]]
                           [--count-in REL | --count-out REL] [--min-count N] [--sort count] [--top N]

  Entities are given by key or by name. Every change is checked afterwards; errors are printed.

Options:
  --write-once        the store writes each relationship only in the file it
                      starts from: missing <- lines are not errors, and fix
                      does not add them
  --today=YYYY-MM-DD  the date used to find facts whose end date has passed

For add, edit and query, --write-once, --today and --no-check may come before the
subcommand or after the leaf command (for example, `add entity` or `edit end`).

Only the Python standard library is used. Works on Python 3.9+.
"""

import datetime
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

LINK = r"\[\[(?P<target>[^\]|#]+)(?:\|[^\]]*)?\]\]"
ANY_LINK_RE = re.compile(LINK)

# Facts, matched after the strike-out marks and the details in brackets are removed.
NAME_RE = re.compile(r"^(?:(?P<word>[^\s=\[\]]+)\s+)?=\s+(?P<value>\S.*)$")     # - aka = Sammy, - = Sammy
CONT_RE = re.compile(r"^" + LINK + r"$")                                         # - [[teams/platform.member_of]]
PROP_RE = re.compile(r"^(?P<key>[^\s:=\[\]]+):\s+(?P<value>.+)$")
PROP_KEY_RE = re.compile(r"^[^\s:=\[\]]+$")
TAIL_RE = re.compile(r"^(?P<body>.*?)\s*\((?P<details>[^()]*)\)\s*$")
EDGE_TAIL_RE = re.compile(r"^(?P<rel>[^\s\[\]~]+)\s+(?P<arrow><->|->|<-)\s+" + LINK + r"(?P<tail>.*)$")
BRACKETS_RE = re.compile(r"^(?:\s*\([^()]*\))*\s*$")                                 # (role: baker) (2025-04/..)
LOOKS_LIKE_EDGE_RE = re.compile(r"\s(?:<->|->|<-)\s+" + LINK)

# Details in brackets.
DATE_RE = re.compile(r"^\d{4}(?:-\d{2}(?:-\d{2})?)?$")
DATEISH = r"[0-9][0-9A-Za-z?\-]*"
RANGE_RE = re.compile(r"^(?P<start>%s)?/(?P<end>%s|\.\.)?$" % (DATEISH, DATEISH))
ONE_DATE_RE = re.compile(r"^\d{4}[0-9A-Za-z?\-]*$")
DETAIL_KV_RE = re.compile(r"^(?P<key>[^\s:,]+):\s*(?P<value>.+)$")
DATE_KEYS = ("range", "from", "until", "on", "open", "end_unknown", "text", "!")

# README and index lines, recognised by shape.
INDEX_RE = re.compile(r"^- " + LINK + r"\s*(?P<rest>.*)$")
TYPE_DECL_RE = re.compile(r"^- `(?P<folder>[^`/]+)/`:?\s*(?P<desc>.*)$")
REL_DECL_RE = re.compile(r"^- `(?P<rel>[^`/]+)`(?P<rest>.*)$")
DETAIL_DECL_RE = re.compile(r"^- `(?P<key>[^`/]+):`\s*(?P<desc>.*)$")                  # - `told:` when we learned it
SIDE = r"(?:`[^`]+/`[\s,]*)+"     # `services/` `datastores/`, or leniently `services/ datastores/`
REL_ENDS_RE = re.compile(r"^\s*(?P<src>%s)(?P<arrow><->|->)\s*(?P<dst>%s)" % (SIDE, SIDE))
POINTER_RE = re.compile(r"^- `(?P<target>[^`]+\.md)`")                          # - `people/_index.md`
PART_RE = re.compile(r"^- `(?P<file>[^`]+/_?index-\d+\.md)`\s*(?P<target>\S*)")  # - `people/_index-2.md` hannah-brooks
INDEX_FILE_RE = re.compile(r"^_?index(?:-\d+)?\.md$")    # _index.md, _index-2.md; before 0.7, index.md and index-2.md
OTHER_NAME_RE = re.compile(r"^- (?P<name>.+?) = " + LINK + r"\s*$")              # - Ally = [[people/alice-chen]]

THING_LINES = 80


def side_folders(side):
    """The folders on one side of a relationship's declaration, and whether any backticks hold more than one."""
    groups = re.findall(r"`([^`]+)`", side)
    folders = [word[:-1] for group in groups for word in group.split() if word.endswith("/")]
    return folders, any(len(group.split()) > 1 for group in groups)


def nfc(text):
    return unicodedata.normalize("NFC", text)


def one_line(text, what):
    if "\n" in text or "\r" in text:
        raise Refused("%s is one line" % what)


class Fact:
    """One `- ` line in an entity's file.

    kind is one of: edge (relationship), name (an alternative name), same_as (merged
    into the linked entity), cont (more facts in the linked file), prop, note."""

    def __init__(self, node, line_no, text, path=None):
        self.node = node
        self.path = path or node.path
        self.line_no = line_no
        self.text = text
        self.kind = "note"
        self.rel = self.arrow = self.target = None
        self.key = self.value = None
        self.details = {}
        self.bad_dates = []
        self.detail_notes = []
        body = text[2:].strip()
        self.ended = body.startswith("~~")
        if self.ended:
            body = body.replace("~~", "").strip()  # the strike-out may also cover the brackets
        # After a relationship's link, everything in brackets is details, in one group or several.
        m = EDGE_TAIL_RE.match(body)
        if m and BRACKETS_RE.match(m.group("tail")):
            self.kind = "edge"
            self.rel, self.arrow, self.target = m.group("rel"), m.group("arrow"), nfc(m.group("target").strip())
            groups = re.findall(r"\(([^()]*)\)", m.group("tail"))
            if groups:
                self.details, self.bad_dates, self.detail_notes = parse_details(", ".join(groups), lenient=True)
            return
        # On other lines, brackets hold details only if everything in them is a detail: `(Payments)` is text.
        m = TAIL_RE.match(body)
        if m and m.group("body"):
            details = parse_details(m.group("details"))
            if details is not None:
                body = m.group("body")
                self.details, self.bad_dates, self.detail_notes = details
        m = NAME_RE.match(body)
        if m:
            self.key, self.value = m.group("word"), m.group("value").strip()
            link = CONT_RE.match(self.value)
            if link:
                self.kind, self.target = "same_as", nfc(link.group("target").strip())
            else:
                self.kind = "name"
            return
        m = CONT_RE.match(body)
        if m:
            self.kind, self.target = "cont", nfc(m.group("target").strip())
            return
        m = PROP_RE.match(body)
        if m:
            self.kind = "prop"
            self.key, self.value = m.group("key"), m.group("value").strip()
            return
        self.value = body

    @property
    def wrong(self):
        return "!" in self.details

    @property
    def current(self):
        return not self.ended

    def mirror_key(self):
        """What the matching line in the other file must contain."""
        return (self.rel, self.ended, render_details(self.details))


def parse_details(text, lenient=False):
    """'2022-02-01/2024-09-30, role: reviewer, ! typo' -> (details, bad dates, notes).

    Returns None when the brackets are not details, for example '(Payments)'. With lenient
    (after a relationship's link), other words are kept as a note on the fact instead.
    The keys `from` and `until` hold the first and last days of the range. Notes flag
    duplicate keys (the last value wins) and an unbalanced double quote."""
    out, bad, notes, seen_keys = {}, [], [], set()
    bang = outside_quotes(text, "!")   # `!` and its reason come last; a `!` inside quotes is part of a value
    if bang is not None:
        out["!"] = text[bang + 1:].strip()
        text = text[:bang]
    if text.count('"') % 2:
        notes.append("unbalanced double quote in the details")
    for part in split_details(text):
        r = RANGE_RE.match(part)
        if r and (r.group("start") or r.group("end")) and "range" not in out:
            out["range"] = part
            if r.group("start"):
                out["from"] = r.group("start")
            end = r.group("end")
            if end == "..":
                out["open"] = True
            elif end:
                out["until"] = end
            else:
                out["end_unknown"] = True
            bad += [d for d in (r.group("start"), end) if d and d != ".." and not valid_date(d)]
            continue
        if ONE_DATE_RE.match(part) and "range" not in out:
            out["range"] = out["on"] = out["from"] = out["until"] = part
            bad += [part] if not valid_date(part) else []
            continue
        kv = DETAIL_KV_RE.match(part)
        if kv:
            if kv.group("key") in seen_keys:
                notes.append("detail key '%s' is given more than once; the last value wins" % kv.group("key"))
            seen_keys.add(kv.group("key"))
            out[kv.group("key")] = kv.group("value").strip()
            continue
        if not lenient:
            return None
        if part == "/" and "range" not in out:  # an empty range: no dates are known
            out["range"] = part
            continue
        out.setdefault("text", []).append(part)
    return out, bad, notes


def outside_quotes(text, char):
    """Index of the first `char` outside double quotes that starts the text or follows a space or comma."""
    quoted = False
    for i, ch in enumerate(text):
        if ch == '"':
            quoted = not quoted
        elif ch == char and not quoted and (i == 0 or text[i - 1] in ", \t"):
            return i
    return None


def split_details(text):
    """Split details at commas, except inside double quotes: 'quote: "a, b", by: x' gives two parts."""
    parts, buf, quoted = [], [], False
    for ch in text:
        if ch == '"':
            quoted = not quoted
        if ch == "," and not quoted:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return [p.strip() for p in parts if p.strip()]


def render_details(details):
    """The canonical text inside the brackets, without the brackets."""
    parts = [details["range"]] if "range" in details else []
    parts += ["%s: %s" % (k, v) for k, v in details.items() if k not in DATE_KEYS]
    parts += details.get("text", [])
    if "!" in details:
        parts.append(("! " + details["!"]).strip())
    return ", ".join(parts)


def valid_date(text):
    if not DATE_RE.match(text):
        return False
    parts = [int(p) for p in text.split("-")] + [1, 1]
    try:
        datetime.date(parts[0], parts[1], parts[2])
        return True
    except ValueError:
        return False


DAWN, NEVER = "0000-01-01", "9999-12-31"   # an unknown start, and no end


def period(text):
    """'2024', '2024-03', '2024-06-30', '2024-01-01/2024-12-31', '2025-03/..' or '/2024-09-30'
    -> (first day, last day). A year or a month is the whole of it; an empty or '..' side has no limit."""
    a, b = text.split("/", 1) if "/" in text else (text, text)
    for side in (a, b):
        if side and side != ".." and not valid_date(side):
            raise Refused("'%s' is not a date like 2024-06-30, or a period like 2024-01/2024-06" % text)
    start = first_day(a) if a and a != ".." else DAWN
    end = last_day(b) if b and b != ".." else NEVER
    if start > end:
        raise Refused("'%s' starts after it ends" % text)
    return start, end


def first_day(text):
    return text + ["-01-01", "-01"][text.count("-")] if text.count("-") < 2 else text


def last_day(text):
    if text.count("-") == 0:
        return text + "-12-31"
    if text.count("-") == 1:
        y, m = int(text[:4]), int(text[5:7])
        if (y, m) == (9999, 12):
            return "9999-12-31"
        try:
            nxt = datetime.date(y + (m == 12), m % 12 + 1, 1)
        except ValueError:
            raise Refused("'%s' is out of range" % text)
        return (nxt - datetime.timedelta(days=1)).isoformat()
    return text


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

    def other_names(self):
        return [f.value for f in self.facts if f.kind == "name" and f.current]

    def merged_into(self):
        return next((f.target for f in self.facts if f.kind == "same_as" and f.current), None)


class Store:
    def __init__(self, root, today=None):
        self.root = os.path.abspath(root)
        self.today = today or datetime.date.today().isoformat()
        self.nodes = {}
        self.types = {}          # folder -> description
        self.rels = {}           # relationship name -> description
        self.rel_ends = {}       # relationship -> (source folders, target folders)
        self.symmetric = set()   # relationships declared with <->, which read the same both ways
        self.detail_keys = {}    # key used in details -> description (optional in a README)
        self.index = {}          # key -> (file, line_no, text after the link)
        self.index_files = []
        self.files = {}          # key -> path, for entities and continuation files
        self.problems = []
        self.counts = Counter()  # by key, from the last query that counted
        self._load()

    # ---------- loading ----------
    def _load(self):
        readme = os.path.join(self.root, "README.md")
        if os.path.exists(readme):
            self._load_readme(readme)
        else:
            self.problem("error", "README.md", 0, "store has no README.md")
        continuations = []
        for folder in sorted(os.listdir(self.root)):
            fpath = os.path.join(self.root, folder)
            if folder.startswith(".") or not os.path.isdir(fpath):
                continue
            names = sorted(os.listdir(fpath))
            new_style = any(INDEX_FILE_RE.match(n) and n.startswith("_") for n in names)
            for name in names:
                if not name.endswith(".md"):
                    continue
                old_style = INDEX_FILE_RE.match(name) and not name.startswith("_") and not new_style
                if name == "README.md" or (INDEX_FILE_RE.match(name) and name.startswith("_")) or old_style:
                    self._load_index_file(os.path.join(fpath, name))
                    if old_style:
                        self.problem("warning", folder + "/" + name, 0,
                                     "since graphmd 0.7 index files start with _: rename it to _%s" % name)
                    continue
                if name.startswith("_"):
                    self.problem("warning", folder + "/" + name, 0, "file name starts with _ but is not an index file")
                    continue
                key = nfc(folder + "/" + name[:-3])
                if key != folder + "/" + name[:-3]:
                    self.problem("warning", folder + "/" + name, 0, "file name is not in Unicode composed form (NFC)")
                self.files[key] = os.path.join(fpath, name)
                if "." in name[:-3]:
                    continuations.append(key)
                else:
                    self._load_node(key, os.path.join(fpath, name))
        for key in continuations:
            base = key.split(".", 1)[0]
            if base in self.nodes:
                self._load_facts(self.nodes[base], self.files[key])
                with open(self.files[key], encoding="utf-8") as fh:
                    first = next((l for l in fh if l.strip()), "")
                if not first.startswith("# "):
                    self.problem("error", os.path.relpath(self.files[key], self.root), 1,
                                 "continuation file does not start with a '# ' line")
            else:
                self.problem("error", os.path.relpath(self.files[key], self.root), 0,
                             "continuation file for [[%s]], which has no file" % base)

    def _load_readme(self, path):
        with open(path, encoding="utf-8") as fh:
            for i, line in enumerate(fh, 1):
                line = line.rstrip("\n")
                m = TYPE_DECL_RE.match(line)
                if m:
                    self.types[nfc(m.group("folder"))] = m.group("desc")
                    continue
                m = DETAIL_DECL_RE.match(line)
                if m:
                    self.detail_keys[m.group("key")] = m.group("desc")
                    continue
                m = REL_DECL_RE.match(line)
                if m and not m.group("rel").endswith(".md"):
                    rel = m.group("rel")
                    self.rels[rel] = m.group("rest")
                    ends = REL_ENDS_RE.match(m.group("rest"))
                    if ends:
                        (src, joined_src), (dst, joined_dst) = side_folders(ends.group("src")), side_folders(ends.group("dst"))
                        self.rel_ends[rel] = (set(map(nfc, src)), set(map(nfc, dst)))
                        if joined_src or joined_dst:
                            self.problem("warning", os.path.relpath(path, self.root), i,
                                         "put each folder in its own backticks: `a/` `b/`, not `a/ b/`")
                        if ends.group("arrow") == "<->":
                            self.symmetric.add(rel)
                    continue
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
        target = nfc(m.group("target").strip())
        where = os.path.relpath(path, self.root)
        if target in self.index:
            self.problem("warning", where, i, "[[%s]] is listed in the index more than once" % target)
        self.index[target] = (where, i, m.group("rest"))

    def _load_node(self, node_id, path):
        node = Node(node_id, path)
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().split("\n")
        node.line_count = len([l for l in lines if l.strip()])
        for line in lines:
            if line.startswith("# ") and node.title is None:
                node.title = line[2:].strip()
            elif line.startswith("## ") or line.startswith("- "):
                break
            elif line.strip() and node.title is not None:
                node.summary.append(line.strip())
        self._load_facts(node, path, lines)
        self.nodes[node_id] = node

    def _load_facts(self, node, path, lines=None):
        """Facts are the `- ` lines above the file's first `## ` heading; the rest is free text."""
        if lines is None:
            with open(path, encoding="utf-8") as fh:
                lines = fh.read().split("\n")
        in_notes = False
        for i, line in enumerate(lines, 1):
            if line.startswith("## "):
                in_notes = True
            elif in_notes:
                node.notes.append(line)
            elif line.startswith("- "):
                node.facts.append(Fact(node, i, line, path))

    def problem(self, level, where, line_no, msg):
        self.problems.append((level, where, line_no, msg))

    # ---------- graph views ----------
    def edges(self, include_ended=True):
        """Relationships as (src, rel, dst, fact), read from the `->` lines.

        A `<->` line reads the same both ways; each file's line gives the link from that entity."""
        for node in self.nodes.values():
            for f in node.facts:
                if f.kind == "edge" and f.arrow in ("->", "<->") and (include_ended or f.current):
                    yield node.id, f.rel, f.target, f
        # Relationships that only exist as a `<-` line still count.
        for node in self.nodes.values():
            for f in node.facts:
                if f.kind == "edge" and f.arrow == "<-" and not self._has_forward(f.target, f.rel, node.id):
                    if include_ended or f.current:
                        yield f.target, f.rel, node.id, f

    def _has_forward(self, src, rel, dst):
        src_node = self.nodes.get(src)
        return bool(src_node) and any(f.kind == "edge" and f.arrow == "->" and f.rel == rel and f.target == dst
                                      for f in src_node.facts)

    def out(self, node_id, rel=None, current=True):
        return [(r, d, f) for s, r, d, f in self.edges(not current) if s == node_id and (rel is None or r == rel)]

    def into(self, node_id, rel=None, current=True):
        return [(r, s, f) for s, r, d, f in self.edges(not current) if d == node_id and (rel is None or r == rel)]

    # ---------- checks ----------
    def check(self, mirrored=True):
        """The rules in SPEC.md, "Rules a valid store follows". Musts are errors, shoulds are warnings."""
        rel_paths = {}
        rel_path = lambda p: rel_paths.setdefault(p, os.path.relpath(p, self.root))
        forward = defaultdict(list)   # (src, dst) -> facts with ->
        backward = defaultdict(list)  # (src, dst) -> facts with <-
        both_ways = defaultdict(list)  # (this, other) -> facts with <->
        names = defaultdict(list)
        folded = defaultdict(list)
        for node in self.nodes.values():
            where = rel_path(node.path)
            folded[node.id.casefold()].append(node.id)
            if node.title is None:
                self.problem("error", where, 1, "no '# Title' line")
            elif not node.title:
                self.problem("error", where, 1, "empty '# ' title")
            if self.types and node.type_folder not in self.types:
                self.problem("error", where, 1, "folder '%s/' is not declared in README.md" % node.type_folder)
            if node.id not in self.index and not node.merged_into():
                self.problem("error", where, 1, "not listed in the index")
            if node.id != node.id.lower():
                self.problem("warning", where, 1, "key has upper-case letters")
            if node.line_count > THING_LINES:
                self.problem("warning", where, 1, "file has %d lines; consider splitting it" % node.line_count)
            for f in node.facts:
                where = rel_path(f.path)
                self._check_dates(f, where)
                if f.kind == "name":
                    names[f.value.casefold()].append(node.id)
                if f.kind == "note" and LOOKS_LIKE_EDGE_RE.search(f.text):
                    self.problem("warning", where, f.line_no,
                                 "looks like a relationship but cannot be read as one; check the brackets at the end")
                for link in ANY_LINK_RE.finditer(f.text):
                    target = nfc(link.group("target").strip())
                    if target not in self.files:
                        self.problem("error", where, f.line_no, "link [[%s]] has no file %s.md" % (target, target))
                    elif link.group("target").strip() != target:
                        self.problem("warning", where, f.line_no, "link is not in Unicode composed form (NFC)")
                if f.kind != "edge" or f.target not in self.nodes:
                    continue
                if self.rels and f.rel not in self.rels:
                    self.problem("error", where, f.line_no, "relationship '%s' is not declared in README.md" % f.rel)
                tgt_folder = f.target.split("/")[0]
                if f.rel in self.symmetric and f.arrow != "<->":
                    self.problem("warning", where, f.line_no,
                                 "'%s' reads the same both ways; write it with <-> in both files" % f.rel)
                if f.arrow == "<->" and f.rel in self.rels and f.rel not in self.symmetric:
                    self.problem("warning", where, f.line_no,
                                 "'%s' is written with <-> but README.md declares it with ->" % f.rel)
                if f.rel in self.rel_ends and f.arrow == "<->":
                    srcs, dsts = self.rel_ends[f.rel]
                    if not ((node.type_folder in srcs and tgt_folder in dsts) or
                            (node.type_folder in dsts and tgt_folder in srcs)):
                        self.problem("error", where, f.line_no, "'%s' joins %s and %s, not %s and %s"
                                     % (f.rel, " or ".join(sorted(srcs)), " or ".join(sorted(dsts)),
                                        node.type_folder, tgt_folder))
                if f.rel in self.rel_ends and f.arrow == "->":
                    srcs, dsts = self.rel_ends[f.rel]
                    if node.type_folder not in srcs:
                        self.problem("error", where, f.line_no, "'%s' should start from %s, not %s"
                                     % (f.rel, " or ".join(sorted(srcs)), node.type_folder))
                    if tgt_folder not in dsts:
                        self.problem("error", where, f.line_no, "'%s' should point to %s, not %s"
                                     % (f.rel, " or ".join(sorted(dsts)), tgt_folder))
                if f.arrow == "->":
                    forward[(node.id, f.target)].append(f)
                elif f.arrow == "<-":
                    backward[(f.target, node.id)].append(f)
                else:
                    both_ways[(node.id, f.target)].append(f)
        # Every -> needs a matching <- in the other file, and the other way round.
        # A store that writes each relationship once (mirrored=False) skips this check.
        if not mirrored:
            forward, backward, both_ways = {}, {}, {}
        for (src, dst), facts in forward.items():
            for f in facts:
                if not any(b.rel == f.rel and b.mirror_key() == f.mirror_key() for b in backward.get((src, dst), [])):
                    other = [b for b in backward.get((src, dst), []) if b.rel == f.rel]
                    msg = ("line differs from its mirror in %s line %d" % (rel_path(other[0].path), other[0].line_no)) \
                        if other else ("missing mirror line in %s.md: '- %s <- [[%s]]'" % (dst, f.rel, src))
                    self.problem("error", rel_path(f.path), f.line_no, msg)
        for (src, dst), facts in backward.items():
            for b in facts:
                if not any(f.rel == b.rel for f in forward.get((src, dst), [])):
                    self.problem("error", rel_path(b.path), b.line_no,
                                 "missing mirror line in %s.md: '- %s -> [[%s]]'" % (src, b.rel, dst))
        # A <-> line needs the same <-> line, pointing back, in the other file.
        for (this, other_id), facts in both_ways.items():
            for f in facts:
                back = [g for g in both_ways.get((other_id, this), []) if g.rel == f.rel]
                if not any(g.mirror_key() == f.mirror_key() for g in back):
                    msg = ("line differs from its mirror in %s line %d" % (rel_path(back[0].path), back[0].line_no)) \
                        if back else ("missing mirror line in %s.md: '- %s <-> [[%s]]'" % (other_id, f.rel, this))
                    self.problem("error", rel_path(f.path), f.line_no, msg)
        for target, (where, line_no, _) in self.index.items():
            if target not in self.nodes:
                self.problem("error", where, line_no, "index lists [[%s]] but there is no file %s.md" % (target, target))
        for keys in folded.values():
            if len(keys) > 1:
                self.problem("error", "", 0, "keys differ only in case: %s" % ", ".join(sorted(keys)))
        for name, ids in names.items():
            if len(set(ids)) > 1:
                self.problem("note", "", 0, "alternative name '%s' is used by %s" % (name, ", ".join(sorted(set(ids)))))
        return self.problems

    def _check_dates(self, f, where):
        d = f.details
        for note in f.detail_notes:
            self.problem("warning", where, f.line_no, note)
        for bad in f.bad_dates:
            self.problem("error", where, f.line_no, "'%s' is not a date like 2024-06-30" % bad)
        if f.bad_dates:
            return
        try:
            if d.get("from") and d.get("until") and first_day(d["from"]) > last_day(d["until"]):
                self.problem("error", where, f.line_no, "starts after it ends")
            if f.wrong and not f.ended:
                self.problem("error", where, f.line_no, "a fact marked ! must be struck out")
            if d.get("open") and f.ended and not f.wrong:
                self.problem("error", where, f.line_no, "a struck-out fact cannot have an open end (/..) unless it is marked !")
            if d.get("until") and not d.get("on") and not f.ended and last_day(d["until"]) < self.today:
                self.problem("warning", where, f.line_no, "end date has passed but the fact is not struck out")
        except Refused as why:
            self.problem("error", where, f.line_no, str(why))

    # ---------- repair ----------
    def fix(self, mirrored=True):
        """Add missing mirror lines and index lines. Returns a list of changes."""
        changes = []
        for node in list(self.nodes.values()):
            for f in node.facts:
                if not mirrored or f.kind != "edge" or f.target not in self.nodes:
                    continue
                other = self.nodes[f.target]
                want_arrow = MIRROR_ARROW[f.arrow]
                if any(g.kind == "edge" and g.arrow == want_arrow and g.rel == f.rel and g.target == node.id
                       for g in other.facts):
                    continue
                line = mirror_line(f, node.id)
                append_fact(other.path, line)
                other.facts.append(Fact(other, -1, line))
                changes.append("%s.md: %s" % (other.id, line))
        for n in sorted((n for n in self.nodes.values() if n.id not in self.index and not n.merged_into()),
                        key=lambda n: n.id):
            path, line = self._add_to_index(n)
            changes.append("%s: %s" % (os.path.relpath(path, self.root), line))
        return changes

    def _add_to_index(self, node):
        """Add an index line for an entity in the file where this store keeps its type's index.

        - Small store: under the `### <folder>` heading in README.md, added if missing.
        - Index split by type: in `<folder>/_index.md`, created (with a line in README.md) if missing.
        - Index split into parts: in the part whose first key comes at or before this key.
          Alternative names also go in `<folder>/_index.md`.
        A folder that still has an `index.md` from before 0.7 keeps using it.
        Returns the file changed and the line added."""
        folder, name = node.id.split("/", 1)
        others = node.other_names()
        line = index_line(node)
        readme = os.path.join(self.root, "README.md")
        folder_path = os.path.join(self.root, folder)
        old = os.path.exists(os.path.join(folder_path, "index.md")) and \
            not os.path.exists(os.path.join(folder_path, "_index.md"))
        stem = "index" if old else "_index"
        type_index = os.path.join(folder_path, stem + ".md")
        parts = [f for f in os.listdir(folder_path) if re.match(r"^%s-\d+\.md$" % stem, f)]
        if parts and os.path.exists(type_index):
            with open(type_index, encoding="utf-8") as fh:
                listed = [m for m in (PART_RE.match(l.rstrip("\n")) for l in fh) if m]
            before = [m for m in listed if nfc(m.group("target")) <= name]
            chosen = (before[-1] if before else listed[0]).group("file") if listed else folder + "/" + sorted(parts)[0]
            for other in others:
                insert_sorted(type_index, "- %s = [[%s]]" % (other, node.id), node.id, OTHER_NAME_RE)
            target = os.path.join(self.root, chosen)
        elif os.path.exists(type_index):
            target = type_index
        elif self.index_files:  # other types keep their index in their own folder, so this one does too
            new_index_file(type_index, folder)
            insert_sorted(readme, "- `%s/%s.md`" % (folder, stem), "%s/%s.md" % (folder, stem), POINTER_RE)
            self.index_files.append(type_index)
            target = type_index
        else:
            insert_sorted(readme, line, node.id, INDEX_RE, sub="### " + folder)
            return readme, line
        insert_sorted(target, line, node.id, INDEX_RE)
        return target, line

    # ---------- reading by question ----------
    def lookup(self, ref):
        """The key for a key, a link or a name. Follows a merged entity to the one that holds its facts."""
        ref = nfc(ref.strip())
        if ref.startswith("[[") and ref.endswith("]]"):
            ref = ref[2:-2]
        seen = set()
        while ref in self.nodes and self.nodes[ref].merged_into() and ref not in seen:
            seen.add(ref)
            ref = self.nodes[ref].merged_into()
        if ref in self.nodes:
            return ref
        want = ref.casefold()
        tails = sorted(k for k in self.nodes if "/" not in ref and k.split("/", 1)[1] == ref
                       and not self.nodes[k].merged_into())
        if len(tails) == 1:
            return tails[0]
        found = sorted(n.id for n in self.nodes.values() if not n.merged_into()
                       and want in [x.casefold() for x in [n.title or ""] + n.other_names()])
        if len(found) == 1:
            return found[0]
        if found:
            raise Refused("'%s' could be any of: %s" % (ref, ", ".join(found)))
        raise Refused("no entity '%s'; look in the index, including alternative names" % ref)

    def bounds(self, f):
        """When a fact was true, as far as its dates say: (earliest start, latest start, earliest end, latest end).

        A year or a month in a date is the whole of it. A fact that is not struck out is true today; a struck-out
        one ended before today. Without dates, the store does not say when either began or ended."""
        d, today = f.details, self.today
        if d.get("on"):                                     # an occurrence on one day, month or year
            return first_day(d["on"]), first_day(d["on"]), last_day(d["on"]), last_day(d["on"])
        if not d.get("range") or d["range"] == "/":
            return (DAWN, today, today, NEVER) if f.current else (DAWN, day_before(today), DAWN, day_before(today))
        start = first_day(d["from"]) if d.get("from") else None
        if d.get("until"):
            e1 = e2 = last_day(d["until"])
        elif d.get("open"):                                 # no end planned
            e1 = e2 = NEVER
        elif f.current:                                     # ends on a day not yet known
            e1, e2 = max(today, start or today), NEVER
        else:                                               # ended on a day not known
            e1, e2 = start or DAWN, day_before(today)
        if start:
            return start, start, e1, e2
        return DAWN, (min(e2, today) if f.current else e2), e1, e2

    def status(self, f, a, b, mode="overlap"):
        """Whether a fact matches the period from day a to day b: 2 certainly, 1 possibly, 0 not.

        overlap     true on some day of the period
        throughout  true on every day of the period
        started     began in the period; needs a recorded start
        ended       ended, or is planned to end, in the period; needs a recorded or bounded end"""
        if f.wrong:
            return 0
        if mode in ("started", "ended") and not (f.details.get("range") or f.details.get("on")):
            return 0
        s1, s2, e1, e2 = self.bounds(f)
        if mode == "overlap":
            yes, no = s2 <= b and e1 >= a, s1 > b or e2 < a
        elif mode == "throughout":
            yes, no = s2 <= a and e1 >= b, s1 > a or e2 < b
        elif mode == "started":
            yes, no = a <= s1 and s2 <= b, s1 == DAWN or s2 < a or s1 > b
        else:
            yes, no = a <= e1 and e2 <= b, e2 == NEVER or e2 < a or e1 > b
        return 0 if no else 2 if yes else 1

    def holds(self, f, day):
        """Whether a fact was certainly true on `day` (YYYY-MM-DD)."""
        return self.status(f, day, day) == 2

    def _rank(self, f, when):
        """How a fact counts for a query: a dated occurrence counts when no period was asked for."""
        a, b, mode, asked = when
        if not asked and f.details.get("on") and not f.wrong:
            return 2
        return self.status(f, a, b, mode)

    def _prop_rank(self, key, spec, when):
        """The best rank of an entity's property, 'key' or 'key=value', in the period."""
        k, _, v = spec.partition("=")
        node = self.nodes.get(key)
        return max([self._rank(f, when) for f in node.facts if f.kind == "prop" and f.key == k
                    and (not v or f.value.casefold() == v.strip().casefold())] if node else [], default=0)

    def query(self, name=None, folder=None, prop=None, rel=None, to=None, frm=None, on=None,
              transitive=False, depth=None, within=None, to_prop=None, from_prop=None,
              count_in=None, count_out=None, min_count=None, sort=None, top=None, during=None, mode="overlap"):
        """Entities that match every filter. Returns [(node, [lines that matched])].

        name        text in the name, an alternative name or the key
        folder      the type folder
        prop        'key' or 'key=value': a property that held on the day
        rel         a relationship name; with `to`, entities that have it towards any of those entities;
                    with `frm`, entities that any of those entities has it towards.
                    Without `rel`, `to` and `frm` match any relationship
        to, frm     keys or names, one or several separated by commas
        transitive  follow `rel` through any number of steps from `to` or `frm`, not just one
        depth       at most this many steps (implies transitive)
        within      only these entities: keys or names, separated by commas
        to_prop     keep entities that have `rel` towards an entity with this property ('key' or 'key=value')
        from_prop   keep entities that an entity with this property has `rel` towards
        count_in    count the relationships with this name that point at each entity (count_out: that start from it)
        min_count, sort ('count'), top   keep entities with at least this count; order by count, then key; keep the first few
                    The counts are in self.counts, by key, after the query.
        during      a period in the spec's notation: '2024', '2024-03', '2024-01-01/2024-12-31', '2025-03/..';
                    default today. Dated occurrences count when no period is given.
        on          the same as `during` with one day, month or year
        mode        'overlap' (true at some time in the period), 'throughout', 'started' or 'ended'
                    Entities that only possibly match, because a date is not known, are in self.possible
                    as [(node, [lines])] after the query; counts include only certain matches."""
        if on and during:
            raise Refused("give --during or --on, not both")
        if mode not in ("overlap", "throughout", "started", "ended"):
            raise Refused("unknown mode '%s'" % mode)
        text = during or on
        if mode in ("started", "ended") and not text:
            raise Refused("--started and --ended need --during or --on")
        a, b = period(text) if text else (self.today, self.today)
        when = (a, b, mode, bool(text))
        group = lambda text: {self.lookup(x) for x in text.split(",") if x.strip()} if text else None  # noqa: E731
        to, frm, within = group(to), group(frm), group(within)
        if depth is not None:
            if depth < 1:
                raise Refused("--depth is at least 1")
            transitive = True
        if top is not None and top < 0:
            raise Refused("--top is at least 0")
        if min_count is not None and min_count < 0:
            raise Refused("--min-count is at least 0")
        if transitive and not (rel and bool(to) != bool(frm)):
            raise Refused("--transitive follows one relationship from --to or from --from: give --rel and one of them")
        if transitive and (to_prop or from_prop):
            raise Refused("--to-prop and --from-prop look at one step; they do not go with --transitive")
        if (to_prop or from_prop) and not rel:
            raise Refused("--to-prop and --from-prop need --rel")
        if count_in and count_out:
            raise Refused("count one direction: --count-in or --count-out")
        counting = count_in or count_out
        if (min_count is not None or sort or top is not None) and not counting:
            raise Refused("--min-count, --sort and --top work on a count: give --count-in or --count-out")
        if sort not in (None, "count"):
            raise Refused("--sort can only be 'count'")
        by_src, by_dst = defaultdict(list), defaultdict(list)   # entity -> (rel, other end, fact)
        if rel or to or frm:
            for s, r, d, f in self.edges(include_ended=True):
                if not rel or r == rel:
                    by_src[s].append((r, d, f))
                    by_dst[d].append((r, s, f))
        counts = Counter()
        if counting:
            for s, r, d, f in self.edges(include_ended=True):
                if r == (count_in or count_out) and self._rank(f, when) == 2:
                    counts[d if count_in else s] += 1
        reached = {}                  # entity -> (rank, the line through which the search found it)
        if transitive:                # every step must hold in the period; a possible step makes the rest possible
            steps = by_dst if to else by_src
            for least in (2, 1):
                seen, frontier = set(to or frm), set(to or frm)
                for _ in range(depth or len(self.nodes)):
                    nxt = set()
                    for n in sorted(frontier):
                        for r, other, f in steps.get(n, []):
                            if other not in seen and self._rank(f, when) >= least:
                                seen.add(other)
                                nxt.add(other)
                                reached.setdefault(other, (least, f))
                    frontier = nxt
                    if not frontier:
                        break
        out, possible = [], []
        for node in sorted(self.nodes.values(), key=lambda n: n.id):
            if node.merged_into() or (within is not None and node.id not in within):
                continue
            if folder and node.type_folder != nfc(folder).rstrip("/"):
                continue
            if counting and counts[node.id] < (min_count or 0):
                continue
            why, rank = [], 2
            if name:
                names = [node.id, node.title or ""] + node.other_names()
                if not any(nfc(name).casefold() in x.casefold() for x in names):
                    continue
            if prop:
                k, _, v = prop.partition("=")
                hit = [(self._rank(f, when), f) for f in node.facts if f.kind == "prop" and f.key == k
                       and (not v or f.value.casefold() == v.strip().casefold())]
                hit = [(r, f) for r, f in hit if r]
                if not hit:
                    continue
                rank = min(rank, max(r for r, f in hit))
                why += [f.text for r, f in hit]
            if transitive:
                if node.id not in reached:
                    continue
                rank = min(rank, reached[node.id][0])
                why.append(reached[node.id][1].text)
            elif rel or to or frm:
                if to or to_prop or not (frm or from_prop):   # it has the relationship, towards one of `to` if given
                    hit = [(min(self._rank(f, when), self._prop_rank(d, to_prop, when) if to_prop else 2), f)
                           for r, d, f in by_src.get(node.id, []) if not to or d in to]
                    rank, why = self._keep(hit, rank, why)
                    if not rank:
                        continue
                if frm:             # one of `frm` has the relationship towards it
                    hit = [(self._rank(f, when), f) for src in sorted(frm) for r, d, f in by_src.get(src, [])
                           if d == node.id]
                    rank, why = self._keep(hit, rank, why)
                    if not rank:
                        continue
                if from_prop:       # an entity with the property has the relationship towards it
                    hit = [(min(self._rank(f, when), self._prop_rank(s, from_prop, when)), f)
                           for r, s, f in by_dst.get(node.id, [])]
                    rank, why = self._keep(hit, rank, why)
                    if not rank:
                        continue
            (out if rank == 2 else possible).append((node, why))
        if sort:
            out.sort(key=lambda item: (-counts[item[0].id], item[0].id))
        if top is not None:
            out = out[:top]
        self.counts, self.possible = counts, possible
        return out

    @staticmethod
    def _keep(hit, rank, why):
        """Fold one filter's (rank, fact) hits into the entity's rank and its matching lines."""
        hit = [(r, f) for r, f in hit if r]
        if not hit:
            return 0, why
        return min(rank, max(r for r, f in hit)), why + [f.text for r, f in hit]

    # ---------- changing ----------
    def node(self, ref):
        return self.nodes[self.lookup(ref)]

    def declared_props(self, folder):
        """Property names a README lists for a type, as in 'Properties: `role`, `level` (junior, senior)'."""
        desc = self.types.get(folder, "")
        m = re.search(r"Properties:\s*(.*)", desc)
        return set(re.findall(r"`([^`]+)`", re.sub(r"\([^)]*\)", "", m.group(1)))) if m else set()

    def add_entity(self, folder, name, summary, akas=(), props=(), key=None, force=False):
        """Create an entity file and its index entry. Returns the key and a list of (file, line) written."""
        one_line(name, "a name")
        one_line(summary, "the summary")
        folder, name, summary = nfc(folder).rstrip("/"), nfc(name.strip()), summary.strip()
        if self.types and folder not in self.types:
            raise Refused("'%s/' is not a type in README.md; declare it first. Types: %s"
                          % (folder, ", ".join(sorted(self.types))))
        if not name or not summary:
            raise Refused("an entity needs a name and a one-line summary")
        for text in [name] + list(akas):
            one_line(text, "a name")
            if ": " in text or " = " in text:
                raise Refused("a name cannot contain ': ' or ' = ': '%s'" % text)
        for n in self.nodes.values():
            same = [x for x in [n.title or ""] + n.other_names() if x.casefold() in [name.casefold()] + [a.casefold() for a in akas]]
            if same and not force:
                raise Refused("[[%s]] already has the name '%s'; use it, or pass --force to add a separate entity"
                              % (n.id, same[0]))
        key = nfc(key) if key else "%s/%s" % (folder, make_key(name))
        if not key.startswith(folder + "/") or key.count("/") != 1 or "." in key or not key.split("/")[1] or key.split("/")[1].startswith("_"):
            raise Refused("'%s' is not a key under %s/" % (key, folder))
        if key.casefold() in [k.casefold() for k in list(self.nodes) + list(self.files)]:
            raise Refused("key %s is taken; pass --key with a distinguishing word, such as %s-2"
                          % (key, key))
        known = self.declared_props(folder)
        lines = ["# " + name, summary, ""]
        warnings = []
        lines += ["- aka = " + a for a in akas]
        for p in props:
            k, sep, v = p.partition("=")
            one_line(k, "a property name")
            one_line(v, "a property value")
            k, v = k.strip(), v.strip()
            if not sep or not PROP_KEY_RE.fullmatch(k) or not v:
                raise Refused("a property is key=value, with no spaces or ':' in the key: '%s'" % p)
            if known and k not in known:
                warnings.append("property '%s' is not listed for %s/ in README.md" % (k, folder))
            lines.append("- %s: %s" % (k, v))
        path = os.path.join(self.root, key + ".md")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        write_text(path, "\n".join(lines).rstrip("\n") + "\n")
        self.files[key] = path
        self._load_node(key, path)
        index_file, line = self._add_to_index(self.nodes[key])
        return key, [(os.path.relpath(path, self.root), "# " + name), (os.path.relpath(index_file, self.root), line)], warnings

    def add_link(self, src, rel, dst, details, mirrored=True):
        """Write a relationship at both ends. `details` is a dict from make_details."""
        a, b = self.lookup(src), self.lookup(dst)
        if a == b:
            raise Refused("an entity cannot link to itself")
        if self.rels and rel not in self.rels:
            raise Refused("'%s' is not a relationship in README.md. Declared: %s" % (rel, ", ".join(sorted(self.rels))))
        fa, fb = a.split("/")[0], b.split("/")[0]
        if rel in self.rel_ends:
            srcs, dsts = self.rel_ends[rel]
            forward = fa in srcs and fb in dsts
            if rel in self.symmetric:
                forward = forward or (fa in dsts and fb in srcs)
            if not forward:
                hint = ""
                if fb in srcs and fa in dsts:
                    hint = "; the other way round fits: add link %s %s %s" % (b, rel, a)
                raise Refused("'%s' joins %s to %s, not %s to %s%s" % (
                    rel, " or ".join(sorted(srcs)), " or ".join(sorted(dsts)), fa, fb, hint))
        if "!" in details:
            raise Refused("a new fact cannot be marked !; that marks a fact that was never true")
        arrow = "<->" if rel in self.symmetric else "->"
        text = edge_line(rel, arrow, b, False, details)
        for f in self.nodes[a].facts:
            if f.kind == "edge" and f.rel == rel and f.target == b and f.arrow in ("->", "<->") \
                    and not f.ended and render_details(f.details) == render_details(details):
                raise Refused("already recorded: %s (%s line %d)" % (f.text, os.path.relpath(f.path, self.root), f.line_no))
        edits = [(self.nodes[a].path, text)]
        if mirrored:
            edits.append((self.nodes[b].path, edge_line(rel, MIRROR_ARROW[arrow], a, False, details)))
        for path, line in edits:
            append_fact(path, line)
        return [(os.path.relpath(p, self.root), l) for p, l in edits]

    def _find_edge(self, src, rel, dst, need_open, mirrored, start=None):
        if start is not None and not valid_date(start):
            raise Refused("'%s' is not a date like 2024-06-30" % start)
        a, b = self.lookup(src), self.lookup(dst)
        pairs = [(a, b), (b, a)] if rel in self.symmetric else [(a, b)]
        for x, y in pairs:
            found = [f for f in self.nodes[x].facts if f.kind == "edge" and f.rel == rel and f.target == y
                     and f.arrow in ("->", "<->") and not f.wrong and (f.current or not need_open)
                     and (start is None or f.details.get("from") == start)]
            if len(found) > 1:
                raise Refused("more than one line matches; give --from with the start date, exactly as written, to pick one:\n  " + "\n  ".join(f.text for f in found))
            if found:
                f = found[0]
                mirror = [g for g in self.nodes[y].facts if g.kind == "edge" and g.rel == rel and g.target == x
                          and g.arrow == MIRROR_ARROW[f.arrow] and g.mirror_key() == f.mirror_key()]
                if mirrored and not mirror:
                    raise Refused("the other end of '%s' is missing or differs; run 'fix' or 'check' first" % f.text)
                return f, (mirror[0] if mirror else None)
        raise Refused("no %s relationship %s %s %s%s" % ("current" if need_open else "such", a, rel, b,
                                                         (" starting " + start) if start else ""))

    def end_link(self, src, rel, dst, until=None, mirrored=True, start=None):
        """Strike out a relationship at both ends and record its last day, or leave the end empty if unknown.
        `start`, if given, is the recorded start date that picks one line when several match."""
        f, g = self._find_edge(src, rel, dst, True, mirrored, start=start)
        d = dict(f.details)
        if f.details.get("on"):
            raise Refused("a single-date fact is a record of what happened; it is not ended")
        d["range"] = ended_range(f.details, until)
        return self._rewrite_edge(f, g, True, d)

    def correct_link(self, src, rel, dst, reason, mirrored=True, start=None):
        """Mark a relationship as never true at both ends: struck out, dates kept, '! reason' added.
        `start`, if given, is the recorded start date that picks one line when several match."""
        f, g = self._find_edge(src, rel, dst, False, mirrored, start=start)
        if not reason.strip():
            raise Refused("say why it was wrong")
        d = dict(f.details)
        d["!"] = reason.strip()
        return self._rewrite_edge(f, g, True, d)

    def _rewrite_edge(self, f, g, ended, details):
        edits = [(f.path, f.line_no, edge_line(f.rel, f.arrow, f.target, ended, details))]
        if g is not None:
            edits.append((g.path, g.line_no, edge_line(g.rel, g.arrow, g.target, ended, details)))
        for path, n, line in edits:
            replace_line(path, n, line)
        return [(os.path.relpath(p, self.root), l) for p, _, l in edits]

    def set_prop(self, key, prop, value, start=None, old=None, add=False):
        """Give a property a new value. The current value is struck out and ends the day before `start`."""
        node = self.node(key)
        one_line(value, "a property value")
        value = value.strip()
        if not value or not PROP_KEY_RE.fullmatch(prop):
            raise Refused("a property has a name without spaces, ':' or '=', and a one-line value")
        if start and not valid_date(start):
            raise Refused("'%s' is not a date like 2024-06-30" % start)
        cur = [f for f in node.facts if f.kind == "prop" and f.key == prop and f.current and not f.wrong]
        if any(f.value == value for f in cur):
            raise Refused("%s already has %s: %s" % (node.id, prop, value))
        known = self.declared_props(node.type_folder)
        note = ["property '%s' is not listed for %s/ in README.md" % (prop, node.type_folder)] \
            if known and prop not in known else []
        written = []
        if cur and not add:
            pick = [f for f in cur if f.value == old] if old else cur
            if len(pick) != 1:
                raise Refused("%s has %d current values for %s; say which to end with --old VALUE, or use --add:\n  %s"
                              % (node.id, len(cur), prop, "\n  ".join(f.text for f in cur)))
            f = pick[0]
            if f.details.get("on"):
                raise Refused("that value is a dated record; use --add to keep it and add another")
            until = day_before(start) if start else None
            d = dict(f.details)
            rng = ended_range(f.details, until)
            if rng == "/":
                d.pop("range", None)
            else:
                d["range"] = rng
            replace_line(f.path, f.line_no, prop_line(prop, f.value, True, d))
            written.append((os.path.relpath(f.path, self.root), prop_line(prop, f.value, True, d)))
        d = {"range": start + "/.."} if start else {}
        line = prop_line(prop, value, False, d)
        append_fact(node.path, line)
        written.append((os.path.relpath(node.path, self.root), line))
        return written, note

    def rename(self, key, new_name):
        """Change the name line, keep the old name as an alternative name and update the index entry.
        Refuse to promote an existing alternative name: the store rules do not define that operation."""
        node = self.node(key)
        one_line(new_name, "a name")
        new_name = nfc(new_name.strip())
        old = node.title
        if not new_name:
            raise Refused("an entity needs a name")
        if ": " in new_name or " = " in new_name:
            raise Refused("a name cannot contain ': ' or ' = '")
        if new_name.casefold() == (old or "").casefold():
            raise Refused("that is already its name")
        for n in self.nodes.values():
            if n.id != node.id and new_name.casefold() in [x.casefold() for x in [n.title or ""] + n.other_names()]:
                raise Refused("[[%s]] already has the name '%s'" % (n.id, new_name))
        promoted = [f for f in node.facts if f.kind == "name" and f.current
                    and f.value.casefold() == new_name.casefold()]
        if promoted:
            raise Refused("'%s' is already an alternative name; promoting it is not defined by the store rules" % new_name)
        with open(node.path, encoding="utf-8") as fh:
            lines = fh.read().split("\n")
        at = next(i for i, l in enumerate(lines) if l.startswith("# "))
        lines[at] = "# " + new_name
        write_text(node.path, "\n".join(lines))
        written = [(os.path.relpath(node.path, self.root), "# " + new_name)]
        if old and old.casefold() not in [x.casefold() for x in node.other_names()]:
            line = "- aka = " + old
            append_fact(node.path, line)
            written.append((os.path.relpath(node.path, self.root), line))
        fresh = Store(self.root, self.today)
        n = fresh.nodes[node.id]
        if node.id in self.index:
            where, line_no, _ = self.index[node.id]
            line = index_line(n)
            replace_line(os.path.join(self.root, where), line_no, line)
            written.append((where, line))
        return written


MIRROR_ARROW = {"->": "<-", "<-": "->", "<->": "<->"}


class Refused(Exception):
    """A change the tool will not make, with the reason."""


def index_line(node):
    """The index entry for an entity: link, name, alternative names, summary."""
    line = "- [[%s]] %s%s" % (node.id, node.title or node.id, "".join(" = " + n for n in node.other_names()))
    return line + (": " + node.summary[0] if node.summary else "")


def make_key(name):
    """The file name for a name, by the rule in the README template: lowercase; spaces, _, . and
    / \\ : * ? " < > | become -; other punctuation goes; accents and scripts stay."""
    out = []
    for ch in nfc(name).lower():
        if ch == "-" or ch in " _./\\:*?\"<>|":
            out.append("-")
        elif unicodedata.category(ch)[0] not in "PS":
            out.append(ch)
    return nfc(re.sub(r"-+", "-", "".join(out)).strip("-"))


def day_before(text):
    try:
        return (datetime.date.fromisoformat(first_day(text)) - datetime.timedelta(days=1)).isoformat()
    except (ValueError, OverflowError):
        raise Refused("there is no day before %s" % text)


def ended_range(details, until):
    """The range for a fact that ends: its start, then the last day it was true ('' if unknown)."""
    start = details.get("from") if details.get("range") else None
    if until:
        if not valid_date(until):
            raise Refused("'%s' is not a date like 2024-06-30" % until)
        if start and first_day(start) > last_day(until):
            raise Refused("it would end (%s) before it starts (%s)" % (until, start))
    return "%s/%s" % (start or "", until or "")


def make_details(start=None, until=None, text=None):
    """Details for a new fact from --from, --until and --details 'role: reviewer, met at university'."""
    if text:
        one_line(text, "details")
    d, bad, notes = parse_details(text, lenient=True) if text else ({}, [], [])
    if bad:
        raise Refused("'%s' is not a date like 2024-06-30" % bad[0])
    if notes:
        raise Refused("; ".join(notes))
    if start or until:
        if d.get("range"):
            raise Refused("give dates with --from and --until, or inside --details, not both")
        for x in (start, until):
            if x and not valid_date(x):
                raise Refused("'%s' is not a date like 2024-06-30" % x)
        if start and until and first_day(start) > last_day(until):
            raise Refused("it would end (%s) before it starts (%s)" % (until, start))
        d["range"] = "%s/%s" % (start or "", until or "..")
    return d


def edge_line(rel, arrow, target, ended, details):
    body = "%s %s [[%s]]" % (rel, arrow, target)
    return "- " + ("~~%s~~" % body if ended else body) + _tail(details)


def prop_line(key, value, ended, details):
    body = "%s: %s" % (key, value)
    return "- " + ("~~%s~~" % body if ended else body) + _tail(details)


def _tail(details):
    text = render_details(details)
    return " (%s)" % text if text else ""


def write_text(path, text):
    """Write a file whole or not at all."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)


def replace_line(path, line_no, text):
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    lines[line_no - 1] = text
    write_text(path, "\n".join(lines))


def mirror_line(f, this_id):
    body = "%s %s [[%s]]" % (f.rel, MIRROR_ARROW[f.arrow], this_id)
    if f.ended:
        body = "~~%s~~" % body
    if f.details:
        body += " (%s)" % render_details(f.details)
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
        # With no existing fact, insert before free text rather than after it.
        insert_at = next((i for i, l in enumerate(lines) if l.startswith("## ")), len(lines))
        while insert_at > 0 and lines[insert_at - 1] == "":
            insert_at -= 1
    lines.insert(insert_at, line)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def new_index_file(path, folder):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("# %s\n\nEvery entity in `%s/`, one per line: link, name, alternative names and summary.\n" % (folder, folder))


def insert_sorted(path, line, key, pattern, sub=None):
    """Insert a line among the lines that match `pattern`, in the order of their `target` group.
    If those lines are not in order, add it after the last of them.

    With `sub`, only under that `### ` heading, which is added at the end of the file if missing."""
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().rstrip("\n").split("\n")
    start, end = 0, len(lines)
    if sub:
        head = next((i for i, l in enumerate(lines) if l.strip() == sub), None)
        if head is None:
            lines += ["", sub, "", line]
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
            return
        start = head + 1
        end = next((i for i in range(start, end) if lines[i].startswith("#")), end)
    entries = [(i, nfc(m.group("target"))) for i in range(start, end) for m in [pattern.match(lines[i])] if m]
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


def run_change(argv):
    """add, edit and query. After a change the store is checked again and any errors are printed."""
    import argparse
    p = argparse.ArgumentParser(prog="graphmd.py", description="graphmd: add, edit and query a store")
    p.add_argument("--write-once", action="store_true")
    p.add_argument("--today")
    p.add_argument("--no-check", action="store_true", default=False)
    sub = p.add_subparsers(dest="cmd", required=True)

    def command(parent, name, *args, **opts):
        c = parent.add_parser(name, **opts)
        c.add_argument("--write-once", action="store_true", default=argparse.SUPPRESS)
        c.add_argument("--today", default=argparse.SUPPRESS)
        c.add_argument("--no-check", action="store_true", default=argparse.SUPPRESS,
                       help="skip the check of the whole store after the change")
        c.add_argument("store")
        for a in args:
            c.add_argument(a)
        return c

    add = sub.add_parser("add").add_subparsers(dest="what", required=True)
    c = command(add, "entity", "folder", "name")
    c.add_argument("--summary", required=True)
    c.add_argument("--aka", action="append", default=[])
    c.add_argument("--prop", action="append", default=[], help="key=value")
    c.add_argument("--key", help="use this key when the derived one is taken")
    c.add_argument("--force", action="store_true", help="add even if the name is already used")
    c = command(add, "link", "src", "rel", "dst")
    c.add_argument("--from", dest="start")
    c.add_argument("--until")
    c.add_argument("--details", help="'role: reviewer, met at university'")

    edit = sub.add_parser("edit").add_subparsers(dest="what", required=True)
    c = command(edit, "end", "src", "rel", "dst")
    c.add_argument("--from", dest="start", help="recorded start date, to pick one line when several match")
    c.add_argument("--until", help="last day it was true; leave out if unknown")
    c = command(edit, "correct", "src", "rel", "dst")
    c.add_argument("--from", dest="start", help="recorded start date, to pick one line when several match")
    c.add_argument("--reason", required=True)
    c = command(edit, "set", "key", "prop", "value")
    c.add_argument("--from", dest="start", help="first day of the new value")
    c.add_argument("--old", help="which current value to end, if there are several")
    c.add_argument("--add", action="store_true", help="keep the current value and add another")
    command(edit, "rename", "key", "name")

    c = command(sub, "query")
    c.add_argument("--name")
    c.add_argument("--type")
    c.add_argument("--prop", help="key or key=value; a key alone matches any value")
    c.add_argument("--rel")
    c.add_argument("--to", help="entities with --rel towards this entity (several: separate with commas); without --rel, any relationship")
    c.add_argument("--from", dest="frm", help="entities that this entity has --rel towards (several: separate with commas); without --rel, any relationship")
    c.add_argument("--transitive", action="store_true",
                   help="follow --rel through any number of steps, not just one, from --to or --from")
    c.add_argument("--depth", type=int, help="at most this many steps (implies --transitive)")
    c.add_argument("--within", help="only these entities, separated by commas; '-' reads keys from standard input")
    c.add_argument("--to-prop", help="with --rel: keep entities whose relationship points at an entity with this property")
    c.add_argument("--from-prop", help="with --rel: keep entities that an entity with this property has the relationship towards")
    c.add_argument("--count-in", help="count the relationships with this name that point at each entity")
    c.add_argument("--count-out", help="count the relationships with this name that start from each entity")
    c.add_argument("--min-count", type=int, help="with a count: keep entities with at least this many")
    c.add_argument("--sort", choices=["count"], help="with a count: most first, ties by key")
    c.add_argument("--top", type=int, help="with a count: keep the first few after sorting")
    c.add_argument("--during", help="a period in the spec's notation: 2024, 2024-03, 2024-01-01/2024-12-31, 2025-03/..")
    c.add_argument("--on", help="a day, month or year instead of today: the same as --during with one date")
    m = c.add_mutually_exclusive_group()
    m.add_argument("--throughout", dest="mode", action="store_const", const="throughout",
                   help="true on every day of the period, not just some")
    m.add_argument("--started", dest="mode", action="store_const", const="started", help="began in the period")
    m.add_argument("--ended", dest="mode", action="store_const", const="ended", help="ended in the period")
    c.add_argument("--why", action="store_true", help="print the lines that matched")
    a = p.parse_args(argv[1:])
    mirrored = not a.write_once
    try:
        store = Store(a.store, a.today)
        if a.cmd == "query":
            within = a.within
            if within == "-":   # keys from another query's output: the first word of each line that is not indented
                within = ",".join(l.split()[0] for l in sys.stdin if l.strip() and not l.startswith(" "))
                if not within:
                    print("no keys on standard input", file=sys.stderr)
                    return 1
            hits = store.query(a.name, a.type, a.prop, a.rel, a.to, a.frm, a.on, a.transitive, a.depth, within,
                               a.to_prop, a.from_prop, a.count_in, a.count_out, a.min_count, a.sort, a.top,
                               during=a.during, mode=a.mode or "overlap")
            counted = a.count_in or a.count_out
            for node, why in hits:
                print("%s  %s%s%s" % (node.id, "count=%d  " % store.counts[node.id] if counted else "", node.title,
                                       ": " + node.summary[0] if node.summary else ""))
                if a.why:
                    for line in why:
                        print("    " + line)
            if store.possible:    # on stderr, so that a pipe into --within - takes only the certain matches
                print("possibly, because a date is not known:", file=sys.stderr)
                for node, why in store.possible:
                    print("  %s  %s" % (node.id, node.title), file=sys.stderr)
                    if a.why:
                        for line in why:
                            print("      " + line, file=sys.stderr)
            print("%d found%s" % (len(hits), ", %d possibly" % len(store.possible) if store.possible else ""),
                  file=sys.stderr)
            return 0 if hits else 1
        warnings = []
        if a.cmd == "add" and a.what == "entity":
            key, written, warnings = store.add_entity(a.folder, a.name, a.summary, a.aka, a.prop, a.key, a.force)
            print("added %s" % key)
        elif a.cmd == "add":
            written = store.add_link(a.src, a.rel, a.dst, make_details(a.start, a.until, a.details), mirrored)
        elif a.what == "end":
            written = store.end_link(a.src, a.rel, a.dst, a.until, mirrored, start=a.start)
        elif a.what == "correct":
            written = store.correct_link(a.src, a.rel, a.dst, a.reason, mirrored, start=a.start)
        elif a.what == "set":
            written, warnings = store.set_prop(a.key, a.prop, a.value, a.start, a.old, a.add)
        else:
            written = store.rename(a.key, a.name)
    except Refused as why:
        print("refused: %s" % why, file=sys.stderr)
        return 1
    for where, line in written:
        print("wrote  %s: %s" % (where, line))
    for w in warnings:
        print("warning  " + w)
    errors = [] if a.no_check else [x for x in Store(a.store, a.today).check(mirrored) if x[0] == "error"]
    for level, where, line_no, msg in errors:
        print("error  %s%s  %s" % (where, ":%d" % line_no if line_no else "", msg))
    return 1 if errors else 0


def main(argv):
    try:
        return _main(argv)
    except Refused as why:
        print("refused: %s" % why, file=sys.stderr)
        return 1


def _main(argv):
    # Global flags may come before the subcommand: --today takes a separate value, the rest do not.
    i = 1
    while i < len(argv) and argv[i].startswith("-"):
        i += 2 if argv[i] == "--today" else 1
    if i < len(argv) and argv[i] in ("add", "edit", "query"):
        return run_change(argv)
    mirrored = "--write-once" not in argv
    today = next((a.split("=", 1)[1] for a in argv if a.startswith("--today=")), None)
    argv = [a for a in argv if not a.startswith("--")]
    if len(argv) < 3 or argv[1] not in ("check", "stats", "show", "fix"):
        print(__doc__.strip())
        return 2
    store = Store(argv[2], today)
    cmd = argv[1]
    if cmd == "check":
        problems = store.check(mirrored)
        for level, where, line_no, msg in problems:
            loc = "%s:%d" % (where, line_no) if line_no else where
            print("%-7s %s  %s" % (level, loc, msg))
        errors = sum(1 for p in problems if p[0] == "error")
        warnings = sum(1 for p in problems if p[0] == "warning")
        notes = len(problems) - errors - warnings
        print("%d errors, %d warnings, %d entities%s" % (errors, warnings, len(store.nodes),
                                                       ", %d notes" % notes if notes else ""))
        return 1 if errors else 0
    if cmd == "stats":
        # A <-> link has a line in each file but is one relationship.
        edges = [e for e in store.edges() if e[3].arrow != "<->" or e[0] <= e[2]]
        print("entities: %d" % len(store.nodes))
        print("relationships: %d (%d current)" % (len(edges), sum(1 for e in edges if e[3].current)))
        print("properties: %d" % sum(1 for n in store.nodes.values() for f in n.facts if f.kind == "prop"))
        by_rel = defaultdict(int)
        for e in edges:
            by_rel[e[1]] += 1
        for rel, n in sorted(by_rel.items()):
            print("  %-14s %d" % (rel, n))
        return 0
    if cmd == "show":
        try:
            node = store.nodes[store.lookup(argv[3])]
        except Refused as why:
            print("no such entity: %s" % why)
            return 1
        print("# %s  (%s)" % (node.title, node.id))
        for r, d, f in store.out(node.id, current=False):
            print("  %s%s %s %s %s" % ("(ended) " if f.ended else "", r, f.arrow, d, render_details(f.details)))
        for r, s, f in store.into(node.id, current=False):
            if f.arrow != "<->":
                print("  %s%s <- %s %s" % ("(ended) " if f.ended else "", r, s, render_details(f.details)))
        return 0
    if cmd == "fix":
        for c in store.fix(mirrored):
            print("added  " + c)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
