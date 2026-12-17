#!/usr/bin/env python3
"""The plain build: the latest upstream nanoMuse, unchanged, with only two things.

1. The app name: «سفيان اكس باور» in the strings and therefore on the launcher.
2. Arabic: the Arabic strings that already ship in values-ar become the default
   resource, and the project's second string file is translated with the same map
   the other build uses.

Nothing else. No provider seed, no removed screens, no added buttons, no behaviour
change of any kind. The upstream sign-in window, the update row, the whole product as
the project ships it, in Arabic, under his name.

It keeps upstream's application id, so it installs beside the other build instead of
over it.

Run it from the repository root: python3 scripts/sufyan-plain.py
"""
import importlib.util
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ANDROID = ROOT / "android" / "src" / "android"
APP = ANDROID / "app"
MAIN = APP / "src" / "main"
RES = MAIN / "res"
JAVA = MAIN / "java"

APP_NAME = "سفيان اكس باور"

changed = []
missing = []


def write(f: Path, text: str) -> None:
    f.write_text(text, encoding="utf-8")
    changed.append(str(f.relative_to(ROOT)))


def load_base():
    """The Arabic work already exists in the other script; reuse it instead of copying."""
    spec = importlib.util.spec_from_file_location("sufyan_rebrand", HERE / "sufyan-rebrand.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def name_only() -> None:
    """The app name, and nothing else in that file."""
    f = RES / "values" / "strings.xml"
    if not f.exists():
        missing.append("values/strings.xml")
        return
    text = f.read_text(encoding="utf-8")
    new = re.sub(
        r'(<string name="app_name"[^>]*>)(.*?)(</string>)',
        lambda m: m.group(1) + APP_NAME + m.group(3),
        text,
        count=1,
        flags=re.S,
    )
    if new != text:
        write(f, new)


def main() -> int:
    if not (APP / "build.gradle.kts").exists():
        print("run me from the repository root (app/build.gradle.kts not found)", file=sys.stderr)
        return 2

    base = load_base()
    # Arabic as the default resource, the project's second string file translated,
    # and the handful of strings the Arabic resources do not reach.
    base.arabic_default()
    base.arabic_leftovers()
    base.arabic_nm()
    for path in base.changed:
        changed.append(path)
    for item in base.missing:
        missing.append(item)

    # His name, last, so nothing overwrites it.
    name_only()

    print("== Sufyan X Power AI · plain build (name and Arabic only)")
    for c in sorted(set(changed)):
        print("  " + c)
    if not changed:
        print("  clean (nothing to do)")
    if missing:
        print("== anchors that moved:", file=sys.stderr)
        for m in missing:
            print("  " + m, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
