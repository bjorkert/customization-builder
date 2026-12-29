#!/usr/bin/env python3
"""Turn the Run workflow form inputs into the SELECTION value.

Reads the inputs as JSON from INPUTS_JSON and writes SELECTION to GITHUB_ENV.
Empty = status only. keep = update the installed set. Otherwise the ticked
boxes, in catalog order.
"""

import json
import os
import sys


def compose(inputs, catalog):
    known = [e["name"] for e in catalog["customizations"]]
    keep = bool(inputs.get("keep"))
    ticked = [n for n in known if inputs.get(n) is True or str(inputs.get(n)).lower() == "true"]

    if keep and ticked:
        raise SystemExit("Tick keep alone, or tick boxes, not both")
    if keep:
        return "keep"
    return ",".join(ticked)


def main(argv):
    with open(argv[0], encoding="utf-8") as fh:
        catalog = json.load(fh)
    inputs = json.loads(os.environ.get("INPUTS_JSON") or "{}")
    selection = compose(inputs, catalog)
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
