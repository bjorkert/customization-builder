#!/usr/bin/env python3
"""Remove LnL customization commands from build workflow files.

Patches now come only from the branch's patches/ folder, so the commands that
fetch customizations from lnl-scripts or the customization repository must not
run in the build as well. Removes:

- the multi-line `/bin/bash -c "$(curl ... CustomizationSelect.sh)" ...` command
  with its continuation lines
- single-line `curl ... loopandlearn/customization/... | git apply` commands

Idempotent. Prints what was removed per file.
"""

import re
import sys

LNL_CALL = re.compile(r'^\s*/bin/bash -c "\$\(curl\b.*\\\s*$')
LNL_CALL_TARGET = re.compile(r"CustomizationSelect\.sh")
PATCH_CURL = re.compile(r"^\s*curl\b.*loopandlearn/customization/.*\|\s*git apply\b")


def strip(text):
    lines = text.split("\n")
    out = []
    removed_calls = 0
    removed_patches = 0
    i = 0
    while i < len(lines):
        line = lines[i]
        if LNL_CALL.match(line) and i + 1 < len(lines) and LNL_CALL_TARGET.search(lines[i + 1]):
            # the command ends at the first line that does not continue with a backslash
            j = i
            while j < len(lines) and lines[j].rstrip().endswith("\\"):
                j += 1
            i = j + 1
            removed_calls += 1
            continue
        if PATCH_CURL.match(line):
            removed_patches += 1
            i += 1
            continue
        out.append(line)
        i += 1
    return "\n".join(out), removed_calls, removed_patches


def main(paths):
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        new, calls, patches = strip(text)
        if new != text:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(new)
        print(f"{path}: removed {calls} lnl-scripts command(s), {patches} patch download(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
