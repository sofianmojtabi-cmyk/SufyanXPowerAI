#!/usr/bin/env python3
"""The other half: the original app, his branding, THEIR server. No relay of his anywhere.

Everything the plain build does (his name, the slogan, the Arabic, the licences row, the
computer icon, no links to the project, no update check), plus the same shared work the
other build carries - the hands dialog, the browser and voices rows, «هاد التيليفون», and
the rule that a missing tool is installed with apk add - and their cloud left exactly as
upstream ships it: the sign-in present and working, the account row in Settings.

Nothing of his relay: no seed, no key bootstrap, no model sync.

Its own package id (com.sufyanxpower.agent.cloud) so it installs beside the other one.

Run it from the repository root: python3 scripts/sufyan-cloud.py

The Arabic words for the whole app live beside it in scripts/sufyan-ar.json, one entry
per resource name, so a missing translation shows up in that file instead of being
buried in this one.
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


SEED_PHONE_KT = '''package io.github.nanomuse.sufyan

/**
 * SUFYAN: Arabic from the first screen, and nothing else. This build carries no provider
 * of his own: their cloud is the service, exactly as upstream ships it.
 *
 * Written by scripts/sufyan-cloud.py.
 */
object SufyanSeed {
    fun applyLanguage(ctx: android.content.Context) {
        val prefs = ctx.getSharedPreferences(
            com.openminis.app.ui.settings.PREF_APPEARANCE,
            android.content.Context.MODE_PRIVATE,
        )
        val current = prefs.getString(com.openminis.app.ui.settings.KEY_LANGUAGE, "").orEmpty()
        if (current.isNotEmpty()) return
        prefs.edit().putString(com.openminis.app.ui.settings.KEY_LANGUAGE, "ar").apply()
        if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.TIRAMISU) {
            val lm = ctx.getSystemService(android.app.LocaleManager::class.java)
            lm?.applicationLocales = android.os.LocaleList.forLanguageTags("ar")
        }
    }
}
'''

VOICES_PHONE_KT = '''package io.github.nanomuse.sufyan

import android.content.Context

/**
 * SUFYAN: the phone's own voice, and nothing from his server. This build has no relay, so
 * there is no voice list to fetch and no audio route to call: the row says «صوت التيليفون»
 * and the phone speaks. Kept in the same shape the sheet and the Settings row expect.
 *
 * Written by scripts/sufyan-cloud.py.
 */
object SufyanVoices {

    data class Voice(
        val id: String,
        val name: String,
        val gender: String?,
        val lang: String?,
        val groupLabel: String,
    )

    private fun prefs(context: Context) =
        context.getSharedPreferences("sufyan_voices", Context.MODE_PRIVATE)

    fun selectedId(context: Context): String? =
        prefs(context).getString("voice_id", null)?.takeIf { it.isNotBlank() }

    fun selectedName(context: Context): String? =
        prefs(context).getString("voice_name", null)?.takeIf { it.isNotBlank() }

    fun currentLabel(context: Context): String = selectedName(context) ?: "صوت التيليفون"

    fun select(context: Context, id: String?, name: String?) {
        prefs(context).edit().apply {
            if (id.isNullOrBlank()) {
                remove("voice_id")
                remove("voice_name")
            } else {
                putString("voice_id", id)
                putString("voice_name", name ?: id)
            }
        }.apply()
    }

    /** Nothing to list without a server: the phone's own voice is the one. */
    suspend fun voices(): List<Voice> = emptyList()
}
'''


def no_relay(plain) -> None:
    """Their service only: his provider, his key, his voices and his sync all leave."""
    d = plain.JAVA / "io" / "github" / "nanomuse" / "sufyan"
    if not d.exists():
        plain.missing.append("sufyan package (no relay)")
        return
    plain.write(d / "SufyanSeed.kt", SEED_PHONE_KT)
    plain.write(d / "SufyanVoices.kt", VOICES_PHONE_KT)

    app = plain.JAVA / "com" / "openminis" / "app" / "MinisApp.kt"
    if not app.exists():
        plain.missing.append("MinisApp.kt (no relay)")
        return
    text = app.read_text(encoding="utf-8")
    old = ("        // SUFYAN: the provider this build ships with, so the app opens ready to talk.\n"
           "        kotlinx.coroutines.CoroutineScope(kotlinx.coroutines.Dispatchers.IO).launch {\n"
           "            io.github.nanomuse.sufyan.SufyanSeed.seed(applicationContext, providerRepository)\n"
           "        }\n")
    if old in text:
        plain.write(app, text.replace(old,
            "        // SUFYAN: no provider is shipped in this build. Their cloud is the service,\n"
            "        // reached through the sign-in, exactly as upstream ships it.\n", 1))
    else:
        plain.missing.append("MinisApp.kt: the seed launch moved")


def identity(plain) -> None:
    """His package id for this half, and his version, set where the build reads them."""
    f = plain.JAVA.parent.parent.parent / "build.gradle.kts"
    if not f.exists():
        plain.missing.append("app/build.gradle.kts")
        return
    text = f.read_text(encoding="utf-8")
    t = text
    for old, new in (
        ('        applicationId = "io.github.nanomuse.app"',
         '        applicationId = "com.sufyanxpower.agent.cloud"'),
        ('        versionCode = 58', '        versionCode = 1'),
        ('        versionName = "1.0.11"', '        versionName = "1.0.0-sufyan"'),
    ):
        if old in t:
            t = t.replace(old, new, 1)
        else:
            plain.missing.append("build.gradle.kts: " + old.strip() + " moved")
    if t != text:
        plain.write(f, t)


# ------------------------------------------- his labels on their models, not their names
def model_labels(plain) -> None:
    f = plain.JAVA / "io" / "github" / "nanomuse" / "cloud" / "NanoMuseCloud.kt"
    if not f.exists():
        plain.missing.append("NanoMuseCloud.kt (labels)")
        return
    text = f.read_text(encoding="utf-8")
    old = '            displayName = item.optString("name").ifBlank { id },\n'
    if old not in text:
        plain.missing.append("NanoMuseCloud.kt: the model name line moved")
        return
    new = '            displayName = sufyanLabel(id, item),\n'
    text = text.replace(old, new, 1)

    anchor = "    private fun saveAccount(context: Context, reply: JSONObject) {\n"
    helper = (
        "    /**\n"
        "     * SUFYAN: one scheme of his own for every model this build serves. Their catalogue\n"
        "     * names are not shown; the provider id stays in the technical field.\n"
        "     */\n"
        "    private fun sufyanLabel(id: String, item: JSONObject): String {\n"
        "        val out = item.optJSONObject(\"architecture\")?.optJSONArray(\"output_modalities\")\n"
        "        val outs = (0 until (out?.length() ?: 0)).map { out!!.optString(it) }\n"
        "        if (\"image\" in outs) return \"SX Power Image\"\n"
        "        if (\"video\" in outs) return \"SX Power Vision\"\n"
        "        val lower = id.lowercase()\n"
        "        if (id == DEFAULT_CHAT_MODEL) return \"SX Power Pro\"\n"
        "        val fast = listOf(\"flash\", \"lite\", \"fast\", \"speed\", \"turbo\", \"mini\", \"nano\")\n"
        "        if (fast.any { lower.contains(it) }) return \"SX Power Fast\"\n"
        "        val sees = listOf(\"vl\", \"vision\", \"omni\")\n"
        "        if (sees.any { lower.contains(it) }) return \"SX Power Vision\"\n"
        "        return \"SX Power Pro\"\n"
        "    }\n\n"
    )
    if "SUFYAN: one scheme of his own for every model" in text:
        plain.write(f, text)
        return
    if anchor not in text:
        plain.missing.append("NanoMuseCloud.kt: saveAccount moved")
        return
    plain.write(f, text.replace(anchor, helper + anchor, 1))


# ------------------------------------------- no brand in the words, and where the account is
def brand_and_notice(plain) -> None:
    # the two strings that still named a product
    h = plain.RES / "values" / "nm_strings.xml"
    if not h.exists():
        plain.missing.append("nm_strings.xml (brand)")
        return
    text = h.read_text(encoding="utf-8")
    t = text
    for key, value in (
        ("nm_appearance_header_model_footer",
         "\u0633\u0645\u064a\u0629 \u0627\u0644\u0646\u0645\u0648\u0630\u062c \u0648\u062d\u062f\u0647\u0627. \u0634\u0639\u0651\u0644 \u0647\u0627\u062f\u064a \u0628\u0627\u0634 \u062a\u0634\u0648\u0641 \u0645\u062c\u0645\u0648\u0639\u0629 \u0627\u0644\u0646\u0645\u0627\u0630\u062c \u0648\u0627\u0644\u0645\u0632\u0648\u0651\u062f \u062a\u062d\u062a\u0647\u0627."),
        ("nm_avatar_style_muse", "\u0644\u0639\u0628\u0629 \u062b\u0644\u0627\u062b\u064a\u0629 \u0627\u0644\u0623\u0628\u0639\u0627\u062f"),
    ):
        pattern = r'(<string name="' + key + r'"[^>]*>)(.*?)(</string>)'
        import re as _re
        if _re.search(pattern, t, flags=_re.S):
            t = _re.sub(pattern, lambda m: m.group(1) + value + m.group(3), t, flags=_re.S)
        else:
            plain.missing.append("nm_strings.xml: " + key + " moved")
    if t != text:
        plain.write(h, t)

    # one plain sentence in About, under the licences row
    f = plain.JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "AboutScreen.kt"
    if not f.exists():
        plain.missing.append("AboutScreen.kt (notice)")
        return
    text = f.read_text(encoding="utf-8")
    anchor = ("                onClick = { showSufyanLicenses.value = true },\n"
              "                showDivider = false,\n"
              "                minHeight = 72.dp,\n"
              "            )\n"
              "        }\n")
    if "SUFYAN: where the account lives" in text:
        return
    if anchor not in text:
        plain.missing.append("AboutScreen.kt: the licences row moved")
        return
    notice = ("\n        // SUFYAN: where the account lives, said plainly. No name, no link, no logo.\n"
              "        Text(\n"
              "            text = \"\u0627\u0644\u062e\u062f\u0645\u0629 \u0643\u062a\u062e\u062f\u0645 \u0639\u0644\u0649 \u0645\u0632\u0648\u0651\u062f \u0633\u062d\u0627\u0628\u064a \u062e\u0627\u0631\u062c\u064a\u060c \u0648\u0627\u0644\u062d\u0633\u0627\u0628 \u0648\u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a \u062f\u064a\u0627\u0644\u0643 \u0645\u062d\u0641\u0648\u0638\u064a\u0646 \u0639\u0646\u062f\u0648.\",\n"
              "            style = MaterialTheme.typography.bodySmall,\n"
              "            color = MaterialTheme.colorScheme.onSurfaceVariant,\n"
              "            modifier = Modifier.padding(horizontal = 20.dp, vertical = 10.dp),\n"
              "        )\n")
    plain.write(f, text.replace(anchor, anchor + notice, 1))


# ------------------------------------------------------------ no brand left in the words
def scrub(plain) -> None:
    """Every string that still says the project's name becomes his, and their links go."""
    edits = [
        ("com/openminis/app/provider/openrouter/OpenRouterModelsApi.kt",
         '"X-Title", "nanoMuse App"', '"X-Title", "Sufyan X Power AI"'),
        ("com/openminis/app/provider/ProviderFactory.kt",
         '"X-Title" to "nanoMuse App"', '"X-Title" to "Sufyan X Power AI"'),
        ("com/openminis/app/auth/OpenRouterOAuthManager.kt",
         '.header("X-Title", "nanoMuse App")', '.header("X-Title", "Sufyan X Power AI")'),
        ("io/github/nanomuse/hands/HandsDisplayUserService.kt",
         'createVirtualDisplay("nanoMuse Hands"', 'createVirtualDisplay("Sufyan X Power AI"'),
        ("io/github/nanomuse/hands/HandsDisplayBridgeMain.kt",
         '"nanoMuse Hands")', '"Sufyan X Power AI")'),
        ("io/github/nanomuse/hands/HandsDisplayBridge.kt",
         'The installed nanoMuse package could not be identified.',
         'The installed Sufyan X Power AI package could not be identified.'),
        ("io/github/nanomuse/hands/Hands.kt",
         'nanoMuse may not draw over other apps', 'Sufyan X Power AI may not draw over other apps'),
        ("io/github/nanomuse/hands/Hands.kt",
         '## Apps without an API \u2014 the ladder (nanoMuse)', '## Apps without an API \u2014 the ladder (Sufyan X Power AI)'),
        ("io/github/nanomuse/hands/HandsDisplayInput.kt",
         'private const val PREFIX = "nanoMuse background input: "',
         'private const val PREFIX = "Sufyan X Power AI background input: "'),
        ("io/github/nanomuse/community/UpdateCheck.kt",
         'const val DOWNLOAD_URL = "https://nanomuse.cn/dl/"', 'const val DOWNLOAD_URL = ""'),
        ("io/github/nanomuse/community/UpdateCheck.kt",
         'const val INDEX_URL = "https://nanomuse.cn/dl/index.json"', 'const val INDEX_URL = ""'),
        ("com/openminis/app/ui/settings/MinisSkillsBrowserScreen.kt",
         '"https://github.com/OpenMinis/MinisSkills"', '""'),
        ("com/openminis/app/ui/settings/SettingsScreen.kt",
         '| nanoMuse Version |', '| Sufyan X Power AI Version |'),
        ("com/openminis/app/ui/components/QuickTestSheet.kt",
         'This is nanoMuse testing text to speech.', 'This is Sufyan X Power AI testing text to speech.'),
        ("com/openminis/app/offload/AlarmOffloadManager.kt",
         'scheduled by the nanoMuse agent', 'scheduled by the Sufyan X Power AI agent'),
    ]
    for rel, old, new in edits:
        f = plain.JAVA / rel
        if not f.exists():
            plain.missing.append(rel + " (scrub)")
            continue
        text = f.read_text(encoding="utf-8")
        if old in text:
            plain.write(f, text.replace(old, new))
        elif new not in text:
            plain.missing.append(rel + ": " + old[:50] + " moved")

    # the one string in every language that still says what it is built on
    import re as _re
    for d in (plain.RES,):
        for xml in d.glob("values*/nm_strings.xml"):
            text = xml.read_text(encoding="utf-8")
            if "OpenMinis" not in text:
                continue
            t = _re.sub(r'(<string name="nm_about_upstream"[^>]*>)(.*?)(</string>)',
                        lambda m: m.group(1) + "Sufyan X Power AI" + m.group(3), text, flags=_re.S)
            if t != text:
                plain.write(xml, t)


# ------------------------------------------------- the words on the way in, in his language
# The first screens a new person meets are the sign-in window and the password step, and
# upstream left them in English inside the second string file. A blind reader gets no
# second chance at a form he cannot see, so every control he meets is in Darija.
WORDS = {
    "nm_cloud_signin_title": "\u062f\u062e\u0644 \u0644\u0644\u062d\u0633\u0627\u0628 \u062f\u064a\u0627\u0644\u0643",
    "nm_cloud_signin_subtitle": "\u0643\u0648\u062f \u0643\u064a\u0648\u0635\u0644\u0643 \u0641\u0627\u0644\u062a\u064a\u0644\u064a\u0641\u0648\u0646 \u0648\u0644\u0627 \u0641\u0627\u0644\u0628\u0631\u064a\u062f\u060c \u0648\u0644\u0627 \u0643\u0644\u0645\u0629 \u0627\u0644\u0633\u0631 \u0625\u0644\u0627 \u062d\u0637\u0651\u064a\u062a\u064a\u0647\u0627.",
    "nm_cloud_mode_code": "\u0628\u0643\u0648\u062f",
    "nm_cloud_mode_password": "\u0628\u0643\u0644\u0645\u0629 \u0627\u0644\u0633\u0631",
    "nm_cloud_code": "\u0627\u0644\u0643\u0648\u062f",
    "nm_cloud_send_code": "\u0635\u064a\u0641\u0637 \u0627\u0644\u0643\u0648\u062f",
    "nm_cloud_resend": "\u0639\u0627\u0648\u062f \u0635\u064a\u0641\u0637",
    "nm_cloud_resend_in": "\u0639\u0627\u0648\u062f \u0645\u0646 \u0628\u0639\u062f %1$d \u062b\u0627\u0646\u064a\u0629",
    "nm_cloud_verify": "\u062f\u062e\u0644",
    "nm_cloud_forgot_password": "\u0646\u0633\u064a\u062a\u064a \u0643\u0644\u0645\u0629 \u0627\u0644\u0633\u0631\u061f \u062f\u062e\u0644 \u0628\u0627\u0644\u0643\u0648\u062f",
    "nm_cloud_password": "\u0643\u0644\u0645\u0629 \u0627\u0644\u0633\u0631",
    "nm_cloud_sign_in_ended": "\u062a\u0633\u0627\u0644\u062a \u0627\u0644\u062c\u0644\u0633\u0629 \u062f\u064a\u0627\u0644\u0643 \u0641 \u0647\u0627\u062f \u0627\u0644\u062a\u064a\u0644\u064a\u0641\u0648\u0646. \u0639\u0627\u0648\u062f \u062f\u062e\u0644 \u0628\u0627\u0634 \u062a\u0643\u0645\u0651\u0644\u061b \u0627\u0644\u062f\u0631\u062f\u0634\u0627\u062a \u062f\u064a\u0627\u0644\u0643 \u0645\u062d\u0641\u0648\u0638\u064a\u0646 \u0647\u0646\u0627 \u062d\u062a\u0649 \u062a\u0639\u0627\u0648\u062f \u062a\u062f\u062e\u0644.",
    "nm_cloud_password_new": "\u0643\u0644\u0645\u0629 \u0633\u0631 \u062c\u062f\u064a\u062f\u0629 (8 \u062d\u0631\u0648\u0641 \u0648\u0644\u0627 \u0632\u064a\u0627\u062f\u0629)",
    "nm_cloud_password_confirm": "\u0639\u0627\u0648\u062f \u0643\u0644\u0645\u0629 \u0627\u0644\u0633\u0631 \u0627\u0644\u062c\u062f\u064a\u062f\u0629",
    "nm_cloud_err_password_short": "\u0643\u0644\u0645\u0629 \u0627\u0644\u0633\u0631 \u062e\u0627\u0635\u0647\u0627 8 \u062d\u0631\u0648\u0641 \u0639\u0644\u0649 \u0627\u0644\u0623\u0642\u0644.",
    "nm_cloud_password_mismatch": "\u0643\u0644\u0645\u062a\u064a\u0646 \u0627\u0644\u0633\u0631 \u0645\u0627 \u0645\u062a\u0633\u0627\u0648\u064a\u064a\u0646\u0634.",
    "nm_cloud_server_url": "\u0639\u0646\u0648\u0627\u0646 \u0627\u0644\u0633\u064a\u0631\u0641\u0631",
    "nm_cloud_server_check": "\u062a\u062d\u0642\u0651\u0642",
    "nm_cloud_server_ok": "%1$s \u062c\u0627\u0648\u0628: \u0627\u0644\u0633\u064a\u0631\u0641\u0631 %2$s.",
    "nm_cloud_server_bad_url": "\u062f\u062e\u0644 \u0639\u0646\u0648\u0627\u0646 \u0627\u0644\u0633\u064a\u0631\u0641\u0631\u060c \u0628\u062d\u0627\u0644 https://example.com.",
    "nm_cloud_server_unreachable": "\u0645\u0627 \u062c\u0627\u0648\u0628 \u062d\u062a\u0649 \u0633\u064a\u0631\u0641\u0631 \u0641 %1$s. \u062a\u062d\u0642\u0651\u0642 \u0645\u0646 \u0627\u0644\u0639\u0646\u0648\u0627\u0646 \u0648\u0645\u0646 \u0623\u0646 \u0627\u0644\u0633\u064a\u0631\u0641\u0631 \u062e\u062f\u0651\u0627\u0645.",
    "nm_cloud_server_https": "\u0627\u0633\u062a\u0639\u0645\u0644 https \u0625\u0644\u0627 \u0643\u0627\u0646 \u0627\u0644\u0633\u064a\u0631\u0641\u0631 \u062e\u0627\u0631\u062c \u0627\u0644\u0634\u0628\u0643\u0629 \u062f\u064a\u0627\u0644\u0643. http \u0645\u0642\u0628\u0648\u0644 \u0641 \u0639\u0646\u0648\u0627\u0646 \u062e\u0627\u0635.",
    "nm_cloud_server_use": "\u0627\u0633\u062a\u0639\u0645\u0644 \u0647\u0627\u062f \u0627\u0644\u0633\u064a\u0631\u0641\u0631",
    "nm_cloud_server_now": "\u0627\u0644\u0633\u064a\u0631\u0641\u0631: %1$s",
    "nm_cloud_server_default": "\u0631\u062c\u0639 \u0644\u0644\u062d\u0633\u0627\u0628",
    "nm_device_chats": "\u0627\u0644\u062f\u0631\u062f\u0634\u0627\u062a \u062f\u064a\u0627\u0644 \u0627\u0644\u0623\u062c\u0647\u0632\u0629",
    "nm_avatar_title": "\u0627\u0644\u0648\u062c\u0647",
    # nothing is free: the account comes with the app, an answer needs credit or his own key
    "nm_welcome_fine_print": "\u0627\u0644\u062d\u0633\u0627\u0628 \u0643\u064a\u062c\u064a \u0645\u0639 \u0627\u0644\u062a\u0637\u0628\u064a\u0642. \u0628\u0627\u0634 \u064a\u062c\u0627\u0648\u0628\u0643 \u0627\u0644\u0646\u0645\u0648\u0630\u062c \u062e\u0627\u0635\u0643 \u0631\u0635\u064a\u062f \u0641 \u0627\u0644\u062d\u0633\u0627\u0628\u060c \u0648\u0644\u0627 \u0627\u0644\u0645\u0641\u062a\u0627\u062d \u062f\u064a\u0627\u0644\u0643. \u062a\u0642\u062f\u0631 \u062a\u0632\u064a\u062f \u0627\u0644\u0645\u0641\u062a\u0627\u062d \u062f\u064a\u0627\u0644\u0643 \u0641\u0623\u064a \u0648\u0642\u062a.",
    "nm_setup_source_cloud_sub": "DeepSeek \u0644\u0644\u062f\u0631\u062f\u0634\u0629 \u0648 Qwen \u0644\u0644\u064a\u062f\u064a\u0646\u060c \u0643\u064a\u062c\u064a\u0648 \u0645\u0646 \u0627\u0644\u0633\u064a\u0631\u0641\u0631 \u062f\u064a\u0627\u0644 \u0627\u0644\u062d\u0633\u0627\u0628. \u0628\u0627\u0634 \u064a\u062c\u0627\u0648\u0628 \u062e\u0627\u0635\u0643 \u0631\u0635\u064a\u062f \u0641 \u0627\u0644\u062d\u0633\u0627\u0628\u060c \u0648\u0644\u0627 \u0627\u0633\u062a\u0639\u0645\u0644 \u0627\u0644\u0645\u0641\u062a\u0627\u062d \u062f\u064a\u0627\u0644\u0643.",
    "nm_ways_title_out": "\u0627\u0644\u0631\u0635\u064a\u062f \u0643\u0645\u0644.",
    "nm_ways_title_day": "\u062d\u0635\u0629 \u0627\u0644\u064a\u0648\u0645 \u0645\u0646 \u0627\u0644\u0631\u0635\u064a\u062f \u0643\u0645\u0644\u062a.",
    # the agent's first words in the first conversation: the one screen he cannot skip
    "nm_intro_hello": "\u0623\u0647\u0644\u0627\u060c \u0623\u0646\u0627 Sufyan X Power AI Agent\u060c \u0627\u0644\u0645\u0633\u0627\u0639\u062f \u0627\u0644\u0644\u064a \u0633\u0627\u0643\u0646 \u0641 \u0627\u0644\u062a\u064a\u0644\u064a\u0641\u0648\u0646 \u062f\u064a\u0627\u0644\u0643. \u062e\u0644\u0651\u064a\u0646\u064a \u0646\u0631\u0641\u0639 \u0639\u0644\u064a\u0643 \u0634\u064a \u062d\u0648\u0627\u064a\u062c.",
    "nm_intro_how_i_work": "\u0634\u0648\u064a\u0629 \u0639\u0644\u0649 \u0643\u064a\u0641\u0627\u0634 \u0643\u0646\u062e\u062f\u0645:\\n\\n- \u0639\u0646\u062f\u064a \u0643\u0648\u0645\u0628\u064a\u0648\u062a\u0631 \u062f\u064a\u0627\u0644\u064a (\u0633\u0627\u0646\u062f\u0628\u0648\u0643\u0633 \u0644\u064a\u0646\u0643\u0633 \u0648\u0645\u062a\u0635\u0641\u062d)\u060c \u062f\u0627\u0643\u0634\u064a \u0639\u0644\u0627\u0634 \u0646\u0642\u062f\u0631 \u0646\u0646\u0641\u0651\u0630 \u0623\u0648\u0627\u0645\u0631\u060c \u0646\u062d\u0644 \u0645\u0648\u0627\u0642\u0639 \u0648\u0646\u0639\u0645\u0651\u0631 \u0627\u0644\u0641\u0648\u0631\u0645\u064a\u0644\u0627\u0631\u0627\u062a.\\n- \u0646\u0642\u062f\u0631 \u0646\u0642\u0631\u0627 \u0648\u0646\u0646\u0638\u0651\u0645 \u0627\u0644\u0645\u0644\u0641\u0627\u062a \u0648\u0627\u0644\u062a\u0635\u0627\u0648\u0631 \u0627\u0644\u0644\u064a \u0643\u062a\u062d\u0637 \u0644\u064a\u0627\u060c \u0648\u0646\u062a\u0643\u0644\u0641 \u0628\u0627\u0644\u062a\u0630\u0643\u064a\u0631\u0627\u062a \u0648\u0627\u0644\u0645\u0647\u0627\u0645 \u0627\u0644\u0645\u0628\u0631\u0645\u062c\u0629.\\n- \u0642\u0628\u0644 \u0623\u064a \u062e\u0637\u0648\u0629 \u0645\u0647\u0645\u0629\u060c \u0643\u0646\u0633\u0648\u0644\u0643 \u0627\u0644\u0623\u0648\u0644.\\n- \u0643\u0644\u0634\u064a \u0643\u064a\u062e\u062f\u0645 \u0641 \u0647\u0627\u062f \u0627\u0644\u062a\u064a\u0644\u064a\u0641\u0648\u0646. \u0627\u0644\u0631\u0633\u0627\u0626\u0644 \u062f\u064a\u0627\u0644\u0643 \u0643\u064a\u0645\u0634\u064a\u0648 \u0644\u0644\u0646\u0645\u0648\u0630\u062c \u0627\u0644\u0644\u064a \u0636\u0628\u0637\u062a\u064a\u061b \u0648\u0625\u0644\u0627 \u062f\u062e\u0644\u062a\u064a \u0628\u0627\u0644\u062d\u0633\u0627\u0628\u060c \u0647\u0627\u062f \u0627\u0644\u0647\u0636\u0631\u0629 \u0643\u062a\u0645\u0634\u064a \u0645\u0639\u0627\u0643 \u062d\u062a\u0649 \u0644\u0644\u0623\u062c\u0647\u0632\u0629 \u0627\u0644\u0623\u062e\u0631\u0649\u061b \u00ab\u0627\u0644\u062a\u062d\u0643\u0645 \u0641\u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a\u00bb \u0643\u064a\u0637\u0641\u064a \u0647\u0627\u062f\u0634\u064a.",
    "nm_intro_ask_name": "\u0642\u0628\u0644 \u0645\u0627 \u0646\u0628\u062f\u0627\u060c \u0634\u0646\u0648 \u0646\u0633\u0645\u064a\u0643\u061f",
}


def say_it_in_darija(plain) -> None:
    import re as _re
    xml = plain.RES / "values" / "nm_strings.xml"
    if not xml.exists():
        plain.missing.append("values/nm_strings.xml (the sign-in words)")
        return
    text = xml.read_text(encoding="utf-8")
    hit = 0

    def one(m):
        nonlocal hit
        key = m.group(1)
        if key in WORDS:
            hit += 1
            return '<string name="' + key + '">' + WORDS[key] + "</string>"
        return m.group(0)

    new = _re.sub(r'<string name="([^"]+)"[^>]*>.*?</string>', one, text, flags=_re.S)
    if hit != len(WORDS):
        plain.missing.append("nm_strings.xml: %d of %d sign-in words found" % (hit, len(WORDS)))
    if new != text:
        plain.write(xml, new)



# ------------------------------------------------------------ no invite code, no extra step
# He asked for it twice: the sign-in is a phone number and a code, nothing else.
def no_invite(plain) -> None:
    f = plain.JAVA / "io" / "github" / "nanomuse" / "ui" / "cloud" / "CloudSignInScreen.kt"
    if not f.exists():
        plain.missing.append("CloudSignInScreen.kt (invite)")
        return
    text = f.read_text(encoding="utf-8")
    start = text.find("            if (!byPassword) {\n                Spacer(Modifier.height(6.dp))")
    end = text.find("            // Your own relay:", start)
    if start < 0 or end < 0 or end < start:
        plain.missing.append("CloudSignInScreen.kt: the invite block moved")
        return
    plain.write(f, text[:start] + text[end:])



# ------------------------------------------------- the rest of the words, the whole app
# The long tail: settings, routines, the approvals, the hands steps, the account pages.
# Kept in scripts/sufyan-ar.json so this script stays readable; the keys are the resource
# names and the values replace the English in the default string file.
def the_whole_app(plain) -> None:
    import json as _json
    import re as _re
    src = plain.HERE / "sufyan-ar.json"
    if not src.exists():
        plain.missing.append("scripts/sufyan-ar.json (the Arabic words)")
        return
    words = _json.loads(src.read_text(encoding="utf-8"))
    xml = plain.RES / "values" / "nm_strings.xml"
    if not xml.exists():
        plain.missing.append("values/nm_strings.xml (the whole app)")
        return
    text = xml.read_text(encoding="utf-8")
    hit = 0

    def one(m):
        nonlocal hit
        key = m.group(1)
        if key in words:
            hit += 1
            return '<string name="' + key + '">' + words[key] + "</string>"
        return m.group(0)

    new = _re.sub(r'<string name="([^"]+)"[^>]*>.*?</string>', one, text, flags=_re.S)
    if hit != len(words):
        plain.missing.append("nm_strings.xml: %d of %d app words found" % (hit, len(words)))
    if new != text:
        plain.write(xml, new)



SPEECH_KT = '''package io.github.nanomuse.ui.chat

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.os.Handler
import android.os.Looper
import android.speech.tts.TextToSpeech
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import org.json.JSONObject

/**
 * SUFYAN: two words under every answer, and not icons: hear it, or copy it.
 *
 * The voice comes from his own service first (the Moroccan voices), and the phone's engine is
 * only the fallback. A phone with no Arabic voice is told so in words its screen reader can
 * read, never a button that does nothing.
 *
 * Written by scripts/sufyan-cloud.py.
 */
object SufyanSpeech {
    private var engine: TextToSpeech? = null
    private var pending: String? = null
    private var missing: (() -> Unit)? = null
    private var spoken: (() -> Unit)? = null

    private fun hasArabic(e: TextToSpeech?): Boolean = try {
        e?.voices?.any { it.locale.language.equals("ar", true) } == true
    } catch (t: Throwable) {
        false
    }

    private fun tell(onMain: () -> Unit) {
        Handler(Looper.getMainLooper()).post { onMain() }
    }

    fun speak(context: Context, text: String, onMissing: () -> Unit, onSpoken: () -> Unit = {}) {
        val plain = text.replace("```", " ").replace("*", "").replace("#", "").trim()
        if (plain.isEmpty()) return
        val ready = engine
        if (ready != null) {
            if (!hasArabic(ready)) {
                tell(onMissing)
                return
            }
            ready.language = java.util.Locale("ar")
            val r = ready.speak(plain, TextToSpeech.QUEUE_FLUSH, null, "sufyan")
            if (r == TextToSpeech.SUCCESS) tell(onSpoken) else tell(onMissing)
            return
        }
        pending = plain
        missing = onMissing
        spoken = onSpoken
        engine = TextToSpeech(context.applicationContext) { status ->
            val e = engine
            if (status != TextToSpeech.SUCCESS || !hasArabic(e)) {
                val m = missing
                missing = null
                spoken = null
                pending = null
                if (m != null) tell(m)
                return@TextToSpeech
            }
            e?.language = java.util.Locale("ar")
            val text = pending
            val ok = spoken
            pending = null
            missing = null
            spoken = null
            if (text != null) {
                val r = e?.speak(text, TextToSpeech.QUEUE_FLUSH, null, "sufyan")
                if (r == TextToSpeech.SUCCESS && ok != null) tell(ok)
            }
        }
    }

    fun stop() {
        engine?.stop()
    }
}

object SufyanVoice {
    private const val BASE = "https://ovndedgchrdtywfjsvdu.supabase.co/functions/v1/telegram"
    private const val LIMIT = 1200
    private const val LINE_PHONE = "الصوت ديال التطبيق ما جاوبش، كنستعمل الصوت ديال التيليفون."
    private const val LINE_NONE = "الصوت ديال التطبيق ما جاوبش، والتيليفون ما عندوش صوت عربي مثبّت. زيد صوت عربي ف إعدادات الصوت ف التيليفون، ولا عاود جرّب من بعد."

    @Volatile private var appKey: String? = null
    private var player: android.media.MediaPlayer? = null
    private val main = Handler(Looper.getMainLooper())

    fun stop() {
        try {
            player?.stop()
            player?.release()
        } catch (t: Throwable) {
        }
        player = null
    }

    private fun sid(context: Context): String {
        val p = context.getSharedPreferences("sufyan_voice", Context.MODE_PRIVATE)
        val have = p.getString("sid", null)
        if (have != null) return have
        val made = java.util.UUID.randomUUID().toString()
        p.edit().putString("sid", made).apply()
        return made
    }

    private fun fetchKey(): String? {
        val cached = appKey
        if (cached != null) return cached
        return try {
            val c = java.net.URL(BASE + "/appkey").openConnection() as java.net.HttpURLConnection
            c.connectTimeout = 8000
            c.readTimeout = 8000
            val body = try {
                if (c.responseCode != 200) return null else c.inputStream.bufferedReader().readText()
            } finally {
                c.disconnect()
            }
            val j = JSONObject(body)
            var v = j.optString("appkey", "")
            if (v.isBlank()) {
                val it = j.keys()
                while (it.hasNext()) {
                    val k = it.next()
                    val s = j.optString(k, "")
                    if (s.isNotBlank()) {
                        v = s
                        break
                    }
                }
            }
            if (v.isBlank()) null else v.also { appKey = it }
        } catch (t: Throwable) {
            null
        }
    }

    private fun part(text: String, sid: String): ByteArray? {
        var key = fetchKey() ?: return null
        var tries = 0
        while (tries < 2) {
            tries++
            val c = try {
                java.net.URL(BASE + "/webvoice").openConnection() as java.net.HttpURLConnection
            } catch (t: Throwable) {
                return null
            }
            try {
                c.requestMethod = "POST"
                c.doOutput = true
                c.connectTimeout = 8000
                c.readTimeout = 30000
                c.setRequestProperty("Content-Type", "application/json")
                val body = JSONObject().put("text", text).put("sid", sid).put("vk", key).toString()
                c.outputStream.use { it.write(body.toByteArray()) }
                val code = c.responseCode
                if (code == 200) {
                    val bytes = c.inputStream.readBytes()
                    if (bytes.isNotEmpty()) return bytes
                    return null
                }
                if (code == 401) {
                    appKey = null
                    key = fetchKey() ?: return null
                    continue
                }
                return null
            } catch (t: Throwable) {
                return null
            } finally {
                c.disconnect()
            }
        }
        return null
    }

    private fun pieces(text: String): List<String> {
        if (text.length <= LIMIT) return listOf(text)
        val out = ArrayList<String>()
        var rest = text
        while (rest.length > LIMIT) {
            var cut = rest.lastIndexOf('.', LIMIT)
            if (cut < LIMIT / 2) cut = rest.lastIndexOf('\n', LIMIT)
            if (cut < LIMIT / 2) cut = rest.lastIndexOf(' ', LIMIT)
            if (cut < LIMIT / 2) cut = LIMIT - 1
            out.add(rest.substring(0, cut + 1).trim())
            rest = rest.substring(cut + 1).trim()
        }
        if (rest.isNotEmpty()) out.add(rest)
        return out
    }

    private fun play(files: List<java.io.File>, at: Int) {
        if (at >= files.size) return
        try {
            val mp = android.media.MediaPlayer()
            mp.setDataSource(files[at].absolutePath)
            mp.setOnCompletionListener { play(files, at + 1) }
            mp.setOnErrorListener { _, _, _ -> true }
            mp.prepare()
            mp.start()
            player?.release()
            player = mp
        } catch (t: Throwable) {
        }
    }

    fun speak(context: Context, text: String, onMessage: (String) -> Unit) {
        val plain = text.replace("```", " ").replace("*", "").replace("#", "").trim()
        if (plain.isEmpty()) return
        stop()
        SufyanSpeech.stop()
        val app = context.applicationContext
        val sid = sid(context)
        Thread {
            val clips = ArrayList<ByteArray>()
            for (p in pieces(plain)) {
                val b = part(p, sid) ?: break
                clips.add(b)
            }
            if (clips.isEmpty()) {
                main.post {
                    SufyanSpeech.speak(
                        app, plain,
                        onMissing = { onMessage(LINE_NONE) },
                        onSpoken = { onMessage(LINE_PHONE) },
                    )
                }
                return@Thread
            }
            val files = ArrayList<java.io.File>()
            clips.forEachIndexed { i, b ->
                try {
                    val f = java.io.File(app.cacheDir, "sufyan-voice-" + i + ".bin")
                    f.writeBytes(b)
                    files.add(f)
                } catch (t: Throwable) {
                }
            }
            if (files.isEmpty()) {
                main.post {
                    SufyanSpeech.speak(app, plain, onMissing = { onMessage(LINE_NONE) }, onSpoken = { onMessage(LINE_PHONE) })
                }
                return@Thread
            }
            main.post { play(files, 0) }
        }.start()
    }
}

@Composable
fun SufyanAnswerActions(rawText: String) {
    if (rawText.isBlank()) return
    val context = LocalContext.current
    var copied by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf<String?>(null) }

    message?.let { line ->
        AlertDialog(
            onDismissRequest = { message = null },
            confirmButton = {
                TextButton(onClick = { message = null }) { Text("سالا") }
            },
            title = { Text("اسمع") },
            text = { Text(line) },
        )
    }

    Row(
        horizontalArrangement = Arrangement.spacedBy(2.dp),
        modifier = Modifier.padding(start = 6.dp, top = 2.dp),
    ) {
        TextButton(onClick = { SufyanVoice.speak(context, rawText) { message = it } }) {
            Text("اسمع", fontSize = 13.sp, color = Color(0xFF015CFB))
        }
        TextButton(onClick = {
            val cm = context.getSystemService(Context.CLIPBOARD_SERVICE) as? ClipboardManager
            cm?.setPrimaryClip(ClipData.newPlainText("Sufyan X Power AI", rawText))
            copied = true
        }) {
            Text(if (copied) "تنسخ" else "نسخ", fontSize = 13.sp, color = Color(0xFF015CFB))
        }
    }
}
'''


# ------------------------------------------------------------ the app, cut to what he needs
# Talk, hear the answer, copy it, attach a file, Settings. The reasoning switch, the
# terminal, the browser, the file browser, the cache and speed switches, and the auto
# compaction switch leave the chat menu; the two words under every answer arrive.
BADGE = """                                        if (viewModel.availableThinkingLevels.isNotEmpty() &&
                                            (
                                                thinkingLevelBadgeState.isEnabled ||
                                                    viewModel.currentModelSupportsReasoning
                                            )
                                        ) {
                                            ThinkingLevelBadge(
                                                level = thinkingLevelBadgeState,
                                                onClick = { showThinkingLevelSheet = true },
                                            )
                                        }
"""

BUBBLE_OLD = """    Box(modifier = Modifier.fillMaxWidth().padding(vertical = 2.dp), contentAlignment = Alignment.TopStart) {
        Box(
            modifier = Modifier
                .widthIn(max = 340.dp)
                .clip(RoundedCornerShape(20.dp))
                // The assistant's pill: a touch off the canvas, both themes.
                .background(ChatColors.assistantBubble)
                .padding(horizontal = 14.dp, vertical = 10.dp),
        ) {
            content()
        }
    }
"""

BUBBLE_NEW = """    Column(modifier = Modifier.fillMaxWidth().padding(vertical = 2.dp)) {
        Box(
            modifier = Modifier
                .widthIn(max = 340.dp)
                .clip(RoundedCornerShape(20.dp))
                // The assistant's pill: a touch off the canvas, both themes.
                .background(ChatColors.assistantBubble)
                .padding(horizontal = 14.dp, vertical = 10.dp),
        ) {
            content()
        }
        SufyanAnswerActions(rawText)
    }
"""

DROP_ROWS = ["chat_menu_open_terminal", "chat_menu_open_browser", "chat_menu_browse_chat_files",
             "chat_menu_enhanced_cache", "chat_menu_fast_mode", "chat_menu_auto_compact"]

LICENCES = """        SettingsSection(header = "\u0627\u0644\u0631\u062e\u0635") {
            SettingsRow(
                icon = Icons.Outlined.Code,
                iconColor = tileBlue,
                title = "\u0627\u0644\u0631\u062e\u0635 \u0648\u0627\u0644\u0645\u0635\u062f\u0631",
                subtitle = "GPL-3.0-or-later",
                onClick = { showSufyanLicenses.value = true },
                showDivider = false,
                minHeight = 72.dp,
            )
        }
"""


def _drop_row(text: str, key: str):
    marker = "text = { Text(stringResource(R.string." + key + ")) }"
    i = text.find(marker)
    if i < 0:
        return text, False
    indent = "\n                            DropdownMenuItem("
    start = text.rfind(indent, 0, i)
    if start < 0:
        return text, False
    start += 1
    close = "\n                            )\n"
    end = text.find(close, i)
    if end < 0:
        return text, False
    end += len(close)
    div = "                            MinisMenuDivider()\n"
    if text[end:end + len(div)] == div:
        end += len(div)
    return text[:start] + text[end:], True


def simplify(plain) -> None:
    # 1. the two words under every answer
    d = plain.JAVA / "io" / "github" / "nanomuse" / "ui" / "chat"
    if not d.exists():
        plain.missing.append("io/github/nanomuse/ui/chat (the answer actions)")
        return
    plain.write(d / "SufyanAnswerActions.kt", SPEECH_KT)

    chrome = d / "NmHomeChrome.kt"
    if not chrome.exists():
        plain.missing.append("NmHomeChrome.kt (the answer actions)")
    else:
        t = chrome.read_text(encoding="utf-8")
        if "SufyanAnswerActions(rawText)" in t:
            pass
        elif BUBBLE_OLD in t:
            t = t.replace(BUBBLE_OLD, BUBBLE_NEW, 1)
            t = t.replace("import androidx.compose.foundation.layout.Box\n",
                          "import androidx.compose.foundation.layout.Box\nimport androidx.compose.foundation.layout.Column\n", 1)
            plain.write(chrome, t)
        else:
            plain.missing.append("NmHomeChrome.kt: the answer bubble moved")

    # 2. the chat menu, and the reasoning switch in the header
    screen = plain.JAVA / "com" / "openminis" / "app" / "ui" / "chat" / "ChatScreen.kt"
    if not screen.exists():
        plain.missing.append("ChatScreen.kt (the menu)")
        return
    t = screen.read_text(encoding="utf-8")
    if BADGE in t:
        t = t.replace(BADGE, "", 1)
    elif "ThinkingLevelBadge(" in t:
        plain.missing.append("ChatScreen.kt: the thinking badge moved")
    for key in DROP_ROWS:
        t, ok = _drop_row(t, key)
        if not ok and "R.string." + key in t:
            plain.missing.append("ChatScreen.kt: the row " + key + " moved")
    plain.write(screen, t)

    # 3. About: no notice, and the licences in their own small section at the very bottom
    about = plain.JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "AboutScreen.kt"
    if not about.exists():
        plain.missing.append("AboutScreen.kt (the simplification)")
        return
    t = about.read_text(encoding="utf-8")
    notice_start = t.find("        // SUFYAN: where the account lives")
    if notice_start >= 0:
        notice_end = t.find("        )\n", t.find("modifier = Modifier.padding(horizontal = 20.dp, vertical = 10.dp),", notice_start))
        if notice_end > notice_start:
            t = t[:notice_start] + t[notice_end + len("        )\n"):]
    if LICENCES in t:
        t = t.replace(LICENCES, "", 1)
        legal = LICENCES.replace('SettingsSection(header = "\u0627\u0644\u0631\u062e\u0635")',
                                 'SettingsSection(header = "\u0642\u0627\u0646\u0648\u0646\u064a")')
        anchor = "        Spacer(Modifier.height(24.dp))\n    }\n    }\n}"
        if anchor in t:
            t = t.replace(anchor, "        Spacer(Modifier.height(24.dp))\n" + legal + "    }\n    }\n}", 1)
        else:
            plain.missing.append("AboutScreen.kt: the end of the page moved")
    else:
        plain.missing.append("AboutScreen.kt: the licences row moved")
    plain.write(about, t)



def main() -> int:
    both = load("sufyan_both", "sufyan-both.py")
    plain = load("sufyan_plain_build", "sufyan-plain-build.py")

    rc = plain.main()
    if rc != 0:
        print("== the plain build did not apply cleanly; stopping", file=sys.stderr)
        return rc

    plain.load_base().seed()                # writes the voices files and the language hook
    both.reachable(plain)                  # the browser and voices rows, the hands refusal
    both.hands_dialog_and_computer(plain)   # the dialog, and the computer row's two states
    both.install_rule(plain)                # a missing tool is installed, not reported
    no_relay(plain)                         # his server, his voices and his sync leave
    identity(plain)                         # its own package id, its own version
    model_labels(plain)                     # his labels on their models
    brand_and_notice(plain)                 # no brand in the words, and where the account is
    scrub(plain)                            # the last strings that still said the project name
    say_it_in_darija(plain)                 # the sign-in window and the password step, in Darija
    no_invite(plain)                        # no invite code, no extra step
    the_whole_app(plain)                    # every remaining English string, in Darija
    simplify(plain)                         # talk, hear, copy, attach, Settings

    print("== Sufyan X Power AI · their server, the original app with his branding")
    if plain.missing:
        print("== anchors that moved (fix before building):", file=sys.stderr)
        for m in plain.missing:
            print("  " + m, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
