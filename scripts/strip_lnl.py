#!/usr/bin/env python3
"""Read and remove the LnL customization commands in the build workflow files.

One parser serves both the migration (selection.py) and the removal, so a
command is removed only if every customization in it was understood. These
commands are recognized:

- `/bin/bash -c "$(curl ... CustomizationSelect.sh)" name name ...`
- `curl ... loopandlearn/customization/main/<file> | git apply ...`

Any other active command that refers to them is a problem and stops the run.
Commented-out commands are left alone.

Usage: strip_lnl.py <workflow file>...   removes the commands
"""

import json
import os
import re
import sys

BUILD_FILES = (".github/workflows/build_loop.yml", ".github/workflows/build_loop_auto.yml")
# Names CustomizationSelect.sh accepts for a customization.
ALIASES = {"2002": "profiles"}

MENTION = re.compile(r"CustomizationSelect\.sh|loopandlearn/customization/", re.I)
COMMENT = re.compile(r"(^|\s)#.*$")
SELECT = re.compile(r'(?:/bin/)?bash -c "\$\(curl\s[^|;&()]*/CustomizationSelect\.sh\)"((?:\s+[A-Za-z0-9_]+)*)')
PATCH = re.compile(
    r"curl\s[^|;&]*?https://(?:raw\.githubusercontent\.com/loopandlearn/customization/(?:refs/heads/)?main"
    r"|github\.com/loopandlearn/customization/raw/(?:refs/heads/)?main)"
    r"/([^\s\"'|]+)[\"']?(?:\s+-[A-Za-z]+)*\s*\|\s*git apply(?:\s+(?:-v|--verbose|--allow-empty|--whitespace=\w+|-))*")


def commands(lines):
    """Yield (first, last, text) per shell command, with continuation lines joined and comments cut."""
    first, parts = 0, []
    for i, line in enumerate(lines):
        code = COMMENT.sub("", line)
        more = code == line and line.rstrip().endswith("\\")
        parts.append(code.rstrip().rstrip("\\") if more else code)
        if not more or i == len(lines) - 1:
            yield first, i, " ".join(" ".join(parts).split())
            first, parts = i + 1, []


def parse(text, catalog):
    """Return (names, problems, text without the commands)."""
    known = {e["name"] for e in catalog["customizations"]}
    files = {v["file"]: v.get("provides", [e["name"]])
             for e in catalog["customizations"] for v in e["variants"]}
    lines = text.split("\n")
    names, problems, drop = [], [], set()
    for first, last, command in commands(lines):
        if not MENTION.search(command):
            continue
        select, patch = SELECT.fullmatch(command), PATCH.fullmatch(command)
        if select:
            for word in select.group(1).split():
                name = ALIASES.get(word, word)
                if name in known:
                    names.append(name)
                else:
                    problems.append(f"line {first + 1}: `{word}` is not available in this builder")
        elif patch and patch.group(1) in files:
            names += files[patch.group(1)]
        elif patch:
            problems.append(f"line {first + 1}: the patch `{patch.group(1)}` is not available in this builder")
        else:
            problems.append(f"line {first + 1}: this command is not recognized: `{command[:200]}`")
        drop.update(range(first, last + 1))
    return list(dict.fromkeys(names)), problems, "\n".join(l for i, l in enumerate(lines) if i not in drop)


def main(paths):
    catalog_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "catalog.json")
    with open(catalog_path, encoding="utf-8") as fh:
        catalog = json.load(fh)
    for path in paths:
        with open(path, encoding="utf-8", newline="") as fh:
            text = fh.read()
        names, problems, new = parse(text, catalog)
        if problems:
            for problem in problems:
                print(f"::error::{path} {problem}")
            return 1
        if new != text:
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(new)
        print(f"{path}: removed the commands for {', '.join(names) or 'no customizations'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
