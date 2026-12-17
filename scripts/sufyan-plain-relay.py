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




# The relay list is not fixed: it grows and changes. The app reads it, caches it, and
# rebuilds the group from what the relay reports. What the build carries is the offline
# fallback and the honest answer to "can it see images", measured today: none of the ten.
def seed_six(plain) -> None:
    f = plain.JAVA / "io" / "github" / "nanomuse" / "sufyan" / "SufyanSeed.kt"
    if not f.exists():
        plain.missing.append("SufyanSeed.kt (relay models)")
        return
    text = f.read_text(encoding="utf-8")
    t = text

    old_ids = '        val ids = LinkedHashSet<String>()\n        ids.add(MODEL_ID)\n        ids.add(MODEL_ID_LITE)\n        ids.add(MODEL_ID_QWEN)\n'
    if old_ids in t:
        t = t.replace(old_ids, '        val ids = LinkedHashSet<String>()\n        // SUFYAN: the last known good list first, so a launch with no network\n        // still shows models that work instead of an empty list.\n        prefs.getString("models_cache", null)?.let { c ->\n            runCatching {\n                val a = org.json.JSONArray(c)\n                for (i in 0 until a.length()) {\n                    a.optString(i).takeIf { it.isNotBlank() }?.let { ids.add(it) }\n                }\n            }\n        }\n        if (ids.isEmpty()) ids.add("sxpower-assistant")\n', 1)
    else:
        plain.missing.append("SufyanSeed.kt: the id list moved")

    old_fetch = "            val arr = org.json.JSONObject(body).optJSONArray(\"data\")\n"
    if old_fetch in t:
        t = t.replace(old_fetch, old_fetch + "            val live = LinkedHashSet<String>()\n", 1)

    if '            for (i in 0 until (arr?.length() ?: 0)) {\n                // Only his own family. allam-2-7b cannot do tool calls, and a model\n                // that breaks the tools is worse than a shorter list.\n                arr?.optJSONObject(i)?.optString("id")\n                    ?.takeIf { it.startsWith("sxpower-assistant") }\n                    ?.let { ids.add(it) }\n            }\n' in t:
        t = t.replace('            for (i in 0 until (arr?.length() ?: 0)) {\n                // Only his own family. allam-2-7b cannot do tool calls, and a model\n                // that breaks the tools is worse than a shorter list.\n                arr?.optJSONObject(i)?.optString("id")\n                    ?.takeIf { it.startsWith("sxpower-assistant") }\n                    ?.let { ids.add(it) }\n            }\n', '            for (i in 0 until (arr?.length() ?: 0)) {\n                // SUFYAN: every id the relay reports, in its order, whatever the family.\n                arr?.optJSONObject(i)?.optString("id")\n                    ?.takeIf { it.isNotBlank() }\n                    ?.let { live.add(it) }\n            }\n            if (live.isNotEmpty()) {\n                ids.clear()\n                ids.addAll(live)\n                prefs.edit().putString("models_cache", org.json.JSONArray(live.toList()).toString()).apply()\n            }\n', 1)
    else:
        plain.missing.append("SufyanSeed.kt: the models loop moved")

    if '        val memberIds = mutableListOf<String>()\n' in t:
        t = t.replace('        val memberIds = mutableListOf<String>()\n', '        // SUFYAN: a model that disappeared from the relay goes from the app too.\n        for (e in known.values) {\n            if (e.baseModel.id !in ids) repo.removeEntry(e.uuid)\n        }\n        val memberIds = mutableListOf<String>()\n', 1)
    else:
        plain.missing.append("SufyanSeed.kt: the member list moved")

    old_sync = "baseModel = LLMModel(id = id, displayName = id, provider = \"openai\"),"
    if old_sync in t:
        t = t.replace(old_sync, "baseModel = LLMModel(id = id, displayName = labelFor(id), provider = \"openai\", inputModalities = if (id in SEES_IMAGES) listOf(\"text\", \"image\") else listOf(\"text\"), outputModalities = listOf(\"text\")),", 1)
    elif 'inputModalities = if (id in SEES_IMAGES)' not in t:
        plain.missing.append("SufyanSeed.kt: the sync entry moved")

    # A model that sees pictures has to SAY so: without the modality the hands and the
    # picture tool never offer it, and a name with "vl" in it would be taken for sighted
    # when the relay does not pass it an image at all.
    old_members = "            memberIds.add(entry.uuid)\n"
    if old_members in t:
        t = t.replace(old_members,
            "            val seen = if (id in SEES_IMAGES) listOf(\"text\", \"image\") else listOf(\"text\")\n"
            "            if (entry.baseModel.inputModalities != seen) {\n"
            "                repo.updateEntry(entry.copy(baseModel = entry.baseModel.copy(\n"
            "                    inputModalities = seen, outputModalities = listOf(\"text\"))))\n"
            "            }\n" + old_members, 1)
    else:
        plain.missing.append("SufyanSeed.kt: the member loop moved")

    for old, mid in (("displayName = \"SXPower Assistant\",", "MODEL_ID"),
                     ("displayName = \"SXPower Assistant Lite\",", "MODEL_ID_LITE"),
                     ("displayName = \"SXPower Assistant Qwen\",", "MODEL_ID_QWEN")):
        if old in t:
            t = t.replace(old, "displayName = labelFor(" + mid + "),", 1)

    anchor = "    private suspend fun syncModels("
    if anchor in t:
        t = t.replace(anchor, '    /** SUFYAN: probed with a real red square on the relay: the four Gemini ids answered Red, every other id refused and named itself text-only. */\n    private val SEES_IMAGES = setOf(\n        "gemini-3-flash-preview", "gemini-2.5-flash",\n        "gemini-3.1-flash-lite", "gemini-2.5-flash-lite",\n    )\n\n    private fun labelFor(id: String): String = id + " \\u00b7 " +\n        (if (id in SEES_IMAGES) "\\u0643\\u064a\\u0634\\u0648\\u0641 \\u0627\\u0644\\u062a\\u0635\\u0627\\u0648\\u0631"\n         else "\\u0645\\u0627 \\u0643\\u064a\\u0634\\u0648\\u0641\\u0634 \\u0627\\u0644\\u062a\\u0635\\u0627\\u0648\\u0631")\n\n' + anchor, 1)
    else:
        plain.missing.append("SufyanSeed.kt: syncModels moved")

    if t != text:
        plain.write(f, t)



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
