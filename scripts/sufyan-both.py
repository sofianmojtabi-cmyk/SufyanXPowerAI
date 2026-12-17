#!/usr/bin/env python3
"""The final shape: one app with both backends. The relay list is read live and cached. No invite step in this build.

Everything the plain build does (his name, the Arabic UI, the slogan, the licences row, the
computer icon, no links to the project, no update check), plus his relay seeded as a second
provider with its six ids and its key bootstrap, and the default on his own model. With an
account he gets their cloud as well; without one the app still works, on his server.

Run it from the repository root: python3 scripts/sufyan-both.py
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
    relay = load("sufyan_plain_relay", "sufyan-plain-relay.py")
    plain = load("sufyan_plain_build", "sufyan-plain-build.py")

    rc = plain.main()
    if rc != 0:
        print("== the plain build did not apply cleanly; stopping before the relay part",
              file=sys.stderr)
        return rc

    base = plain.load_base()
    # his relay as a second provider, its six ids in his order, his model first and default.
    # The cloud entry and the sign-in stay exactly as they are: both backends, one app.
    base.seed()
    relay.seed_six(plain)

    # he asked for no invite step: the line and its field go, the rest of the sign-in stays
    f = plain.JAVA / "io" / "github" / "nanomuse" / "ui" / "cloud" / "CloudSignInScreen.kt"
    if f.exists():
        text = f.read_text(encoding="utf-8")
        cut = plain.cut_block(text, "if (!byPassword) {\n                Spacer(Modifier.height(6.dp))",
                              "CloudSignInScreen.kt: the invite block")
        if cut != text:
            plain.write(f, cut)

    for path in base.changed:
        plain.changed.append(path)
    for item in base.missing:
        plain.missing.append(item)

    print("== Sufyan X Power AI · both backends, his relay first")
    if plain.missing:
        print("== anchors that moved (fix before building):", file=sys.stderr)
        for m in plain.missing:
            print("  " + m, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
