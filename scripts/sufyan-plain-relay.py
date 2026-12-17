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


# The relay's own order, as /v1/models returns it today, GLM first and default.
RELAY_MODELS = [
    ("z-ai/glm-5.3:free", "GLM 5.3"),
    ("nvidia/nemotron-3-ultra-550b-a55b:free", "Nemotron 3 Ultra"),
    ("google/gemma-4-31b-it:free", "Gemma 4 31B"),
    ("sxpower-assistant", "SXPower Assistant"),
    ("sxpower-assistant-lite", "SXPower Assistant Lite"),
    ("sxpower-assistant-qwen", "SXPower Assistant Qwen"),
]


def seed_six(plain) -> None:
    """The seeded group is the relay's six ids in the relay's order, GLM first."""
    f = plain.JAVA / "io" / "github" / "nanomuse" / "sufyan" / "SufyanSeed.kt"
    if not f.exists():
        plain.missing.append("SufyanSeed.kt (relay models)")
        return
    text = f.read_text(encoding="utf-8")
    new = text

    adds = "".join('        ids.add("%s")\n' % mid for mid, _ in RELAY_MODELS)
    old_adds = ('        ids.add(MODEL_ID)\n'
                '        ids.add(MODEL_ID_LITE)\n'
                '        ids.add(MODEL_ID_QWEN)\n')
    if old_adds in new:
        new = new.replace(old_adds, adds, 1)
    else:
        plain.missing.append("SufyanSeed.kt: the id list moved")

    if '?.takeIf { it.startsWith("sxpower-assistant") }' in new:
        new = new.replace('?.takeIf { it.startsWith("sxpower-assistant") }',
                          '?.takeIf { it.isNotBlank() }', 1)

    entry = ('        val glm = ModelEntry(\n'
             '            providerInstanceId = INSTANCE_ID,\n'
             '            baseModel = LLMModel(id = "%s", displayName = "%s", provider = "openai"),\n'
             '            isCustom = true,\n'
             '        )\n'
             '        repo.addEntry(glm)\n\n' % RELAY_MODELS[0])
    old_group = '        val group = ModelGroup(\n            name = "Sufyan",'
    if old_group in new:
        new = new.replace(old_group, entry + old_group, 1)
        new = new.replace('memberEntryIds = mutableListOf(entry.uuid, lite.uuid, qwen.uuid)',
                          'memberEntryIds = mutableListOf(glm.uuid, entry.uuid, lite.uuid, qwen.uuid)', 1)
    else:
        plain.missing.append("SufyanSeed.kt: the group moved")

    if new != text:
        plain.write(f, new)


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
    seed_six(plain)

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
