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


# The relay's own models, his pick first because it is the one that can see a picture,
# then the two other sxpower ids, then the strong text ones. Each line says in Arabic
# whether it can see images, so he chooses knowingly. Proved against the relay today:
# sxpower-assistant took an image once in four tries (the alias rotates upstream models),
# GLM answered "no image came through", so nothing here is claimed as certain.
RELAY_MODELS = [
    ("sxpower-assistant", "SXPower Assistant", "\u0643\u064a\u0634\u0648\u0641 \u0627\u0644\u062a\u0635\u0627\u0648\u0631 (\u0645\u0627\u0634\u064a \u062f\u0627\u064a\u0645\u0627)"),
    ("sxpower-assistant-lite", "SXPower Assistant Lite", "\u0645\u0627 \u0643\u064a\u0634\u0648\u0641\u0634 \u0627\u0644\u062a\u0635\u0627\u0648\u0631"),
    ("sxpower-assistant-qwen", "SXPower Assistant Qwen", "\u0645\u0627 \u0643\u064a\u0634\u0648\u0641\u0634 \u0627\u0644\u062a\u0635\u0627\u0648\u0631"),
    ("z-ai/glm-5.3:free", "GLM 5.3", "\u0645\u0627 \u0643\u064a\u0634\u0648\u0641\u0634 \u0627\u0644\u062a\u0635\u0627\u0648\u0631"),
    ("nvidia/nemotron-3-ultra-550b-a55b:free", "Nemotron 3 Ultra", "\u0645\u0627 \u0643\u064a\u0634\u0648\u0641\u0634 \u0627\u0644\u062a\u0635\u0627\u0648\u0631"),
    ("google/gemma-4-31b-it:free", "Gemma 4 31B", "\u0645\u0627 \u0643\u064a\u0634\u0648\u0641\u0634 \u0627\u0644\u062a\u0635\u0627\u0648\u0631"),
]


def seed_six(plain) -> None:
    """His pick first and default, the relay's six in that order, each with its Arabic line."""
    f = plain.JAVA / "io" / "github" / "nanomuse" / "sufyan" / "SufyanSeed.kt"
    if not f.exists():
        plain.missing.append("SufyanSeed.kt (relay models)")
        return
    text = f.read_text(encoding="utf-8")
    new_text = text

    adds = "".join('        ids.add("%s")\n' % mid for mid, _, _ in RELAY_MODELS)
    old_adds = ('        ids.add(MODEL_ID)\n'
                '        ids.add(MODEL_ID_LITE)\n'
                '        ids.add(MODEL_ID_QWEN)\n')
    if old_adds in new_text:
        new_text = new_text.replace(old_adds, adds, 1)
    else:
        plain.missing.append("SufyanSeed.kt: the id list moved")

    if '?.takeIf { it.startsWith("sxpower-assistant") }' in new_text:
        new_text = new_text.replace('?.takeIf { it.startsWith("sxpower-assistant") }',
                          '?.takeIf { it.isNotBlank() }', 1)

    # the three seeded entries: name, then the line that says whether it sees images
    for mid, label, line in RELAY_MODELS[:3]:
        old = 'displayName = "%s",' % label
        if old in new_text:
            new_text = new_text.replace(old, 'displayName = "%s \u00b7 %s",' % (label, line), 1)
        else:
            plain.missing.append("SufyanSeed.kt: displayName " + label)

    # the ones the sync adds: id, then the same kind of line, from one helper
    old_sync = 'baseModel = LLMModel(id = id, displayName = id, provider = "openai"),'
    if old_sync in new_text:
        new_text = new_text.replace(old_sync, 'baseModel = LLMModel(id = id, displayName = labelFor(id), provider = "openai"),', 1)
    else:
        plain.missing.append("SufyanSeed.kt: the sync entry moved")

    helper = ("    private fun labelFor(id: String): String = id + \" \\u00b7 \" +\n"
              "        (if (id == \"sxpower-assistant\") \"\\u0643\\u064a\\u0634\\u0648\\u0641 \\u0627\\u0644\\u062a\\u0635\\u0627\\u0648\\u0631 (\\u0645\\u0627\\u0634\\u064a \\u062f\\u0627\\u064a\\u0645\\u0627)\"\n"
              "         else \"\\u0645\\u0627 \\u0643\\u064a\\u0634\\u0648\\u0641\\u0634 \\u0627\\u0644\\u062a\\u0635\\u0627\\u0648\\u0631\")\n\n")
    anchor = "    private suspend fun syncModels("
    if anchor in new_text:
        new_text = new_text.replace(anchor, helper + anchor, 1)
    else:
        plain.missing.append("SufyanSeed.kt: syncModels moved")

    if new_text != text:
        plain.write(f, new_text)


# ---------------------------------------------------------- one voice engine, the phone's
def only_phone_voice(plain) -> None:
    """A dead engine he can pick is a trap: the provider one is gone, the phone's stays."""
    f = plain.JAVA / "com" / "openminis" / "app" / "speech" / "SpeechRecognitionManager.kt"
    if not f.exists():
        plain.missing.append("SpeechRecognitionManager.kt")
        return
    text = f.read_text(encoding="utf-8")
    old = "        engines.add(ProviderSpeechRecognitionEngine(appContext))\n"
    if old not in text:
        plain.missing.append("SpeechRecognitionManager.kt: the provider engine line moved")
        return
    plain.write(f, text.replace(
        old,
        "        // SUFYAN: the provider's transcription is dead on his relay, so it is not\n"
        "        // offered at all. The phone's own recogniser is the one engine.\n", 1))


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
    only_phone_voice(plain)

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
