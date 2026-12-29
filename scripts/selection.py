#!/usr/bin/env python3
"""Turn the Run workflow form inputs into the SELECTION value.

Reads the inputs as JSON from INPUTS_JSON and writes SELECTION to GITHUB_ENV.
Empty = status only. keep = update the installed set. Otherwise the ticked
boxes, in catalog order.

keep also migrates: if the branch's build_loop.yml or build_loop_auto.yml still
has the LnL customization commands (the ones the builder removes on publish),
their customizations become the selection, so keep installs them.
"""

import json
import os
import re
import sys

BUILD_FILES = (".github/workflows/build_loop.yml", ".github/workflows/build_loop_auto.yml")
# Names the old CustomizationSelect.sh accepted for a customization.
LEGACY_ALIASES = {"2002": "profiles"}
PATCH_URL = re.compile(r"loopandlearn/customization/main/([A-Za-z0-9_]+)/")


def legacy_names(text):
    """Customization names from the LnL commands in a build workflow, in file order."""
    names = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.lstrip().startswith("#"):
            continue
        if "CustomizationSelect.sh)" in line:
            j = i + 1
            while j < len(lines):
                names += re.findall(r"[A-Za-z0-9_]+", lines[j])
                if not lines[j].rstrip().endswith("\\"):
                    break
                j += 1
        elif "loopandlearn/customization/main/" in line:
            names += PATCH_URL.findall(line)
    return [LEGACY_ALIASES.get(n, n) for n in names]


def migrated(target, known):
    """Known customization names from the branch's LnL commands, or None if it has none."""
    found = []
    for rel in BUILD_FILES:
        path = os.path.join(target, rel)
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as fh:
                found += legacy_names(fh.read())
    if not found:
        return None
    unknown = [n for n in dict.fromkeys(found) if n not in known]
    for name in unknown:
        print(f"::warning::{name} is not in the builder catalog, so it is not installed. Use the GitHub workflow for it.")
    return [n for n in known if n in found]


def compose(inputs, catalog, target="target"):
    known = [e["name"] for e in catalog["customizations"]]
    keep = bool(inputs.get("keep"))
    ticked = [n for n in known if inputs.get(n) is True or str(inputs.get(n)).lower() == "true"]

    if keep and ticked:
        raise SystemExit("Tick keep alone, or tick boxes, not both")
    if keep:
        names = migrated(target, known)
        if names is None:
            return "keep"
        return ",".join(names) or "keep"
    return ",".join(ticked)


def main(argv):
    with open(argv[0], encoding="utf-8") as fh:
        catalog = json.load(fh)
    target = argv[1] if len(argv) > 1 else "target"
    inputs = json.loads(os.environ.get("INPUTS_JSON") or "{}")
    selection = compose(inputs, catalog, target)
    print(f"selection: {selection or '(status only)'}")
    env_file = os.environ.get("GITHUB_ENV")
    if env_file:
        with open(env_file, "a", encoding="utf-8") as fh:
            fh.write(f"SELECTION={selection}\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit as exc:
        if exc.code not in (0, None):
            print(f"::error::{exc.code}")
        sys.exit(exc.code if isinstance(exc.code, int) else 2)
