#!/usr/bin/env python3
"""Turn the Run workflow form inputs into the SELECTION value.

Reads the inputs as JSON from INPUTS_JSON and writes SELECTION to GITHUB_ENV.
Empty = status only. keep = update the installed set. Otherwise the ticked
boxes plus the names in "extra", in catalog order.
"""

import json
import os
import sys


def compose(inputs, catalog):
    known = [e["name"] for e in catalog["customizations"]]
    unavailable = {u["name"]: u["reason"] for u in catalog["unavailable"]}
    keep = bool(inputs.get("keep"))
    ticked = [n for n in known if inputs.get(n) is True or str(inputs.get(n)).lower() == "true"]
    extra = [s.strip() for s in str(inputs.get("extra") or "").split(",") if s.strip()]

    if keep and (ticked or extra):
        raise SystemExit("Tick keep alone, or tick boxes / type names, not both")
    if keep:
        return "keep"

    for name in extra:
        if name in unavailable:
            raise SystemExit(f"{name} is not available: {unavailable[name]}")
        if name not in known:
            raise SystemExit(f"Unknown customization in extra: {name}")
    chosen = ticked + [n for n in extra if n not in ticked]
    return ",".join(n for n in known if n in chosen)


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
