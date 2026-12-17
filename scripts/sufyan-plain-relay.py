#!/usr/bin/env python3
"""Option (b), prepared and not delivered: the plain build with his relay as the backend.

Everything the plain build does, plus three things that make his server the only backend:
the provider is seeded at his relay with the three model ids, and the two ways into the
cloud account are gone, so nothing in the app reaches for an account, a model catalog or a
chat endpoint that is not his.

It is built only when someone starts the workflow by hand. Nothing here runs on a push.

Run it from the repository root: python3 scripts/sufyan-plain-relay.py
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    plain = load("sufyan_plain_build", "sufyan-plain-build.py")
    rc = plain.main()
    if rc != 0:
        print("== the plain build did not apply cleanly; stopping before the relay part",
              file=sys.stderr)
        return rc

    base = plain.load_base()
    # his relay, seeded; and no way into anyone's account
    base.seed()
    base.no_cloud_entry()
    base.no_cloud_drawer()

    for path in base.changed:
        plain.changed.append(path)
    for item in base.missing:
        plain.missing.append(item)

    print("== Sufyan X Power AI · plain build, his relay only (not delivered by a push)")
    if plain.missing:
        print("== anchors that moved (fix before building):", file=sys.stderr)
        for m in plain.missing:
            print("  " + m, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
