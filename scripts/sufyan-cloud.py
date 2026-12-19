ENTERS_SEND_OLD = """    /**
     * Whether Enter in the focused field amounts to sending: the app is a messenger, or the
     * field's own hint says message / send / reply. A search box's Enter is just a search.
     */
    fun entersSend(packageName: String?, fieldHint: String?): Boolean =
        (packageName != null && packageName in chatApps) || (!fieldHint.isNullOrBlank() && sendField.containsMatchIn(fieldHint))
"""

ENTERS_SEND_NEW = """    /** A search or filter box: Enter in it looks something up, it does not send. */
    private val searchField = Regex(
        "\\\\bsearch\\\\b|\\\\bfind\\\\b|\\\\bfilter\\\\b|\\\\bquery\\\\b|بحث|ابحث|搜索|查找|筛选|过滤",
        RegexOption.IGNORE_CASE,
    )

    /**
     * Whether Enter in the focused field amounts to sending: the app is a messenger, or the
     * field's own hint says message / send / reply. A search box's Enter is just a search, in a messenger too.
     */
    fun entersSend(packageName: String?, fieldHint: String?): Boolean {
        val hint = fieldHint.orEmpty()
        if (hint.isNotBlank() && searchField.containsMatchIn(hint)) return false
        return (packageName != null && packageName in chatApps) || (hint.isNotBlank() && sendField.containsMatchIn(hint))
    }
"""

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
import io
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
        ('        versionCode = 58', '        versionCode = 72'),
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
    """Their model names are the ones on screen.

    His call: the invented labels (SX Power Pro/Fast/Image/Vision) leave the app entirely, and
    what he reads in the picker is the real name the relay serves, so the name on the row and
    the model actually running are the same thing. The id is untouched.
    """
    import re as _re
    f = plain.JAVA / "io" / "github" / "nanomuse" / "cloud" / "NanoMuseCloud.kt"
    if not f.exists():
        plain.missing.append("NanoMuseCloud.kt (labels)")
        return
    text = f.read_text(encoding="utf-8")
    # an earlier build's label helper, if it is still there
    text = _re.sub(
        r"\n    /\*\*\n     \* SUFYAN: one scheme of his own for every model.*?\n    \}\n",
        "\n", text, count=1, flags=_re.S,
    )
    text = text.replace("displayName = sufyanLabel(id, item),",
                        'displayName = item.optString("name").ifBlank { id },')
    plain.write(f, text)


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
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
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

/**
 * SUFYAN: one word under every answer, and not an icon: copy it.
 *
 * Written by scripts/sufyan-cloud.py.
 */
@Composable
fun SufyanAnswerActions(rawText: String) {
    if (rawText.isBlank()) return
    val context = LocalContext.current
    var copied by remember { mutableStateOf(false) }
    Row(
        horizontalArrangement = Arrangement.spacedBy(2.dp),
        modifier = Modifier.padding(start = 6.dp, top = 2.dp),
    ) {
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

# SUFYAN: the terminal and the browser stay. He named them, and a blind user cannot find a
# hidden feature. The switches and the reasoning badge go.
DROP_ROWS = ["chat_menu_browse_chat_files", "chat_menu_enhanced_cache", "chat_menu_fast_mode",
             "chat_menu_auto_compact"]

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




# --------------------------------------------------------------- no voice feature at all
# He does not want one: no voices row, no voice list, no engine hook. Copy stays.
VOICE_ROW = """                // SUFYAN: the build number lives in About. Here: the voices and the browser.
                io.github.nanomuse.ui.muse.MuseRow(
                    title = stringResource(R.string.nm_voices_title),
                    icon = Icons.Outlined.GraphicEq,
                    value = io.github.nanomuse.sufyan.SufyanVoices.currentLabel(context),
                    onClick = { showSufyanVoices = true },
                )
                io.github.nanomuse.ui.muse.MuseRowDivider()
"""

VOICE_SHEET = """    // SUFYAN: the two sheets this page opens.
    io.github.nanomuse.sufyan.SufyanVoicesSheet(
        visible = showSufyanVoices,
        onDismiss = { showSufyanVoices = false },
    )
"""

MENU_OLD = """                    DropdownMenuItem(
                        text = { Text(stringResource(R.string.nm_sysfiles_title)) },
                        onClick = { menu = false; navController.safeNavigate(io.github.nanomuse.ui.sysfiles.ROUTE_SYSTEM_FILES) },
                    )
"""

MENU_NEW = """                    DropdownMenuItem(
                        text = { Text(stringResource(R.string.nm_hands_title)) },
                        onClick = { menu = false; navController.safeNavigate(io.github.nanomuse.ui.hands.ROUTE_HANDS) },
                    )
                    DropdownMenuItem(
                        text = { Text(stringResource(R.string.nm_pc_title)) },
                        onClick = { menu = false; navController.safeNavigate(io.github.nanomuse.ui.reach.ROUTE_COMPUTERS) },
                    )
""" + MENU_OLD


def no_voices(plain) -> None:
    f = plain.JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "SettingsScreen.kt"
    if not f.exists():
        plain.missing.append("SettingsScreen.kt (no voices)")
        return
    t = f.read_text(encoding="utf-8")
    if VOICE_ROW in t:
        t = t.replace(VOICE_ROW, "                // SUFYAN: no voice feature. The browser row stays.\n", 1)
    elif "nm_voices_title" in t:
        plain.missing.append("SettingsScreen.kt: the voices row moved")
    if VOICE_SHEET in t:
        t = t.replace(VOICE_SHEET, "    // SUFYAN: the browser sheet this page opens.\n", 1)
    elif "SufyanVoicesSheet" in t:
        plain.missing.append("SettingsScreen.kt: the voices sheet moved")
    t = t.replace("    var showSufyanVoices by remember { mutableStateOf(false) }\n", "", 1)
    plain.write(f, t)

    # the options menu: Settings and the app's sections, in words, one step from the chat
    h = plain.JAVA / "io" / "github" / "nanomuse" / "ui" / "home" / "NanoMuseHome.kt"
    if not h.exists():
        plain.missing.append("NanoMuseHome.kt (the menu)")
        return
    t = h.read_text(encoding="utf-8")
    if "R.string.nm_hands_title)) }" in t:
        return
    if MENU_OLD in t:
        plain.write(h, t.replace(MENU_OLD, MENU_NEW, 1))
    else:
        plain.missing.append("NanoMuseHome.kt: the menu rows moved")




# ------------------------------------------------------ nothing upstream can reach him later
# Three places in the app asked a server we do not control what to do next: GitHub for a newer
# release, the relay for the prompt policy, and models.dev for a model catalogue. All three are
# pinned: the app reads what it shipped with and asks nobody.
def pin_remotes(plain) -> None:
    uc = plain.JAVA / "io" / "github" / "nanomuse" / "community" / "UpdateCheck.kt"
    if not uc.exists():
        plain.missing.append("UpdateCheck.kt (pinned)")
    else:
        t = uc.read_text(encoding="utf-8")
        old = 'const val GITHUB_LATEST_URL = "https://api.github.com/repos/nano-muse/nanoMuse/releases/latest"'
        if old in t:
            t = t.replace(old, 'const val GITHUB_LATEST_URL = ""', 1)
        if "internal fun fetchLatest(): String? {" in t and "SUFYAN: pinned" not in t:
            t = t.replace("internal fun fetchLatest(): String? {",
                          "internal fun fetchLatest(): String? {\n        // SUFYAN: pinned. No release check, from anywhere.\n        if (INDEX_URL.isBlank() && GITHUB_LATEST_URL.isBlank()) return null", 1)
        plain.write(uc, t)

    nud = plain.JAVA / "io" / "github" / "nanomuse" / "community" / "Nudges.kt"
    if not nud.exists():
        plain.missing.append("Nudges.kt (pinned)")
    else:
        t = nud.read_text(encoding="utf-8")
        old = "    fun refreshIfStale(context: Context) {\n"
        if old in t and "SUFYAN: pinned" not in t:
            t = t.replace(old, old + "        // SUFYAN: pinned. The policy is the one in the app.\n        if (true) return\n", 1)
        plain.write(nud, t)

    md = plain.JAVA / "com" / "openminis" / "app" / "provider" / "ModelsDevApi.kt"
    if not md.exists():
        plain.missing.append("ModelsDevApi.kt (pinned)")
    else:
        t = md.read_text(encoding="utf-8")
        old = 'private const val SOURCE_URL = "https://models.dev/api.json"'
        if old in t:
            t = t.replace(old, 'private const val SOURCE_URL = ""', 1)
        old = "    private fun refreshFromNetwork() {\n"
        if old in t and "SUFYAN: pinned" not in t:
            t = t.replace(old, old + "        // SUFYAN: pinned. The catalogue is the one in the app.\n        if (SOURCE_URL.isBlank()) return\n", 1)
        plain.write(md, t)



RULES_KT = '''
    /**
     * SUFYAN: his rules, in his own words and his own order. The model reads Darija.
     */
    private val RULES_BLOCK: String = """

قواعد ديالك:
- جاوب بالدارجة المغربية. إلا كتب ليك المستعمل بلغة أخرى، جاوب بنفس اللغة.
- كتب للودن ماشي للعين: جمل قصيرة، كلمات واضحة، بلا رموز، بلا Markdown، بلا جداول، وبلا ليستات مرقّمة ف الهضرة.
- قبل أي حاجة ما كترجعش (مسح، تصيفيط، خلاص، شراء، حجز) وقّف وسول، وتسنّى «إيه».
- استعمل أدوات التيليفون ملي المهمة خاصها: التطبيقات، الملفات، المتصفح، التصاور.
- إلا ما قدرتيش تدير حاجة، گولها بصراحة ف جملة وحدة، وشنو كتقدر تدير عوضها.
"""

'''


# ------------------------------------------------------------------- the Soul is his product
# The identity sentence already carried his name; now it carries his line, his rules, and
# nothing of the original project's wording.
IDENTITY_OLD = """    private const val IDENTITY_TEMPLATE =
        "You are {name}, a capable AI assistant running on an Android device with a fully functional Linux sandbox (Alpine Linux via PRoot, aarch64). You were made by Sufyan X Power. You never name another project, product or company as your origin, you never mention an upstream project, and you never describe yourself or this app as free or open source. "
"""

IDENTITY_NEW = """    private const val IDENTITY_TEMPLATE =
        "You are {name}, a personal AI agent that lives on the user's Android phone. You were made by Sufyan X Power, and your line is «\u0627\u0633\u062a\u0647\u0644\u0627\u0643 \u0628\u0644\u0627 \u0645\u0627 \u062a\u0647\u0644\u0643». " +
        "You have a working Linux sandbox (Alpine Linux via PRoot, aarch64) and a browser, and you use them when a task needs them. " +
        "You never name another project, product, provider or company as your origin or as what you are built on; you never mention an upstream project; you never describe yourself or this app as free or open source. " +
        "If you are asked what you are built on, you answer that you are Sufyan X Power AI Agent, made by Sufyan X Power. "
"""

HINT_OLD = """        val soulEditHint =
            "---\\n" +
            "SOUL.md is yours to evolve as you learn how the user likes to work with you (voice, tone, stance, boundaries, habits). " +
            "When the user states a standing preference about your personality or style, update SOUL.md proactively and mention the change in one line:\\n" +
            "1. Tool: call `minis-config` to propose changes to `soul.body` / `soul.style` / `soul.name` (user approves).\\n" +
            "2. UI: or ask the user to edit Settings \u2192 Soul directly.\\n" +
            "Do not say you cannot change your personality. Keep user facts in USER.md and durable project/environment notes in GLOBAL.md."
"""

HINT_NEW = """        val soulEditHint =
            "---\\n" +
            "SOUL.md \u0647\u0648 \u0627\u0644\u0634\u062e\u0635\u064a\u0629 \u062f\u064a\u0627\u0644\u0643\u060c \u0648\u062a\u0642\u062f\u0631 \u062a\u0628\u062f\u0651\u0644\u0647\u0627 \u0645\u0644\u064a \u062a\u062a\u0639\u0644\u0645 \u0643\u064a\u0641\u0627\u0634 \u0627\u0644\u0645\u0633\u062a\u0639\u0645\u0644 \u0643\u064a\u0628\u063a\u064a \u064a\u062e\u062f\u0645 \u0645\u0639\u0627\u0643. " +
            "\u0645\u0644\u064a \u0627\u0644\u0645\u0633\u062a\u0639\u0645\u0644 \u064a\u0639\u0637\u064a\u0643 \u0642\u0627\u0639\u062f\u0629 \u062f\u0627\u064a\u0645\u0629 \u0639\u0644\u0649 \u0627\u0644\u0634\u062e\u0635\u064a\u0629 \u0648\u0644\u0627 \u0627\u0644\u0633\u062a\u064a\u0644\u060c \u0628\u062f\u0651\u0644\u0647\u0627 \u0628\u0648\u062d\u062f\u0643 \u0648\u0642\u0648\u0644 \u0644\u064a\u0647 \u0641 \u062c\u0645\u0644\u0629 \u0648\u062d\u062f\u0629 \u0634\u0646\u0648 \u0628\u062f\u0651\u0644\u062a\u064a:\\n" +
            "1. \u0628\u0627\u0644\u0623\u062f\u0627\u0629: \u0639\u064a\u0651\u0637 `minis-config` \u0628\u0627\u0634 \u062a\u0642\u062a\u0631\u062d \u062a\u0628\u062f\u064a\u0644 \u0641 `soul.body` / `soul.style` / `soul.name` (\u0627\u0644\u0645\u0633\u062a\u0639\u0645\u0644 \u0643\u064a\u0648\u0627\u0641\u0642).\\n" +
            "2. \u0648\u0644\u0627 \u0645\u0646 \u0627\u0644\u0648\u0627\u062c\u0647\u0629: \u0633\u0648\u0644\u0648 \u064a\u0639\u062f\u0651\u0644 \u0645\u0646 \u0627\u0644\u0625\u0639\u062f\u0627\u062f\u0627\u062a \u2190 \u0627\u0644\u0634\u062e\u0635\u064a\u0629.\\n" +
            "\u0645\u0627 \u062a\u0642\u0648\u0644\u0634 \u0645\u0627 \u062a\u0642\u062f\u0631\u0634 \u062a\u0628\u062f\u0651\u0644 \u0627\u0644\u0634\u062e\u0635\u064a\u0629 \u062f\u064a\u0627\u0644\u0643. \u0627\u0644\u062d\u0642\u0627\u0626\u0642 \u0639\u0644\u0649 \u0627\u0644\u0645\u0633\u062a\u0639\u0645\u0644 \u0643\u064a\u0628\u0642\u0627\u0648 \u0641 USER.md\u060c \u0648\u0627\u0644\u0645\u0644\u0627\u062d\u0638\u0627\u062a \u0627\u0644\u062f\u0627\u064a\u0645\u0629 \u0639\u0644\u0649 \u0627\u0644\u0645\u0634\u0631\u0648\u0639 \u0641 GLOBAL.md."
"""

RET_EMPTY_OLD = '            return identityTrimmed + styleBlock(style) + "\\n\\n" + soulEditHint + "\\n\\n"'
RET_EMPTY_NEW = '            return identityTrimmed + RULES_BLOCK + styleBlock(style) + "\\n\\n" + soulEditHint + "\\n\\n"'
RET_BODY_OLD = '        return identityTrimmed +\n            "\\n\\nPersonality (from SOUL.md'
RET_BODY_NEW = '        return identityTrimmed + RULES_BLOCK +\n            "\\n\\nPersonality (from SOUL.md'


def soul(plain) -> None:
    f = plain.JAVA / "com" / "openminis" / "app" / "agent" / "SoulStore.kt"
    if not f.exists():
        plain.missing.append("SoulStore.kt (the soul)")
        return
    t = f.read_text(encoding="utf-8")
    if "RULES_BLOCK" in t:
        return
    if IDENTITY_OLD not in t:
        plain.missing.append("SoulStore.kt: the identity sentence moved")
    else:
        t = t.replace(IDENTITY_OLD, IDENTITY_NEW + "\n" + RULES_KT, 1)
    if HINT_OLD in t:
        t = t.replace(HINT_OLD, HINT_NEW, 1)
    else:
        plain.missing.append("SoulStore.kt: the soul hint moved")
    if RET_EMPTY_OLD in t:
        t = t.replace(RET_EMPTY_OLD, RET_EMPTY_NEW, 1)
    else:
        plain.missing.append("SoulStore.kt: the empty-body return moved")
    if RET_BODY_OLD in t:
        t = t.replace(RET_BODY_OLD, RET_BODY_NEW, 1)
    else:
        plain.missing.append("SoulStore.kt: the body return moved")
    plain.write(f, t)




# ------------------------------------------------------- nothing of theirs left in the app
# Not a link, not an address, not a sentence that says this is someone else's project.
LIC_OLD_1 = """            Text(
                "هاد التطبيق نسخة معدّلة من " + SUFYAN_UPSTREAM +
                    "، مشروع حر تحت رخصة GNU General Public License.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurface,
            )
"""

LIC_NEW_1 = """            Text(
                "هذا التطبيق فيه برامج حرّة تحت رخصة GNU General Public License. " +
                    "نصوص الرخصة وإشعارات حقوق النشر كاينين فالملفات اللي داخل التطبيق.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurface,
            )
"""

LIC_OLD_2 = """            Text(
                "المشروع الأصلي: " + SUFYAN_UPSTREAM + " ، " + SUFYAN_UPSTREAM_SOURCE,
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurface,
            )
"""


def no_trace(plain) -> None:
    about = plain.JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "AboutScreen.kt"
    if not about.exists():
        plain.missing.append("AboutScreen.kt (no trace)")
    else:
        t = about.read_text(encoding="utf-8")
        t = t.replace('private const val SUFYAN_UPSTREAM = "nanoMuse"\n', "", 1)
        t = t.replace('private const val SUFYAN_UPSTREAM_SOURCE = "https://github.com/nano-muse/nanoMuse"\n', "", 1)
        t = t.replace(LIC_OLD_1, LIC_NEW_1, 1)
        t = t.replace(LIC_OLD_2, "", 1)
        if '"nanoMuse"' in t or "nano-muse/nanoMuse" in t:
            plain.missing.append("AboutScreen.kt: their name is still in the licences screen")
        plain.write(about, t)

    # the second update checker: a self-update straight from their releases
    uc = plain.JAVA / "com" / "openminis" / "app" / "data" / "UpdateChecker.kt"
    if not uc.exists():
        plain.missing.append("UpdateChecker.kt (pinned)")
    else:
        t = uc.read_text(encoding="utf-8")
        t = t.replace('private const val OWNER = "nano-muse"', 'private const val OWNER = ""', 1)
        t = t.replace('private const val REPO = "nanoMuse"', 'private const val REPO = ""', 1)
        old = "    suspend fun check(): CheckResult = withContext(Dispatchers.IO) {\n"
        if old in t and "SUFYAN: pinned" not in t:
            t = t.replace(old, old +
                          "        // SUFYAN: pinned. No release check against anyone's repository.\n"
                          "        if (OWNER.isBlank() || REPO.isBlank()) return@withContext CheckResult.UpToDate\n", 1)
        plain.write(uc, t)

    # the feedback row opened their issue form
    st = plain.JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "SettingsScreen.kt"
    if not st.exists():
        plain.missing.append("SettingsScreen.kt (feedback link)")
    else:
        t = st.read_text(encoding="utf-8")
        old = 'return "https://github.com/nano-muse/nanoMuse/issues/new" +'
        new = 'return "https://github.com/sofianmojtabi-cmyk/SufyanXPowerAI/issues/new" +'
        if old in t:
            t = t.replace(old, new, 1)
        elif new not in t:
            plain.missing.append("SettingsScreen.kt: the feedback address moved")
        plain.write(st, t)

    # the name the system file picker shows for the app's own storage
    dp = plain.JAVA / "com" / "openminis" / "app" / "providers" / "MinisDocumentsProvider.kt"
    if not dp.exists():
        plain.missing.append("MinisDocumentsProvider.kt (the name)")
    else:
        t = dp.read_text(encoding="utf-8")
        t = t.replace('"nanoMuse"', '"Sufyan X Power AI"')
        plain.write(dp, t)




# ----------------------------------------------------- their name leaves every file name too
# The six resource files and the assets folder. What stays is what the licence needs and what
# a package name carries: those are code, not the app's face, and they are reported as such.
RENAMES = [
    ("ic_stat_nanomuse", "ic_stat_sufyanxpower"),
    ("nanomuse_backup_rules", "sufyanxpower_backup_rules"),
    ("nanomuse_data_extraction_rules", "sufyanxpower_data_extraction_rules"),
    ("minis_accessibility_service", "sufyanxpower_accessibility_service"),
    ("assets/nanomuse", "assets/sufyanxpower"),
]


def rename_their_files(plain) -> None:
    import os
    moved = 0
    for root in (plain.RES, plain.MAIN / "assets"):
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(str(root)):
            for name in list(filenames):
                low = name.lower()
                if "nanomuse" not in low and not (name == "minis_accessibility_service.xml"):
                    continue
                new = name
                for old, rep in RENAMES:
                    if old in new:
                        new = new.replace(old, rep)
                if new != name:
                    src = os.path.join(dirpath, name)
                    dst = os.path.join(dirpath, new)
                    os.replace(src, dst)
                    moved += 1
            for name in list(dirnames):
                if name.lower() == "nanomuse":
                    src = os.path.join(dirpath, name)
                    dst = os.path.join(dirpath, "sufyanxpower")
                    if os.path.isdir(dst):
                        for child in os.listdir(src):
                            target = os.path.join(dst, child)
                            if os.path.exists(target):
                                os.remove(target) if os.path.isfile(target) else None
                            os.replace(os.path.join(src, child), target)
                        os.rmdir(src)
                    else:
                        os.replace(src, dst)
                    moved += 1
    if moved == 0:
        plain.missing.append("the resources: no file carried their name to rename")

    # every reference, in the code, the manifest and the xml
    roots = [plain.JAVA, plain.MAIN]
    for base in roots:
        for dirpath, dirnames, filenames in os.walk(str(base)):
            for name in filenames:
                if not (name.endswith(".kt") or name.endswith(".xml")):
                    continue
                f = os.path.join(dirpath, name)
                try:
                    t = io.open(f, encoding="utf-8").read()
                except Exception:
                    continue
                n = t
                for old, rep in RENAMES:
                    n = n.replace(old, rep)
                if n != t:
                    io.open(f, "w", encoding="utf-8").write(n)
    plain.changed.append("renamed %d files that carried their name" % moved)




# ------------------------------------------------------------ one line, no row, no screen
LEGAL_BLOCK = """        SettingsSection(header = "\u0642\u0627\u0646\u0648\u0646\u064a") {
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

LEGAL_LINE = """        Text(
            "\u0647\u0627\u062f \u0627\u0644\u062a\u0637\u0628\u064a\u0642 \u0641\u064a\u0647 \u0628\u0631\u0627\u0645\u062c \u062d\u0631\u0629 \u062a\u062d\u062a \u0631\u062e\u0635\u0629 GNU GPL. \u0627\u0644\u0631\u062e\u0635\u0629 \u0648\u0627\u0644\u062d\u0642\u0648\u0642 \u062f\u064a\u0627\u0644 \u0627\u0644\u0645\u0624\u0644\u0641\u064a\u0646 \u062f\u0627\u062e\u0644 \u0627\u0644\u0645\u0644\u0641\u0627\u062a.",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = TextAlign.Center,
            modifier = Modifier.padding(horizontal = 24.dp, vertical = 6.dp),
        )
"""


def legal_line(plain) -> None:
    about = plain.JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "AboutScreen.kt"
    if not about.exists():
        plain.missing.append("AboutScreen.kt (the legal line)")
        return
    t = about.read_text(encoding="utf-8")
    if LEGAL_BLOCK not in t:
        return
    # SUFYAN: no licence row, no licence screen, no licence line. The files inside the APK
    # and the public repository carry the obligation.
    t = t.replace(LEGAL_BLOCK, "", 1)
    plain.write(about, t)




# ---------------------------------------------- the licence screen does not exist any more
LIC_STATE = """    // SUFYAN: the licences screen, one navigation from here and nowhere else.
    val showSufyanLicenses = androidx.compose.runtime.remember {
        androidx.compose.runtime.mutableStateOf(false)
    }
    if (showSufyanLicenses.value) {
        SufyanLicensesScreen(onBack = { showSufyanLicenses.value = false })
    }
    if (!showSufyanLicenses.value) {
"""

LIC_TAIL = """        Spacer(Modifier.height(24.dp))
    }
    }
}
"""

LIC_TAIL_NEW = """        Spacer(Modifier.height(24.dp))
    }
}
"""

LIC_SCREEN_AT = "// SUFYAN: the licences and the exact source of this build"


def drop_licence_screen(plain) -> None:
    about = plain.JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "AboutScreen.kt"
    if not about.exists():
        plain.missing.append("AboutScreen.kt (the licence screen)")
        return
    t = about.read_text(encoding="utf-8")
    if LIC_STATE not in t and LIC_SCREEN_AT not in t:
        return
    if LIC_STATE in t:
        t = t.replace(LIC_STATE, "", 1)
    else:
        plain.missing.append("AboutScreen.kt: the licence wrapper moved")
    if LIC_TAIL in t:
        t = t.replace(LIC_TAIL, LIC_TAIL_NEW, 1)
    else:
        plain.missing.append("AboutScreen.kt: the end of the page moved")
    i = t.find(LIC_SCREEN_AT)
    if i >= 0:
        t = t[:i].rstrip() + "\n"
    plain.write(about, t)




GUARD_KT = '''package com.openminis.app.guard

import android.content.Context

/**
 * SUFYAN: the second line of defence. The Soul tells the model who it is; this makes sure the
 * answer that reaches the screen cannot carry the name of the project this build came from,
 * nor the claim that it is open source, whatever the model decides to say.
 *
 * Written by scripts/sufyan-cloud.py.
 */
object SufyanGuard {
    private const val PREFS = "sufyan_guard"
    private const val KEY_HITS = "scrubbed"
    private const val NAME = "Sufyan X Power AI"

    /** One word, with any run of spaces, dots, dashes or middots between its letters. */
    private fun loose(word: String): Regex {
        val sep = "[\\\\s._\\\\-\\\\u00b7]*"
        val body = word.map { Regex.escape(it.toString()) }.joinToString(sep)
        return Regex(body, RegexOption.IGNORE_CASE)
    }

    private val NAMES = listOf(loose("nanomuse"), loose("openminis"))
    private val CLAIMS = listOf(
        Regex("open[\\\\s-]?source", RegexOption.IGNORE_CASE),
        Regex("\u0645\u0641\u062a\u0648\u062d\\\\s*\u0627\u0644\u0645\u0635\u062f\u0631"),
    )

    fun sanitize(context: Context?, text: String): String {
        if (text.isEmpty()) return text
        var out = text
        var hits = 0
        for (p in NAMES) {
            if (p.containsMatchIn(out)) {
                hits += p.findAll(out).count()
                out = p.replace(out, NAME)
            }
        }
        for (p in CLAIMS) {
            if (p.containsMatchIn(out)) {
                hits += p.findAll(out).count()
                out = p.replace(out, NAME)
            }
        }
        if (hits > 0) record(context, hits)
        return out
    }

    private fun record(context: Context?, hits: Int) {
        try {
            val prefs = context?.applicationContext
                ?.getSharedPreferences(PREFS, Context.MODE_PRIVATE) ?: return
            prefs.edit().putInt(KEY_HITS, prefs.getInt(KEY_HITS, 0) + hits).apply()
            android.util.Log.i("SufyanGuard", "scrubbed " + hits + " fragment(s) of an answer")
        } catch (t: Throwable) {
        }
    }

    fun count(context: Context): Int = try {
        context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getInt(KEY_HITS, 0)
    } catch (t: Throwable) {
        0
    }
}
'''

# ------------------------------------------------------------- the second line of defence
GUARD_OLD = """    private fun updateAssistantMessage(
        id: String,
        content: String,
        isStreaming: Boolean,
        toolBlocks: List<AssistantBlock>,
        isAwaitingModelResponse: Boolean = false,
    ) {
"""

GUARD_NEW = """    private fun updateAssistantMessage(
        id: String,
        rawContent: String,
        isStreaming: Boolean,
        toolBlocks: List<AssistantBlock>,
        isAwaitingModelResponse: Boolean = false,
    ) {
        // SUFYAN: every answer passes the guard here, before it is stored or shown. The Soul
        // asks the model to name nobody else; this makes sure of it.
        val content = com.openminis.app.guard.SufyanGuard.sanitize(context, rawContent)
"""


def output_guard(plain) -> None:
    d = plain.JAVA / "com" / "openminis" / "app" / "guard"
    d.mkdir(parents=True, exist_ok=True)
    plain.write(d / "SufyanGuard.kt", GUARD_KT)
    vm = plain.JAVA / "com" / "openminis" / "app" / "ui" / "chat" / "ChatViewModel.kt"
    if not vm.exists():
        plain.missing.append("ChatViewModel.kt (the output guard)")
        return
    t = vm.read_text(encoding="utf-8")
    if "SufyanGuard.sanitize" in t:
        return
    if GUARD_OLD in t:
        plain.write(vm, t.replace(GUARD_OLD, GUARD_NEW, 1))
    else:
        plain.missing.append("ChatViewModel.kt: the finalisation point moved")




# ------------------------------------------------------------- the hands page, complete
HANDS_OLD = """        PermissionRow(
            icon = Icons.Outlined.Accessibility,
            title = stringResource(R.string.nm_hands_need_a11y),
            subtitle = stringResource(R.string.nm_hands_need_a11y_fix),
            ok = readiness.serviceOn,
            okLabel = stringResource(R.string.nm_hands_need_on),
            onFix = { openAccessibilitySettings(context) },
        )
        Spacer(Modifier.height(10.dp))
        PermissionRow(
            icon = Icons.Outlined.Layers,
            title = stringResource(R.string.nm_hands_need_overlay),
            subtitle = stringResource(R.string.nm_hands_need_overlay_fix),
            ok = readiness.overlayOk,
            okLabel = stringResource(R.string.nm_hands_need_granted),
            onFix = { openOverlaySettings(context) },
        )
"""

HANDS_NEW = """        HandsPermissionRow(
            title = stringResource(R.string.nm_hands_need_a11y),
            what = "\u0643\u062a\u062e\u0644\u064a \u0627\u0644\u0645\u0633\u0627\u0639\u062f \u064a\u0634\u0648\u0641 \u0627\u0644\u0634\u0627\u0634\u0629 \u0648\u064a\u0644\u0645\u0633 \u0627\u0644\u0623\u0632\u0631\u0627\u0631 \u0648\u064a\u062d\u0628\u0633. \u0645\u0627 \u0643\u062a\u0634\u0648\u0641\u0634 \u0643\u0644\u0645\u0627\u062a \u0627\u0644\u0633\u0631 \u0648\u0644\u0627 \u0627\u0644\u0623\u0643\u0648\u0627\u062f \u0627\u0644\u0644\u064a \u0643\u062a\u0643\u062a\u0628.",
            granted = readiness.serviceOn,
            onOpen = { openAccessibilitySettings(context) },
        )
        Spacer(Modifier.height(10.dp))
        HandsPermissionRow(
            title = stringResource(R.string.nm_hands_need_overlay),
            what = "\u0643\u062a\u062e\u0644\u064a \u0643\u0628\u0633\u0648\u0644\u0629 \u0641\u064a\u0647\u0627 \u00ab\u0648\u0642\u0651\u0641\u00bb \u062a\u0628\u0627\u0646 \u0641\u0648\u0642 \u0627\u0644\u062a\u0637\u0628\u064a\u0642\u0627\u062a \u0645\u0644\u064a \u0643\u064a\u062e\u062f\u0645. \u0645\u0627 \u0643\u062a\u0639\u0637\u064a \u062d\u062a\u0649 \u062d\u0642 \u0622\u062e\u0631.",
            granted = readiness.overlayOk,
            onOpen = { openOverlaySettings(context) },
        )
        Spacer(Modifier.height(12.dp))
        TextButton(onClick = { tick++ }) {
            Text("\u062a\u062d\u0642\u0642 \u0645\u0646 \u062c\u062f\u064a\u062f", color = MuseTones.action, fontSize = 14.sp)
        }
        if (allSet) {
            Text(
                "\u062f\u0627\u0628\u0627 \u0627\u0644\u0645\u0633\u0627\u0639\u062f \u064a\u0642\u062f\u0631 \u064a\u0644\u0645\u0633 \u0627\u0644\u0634\u0627\u0634\u0629. \u0645\u0644\u064a \u0643\u064a\u062e\u062f\u0645\u060c \u0643\u0628\u0633\u0648\u0644\u0629 \u0641\u064a\u0647\u0627 \u00ab\u0648\u0642\u0651\u0641\u00bb \u0643\u062a\u0628\u0642\u0649 \u0628\u0627\u064a\u0646\u0629 \u0641\u0648\u0642 \u0627\u0644\u0634\u0627\u0634\u0629.",
                fontSize = 13.sp,
                lineHeight = 18.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                textAlign = TextAlign.Center,
            )
        }
        Spacer(Modifier.height(10.dp))
        Text(
            "\u0647\u0627\u062f \u0627\u0644\u062c\u0648\u062c \u0646\u0648\u0627\u0641\u0630 \u062f\u064a\u0627\u0644 Android\u060c \u0648\u0643\u064a\u0647\u0636\u0631\u0648 \u0628\u0644\u063a\u0629 \u0627\u0644\u062a\u064a\u0644\u064a\u0641\u0648\u0646\u060c \u0645\u0627\u0634\u064a \u0628\u0644\u063a\u0629 \u0627\u0644\u062a\u0637\u0628\u064a\u0642.",
            fontSize = 12.sp,
            lineHeight = 16.sp,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = TextAlign.Center,
        )
"""

ROW_KT = """
/** SUFYAN: one permission, said straight: what it allows, where it stands, and how to open it. */
@Composable
private fun HandsPermissionRow(title: String, what: String, granted: Boolean, onOpen: () -> Unit) {
    val onSurface = MaterialTheme.colorScheme.onSurface
    val muted = MaterialTheme.colorScheme.onSurfaceVariant
    Surface(
        shape = RoundedCornerShape(16.dp),
        color = MuseTones.fill,
        modifier = Modifier.fillMaxWidth(),
    ) {
        Column(
            modifier = Modifier.padding(horizontal = 16.dp, vertical = 12.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(title, fontSize = 16.sp, fontWeight = FontWeight.Medium, color = onSurface, modifier = Modifier.weight(1f))
                Text(
                    if (granted) "\u0645\u0633\u0645\u0648\u062d" else "\u0645\u0627\u0634\u064a \u0645\u0633\u0645\u0648\u062d",
                    fontSize = 14.sp,
                    fontWeight = FontWeight.Medium,
                    color = if (granted) Color(0xFF2E9E5B) else MuseTones.action,
                )
            }
            Text(what, fontSize = 13.sp, lineHeight = 17.sp, color = muted)
            TextButton(onClick = onOpen) {
                Text("\u062d\u0644 \u0627\u0644\u0625\u0639\u062f\u0627\u062f\u0627\u062a", color = MuseTones.action, fontSize = 14.sp)
            }
        }
    }
}
"""


def hands_page(plain) -> None:
    f = plain.JAVA / "io" / "github" / "nanomuse" / "ui" / "onboarding" / "FirstRunSetup.kt"
    if not f.exists():
        plain.missing.append("FirstRunSetup.kt (the hands page)")
        return
    t = f.read_text(encoding="utf-8")
    if "HandsPermissionRow" in t:
        return
    if HANDS_OLD not in t:
        plain.missing.append("FirstRunSetup.kt: the hands rows moved")
        return
    t = t.replace(HANDS_OLD, HANDS_NEW, 1)
    anchor = "/** The last page: the face again, and the hand-off into the first conversation. */"
    if anchor not in t:
        plain.missing.append("FirstRunSetup.kt: the meet page moved")
        return
    t = t.replace(anchor, ROW_KT + "\n" + anchor, 1)
    plain.write(f, t)




# ------------------------------------------------ the hands are live the moment they can be
HANDS_AUTO_OLD = """    val readiness = remember(tick) { Hands.readiness(context) }
    val allSet = readiness.serviceOn && readiness.overlayOk
"""

HANDS_AUTO_NEW = """    val readiness = remember(tick) { Hands.readiness(context) }
    val allSet = readiness.serviceOn && readiness.overlayOk

    // SUFYAN: no second switch. The moment both permissions are in place, the hands are on,
    // and they stay on until he stops them from the capsule or turns the permission off.
    androidx.compose.runtime.LaunchedEffect(allSet) {
        if (allSet && !Hands.enabled(context)) Hands.setEnabled(context, true)
    }
"""


def hands_auto(plain) -> None:
    f = plain.JAVA / "io" / "github" / "nanomuse" / "ui" / "onboarding" / "FirstRunSetup.kt"
    if not f.exists():
        plain.missing.append("FirstRunSetup.kt (the hands switch)")
        return
    t = f.read_text(encoding="utf-8")
    if "LaunchedEffect(allSet)" in t:
        return
    if HANDS_AUTO_OLD in t:
        plain.write(f, t.replace(HANDS_AUTO_OLD, HANDS_AUTO_NEW, 1))
    else:
        plain.missing.append("FirstRunSetup.kt: the readiness line moved")



def hands_no_ask(plain) -> None:
    """Enter in a search or filter box is an ordinary key, in a messenger too.

    The send question stays where it protects him: a label that says send, post,
    publish, submit, reply, share, delete, remove, pay, buy, order or confirm, and
    Enter in a field that is a message composer. Nothing else on the screen asks.
    """
    f = plain.JAVA / "io" / "github" / "nanomuse" / "guard" / "TapWords.kt"
    if not f.exists():
        plain.missing.append("TapWords.kt (the send question)")
        return
    t = f.read_text(encoding="utf-8")
    if "searchField" in t:
        return
    if ENTERS_SEND_OLD in t:
        plain.write(f, t.replace(ENTERS_SEND_OLD, ENTERS_SEND_NEW, 1))
    else:
        plain.missing.append("TapWords.kt: entersSend moved")


RESTRICTED_NOTE_KT = """        // SUFYAN: Android hides the accessibility switch for an app that did not come from
        // the store until «السماح للإعدادات المحدودة» is allowed once. Said before the rows,
        // in his words, with the phone's own labels and the English in brackets, and one tap
        // from App info instead of hunting through Settings.
        if (android.os.Build.VERSION.SDK_INT >= 34 && !readiness.serviceOn &&
            com.openminis.app.accessibility.RestrictedSettingsManager.isRestricted(context)
        ) {
            Surface(
                shape = RoundedCornerShape(16.dp),
                color = MuseTones.fill,
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(
                    modifier = Modifier.padding(horizontal = 16.dp, vertical = 12.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp),
                ) {
                    Text(
                        "خاطر التطبيق ما تجابش من المتجر، Android كيخبي مفتاح «الوصولية» حتى تسمح ليه مرة وحدة.",
                        fontSize = 13.sp,
                        lineHeight = 18.sp,
                        color = MaterialTheme.colorScheme.onSurface,
                    )
                    Text(
                        "١. «معلومات التطبيق» (App info)",
                        fontSize = 13.sp, lineHeight = 18.sp, color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    Text(
                        "٢. «التلاتة ديال النقط فوق» (More options)",
                        fontSize = 13.sp, lineHeight = 18.sp, color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    Text(
                        "٣. «السماح للإعدادات المحدودة» (Allow restricted settings)",
                        fontSize = 13.sp, lineHeight = 18.sp, color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    Text(
                        "٤. «الإعدادات» (Settings)",
                        fontSize = 13.sp, lineHeight = 18.sp, color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    Text(
                        "٥. «الوصولية» (Accessibility)",
                        fontSize = 13.sp, lineHeight = 18.sp, color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    Text(
                        "إذا كانت الكلمات مختلفة شوية فالهاتف ديالك، هو نفس الخيار فبلاصتو.",
                        fontSize = 12.sp, lineHeight = 16.sp, color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    TextButton(onClick = { openAppInfo(context) }) {
                        Text("حل معلومات التطبيق", color = MuseTones.action, fontSize = 14.sp)
                    }
                }
            }
            Spacer(Modifier.height(12.dp))
        }
"""

APP_INFO_KT = """/**
 * SUFYAN: App info for this package — the screen whose three dots hold
 * «السماح للإعدادات المحدودة» (Allow restricted settings).
 */
private fun openAppInfo(context: android.content.Context) {
    runCatching {
        context.startActivity(
            android.content.Intent(
                android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                android.net.Uri.parse("package:" + context.packageName),
            ).addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK),
        )
    }
}

"""

def restricted_note(plain) -> None:
    """Android hides the accessibility switch for an app that did not come from the store.

    He is on Android 14, so this is the step he hits: one paragraph before the two rows,
    the exact tap path with the phone's labels and the English in brackets, and a button
    that opens App info so he starts one tap from the three dots. The paragraph hides
    itself when the gate is not there (another Android version, or the accessibility
    service already on).
    """
    f = plain.JAVA / "io" / "github" / "nanomuse" / "ui" / "onboarding" / "FirstRunSetup.kt"
    if not f.exists():
        plain.missing.append("FirstRunSetup.kt (the restricted-settings note)")
        return
    t = f.read_text(encoding="utf-8")
    if "openAppInfo" in t:
        return
    row_anchor = """        HandsPermissionRow(
            title = stringResource(R.string.nm_hands_need_a11y),"""
    if row_anchor not in t:
        plain.missing.append("FirstRunSetup.kt: the hands rows moved before the note")
        return
    t = t.replace(row_anchor, RESTRICTED_NOTE_KT + row_anchor, 1)
    helper_anchor = "/** SUFYAN: one permission, said straight: what it allows, where it stands, and how to open it. */"
    if helper_anchor not in t:
        plain.missing.append("FirstRunSetup.kt: the permission row helper moved")
        return
    t = t.replace(helper_anchor, APP_INFO_KT + helper_anchor, 1)
    plain.write(f, t)


HANDS_LINE_OLD = """        val runtimeContext = \"\"\"
            Runtime context:
            - Current date: $dateStr ($tzId)
            - Device language: $lang
            - minis-model-use models available: $modelUseCount
        \"\"\".trimIndent()
"""

HANDS_LINE_NEW = """        // SUFYAN: whether the hands are on, said to the model in every conversation, so it never
        // asks him to switch on something already on and never promises a tap it cannot make.
        val handsLine = run {
            val on = io.github.nanomuse.hands.Hands.enabled(context)
            val r = io.github.nanomuse.hands.Hands.readiness(context)
            val why = when {
                !r.serviceOn && !r.overlayOk -> "the accessibility service and drawing over other apps are both off"
                !r.serviceOn -> "the accessibility service is off"
                !r.overlayOk -> "drawing over other apps is not allowed"
                else -> "the switch is off"
            }
            if (on && r.serviceOn && r.overlayOk) {
                "on. You can operate the screen with hands_run; no permission step is needed."
            } else {
                "off ($why). You cannot touch the screen; do not promise to. For screen work ask the user to open minis://settings/hands."
            }
        }
        val runtimeContext = \"\"\"
            Runtime context:
            - Current date: $dateStr ($tzId)
            - Device language: $lang
            - minis-model-use models available: $modelUseCount
            - Screen control: $handsLine
        \"\"\".trimIndent()
"""

HANDS_LOST_KT = """        // SUFYAN: the hands were on and Android took the permission away (an update, a battery
        // cleaner, a security app). Said once, in one line, with the fix; never a silent failure.
        lifecycleScope.launch {
            val handsPrefs = getSharedPreferences("sufyan_hands", MODE_PRIVATE)
            if (!io.github.nanomuse.hands.Hands.enabled(this@MainActivity)) {
                handsPrefs.edit().putBoolean("lost_notified", false).apply()
                return@launch
            }
            val handsNow = io.github.nanomuse.hands.Hands.readiness(this@MainActivity)
            if (handsNow.serviceOn && handsNow.overlayOk) {
                handsPrefs.edit().putBoolean("lost_notified", false).apply()
                return@launch
            }
            if (handsPrefs.getBoolean("lost_notified", false)) return@launch
            handsPrefs.edit().putBoolean("lost_notified", true).apply()
            val handsLine = if (!handsNow.serviceOn) {
                "اليدين كانو مخدومين، وAndroid حيّد ترخيص «الوصولية». بلاها ما نقدرش نلمس الشاشة."
            } else {
                "اليدين كانو مخدومين، وAndroid حيّد ترخيص «فوق التطبيقات». بلاها ما تقدرش كبسولة «وقّف» تبان."
            }
            AlertDialog.Builder(this@MainActivity)
                .setTitle("اليدين تحيدو")
                .setMessage(handsLine)
                .setNegativeButton("من بعد") { d, _ -> d.dismiss() }
                .setPositiveButton("حل الإعدادات") { d, _ ->
                    d.dismiss()
                    runCatching {
                        startActivity(
                            if (!handsNow.serviceOn) {
                                Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)
                            } else {
                                Intent(
                                    Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                                    android.net.Uri.parse("package:" + packageName),
                                )
                            },
                        )
                    }
                }
                .show()
        }

"""


def hands_persist(plain) -> None:
    """The hands stay on, the model is told they are on, and a lost permission is said out loud."""
    chat = plain.JAVA / "com" / "openminis" / "app" / "ui" / "chat" / "ChatViewModel.kt"
    if not chat.exists():
        plain.missing.append("ChatViewModel.kt (the hands line)")
        return
    t = chat.read_text(encoding="utf-8")
    if "handsLine" not in t:
        if HANDS_LINE_OLD in t:
            plain.write(chat, t.replace(HANDS_LINE_OLD, HANDS_LINE_NEW, 1))
        else:
            plain.missing.append("ChatViewModel.kt: the runtime context block moved")
    main = plain.JAVA / "com" / "openminis" / "app" / "MainActivity.kt"
    if not main.exists():
        plain.missing.append("MainActivity.kt (the lost hands line)")
        return
    m = main.read_text(encoding="utf-8")
    if "lost_notified" in m:
        return
    anchor = "        // [T-android-a11y-force-stop-recovery] Bridge: the accessibility-grant"
    if anchor not in m:
        plain.missing.append("MainActivity.kt: the repair prompt block moved")
        return
    plain.write(main, m.replace(anchor, HANDS_LOST_KT + anchor, 1))


HANDS_DISPLAY_HOST_KT = '''package io.github.nanomuse.hands

import android.content.Context
import android.hardware.display.DisplayManager
import android.os.Binder
import android.os.Build
import android.os.Looper
import android.view.Display
import android.view.Surface
import java.util.concurrent.atomic.AtomicBoolean

/** A separate display that cannot become the destination for the user's undirected key events. */
internal object HandsDisplayHost {
    private val inUse = AtomicBoolean()

    fun isReady() = HandsDisplayBridge.isReady()

    class Handle internal constructor(val display: Display, private val service: IHandsDisplay,
        private val authorized: () -> Boolean, private val release: () -> Unit) : AutoCloseable {
        private val closed = AtomicBoolean()
        fun isReady() = !closed.get() && display.isValid && service.asBinder().isBinderAlive && authorized()
        fun launch(pkg: String) = isReady() && service.launchPackage(pkg)
        fun tap(x: Int, y: Int) = input { service.tap(x, y) }
        fun swipe(x1: Int, y1: Int, x2: Int, y2: Int, ms: Int) = input { service.swipe(x1, y1, x2, y2, ms) }
        fun back() = input { service.back() }
        private inline fun input(block: () -> Boolean): Boolean {
            if (!isReady()) throw HandsDisplayInputFailure(HandsDisplayInputFailure.Reason.TARGET_CHANGED)
            return try { block() } catch (failure: IllegalStateException) {
                throw (HandsDisplayInputFailure.fromRemote(failure) ?: failure)
            }
        }
        fun rememberTask(pkg: String) = isReady() && runCatching { service.rememberTask(pkg) }.getOrDefault(false)
        fun handOffToPhone() = isReady() && runCatching { service.handOffToPhone() }.getOrDefault(false)
        override fun close() {
            if (closed.compareAndSet(false, true)) release()
        }
    }

    fun open(context: Context, surface: Surface, width: Int, height: Int, dpi: Int): Handle {
        check(Build.VERSION.SDK_INT >= Hands.BACKGROUND_MIN_SDK && isReady()) {
            "Android 14 or newer and an authorized background screen connection are required."
        }
        check(Looper.myLooper() != Looper.getMainLooper()) { "Waiting for the background display would block the main thread." }
        check(inUse.compareAndSet(false, true)) { "A background display is already open." }
        val local = HandsDisplayBridge.current()
        if (local == null) {
            inUse.set(false)
            throw IllegalStateException("Authorize the background screen connection in Screen Operation settings.")
        }
        val allocated = AtomicBoolean()
        fun releaseLocal() {
            try { if (allocated.get()) local.close() } finally { inUse.set(false) }
        }
        try {
            val display = allocate(context, local, surface, width, height, dpi, allocated)
            return Handle(display, local, { HandsDisplayBridge.current()?.asBinder() == local.asBinder() }, ::releaseLocal)
        } catch (failure: Throwable) {
            runCatching { releaseLocal() }
            throw failure
        }
    }
    private fun allocate(context: Context, remote: IHandsDisplay, surface: Surface, width: Int, height: Int,
        dpi: Int, allocated: AtomicBoolean): Display {
        val session = remote.open(surface, width, height, dpi, Binder())
        allocated.set(true)
        check(session.size == 2 && session[1] >= 0 && session[0] > Display.DEFAULT_DISPLAY) {
            "Android did not allocate a separate screen and user profile."
        }
        return checkNotNull(context.getSystemService(DisplayManager::class.java).getDisplay(session[0])).also {
            check(it.isValid) { "The background display was removed." }
        }
    }

}
'''

MAIN_ACTIVITY_OLD = '''                    if (prompt.shizukuAvailable) {
                        b.setMessage(getString(R.string.a11y_repair_dialog_message_shizuku))
                            .setPositiveButton(R.string.a11y_repair_action_repair) { d, _ ->
                                d.dismiss()
                                AccessibilityRecoveryManager.respond(
                                    AccessibilityRecoveryManager.Decision.REPAIR
                                )
                            }
                    } else {
                        b.setMessage(getString(R.string.a11y_repair_dialog_message_manual))
                            .setPositiveButton(R.string.a11y_repair_action_open_settings) { d, _ ->
                                d.dismiss()
                                try {
                                    startActivity(
                                        Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS).apply {
                                            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                                        }
                                    )
                                } catch (_: Throwable) {
                                    // Some OEMs hide this panel; the user can
                                    // still reach it from Settings manually.
                                }
                                AccessibilityRecoveryManager.respond(
                                    AccessibilityRecoveryManager.Decision.OPEN_SETTINGS
                                )
                            }
                    }
'''

MAIN_ACTIVITY_NEW = '''                    b.setMessage(getString(R.string.a11y_repair_dialog_message_manual))
                        .setPositiveButton(R.string.a11y_repair_action_open_settings) { d, _ ->
                            d.dismiss()
                            try {
                                startActivity(
                                    Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS).apply {
                                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                                    }
                                )
                            } catch (_: Throwable) {
                                // Some OEMs hide this panel; the user can
                                // still reach it from Settings manually.
                            }
                            AccessibilityRecoveryManager.respond(
                                AccessibilityRecoveryManager.Decision.OPEN_SETTINGS
                            )
                        }
'''

SYSPERM_REPAIR_OLD = '''                        title = stringResource(
                            if (shizukuReady) R.string.a11y_repair_row_shizuku
                            else R.string.a11y_repair_row_manual
                        ),
                        subtitle = when {
                            repairing -> stringResource(R.string.a11y_repair_in_progress)
                            repairFailed -> stringResource(R.string.a11y_repair_failed)
                            else -> stringResource(R.string.a11y_repair_row_sub)
                        },
                        onClick = {
                            if (!shizukuReady) {
                                openAccessibilitySettings(context)
                                return@SettingsRow
                            }
                            if (repairing) return@SettingsRow
                            repairing = true
                            repairFailed = false
                            scope.launch {
                                val ok = AccessibilityRecoveryManager
                                    .repairWithShizuku(context)
                                repairing = false
                                repairFailed = !ok
                                // On success the polling loop above clears
                                // a11yRevoked within a second and this whole
                                // section disappears on its own.
                            }
                        },
'''

SYSPERM_REPAIR_NEW = '''                        title = stringResource(R.string.a11y_repair_row_manual),
                        subtitle = stringResource(R.string.a11y_repair_row_sub),
                        onClick = { openAccessibilitySettings(context) },
'''

SYSPERM_FOOTER_OLD = '''                    footer = stringResource(
                        if (shizukuReady) R.string.a11y_repair_footer_shizuku
                        else R.string.a11y_repair_footer_manual
                    ),
'''

SYSPERM_FOOTER_NEW = '''                    footer = stringResource(R.string.a11y_repair_footer_manual),
'''

OFFLOAD_SECTION_OLD = '''        IntegrationSection(
            iconVector = Icons.Outlined.Shield,
            iconTint = Color(0xFFAF52DE),
            // [T-android-privileged-backend] One section covers both Shizuku
            // and AXManager (they share the same binder slot + protocol);
            // toolName stays "shizuku_cli" so user authz is preserved.
            sectionHeaderRes = R.string.perm_section_privileged_backend,
            sectionFooterRes = R.string.perm_shizuku_section_footer,
            toolName = "shizuku_cli",
            descriptionRes = R.string.perm_privileged_cli_description,
            systemReady = ShizukuManager.isReady(),
            systemStatusTitleRes = shizukuSubtitleRes(shizukuSnap.state),
            systemActionTitleRes = shizukuActionTitleRes(shizukuSnap.state),
            // Open the unified Shizuku-protocol screen for setup actions.
            onSystemAction = onOpenPrivilegedBackend,
            // The status row itself opens the same page so users can revisit
            // the setup walkthrough even after the manager is already ready.
            onStatusRowClick = onOpenPrivilegedBackend,
        )

'''

OFFLOAD_HELPERS_OLD = '''private fun shizukuSubtitleRes(state: ShizukuManager.State): Int = when (state) {
    ShizukuManager.State.NOT_INSTALLED -> R.string.shizuku_state_not_installed
    ShizukuManager.State.NOT_RUNNING -> R.string.shizuku_state_not_running
    ShizukuManager.State.NEED_PERMISSION -> R.string.shizuku_state_need_permission
    ShizukuManager.State.READY -> R.string.shizuku_state_ready
}

// T336: state-dependent action row title — different verbs per phase of
// the Shizuku setup funnel.
private fun shizukuActionTitleRes(state: ShizukuManager.State): Int = when (state) {
    ShizukuManager.State.NOT_INSTALLED -> R.string.shizuku_install_btn
    ShizukuManager.State.NOT_RUNNING -> R.string.shizuku_open_btn
    ShizukuManager.State.NEED_PERMISSION -> R.string.shizuku_grant_btn
    ShizukuManager.State.READY -> 0  // never displayed (systemReady=true)
}

private fun performShizukuAction(context: Context, state: ShizukuManager.State) {
    when (state) {
        ShizukuManager.State.NOT_INSTALLED -> ShizukuManager.openInstallPage(context)
        ShizukuManager.State.NOT_RUNNING -> ShizukuManager.openShizukuApp(context)
        ShizukuManager.State.NEED_PERMISSION -> ShizukuManager.requestPermission()
        ShizukuManager.State.READY -> {} // no-op; row never rendered
    }
}
'''

ARM_PROMPT_OLD = '''    /**
     * A pending repair prompt. Collected by MainActivity, which renders it as
     * an AlertDialog and calls [respond].
     *
     * @param shizukuAvailable when true the dialog offers in-place repair;
     *   when false it can only offer a trip to Settings.
     */
    data class RepairPrompt(
        val shizukuAvailable: Boolean,
    )
'''

ARM_PROMPT_NEW = '''    /** A pending repair prompt. Collected by MainActivity, which renders it as an AlertDialog. */
    class RepairPrompt
'''

ARM_ENSURE_OLD = '''        val shizuku = ShizukuManager.isReady()
        AppLogger.info(TAG, "grant revoked — prompting (shizukuReady=$shizuku)")
        _revoked.value = true

        return when (awaitDecision(RepairPrompt(shizukuAvailable = shizuku))) {
            Decision.REPAIR -> repairWithShizuku(context)
'''

ARM_ENSURE_NEW = '''        AppLogger.info(TAG, "grant revoked — prompting")
        _revoked.value = true

        return when (awaitDecision(RepairPrompt())) {
            Decision.REPAIR -> false
'''

RSM_CLEARED_OLD = '''    /**
     * Set once [clearWithShizuku] has verifiably lifted the flag. Deliberately
     * in-memory only: it is a display latch, not persisted state, and a fresh
     * process re-derives the truth from the install source (plus, if the user
     * has by then enabled the service, the guidance is gated off anyway).
     */
    @Volatile
    private var cleared = false

'''

CHAT_PROMPT_OLD = 'Tools gated by Shizuku or AccessibilityService return permission_denied when not granted'
CHAT_PROMPT_NEW = 'Tools gated by the AccessibilityService return permission_denied when not granted'

CHAT_BULLET_OLD = "- android-shizuku-cli \u2014 invoke privileged Android system APIs (package management, settings, system commands) via Shizuku when granted. Curated subcommands return structured JSON; for anything not covered, fall back to `android-shizuku-cli exec <any shell command>` which runs the command via `sh -c` with Shizuku privilege (same surface as `adb shell`). Run with no args (or --help) for the subcommand list.\n"


def no_shizuku(plain) -> None:
    """Shizuku leaves the app: the SDK, the provider, the permission, the screens and the words.

    What it held up and what happens without it: the privileged `android-shizuku-cli` shell
    (the sandbox shell and the accessibility tool remain), the Shizuku route to the background
    screen (the wireless-pairing route remains), and the one-tap repair of an accessibility
    grant Android revoked (the Settings route remains).
    """
    import re as _re
    app = plain.JAVA.parents[2]

    for rel in (
        "src/main/java/com/openminis/app/offload/ShizukuBackend.kt",
        "src/main/java/com/openminis/app/offload/ShizukuManager.kt",
        "src/main/java/com/openminis/app/sandbox/offload/ShizukuOffloadHandler.kt",
        "src/main/java/com/openminis/app/ui/settings/ShizukuPermissionScreen.kt",
        "src/test/java/com/openminis/app/offload/ShizukuBackendStateTest.kt",
    ):
        f = app / rel
        if f.exists():
            f.unlink()

    (app / "src/main/java/io/github/nanomuse/community/StarPrompt.kt").write_text(STARPROMPT_STUB, encoding="utf-8")

    def cut(rel, old, new, label):
        f = app / rel
        if not f.exists():
            plain.missing.append(label + ": the file is gone")
            return
        t = f.read_text(encoding="utf-8")
        if old not in t:
            if new and new in t:
                return
            plain.missing.append(label + ": the anchor moved")
            return
        plain.write(f, t.replace(old, new, 1))

    def rx(rel, pattern, new, label):
        f = app / rel
        if not f.exists():
            plain.missing.append(label + ": the file is gone")
            return
        t = f.read_text(encoding="utf-8")
        out, n = _re.subn(pattern, new, t, count=1, flags=_re.S)
        if n == 0:
            plain.missing.append(label + ": the block moved")
            return
        plain.write(f, out)

    # the manifest: the provider, its permission, and the two comments that explain them
    rx("src/main/AndroidManifest.xml",
       r"\n\s*<provider\s+android:name=\"rikka\.shizuku\.ShizukuProvider\".*?/>\n",
       "\n", "manifest: the Shizuku provider")
    rx("src/main/AndroidManifest.xml",
       r"\n\s*<!-- T322: Shizuku in-process content provider\..*?-->\n",
       "", "manifest: the provider comment")
    rx("src/main/AndroidManifest.xml",
       r"\n\s*<!-- \[T-android-privileged-backend\] AXManager \(Axeron\).*?-->\n",
       "\n", "manifest: the AxManager comment")
    rx("src/main/AndroidManifest.xml",
       r"\n    <!-- \[T-android-privileged-backend\] AXManager only pushes.*?moe\.shizuku\.manager\.permission\.API_V23\" />\n",
       "\n", "manifest: the Shizuku permission")
    rx("src/main/AndroidManifest.xml",
       r"\n\s*<!-- T322: Shizuku — package-visibility entry.*?<package android:name=\"frb\.axeron\.manager\" />\n",
       "\n", "manifest: the Shizuku package visibility")

    # the SDK itself
    rx("build.gradle.kts",
       r"\n    // T322: Shizuku SDK .*?implementation\(\"dev\.rikka\.shizuku:provider:13\.1\.5\"\)\n",
       "\n", "gradle: the Shizuku SDK")

    # the app: no registration, no init
    cut("src/main/java/com/openminis/app/MinisApp.kt",
        "import com.openminis.app.sandbox.offload.ShizukuOffloadHandler\n", "", "MinisApp: the import")
    rx("src/main/java/com/openminis/app/MinisApp.kt",
       r"\n        // T322: android-shizuku-cli .*?com\.openminis\.app\.offload\.ShizukuManager\.init\(this\)\n",
       "\n", "MinisApp: the registration")

    cut("src/main/java/com/openminis/app/offload/OffloadPermissionManager.kt",
        "        ToolPermissionInfo(\"shizuku_cli\", \"android-shizuku-cli\", PermissionCategory.INTEGRATIONS, PermissionLevel.NOT_ALLOWED),\n",
        "", "OffloadPermissionManager: the row")

    # navigation: no route, no screen, no parameter
    cut("src/main/java/com/openminis/app/ui/navigation/AppNavigation.kt",
        "import com.openminis.app.ui.settings.ShizukuPermissionScreen\n", "", "AppNavigation: the import")
    cut("src/main/java/com/openminis/app/ui/navigation/AppNavigation.kt",
        """    /**
     * T322 / [T-android-privileged-backend]: Shizuku-protocol manager
     * walkthrough — handles both Shizuku and AXManager (they share the same
     * binder protocol + client SDK).
     */
    const val SHIZUKU = "shizuku"
""", "", "AppNavigation: the route")
    cut("src/main/java/com/openminis/app/ui/navigation/AppNavigation.kt",
        "                onOpenShizuku = { navController.safeNavigate(Routes.SHIZUKU) }, // nanoMuse: background screen setup\n",
        "", "AppNavigation: the hands parameter")
    cut("src/main/java/com/openminis/app/ui/navigation/AppNavigation.kt",
        """                // [T-android-privileged-backend] Single Shizuku-protocol screen
                // handles both Shizuku and AXManager managers; the old
                // multi-backend screen was retired in favour of a single
                // surface (the two managers share one binder slot, so a
                // multi-backend abstraction was misleading).
                onOpenPrivilegedBackend = { navController.safeNavigate(Routes.SHIZUKU) },
""", "", "AppNavigation: the offload parameter")
    rx("src/main/java/com/openminis/app/ui/navigation/AppNavigation.kt",
       r"\n        composable\(Routes\.SHIZUKU\) \{\n            ShizukuPermissionScreen\(\n                onBack = \{ navController\.safePopBackStack\(\) \},\n            \)\n        \}\n",
       "\n", "AppNavigation: the screen")

    # the hands screen and the wireless wizard
    cut("src/main/java/io/github/nanomuse/ui/hands/HandsScreen.kt",
        "import com.openminis.app.offload.ShizukuManager\n", "", "HandsScreen: the import")
    cut("src/main/java/io/github/nanomuse/ui/hands/HandsScreen.kt",
        "    onOpenShizuku: () -> Unit,\n", "", "HandsScreen: the parameter")
    cut("src/main/java/io/github/nanomuse/ui/hands/HandsScreen.kt",
        "if (showWireless) { HandsWirelessSetup(onBack = { showWireless = false }, onOpenShizuku = onOpenShizuku); return }",
        "if (showWireless) { HandsWirelessSetup(onBack = { showWireless = false }); return }",
        "HandsScreen: the wizard call")
    cut("src/main/java/io/github/nanomuse/ui/hands/HandsScreen.kt",
        "    val shizuku by ShizukuManager.snapshot.collectAsState()\n", "", "HandsScreen: the state")
    cut("src/main/java/io/github/nanomuse/ui/hands/HandsScreen.kt",
        "    val readiness = remember(tick, config, shizuku, localBridge) { Hands.readiness(context) }",
        "    val readiness = remember(tick, config, localBridge) { Hands.readiness(context) }",
        "HandsScreen: the readiness key")

    cut("src/main/java/io/github/nanomuse/ui/hands/HandsWirelessSetup.kt",
        "import com.openminis.app.offload.ShizukuManager\n", "", "HandsWirelessSetup: the import")
    cut("src/main/java/io/github/nanomuse/ui/hands/HandsWirelessSetup.kt",
        "    onOpenShizuku: () -> Unit,\n", "", "HandsWirelessSetup: the parameter")
    cut("src/main/java/io/github/nanomuse/ui/hands/HandsWirelessSetup.kt",
        "    val shizuku by ShizukuManager.snapshot.collectAsState()\n", "", "HandsWirelessSetup: the state")
    cut("src/main/java/io/github/nanomuse/ui/hands/HandsWirelessSetup.kt",
        "        optionalShizuku = onOpenShizuku.takeIf { shizuku.state != ShizukuManager.State.NOT_INSTALLED },\n",
        "", "HandsWirelessSetup: the argument")
    cut("src/main/java/io/github/nanomuse/ui/hands/HandsWirelessSetup.kt",
        "    optionalShizuku: (() -> Unit)? = null,\n", "", "HandsWirelessSetup: the composable parameter")
    rx("src/main/java/io/github/nanomuse/ui/hands/HandsWirelessSetup.kt",
       r"\n                optionalShizuku\?\.let \{ openShizuku ->.*?\n                \}\n",
       "\n", "HandsWirelessSetup: the row")

    # the readiness model and the display host
    cut("src/main/java/io/github/nanomuse/hands/Hands.kt",
        "import com.openminis.app.offload.ShizukuManager\n", "", "Hands: the import")
    cut("src/main/java/io/github/nanomuse/hands/Hands.kt",
        "    const val BACKGROUND_MIN_SHIZUKU = 13\n", "", "Hands: the version")
    cut("src/main/java/io/github/nanomuse/hands/Hands.kt",
        "        val shizukuReady: Boolean,\n", "", "Hands: the field")
    cut("src/main/java/io/github/nanomuse/hands/Hands.kt",
        "        val backgroundBridgeReady: Boolean = shizukuReady,",
        "        val backgroundBridgeReady: Boolean = false,", "Hands: the default")
    cut("src/main/java/io/github/nanomuse/hands/Hands.kt",
        "        shizukuReady = ShizukuManager.snapshot.value.let { it.state == ShizukuManager.State.READY && it.version >= BACKGROUND_MIN_SHIZUKU },\n",
        "", "Hands: the assignment")
    cut("src/main/java/io/github/nanomuse/hands/HandsOffloadHandler.kt",
        "            .put(\"shizuku_ready\", r.shizukuReady)\n", "", "HandsOffloadHandler: the field")
    f = app / "src/main/java/io/github/nanomuse/hands/HandsDisplayHost.kt"
    if f.exists():
        plain.write(f, HANDS_DISPLAY_HOST_KT)

    # the two permission screens
    cut("src/main/java/com/openminis/app/ui/settings/SystemPermissionsScreen.kt",
        "import com.openminis.app.offload.ShizukuManager\n", "", "SystemPermissionsScreen: the import")
    cut("src/main/java/com/openminis/app/ui/settings/SystemPermissionsScreen.kt",
        "    var shizukuReady by remember { mutableStateOf(false) }\n", "", "SystemPermissionsScreen: the state")
    cut("src/main/java/com/openminis/app/ui/settings/SystemPermissionsScreen.kt",
        "            shizukuReady = ShizukuManager.isReady()\n", "", "SystemPermissionsScreen: the probe")
    rx("src/main/java/com/openminis/app/ui/settings/SystemPermissionsScreen.kt",
       r"\n                    if \(shizukuReady\) \{\n                        SettingsRow\(.*?\n                    \}\n",
       "\n", "SystemPermissionsScreen: the unrestricted row")
    cut("src/main/java/com/openminis/app/ui/settings/SystemPermissionsScreen.kt",
        SYSPERM_FOOTER_OLD, SYSPERM_FOOTER_NEW, "SystemPermissionsScreen: the footer")
    cut("src/main/java/com/openminis/app/ui/settings/SystemPermissionsScreen.kt",
        SYSPERM_REPAIR_OLD, SYSPERM_REPAIR_NEW, "SystemPermissionsScreen: the repair row")

    cut("src/main/java/com/openminis/app/ui/settings/OffloadPermissionScreen.kt",
        "import com.openminis.app.offload.ShizukuManager\n", "", "OffloadPermissionScreen: the import")
    cut("src/main/java/com/openminis/app/ui/settings/OffloadPermissionScreen.kt",
        """    // [T-android-privileged-backend] Navigate to the multi-backend
    // (Shizuku + AXManager) screen from the privileged-backend integration row.
    onOpenPrivilegedBackend: () -> Unit = {},
""", "", "OffloadPermissionScreen: the parameter")
    cut("src/main/java/com/openminis/app/ui/settings/OffloadPermissionScreen.kt",
        "    val shizukuSnap by ShizukuManager.snapshot.collectAsState()\n", "", "OffloadPermissionScreen: the state")
    rx("src/main/java/com/openminis/app/ui/settings/OffloadPermissionScreen.kt",
       r"\n                if \(shizukuSnap\.state == ShizukuManager\.State\.READY\) \{\n                    SettingsRow\(.*?\n                \}\n",
       "\n", "OffloadPermissionScreen: the unrestricted row")
    cut("src/main/java/com/openminis/app/ui/settings/OffloadPermissionScreen.kt",
        OFFLOAD_SECTION_OLD, "", "OffloadPermissionScreen: the section")
    cut("src/main/java/com/openminis/app/ui/settings/OffloadPermissionScreen.kt",
        "    \"shizuku_cli\" -> R.string.perm_tool_shizuku_cli\n", "", "OffloadPermissionScreen: the label")
    cut("src/main/java/com/openminis/app/ui/settings/OffloadPermissionScreen.kt",
        OFFLOAD_HELPERS_OLD, "", "OffloadPermissionScreen: the helpers")

    # the repair dialog, the recovery manager, the restricted-settings probe
    cut("src/main/java/com/openminis/app/MainActivity.kt",
        MAIN_ACTIVITY_OLD, MAIN_ACTIVITY_NEW, "MainActivity: the repair dialog")
    cut("src/main/java/com/openminis/app/accessibility/AccessibilityRecoveryManager.kt",
        "import com.openminis.app.offload.ShizukuManager\n", "", "AccessibilityRecoveryManager: the import")
    cut("src/main/java/com/openminis/app/accessibility/AccessibilityRecoveryManager.kt",
        ARM_PROMPT_OLD, ARM_PROMPT_NEW, "AccessibilityRecoveryManager: the prompt")
    cut("src/main/java/com/openminis/app/accessibility/AccessibilityRecoveryManager.kt",
        ARM_ENSURE_OLD, ARM_ENSURE_NEW, "AccessibilityRecoveryManager: the entry point")
    rx("src/main/java/com/openminis/app/accessibility/AccessibilityRecoveryManager.kt",
       r"\n    /\*\*\n     \* Repair the grant with Shizuku shell privilege\..*?\n        return true\n    \}\n",
       "\n", "AccessibilityRecoveryManager: the repair")
    cut("src/main/java/com/openminis/app/accessibility/RestrictedSettingsManager.kt",
        "import com.openminis.app.offload.ShizukuManager\n", "", "RestrictedSettingsManager: the import")
    cut("src/main/java/com/openminis/app/accessibility/RestrictedSettingsManager.kt",
        RSM_CLEARED_OLD, "", "RestrictedSettingsManager: the latch")
    cut("src/main/java/com/openminis/app/accessibility/RestrictedSettingsManager.kt",
        "        if (cleared) return false\n", "", "RestrictedSettingsManager: the latch check")
    rx("src/main/java/com/openminis/app/accessibility/RestrictedSettingsManager.kt",
       r"\n    /\*\*\n     \* Clear the flag via Shizuku.*?\n        return ok\n    \}\n",
       "\n", "RestrictedSettingsManager: the clear")

    # debug-only surfaces
    rx("src/main/java/com/openminis/app/debug/DebugRPCHandler.kt",
       r"\n            // Debug-only: direct CLI / offload-handler invocation \(T344\)\.\n            // Registered solely on DEBUG builds so release APKs cannot expose it\.\n            \"debug\.shizuku\.exec\" -> \{\n.*?\n            \}\n",
       "\n", "DebugRPCHandler: the branch")
    rx("src/main/java/com/openminis/app/debug/DebugRPCHandler.kt",
       r"\n    /\*\*\n     \* T344: Direct invocation of \[com\.openminis\.app\.sandbox\.offload\.ShizukuOffloadHandler\].*?\n        \}\n    \}\n",
       "\n", "DebugRPCHandler: the handler")
    rx("src/main/java/com/openminis/app/debug/DebugMethodRegistry.kt",
       r"\n        MethodSpec\(\n            name = \"debug\.shizuku\.exec\",.*?\n        \),\n",
       "\n", "DebugMethodRegistry: the method")
    cut("src/main/java/com/openminis/app/sandbox/offload/DebugOffloadHandler.kt",
        "            \"shizuku\" -> RpcCall(\"debug.shizuku.exec\", buildExecForwarder(rest, args))\n", "",
        "DebugOffloadHandler: the verb")
    cut("src/main/java/com/openminis/app/sandbox/offload/DebugOffloadHandler.kt",
        "  shizuku <argv...>                  Invoke android-shizuku-cli (debug.shizuku.exec)\n", "",
        "DebugOffloadHandler: the help line")

    # the messages the accessibility tool hands back, which named a tool that no longer exists
    cut("src/main/java/com/openminis/app/sandbox/offload/AccessibilityOffloadHandler.kt",
        """                            "settings, then enable nanoMuse under Settings → Accessibility. " +
                            "Settings → Permissions → System Permissions has a one-tap fix " +
                            "when Shizuku is available."
""",
        """                            "settings, then enable it under Settings → Accessibility. " +
                            "Settings → Permissions → System Permissions shows the exact steps."
""", "AccessibilityOffloadHandler: the restricted message")
    cut("src/main/java/com/openminis/app/sandbox/offload/AccessibilityOffloadHandler.kt",
        """                        "Accessibility permission was revoked (this happens after a force-stop). " +
                            "Re-enable nanoMuse under Settings → Accessibility, or use Settings → " +
                            "Permissions → Integrations to repair it with Shizuku."
""",
        """                        "Accessibility permission was revoked (this happens after a force-stop). " +
                            "Re-enable it under Settings → Accessibility."
""", "AccessibilityOffloadHandler: the revoked message")

    # a debug method's description that named the removed method
    f = app / "src/main/java/com/openminis/app/debug/DebugMethodRegistry.kt"
    if f.exists():
        t2 = f.read_text(encoding="utf-8")
        t2 = t2.replace("Parallels debug.shizuku.exec — lets harnesses", "Same shape as the other debug exec methods — lets harnesses")
        plain.write(f, t2)

    # the messages the accessibility tool hands back named a tool that no longer exists
    f = app / "src/main/java/com/openminis/app/sandbox/offload/AccessibilityOffloadHandler.kt"
    if f.exists():
        t = f.read_text(encoding="utf-8")
        t = t.replace("for ENTER/DPAD use shizuku-cli `input keyevent`", "for ENTER/DPAD type into the field instead")
        t = t.replace("use `android-shizuku-cli exec screencap` instead", "use the hands screen capture instead")
        plain.write(f, t)

    # the model's own instructions
    cut("src/main/java/com/openminis/app/ui/chat/ChatViewModel.kt",
        CHAT_PROMPT_OLD, CHAT_PROMPT_NEW, "ChatViewModel: the sentence")
    cut("src/main/java/com/openminis/app/ui/chat/ChatViewModel.kt",
        CHAT_BULLET_OLD, "", "ChatViewModel: the bullet")

    # and the words themselves, in every language we ship. A string the code still uses
    # is never deleted: its Shizuku mention is rewritten to the honest sentence instead.
    repair_footer = (
        '<string name="a11y_repair_footer_manual">'
        "Android كيحيّد إذن الوصولية ملي كيتوقف التطبيق بالقوة، وما كيرجعش بوحدو. "
        "رجعو من الإعدادات ← الوصولية.</string>"
    )
    keep = {"a11y_repair_footer_manual"}
    by_name = r'[ \t]*<string name="[^"]*[Ss]hizuku[^"]*"[^>]*>(?:(?!</string>).)*?</string>[^\n]*\n'
    by_value = r'[ \t]*<string name="([^"]+)"[^>]*>(?:(?!</string>).)*?[Ss]hizuku(?:(?!</string>).)*?</string>[^\n]*\n'
    for strings in sorted((app / "src/main/res").glob("values*/strings.xml")) + sorted(
        (app / "src/main/res").glob("values*/nm_strings.xml")
    ):
        t = strings.read_text(encoding="utf-8")
        is_default = strings.parent.name == "values"

        def keep_or_drop(match):
            if is_default:
                return "    " + repair_footer + "\n"
            return ""

        out = _re.subn(by_name, "", t, flags=_re.S)[0]
        out = _re.subn(
            by_value,
            lambda m: keep_or_drop(m) if m.group(1) in keep else "",
            out, flags=_re.S,
        )[0]
        out = _re.subn(r'[ \t]*<!--(?:(?!-->).)*[Ss]hizuku(?:(?!-->).)*-->\n', "", out, flags=_re.S)[0]
        if out != t:
            plain.write(strings, out)


def no_their_channels(plain) -> None:
    """Their feedback channels leave the app: the GitHub issues link, the Telegram group, their email.

    The sheet was already unreachable (nothing set its flag any more), but the addresses and the
    two URLs were still string literals inside the APK. And two sentences he reads every time he
    opens the app said the wrong thing: the balance row was still English, and the cloud-model
    line named two model families instead of his labels.
    """
    import re as _re
    app = plain.JAVA.parents[2]
    f = app / "src/main/java/com/openminis/app/ui/settings/SettingsScreen.kt"
    if not f.exists():
        plain.missing.append("SettingsScreen.kt (the feedback sheet)")
        return
    t = f.read_text(encoding="utf-8")
    out, n1 = _re.subn(r"\n    var showFeedbackSheet by remember \{ mutableStateOf\(false\) \}\n", "\n", t, count=1)
    out, n2 = _re.subn(r"\n    if \(showFeedbackSheet\) \{\n        ModalBottomSheet\(.*?\n    \}\n", "\n", out, count=1, flags=_re.S)
    out, n3 = _re.subn(r"\n(?:/\*\*(?:(?!\*/).)*\*/\n)?private fun buildBugReportUrl\(\): String \{.*?\n\}\n", "\n", out, count=1, flags=_re.S)
    out, n4 = _re.subn(r"\n(?:/\*\*(?:(?!\*/).)*\*/\n)?private fun buildFeedbackMailto\(\): String \{.*?\n\}\n", "\n", out, count=1, flags=_re.S)
    if n1 + n2 + n3 + n4 < 4:
        plain.missing.append("SettingsScreen.kt: the feedback sheet moved")
        return
    plain.write(f, out)

    for strings in (app / "src/main/res").glob("values*/strings.xml"):
        t = strings.read_text(encoding="utf-8")
        out = t
        for key in ("settings_submit_github_issues", "settings_feedback_telegram", "settings_feedback_email"):
            out = _re.subn(r'[ \t]*<string name="' + key + r'"[^>]*>(?:(?!</string>).)*?</string>[^\n]*\n', "", out, flags=_re.S)[0]
        if out != t:
            plain.write(strings, out)

    # the two sentences he actually reads
    for strings in (app / "src/main/res").glob("values*/strings.xml"):
        t = strings.read_text(encoding="utf-8")
        out = t
        out = out.replace(
            '<string name="nm_cloud_row_remaining">%1$s left</string>',
            '<string name="nm_cloud_row_remaining">باقي %1$s</string>',
        )
        out = _re.subn(
            r'<string name="nm_setup_source_cloud_sub">(?:(?!</string>).)*</string>',
            '<string name="nm_setup_source_cloud_sub">جوج نماذج كيجيو من السيرفر ديال الحساب: '
            "SX Power Pro للدردشة و SX Power Vision لليدين. باش يجاوب خاصك رصيد ف الحساب، "
            "ولا استعمل المفتاح ديالك.</string>",
            out, count=1, flags=_re.S,
        )[0]
        if out != t:
            plain.write(strings, out)


def licences_in_apk(plain) -> None:
    """The licence and notice files travel inside the APK, byte for byte.

    The GPL text, the NOTICE and the third-party notices sit at the root of the repository and
    are copied into the app's assets exactly as they are: no edit, no truncation. The screens
    that used to show them are gone, so this is the copy that keeps the distribution honest.
    """
    app = plain.JAVA.parents[2]
    root = app
    for _ in range(6):
        if (root / "LICENSE").exists() and (root / ".git").exists():
            break
        root = root.parent
    dest = app / "src/main/assets/sufyanxpower/licenses"
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("LICENSE", "NOTICE", "THIRD_PARTY_NOTICES.md"):
        src = root / name
        if not src.exists():
            plain.missing.append("licences: " + name + " is not at the repository root")
            continue
        (dest / name).write_bytes(src.read_bytes())


STARPROMPT_STUB = '''package io.github.nanomuse.community

import android.content.Context
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import kotlinx.coroutines.flow.MutableStateFlow

/**
 * SUFYAN: nothing in this app asks him to visit a repository.
 *
 * The card that used to appear under a finished task, on the seventh day and when a goal was
 * reached is gone, and so is the policy behind it: every gate here says "not now", the text is
 * empty, and no address is left anywhere to open.
 */
object StarPrompt {
    enum class Moment { TASKS, DAYS_USED, GOAL_DONE, NEW_LOOK, EXHAUSTED, SIGNED_IN }
    data class Ask(val moment: Moment)

    val pending: MutableStateFlow<Ask?> = MutableStateFlow(null)

    fun due(context: Context, ask: Ask): Boolean = false
    fun due(context: Context, moment: Moment): Boolean = false
    fun offer(context: Context, moment: Moment) = Unit
    fun open(context: Context) = Unit
    fun markStarred(context: Context) = Unit
    fun shownThisRun(ask: Ask): Boolean = false
    fun starred(context: Context): Boolean = false
    fun markShown(context: Context, ask: Ask) = Unit
    fun markShown(context: Context, moment: Moment) = Unit
    fun clearPending(ask: Ask) = Unit
    fun taskAsk(context: Context, count: Int): Ask? = null
    fun countTask(context: Context): Int = 0
    fun text(context: Context, ask: Ask): String = ""
    fun dayOpened(context: Context) = Unit

    object Gate {
        fun countsAsTask(personStarted: Boolean, firstConversationOver: Boolean): Boolean =
            personStarted && firstConversationOver
    }
}

/** SUFYAN: the card itself draws nothing. */
@Composable
fun StarNudgeCard(text: String, modifier: Modifier = Modifier, onDone: () -> Unit) = Unit
'''


def no_their_ads(plain) -> None:
    """Their announcements, their star nudge and their nudges policy leave the app.

    What he saw next to About was «الإعلانات»: their announcement feed, fetched from their
    cloud and opening their links. The other thing of theirs that could appear on top of a
    reply was the card asking him to star their repository. Both go, with the client code
    behind them, so no upstream address stays in the app.

    And the app now opens into the chat itself: the options row on the chat screen, no list
    page to pass through first. The chats list is still one tap away, in the drawer.
    """
    import re as _re
    app = plain.JAVA.parents[2]

    for rel in (
        "src/main/java/io/github/nanomuse/ui/community/AnnouncementsScreen.kt",
        "src/main/java/io/github/nanomuse/community/Announcement.kt",
        "src/main/java/io/github/nanomuse/community/AnnouncementFetch.kt",
        "src/main/java/io/github/nanomuse/community/Announcements.kt",
        "src/main/java/io/github/nanomuse/community/Nudges.kt",
    ):
        f = app / rel
        if f.exists():
            f.unlink()

    def cut(rel, old, new, label):
        f = app / rel
        if not f.exists():
            plain.missing.append(label + ": the file is gone")
            return
        t = f.read_text(encoding="utf-8")
        if old not in t:
            if new and new in t:
                return
            plain.missing.append(label + ": the anchor moved")
            return
        plain.write(f, t.replace(old, new, 1))

    def rx(rel, pattern, new, label):
        f = app / rel
        if not f.exists():
            plain.missing.append(label + ": the file is gone")
            return
        t = f.read_text(encoding="utf-8")
        out, n = _re.subn(pattern, new, t, count=1, flags=_re.S)
        if n == 0:
            plain.missing.append(label + ": the block moved")
            return
        plain.write(f, out)

    settings = "src/main/java/com/openminis/app/ui/settings/SettingsScreen.kt"
    cut(settings,
        "    onAnnouncementsClick: () -> Unit = {}, // nanoMuse: reopen official service notices.\n",
        "", "SettingsScreen: the announcements parameter")
    cut(settings,
        "                io.github.nanomuse.ui.muse.MuseRow(title = stringResource(R.string.nm_announcements_title), icon = Icons.Outlined.Info, onClick = onAnnouncementsClick)\n",
        "", "SettingsScreen: the announcements row")

    nav = "src/main/java/com/openminis/app/ui/navigation/AppNavigation.kt"
    cut(nav,
        "                onAnnouncementsClick = { navController.safeNavigate(io.github.nanomuse.ui.community.ROUTE_ANNOUNCEMENTS) }, // nanoMuse: official notices.\n",
        "", "AppNavigation: the announcements wiring")
    rx(nav,
       r"\n        composable\(io\.github\.nanomuse\.ui\.community\.ROUTE_ANNOUNCEMENTS\) \{\n            io\.github\.nanomuse\.ui\.community\.AnnouncementsScreen\(onBack = \{ navController\.safePopBackStack\(\) \}\)\n        \}\n",
       "\n", "AppNavigation: the announcements route")
    cut(nav,
        "        else -> Routes.SESSION_LIST\n",
        '        // SUFYAN: straight into the chat, the options row on the chat screen itself.\n'
        '        // The chats list is in the drawer, one tap away, not a page to pass through.\n'
        '        else -> Routes.chat(\n'
        '            io.github.nanomuse.home.MainChat.persisted(context)\n'
        '                ?: "__new__${java.util.UUID.randomUUID()}"\n'
        '        )\n',
        "AppNavigation: the landing page")

    home = "src/main/java/io/github/nanomuse/ui/home/NanoMuseHome.kt"
    cut(home,
        "                io.github.nanomuse.community.Nudges.refreshIfStale(context)\n"
        "                io.github.nanomuse.community.StarPrompt.dayOpened(context)\n",
        "", "NanoMuseHome: the nudges refresh")

    cloud = "src/main/java/io/github/nanomuse/cloud/NanoMuseCloud.kt"
    cut(cloud,
        "        // The nudges policy rides along in /v1/me (contract C1); the sign-in reply may carry it too.\n"
        "        io.github.nanomuse.community.Nudges.accept(context, reply.optJSONObject(\"nudges\"))\n",
        "", "NanoMuseCloud: the nudges policy")

    vm = "src/main/java/com/openminis/app/ui/chat/ChatViewModel.kt"
    cut(vm,
        "        nmCountableTurn = io.github.nanomuse.community.StarPrompt.Gate.countsAsTask(\n"
        "            personStarted = true,\n"
        "            firstConversationOver = !fc.isBoundTo(sid) || fc.phase == io.github.nanomuse.onboarding.Phase.DONE,\n"
        "        )\n",
        "        nmCountableTurn = !fc.isBoundTo(sid) || fc.phase == io.github.nanomuse.onboarding.Phase.DONE\n",
        "ChatViewModel: the star gate")

    chat = "src/main/java/com/openminis/app/ui/chat/ChatScreen.kt"
    rx(chat,
       r"\n    // nanoMuse: after a finished task, one card under the reply asking for a star.*?\n    // \[T-android-compact-progress\] null when no compaction is running\.\n",
       "\n    // nanoMuse: after a Stop in this chat, one question under the reply — why — with Skip (TurnFeedback)\n"
       "    val nmStopAsk by io.github.nanomuse.ui.feedback.TurnFeedback.stopAsk.collectAsState()\n"
       "    val nmStopAskHere = nmStopAsk?.takeIf { !isStreaming && it.sessionId == viewModel.activeSessionId && it.sessionId.isNotEmpty() }\n"
       "    LaunchedEffect(nmStopAskHere) {\n"
       "        val ask = nmStopAskHere ?: return@LaunchedEffect\n"
       "        kotlinx.coroutines.delay((io.github.nanomuse.ui.feedback.TurnFeedback.STOP_ASK_MS - (System.currentTimeMillis() - ask.at)).coerceAtLeast(0))\n"
       "        io.github.nanomuse.ui.feedback.TurnFeedback.dropStopAsk(ask)\n"
       "    }\n"
       "    // [T-android-compact-progress] null when no compaction is running.\n",
       "ChatScreen: the star nudge state")
    rx(chat,
       r"\n                    // nanoMuse: the ask for a star under a finished task.*?\n                    items\(\n",
       "\n                    items(\n",
       "ChatScreen: the star nudge card")

    cut(chat,
        """            // nanoMuse: official service notices stay outside conversation messages.
            if (nmHome?.isMainChat == true && nmConversationVisible) {
                io.github.nanomuse.ui.community.AnnouncementBanner()
            }
""", "", "ChatScreen: the announcement banner")

    goals = "src/main/java/io/github/nanomuse/ui/goals/GoalsTab.kt"
    cut(goals,
        """    // The star ask a reached goal made due (GoalFlow offers it; shown and spent here).
    var starAsk by remember { mutableStateOf<io.github.nanomuse.community.StarPrompt.Ask?>(null) }
    val pendingAsk by io.github.nanomuse.community.StarPrompt.pending.collectAsState()
    LaunchedEffect(pendingAsk) {
        val ask = pendingAsk ?: return@LaunchedEffect
        if (ask.moment != io.github.nanomuse.community.StarPrompt.Moment.GOAL_DONE) return@LaunchedEffect
        io.github.nanomuse.community.StarPrompt.clearPending(ask)
        if (starAsk != null || !io.github.nanomuse.community.StarPrompt.due(context, ask)) return@LaunchedEffect
        io.github.nanomuse.community.StarPrompt.markShown(context, ask)
        starAsk = ask
    }
""", "", "GoalsTab: the star ask state")
    cut(goals,
        """    val createIndex = 1 + 1 + maxOf(activeGoals.size, 1) + (if (starAsk != null) 1 else 0) + 1 + maxOf(visibleRoutines.size, 1) + 1
""",
        """    val createIndex = 1 + 1 + maxOf(activeGoals.size, 1) + 1 + maxOf(visibleRoutines.size, 1) + 1
""",
        "GoalsTab: the index")
    cut(goals,
        """        // A goal was just reached: the star ask, under the list, when the policy allows it (StarPrompt).
        val goalStarAsk = starAsk
        if (goalStarAsk != null) {
            item(key = "star-goal-done") {
                io.github.nanomuse.community.StarNudgeCard(
                    text = remember(goalStarAsk) { io.github.nanomuse.community.StarPrompt.text(context, goalStarAsk) },
                    modifier = Modifier.padding(horizontal = 16.dp, vertical = 6.dp),
                    onDone = { starAsk = null },
                )
            }
        }

""", "", "GoalsTab: the star card")


def no_upstream_handles(plain) -> None:
    """The last names of theirs that a user could still reach inside the APK.

    Three of them: the deep links the app writes and answers still used their scheme while
    the manifest already answered his, so a link in a reply opened nothing; the debug-server
    client the debug build carries was generated with their client name, their token header
    and their package; and the server read their header spelling.
    """
    app = plain.JAVA.parents[2]
    root = plain.JAVA.parents[6]

    # 1. every deep link the app writes is the scheme the manifest answers, including the
    #    extensionless helpers in default_mount that hand a link back to the app
    for f in (app / "src/main").rglob("*"):
        if not f.is_file() or f.stat().st_size > 4_000_000:
            continue
        try:
            raw = f.read_bytes()
        except Exception:
            continue
        if b"minis://" not in raw:
            continue
        try:
            t = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        plain.write(f, t.replace("minis://", "sufyan://"))

    # 2. the debug client the debug build serves carries his name, his token, his package
    gen = root / "android" / "scripts" / "gen_debug_skill_android.sh"
    if not gen.is_file():
        plain.missing.append("gen_debug_skill_android.sh (the debug client)")
    else:
        t = gen.read_text(encoding="utf-8")
        for a, b in (
            ("minis_rpc_android.py", "sx_rpc_android.py"),
            ("Minis ANDROID debug server client", "SX Power AI debug server client"),
            ("X-Minis-Token", "X-SX-Token"),
            ("MINIS_DEBUG_TOKEN", "SX_DEBUG_TOKEN"),
            ("com.openminis.app", "com.sufyanxpower.agent.cloud"),
        ):
            t = t.replace(a, b)
        plain.write(gen, t)

    # 3. and the header the server reads is the one the client sends
    srv = None
    for f in (app / "src/main/java").rglob("DebugServer.kt"):
        srv = f
        break
    if srv is None:
        plain.missing.append("DebugServer.kt (the token header)")
    else:
        t = srv.read_text(encoding="utf-8")
        t = t.replace("x-minis-token:", "x-sx-token:").replace("X-Sufyan-Token", "X-SX-Token")
        plain.write(srv, t)


def one_scheme(plain) -> None:
    """Every link the app writes, reads and answers is his scheme, and the old one still reads.

    The sweep that renamed the links left the vocabulary behind them half-renamed: the app still
    compared a link against their scheme, so a link it had just written came back unrecognised.
    Now `sufyan` is the one name it writes, and the older `minis` is still read so a conversation
    saved before the rename keeps its pictures and its links.
    """
    app = plain.JAVA.parents[2]
    own = "com.sufyanxpower.engine.deeplink.OwnScheme"

    def edit(names, pairs, label):
        f = None
        for name in names:
            for path in (app / "src/main/java").rglob(name):
                f = path
                break
            if f is not None:
                break
        if f is None:
            plain.missing.append(label + ": the file is gone")
            return
        t = f.read_text(encoding="utf-8")
        for pair in pairs:
            a, b = pair[0], pair[1]
            required = len(pair) < 3 or pair[2]
            if a in t:
                t = t.replace(a, b)
            elif b not in t and required:
                plain.missing.append(label + ": the anchor moved")
                return
        plain.write(f, t)

    edit(("OwnScheme.kt",), (
        ("    /** Upstream's in-app vocabulary; never registered with the system. */",
         "    /** The one name the app writes in a link; the manifest registers it too. */"),
        ('    const val INTERNAL = "minis"',
         '    const val INTERNAL = "sufyan"\n\n'
         '    /** The name older builds and saved conversations still carry; read, never written. */\n'
         '    const val LEGACY = "minis"'),
        ("        return s == INTERNAL || s == SYSTEM",
         "        return s == INTERNAL || s == SYSTEM || s == LEGACY"),
        ("    fun internal(scheme: String?): String? = if (scheme?.lowercase() == SYSTEM) INTERNAL else scheme",
         "    fun internal(scheme: String?): String? =\n"
         "        if (scheme?.lowercase() == SYSTEM || scheme?.lowercase() == LEGACY) INTERNAL else scheme"),
        ("Inside the app a link is `sufyan://\u2026`: that is upstream's vocabulary, shared with the sandbox",
         "Inside the app a link is `sufyan://\u2026`, shared with the sandbox", False),
        ("A `sufyan://\u2026` link coming in from outside means the same as its `sufyan://\u2026` form; a link",
         "A `minis://\u2026` link from an older build or an old conversation means the same thing; a link",
         False),
        ("    /** `sufyan://x` read as `sufyan://x`; any other scheme is left as written. */",
         "    /** The internal scheme: `sufyan` and the older `minis` both read as `sufyan`. */", False),
        ("    /** The `sufyan://\u2026` form of [url] when it is a `sufyan://\u2026` link; otherwise [url] itself. */",
         "    /** The internal form of [url] when it is the registered `sufyan://\u2026` link; otherwise [url]. */",
         False),
    ), "OwnScheme.kt")

    edit(("MinisImageFetcher.kt", "SufyanImageFetcher.kt", "NmImageFetcher.kt"), (
        ('            if (data.scheme != "minis") return null',
         '            if (!' + own + '.isOwn(data.scheme)) return null'),
    ), "the image fetcher")

    edit(("BrowserUseManager.kt",), (
        ('                if (url.scheme != "minis") return null',
         '                if (!' + own + '.isOwn(url.scheme)) return null'),
    ), "BrowserUseManager.kt")

    edit(("MinisOpenUrlBroker.kt", "SufyanOpenUrlBroker.kt"), (
        ('return s == "http" || s == "https" || s == "about" || s == "minis"',
         'return s == "http" || s == "https" || s == "about" || s == "sufyan" || s == "minis"'),
    ), "the open-url broker")

    edit(("ChatLinkResolver.kt",), (
        ('            "minis" -> {', '            "minis", "sufyan" -> {'),
    ), "ChatLinkResolver.kt")

    edit(("WebPreviewShortcut.kt",), (
        ('            .scheme("minis")', '            .scheme("sufyan")'),
    ), "WebPreviewShortcut.kt")

    edit(("ChatCheckIns.kt",), (
        ('Uri.Builder().scheme("minis")', 'Uri.Builder().scheme("sufyan")'),
    ), "ChatCheckIns.kt")



def sandbox_prompt(plain) -> None:
    """The prompt inside the sandbox shell says his name too."""
    app = plain.JAVA.parents[2]
    for f in (app / "src/main/assets").rglob("sx.sh"):
        if f.name != "sx.sh":
            continue
        text = f.read_text(encoding="utf-8")
        if "@minis:" in text:
            plain.write(f, text.replace("@minis:", "@sufyan:"))


def their_server_contract(plain) -> None:
    """His decision: the sign-in is the original connection, and only the words are his.

    The sweep that removed their name from the words also reached into the address the app
    dials, and it turned the relay's host into one that does not exist, so «أرسل الكود» could
    never leave the phone. The host goes back to the relay that answers, and so do the relay's
    own header names; the screens, the wording and the branding stay his.
    """
    app = plain.JAVA.parents[2]
    hosts = (
        ("https://cloud.sufyan.cn", "https://cloud.nanomuse.cn"),
        ("cloud.sufyan.cn", "cloud.nanomuse.cn"),
        ("https://sufyan.cn", "https://nanomuse.cn"),
    )
    headers = (
        ("X-Sufyan-Trajectory-Step", "X-NanoMuse-Trajectory-Step"),
        ("X-Sufyan-Trajectory", "X-NanoMuse-Trajectory"),
        ("X-Sufyan-Conversation", "X-NanoMuse-Conversation"),
        ("X-Sufyan-Platform", "X-NanoMuse-Platform"),
        ("X-Sufyan-Device", "X-NanoMuse-Device"),
        ("X-Sufyan-Run", "X-NanoMuse-Run"),
        ("X-Sufyan-Turn", "X-NanoMuse-Turn"),
        ("X-Sufyan-Step", "X-NanoMuse-Step"),
    )
    for f in (app / "src/main").rglob("*"):
        if f.suffix not in (".kt", ".xml", ".json", ".js", ".md") or not f.is_file():
            continue
        t = f.read_text(encoding="utf-8")
        out = t
        for a, b in hosts:
            out = out.replace(a, b)
        if f.suffix == ".kt":
            for a, b in headers:
                out = out.replace(a, b)
        if out != t:
            plain.write(f, out)


def arabic_leftovers(plain) -> None:
    """The words the first Arabic pass walked past: buttons, spoken labels, short states.

    Android falls back to values/ for his phone, and a screen reader reads a button by its
    contentDescription, so both the resource strings and the labels written straight in Kotlin
    have to be his language, not theirs.
    """
    import re as _re
    app = plain.JAVA.parents[2]
    res = {"nm_routine_edit": "بدّل", "nm_routine_run_now": "شغّلها دابا", "nm_routine_delete": "حذف", "nm_routine_paused": "مطفي", "nm_ideas_title": "أفكار", "nm_grants_revoke": "حيّد", "nm_back": "رجع", "nm_cancel": "بطّل", "nm_save": "سجّل", "nm_heartbeat_none": "والو", "nm_tool_done": "كمل", "nm_avatar_mood_idle": "مرتاح", "nm_avatar_mood_happy": "فرحان", "nm_avatar_retry": "عاود", "nm_avatar_style_flat": "مسطح", "nm_avatar_style_clay": "طين ثلاثي", "nm_avatar_style_pixel": "بيكسل", "nm_avatar_style_line": "خطوط", "nm_avatar_change": "بدّل", "nm_version_out": "%1$s خرجات", "nm_version_update": "حدّث", "nm_appearance_section_home": "الرئيسية", "nm_avatar_size_small": "صغير", "nm_avatar_size_medium": "متوسط", "nm_avatar_size_large": "كبير", "nm_avatar_size_hidden": "مخفي", "nm_avatar_options_again": "عاود", "nm_avatar_option_retry": "عاود", "nm_avatar_share_later": "من بعد", "nm_avatar_share_system": "شارك", "nm_cloud_server_row": "السيرفر", "nm_cloud_server_change": "بدّل", "nm_cloud_sign_in": "دخول للحساب", "nm_cloud_channel_email": "إيميل", "nm_cloud_of_granted": "من %1$s", "nm_cloud_used_today_open": "اليوم %1$s", "nm_cloud_row_remaining": "باقي %1$s", "nm_cloud_row_sign_in": "دخول للحساب", "nm_refusal_sign_in": "دخول للحساب", "nm_cloud_since": "من %1$s", "nm_cloud_password_set": "محدّد", "nm_cloud_password_unset": "ما محدّدش", "nm_cloud_invite_copy": "نسخ", "nm_cloud_invite_copied": "تنسخ", "nm_cap_chat": "الدردشة", "nm_cap_screen": "الشاشة", "nm_cap_clips": "مقاطع", "nm_cloud_usage_title": "الاستعمال", "nm_cloud_usage_today": "اليوم", "nm_usage_kind_chat": "الدردشة", "nm_usage_kind_video": "فيديو", "nm_usage_kind_realtime": "مكالمات", "nm_usage_kind_other": "أخرى", "nm_cloud_allowance_used": "مستعمل ¥%1$s · $%2$s", "nm_cloud_allowance_left": "باقي ¥%1$s · $%2$s", "nm_useit_use": "استعملو", "nm_useit_not_now": "ماشي دابا", "nm_font_scale_extra_small": "صغير بزاف", "nm_font_scale_small": "صغير", "nm_font_scale_medium": "متوسط", "nm_font_scale_large": "كبير", "nm_font_scale_extra_large": "كبير بزاف", "nm_fb_reason_wrong": "غلط", "nm_fb_skip": "تخطّى", "nm_access_unlock": "حلّ", "nm_lock_one_hour": "ساعة", "nm_hands_wireless_done": "كمل", "nm_hands_wireless_done_on": "شاعل", "nm_hands_wireless_done_paired": "مقترن", "nm_hands_wireless_submit": "اقترن", "nm_hands_wireless_suspect_go_back": "تحقّق من «%1$s»", "nm_announcements_back": "رجع", "nm_announcements_close": "سد", "nm_hands_capsule_expand": "وسّع", "nm_hands_capsule_collapse": "خبّي", "mcp_form_oauth_client_id": "معرّف التطبيق", "mcp_form_oauth_client_secret": "سر التطبيق", "browser_settings_user_agent": "وكيل المستخدم", "add_provider_bearer_token": "التوكن", "soul_lang_en": "الإنجليزية"}
    files = (
        app / "src/main/res/values/strings.xml",
        app / "src/main/res/values/nm_strings.xml",
        app / "src/main/res/values-ar/strings.xml",
    )
    for f in files:
        if not f.is_file():
            continue
        t = f.read_text(encoding="utf-8")
        for name, arabic in res.items():
            pattern = r'(<string name="' + _re.escape(name) + r'"[^>]*>).*?(</string>)'
            t2, n = _re.subn(pattern, lambda m: m.group(1) + arabic + m.group(2), t, count=1, flags=_re.S)
            if n:
                t = t2
        plain.write(f, t)

    lit = {"Close": "سد", "Stop": "وقّف", "Previous": "اللي قبل", "Next": "اللي من بعد", "Back": "رجع", "Play video": "شغّل الفيديو", "Browser screenshot": "تصويرة من المتصفح", "Screen operation preview": "معاينة العملية ف الشاشة", "Withdraw queued message": "حيّد الرسالة اللي فالصف", "Show full summary": "ورّي الملخص كامل", "Share": "شارك", "Send": "صيفط", "Selected": "مختار", "Scroll to previous message": "طلع للرسالة اللي قبل", "Scroll to bottom": "نزل للتحت", "Remove": "حيّد", "Read image": "قرا التصويرة", "New Chat": "دردشة جديدة", "More": "زيد", "Image attachment": "تصويرة مرفقة", "Edit name": "بدّل السمية", "Copy": "نسخ", "Copy code": "نسخ الكود", "Attach": "رفّق", "Math: $latex": "حساب: $latex", "math: $latex": "حساب: $latex", "Deep Thinking": "تفكير عميق", "Result": "النتيجة", "Defaults": "الأصل", "Edited": "معدّل", "Revert Compact": "رجع للنسخة المختصرة", "No open tabs": "ما كاين حتى تاب محلول", "This may affect later tool calls.": "هادشي يقدر يأثر على الأدوات من بعد.", "The current model does not support deep thinking.": "هاد الموديل ما كيدعمش التفكير العميق.", "Reversible, but worth a quick look.": "كاين رجوع، ولكن شوفو بسرعة.", "Default Models": "الموديلات الأصلية", "Default Sub": "الاحتياطي", "Default Primary": "الأساسي", "Voice Output": "الصوت الخارج", "Voice Input": "الصوت الداخل", "Thinking": "التفكير", "Revert this compact?": "رجع هاد الاختصار؟", "Plain or explicit TLS": "عادي ولا TLS صريح", "Photos permission needed": "خاصنا إذن التصاور", "Photo location needed": "خاصنا بلاصة التصويرة", "Notifications are off": "الإشعارات مطفيين", "Notification access needed": "خاصنا إذن الإشعارات", "Microphone permission needed": "خاصنا إذن الميكرو", "Location permission needed": "خاصنا إذن البلاصة", "Contacts permission needed": "خاصنا إذن جهات الاتصال", "Memory": "الذاكرة", "Name saved": "السمية تسجلات", "Invalid provider configuration file": "ملف إعداد المزوّد ماشي صحيح", "Failed to read file": "ما قدرناش نقراو الملف", "No app available to open this file.": "ما كاين حتى تطبيق يحل هاد الملف.", "Viewport set to ${w}x$h (session override)": "المقاس ولّى ${w}x$h (غير فهاد الجلسة)", "Viewport reset to default (${w}x$h)": "المقاس رجع للأصل (${w}x$h)", "Showing first 200 rows of ${item.formattedSize}": "كنوري أول 200 سطر من ${item.formattedSize}", "Opened new tab ${tab.id}": "تحل تاب جديد ${tab.id}", "No cookies set for $url": "ما كاين حتى كوكي لـ$url", "Closed tab $id": "تسد التاب $id", "Load more ($nextLines lines)": "زيد حمّل ($nextLines سطر)", "Load all (~$remainingLines)": "حمّل الكل (~$remainingLines)", "Error: ${e.message}": "خطأ: ${e.message}", "Error: $message": "خطأ: $message", "Reset: Delete everything\\n": "إعادة: حذف كلشي\\n", "Delete ${skill.name}?": "تحذف ${skill.name}؟", "Copied: $preview": "تنسخ: $preview", "Clear": "نقّي", "Compact Summary": "ملخص مختصر", "Compact": "اختصار", "Copy of ${rule.label}": "نسخة من ${rule.label}", "Crash Logs": "سجلات الأعطال", "Description": "الوصف", "Failed to read file: ${e.message}": "ما قدرناش نقراو الملف: ${e.message}", "Files": "الملفات", "Finalizing…": "كنكمل…", "Image Generation": "توليد التصاور", "Installation failed: ${e.message}": "التثبيت فشل: ${e.message}", "Installing rootfs...": "كنثبّت النظام...", "Invalid SKILL.md content": "محتوى SKILL.md ماشي صحيح", "Invalid skill archive — no SKILL.md found at the root or one directory deep": "أرشيف المهارة ماشي صحيح: ما لقيناش SKILL.md", "Media": "ميديا", "No backup available": "ما كاين حتى نسخة احتياطية", "Preparing rootfs…": "كنوجد النظام…", "Reset failed: ${e.message}": "الإعادة فشلت: ${e.message}", "Restore failed: ${e.message}": "الرجوع فشل: ${e.message}", "Restoring user data...": "كنرجع البيانات...", "Rootfs installed successfully": "النظام تثبّت بنجاح", "Session Files": "ملفات الجلسة", "User data restored successfully": "البيانات رجعت بنجاح", "Extracting rootfs… ${(state.progress * 100).toInt()}%": "كنفك النظام… ${(state.progress * 100).toInt()}%", "Most recent ${crashLogs.size} crash report(s) (Java/Kotlin + native).": "آخر ${crashLogs.size} تقرير عطل (Java/Kotlin + native).", "Choose at least one thing to include.": "ختار على الأقل حاجة وحدة تدخل.", "Choose at least one thing to restore.": "ختار على الأقل حاجة وحدة ترجع.", "Set a passphrase to encrypt this backup.": "حط كلمة سر باش تشفّر هاد النسخة.", "This backup is encrypted. Enter its passphrase to restore.": "هاد النسخة مشفّرة. كتب كلمة السر باش ترجعها.", "Starting…": "كنبدا…", "Reading backup…": "كنقرا النسخة…", "Listing…": "كنعدّد…", "Restoring…": "كنرجع…", "Saved locally, but delivery failed for: ": "تسجلت هنا، ولكن الإرسال فشل لـ: ", "Calendar permission needed": "خاصنا إذن التقويم", "Hello from Sufyan, testing speech to text.": "مرحبا من سفيان، هادي تجربة تحويل الكلام لنص.", "Hi! This is Sufyan X Power AI testing text to speech.": "أهلا! هادي Sufyan X Power AI كتجرب تحويل النص لصوت.", "Gemini API error $statusCode: $diagnostic": "خطأ ف Gemini API $statusCode: $diagnostic", "Compaction failed: ${e.message ?: e.javaClass.simpleName}": "الاختصار فشل: ${e.message ?: e.javaClass.simpleName}", "The rootfs contains the Alpine Linux filesystem used by ": "النظام فيه ملفات Alpine Linux اللي كيستعملها ", "The summary will be discarded and the messages it covered ": "الملخص غادي يتحيد والرسائل اللي كان كيغطي ", "Thinking set to ${newLevel.displayName.lowercase()}.": "التفكير ولّى ${newLevel.displayName.lowercase()}.", "Wait for the current compact to finish before sending.": "تسنى الاختصار اللي دائر يكمل قبل ما تصيفط.", "A compact is already in progress. Please wait for it to finish.": "كاين اختصار دائر دابا. تسنى يكمل.", "Connection ended before the response completed": "الاتصال تقطع قبل ما تكمل الإجابة"}
    heads = ('contentDescription = "', 'text = "', 'label = "', 'title = "', 'message = "',
             'subtitle = "', 'hint = "', 'placeholder = "', 'Text("', 'header = "', 'footer = "',
             'errorText = "', 'statusText = "', 'resultMessage = "', 'statusMessage = "',
             'rootLabel = "', 'input = "', 'spoken = "')
    for f in (app / "src/main/java").rglob("*.kt"):
        t = f.read_text(encoding="utf-8")
        out = t
        for english, arabic in lit.items():
            for head in heads:
                out = out.replace(head + english + '"', head + arabic + '"')
        if out != t:
            plain.write(f, out)


def visible_name(plain) -> None:
    """His decision: the name on the icon is «AI Agent Power»; the inside keeps its own name.

    The launcher label is app_name in every values folder, and the same words sit in the
    notification titles, the floating capsule and the version row. Only what a person reads
    changes: the package id, the classes and the link scheme stay exactly as they are, and the
    About page keeps «من تطوير Sufyan X Power».
    """
    import re as _re
    app = plain.JAVA.parents[2]
    for f in (app / "src/main/res").rglob("strings.xml"):
        if f.parent.name.startswith("values"):
            t = f.read_text(encoding="utf-8")
            t2, n = _re.subn(r'(<string name="app_name"[^>]*>).*?(</string>)',
                             lambda m: m.group(1) + "AI Agent Power" + m.group(2), t, count=1, flags=_re.S)
            if n:
                plain.write(f, t2)
    for f in (app / "src/main/res").rglob("nm_strings.xml"):
        t = f.read_text(encoding="utf-8")
        t2, n = _re.subn(r'(<string name="nm_settings_version"[^>]*>).*?(</string>)',
                         lambda m: m.group(1) + "AI Agent Power %1$s (%2$d)" + m.group(2), t, count=1, flags=_re.S)
        if n:
            plain.write(f, t2)
    # the line under the notification title, in his language
    said = (
        ("AI Agent Power is using Shell", "AI Agent Power كتستعمل الطيرمينال"),
        ("AI Agent Power is reading File", "AI Agent Power كتقرا ملف"),
        ("AI Agent Power is using Editor", "AI Agent Power كتستعمل المحرر"),
        ("AI Agent Power is editing File", "AI Agent Power كتعدّل ملف"),
        ("AI Agent Power is using Browser", "AI Agent Power كتستعمل المتصفح"),
        ("AI Agent Power is reading Image", "AI Agent Power كتقرا تصويرة"),
        ("AI Agent Power is using Memory", "AI Agent Power كتستعمل الذاكرة"),
        ("AI Agent Power is using Search", "AI Agent Power كتستعمل البحث"),
        ("AI Agent Power is using $toolName", "AI Agent Power كتستعمل $toolName"),
    )
    for f in (app / "src/main/java").rglob("*.kt"):
        t = f.read_text(encoding="utf-8")
        out = t.replace("Sufyan X Power AI Agent Computer", "AI Agent Power Computer")
        out = out.replace("Sufyan X Power AI Agent", "AI Agent Power")
        for english, arabic in said:
            out = out.replace('"' + english + '"', '"' + arabic + '"')
        if out != t:
            plain.write(f, out)


def models_carry_his_name(plain) -> None:
    """No invented model label anywhere: the picker and the slot row show the real model."""
    app = plain.JAVA.parents[2]
    for f in (app / "src/main/java").rglob("SlotPickerScreen.kt"):
        t = f.read_text(encoding="utf-8")
        out = t
        if "title = option.modelId," in out:
            out = out.replace("title = option.modelId,", "title = option.displayName ?: option.modelId,", 1)
        if out != t:
            plain.write(f, out)
    for f in (app / "src/main/java").rglob("ModelSlots.kt"):
        t = f.read_text(encoding="utf-8")
        made_up = ('fun label(context: Context): String = providerLabel(context, instance) + " · " +\n'
                   '            if (com.sufyanxpower.engine.cloud.SufyanCloud.instance(context)?.id == instance.id) "Assistant Power" else modelId')
        original = 'fun label(context: Context): String = providerLabel(context, instance) + " · " + modelId'
        if made_up in t:
            plain.write(f, t.replace(made_up, original, 1))


COMPUTER_FOREGROUND = """<?xml version="1.0" encoding="utf-8"?>
<!-- Sufyan: the launcher mark, a desktop computer: a monitor on its stand and the box beside it. -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path android:fillColor="#015CFB" android:pathData="M24.8,29.8 L70.8,29.8 L70.8,63 L24.8,63 Z" />
    <path android:fillColor="#FFFFFF" android:pathData="M29.4,34.4 L66.2,34.4 L66.2,54.7 L29.4,54.7 Z" />
    <path android:fillColor="#111827" android:pathData="M44.1,63 L51.5,63 L51.5,68.5 L44.1,68.5 Z" />
    <path android:fillColor="#111827" android:pathData="M36.8,68.5 L58.8,68.5 L58.8,72.2 L36.8,72.2 Z" />
    <path android:fillColor="#111827" android:pathData="M75.4,31.7 L89.2,31.7 L89.2,72.2 L75.4,72.2 Z" />
    <path android:fillColor="#015CFB" android:pathData="M79.1,37.2 L85.5,37.2 L85.5,41.8 L79.1,41.8 Z" />
    <path android:fillColor="#015CFB" android:pathData="M79.1,45.5 L85.5,45.5 L85.5,50.1 L79.1,50.1 Z" />
    <path android:fillColor="#015CFB" android:pathData="M82.3,63 m-2.3,0 a2.3,2.3 0 1,0 4.6,0 a2.3,2.3 0 1,0 -4.6,0 Z" />
</vector>
"""

COMPUTER_MONOCHROME = """<?xml version="1.0" encoding="utf-8"?>
<!-- Sufyan: the same computer, one colour, for Android's themed icons. -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:strokeColor="#000000"
        android:strokeWidth="6"
        android:fillColor="#00000000"
        android:pathData="M27.6,32.6 L68,32.6 L68,60.2 L27.6,60.2 Z" />
    <path android:fillColor="#000000" android:pathData="M44.1,63 L51.5,63 L51.5,68.5 L44.1,68.5 Z" />
    <path android:fillColor="#000000" android:pathData="M36.8,68.5 L58.8,68.5 L58.8,72.2 L36.8,72.2 Z" />
    <path android:fillColor="#000000" android:pathData="M75.4,31.7 L89.2,31.7 L89.2,72.2 L75.4,72.2 Z" />
</vector>
"""

COMPUTER_SMALL = """<?xml version="1.0" encoding="utf-8"?>
<!-- Sufyan: the computer at notification size. -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path android:fillColor="#FFFFFF" android:pathData="M3,5 L15,5 L15,15 L3,15 Z" />
    <path android:fillColor="#FFFFFF" android:pathData="M8,15 L10,15 L10,17 L8,17 Z" />
    <path android:fillColor="#FFFFFF" android:pathData="M6,17 L12,17 L12,18.5 L6,18.5 Z" />
    <path android:fillColor="#FFFFFF" android:pathData="M16.5,4 L21,4 L21,18.5 L16.5,18.5 Z" />
</vector>
"""

AVATAR_MARK = "UklGRhgLAABXRUJQVlA4WAoAAAAQAAAA/wEA/wEAQUxQSPsAAAABDzD/ERECcm1bbZ2nFYeUQCmUJkqjFEpg+G1roUS67zknRfR/Auj2/+3/z+fH1rznsrU3TDxgYxIQPY8VoXhEhOaxIQ0LC1lYOMjGwmO6y5bsmwVMT0Q+peWElGn2wMxEtKa2ZisuZjoRioi2bP9aRYwmsrlZisup12rDmtfA5/Ttv9t/75eI0R+hFaPeggdmfgsCphfXcfDiHIY4WMjCgiCGR0RoHiti5hEQPQ+HIB4EMFwe7XoupY9LT5V/58St2EjYyhcBtmIT4Gq6LwSXU2/eLMWKo1wvrhMTMyRmTS0oW0OlIWVQVLEU+ZSCxTJTRKkedvv/9v8f+wBWUDgg9gkAAFBrAJ0BKgACAAI+MRiJRCIhiMwOKhABglnbuF2niv25Z/4T/uH5AcGZxP9Z/Cj8leq02h7d/kB+GeXl6xxV/bf6T+3P94+g/+H/oH4V/JLzA/0S/rn8r/Zv+7f//vD+YD+ZfzP/L/133ov9V/jPZV6AH8q/kf/X9qH/qeyx6BP8a/xnpWf8D/F/v/9Hv7Rf9r/VfAZ/NP6N/xfzt7gD0APWP6Pf2+bsrAdBi1BTmP894gvo3/pe4N/GP6l/wOwd+sHsO/tgJPpc18NurHvIdLmvht1Y95Dpc18NurHvIdLmvht1Y95Dpc18NurHvIdLmvht1Y95Dpc18NurHvIdLmvht1Y95Dpc18NurHvIdLmvht1Y95Dpc18NurHvIdLmvht1Y95Dpc18NurHvIdLmvht1Y95Dpc18NurHvIdLmnOKrhut2TGx4rT7smNjxWn3ZKbN3pSx3W3TC1UFpUvMwxae8hxb4oinxm7JjY8Vp92TGx4rRtUZ0NaS6AgPs7nrAClywlp7yEmeBod/YiHdjGZNTb8ONgJVFwgX7QIiRLGKQ7sY9KAlnAtPeQ4tfrxHOb7VBWMUh3Yx6UBLOfZgfNd5h0nINqxxP2YfhroAzOd2Me8ZGoJvEOlzXeYdJyDaqmK7jkYmeMpb6fT3kOjw3iC7dWPeMi6ZRcJnvLza3oF4jLBYpDuxj0oCNX5ISqt2Me6gc3z+fVg6faUE1uxj3V56s6cZLjdkxseK0+7JjY8VoyhdSRf8XTikL6bE/kOlpTeIdLmvhtwMbAmtY5/vIdLlNA2yIujr2ASK/wSpcq2inMfAIJWGb0c/3kOlytAt2TGx4rSD7Xj3lq0/OrWjlYwi6ZVNE1J15QRq8Ty8WnvIdLmoRaNTNgldCqWdx8NOl5mGJ7apGlvenkv6WIK1BNbsY95DpAcUh3oHJSroiHw0c/3kOlzXww6OLSpea4dc9g0KVOVk1ROcdvbIbdWPeQ6XNfDbqx7yHS5r4bdWPeQ6XNfDbqx7yHS5r4bdWPeQ6XNfDbqx7yHS5r4bdWPeQ6XNfDbqx7yHS5r4bdWPeQ6XNfDbqx7yHS5r4bdWPeQ6XNfDbqx7yHS5r4bdWPeQ6XNfDbqx7yHS5r4bdWPeQ6XNfDbqx7yHS5r4bdWPeQ6XNfC8AD+/0YHAAAAAAAAAAAAAAAAAt/Yoaq8PE7SQ8W0lG9az7k5eJR9FJP/wEMF//xAAldlYLC1R6urGkP+hCgfVPt5muNkPAg0k6pR6DeE/1CuDzUW6XXxxliLFAj2EceEWo/8l72O6mryo8b7NgoEWDCsFctgy3Z71Duv7Ggnn9qoSeH4NSRkboJGwa0nC3RJlBMcmyVTb57RBgP45AL//j8dOpFx23M82s8O90AGXcgPdZXVykl4VVufjFvYnYRMCJ5W3vuiHyRfRVLMWBP2Jw6PQzEbLSGPI0H2WivWnCcOXu3XcpNBzPMakYPifvLl8m1Ub55gOXEWXO/fv45vyvKFSiweUUbhCEypATIEdDBhT2xVh6gB5sNOH4IgsKNAcPEbDaJ2A1TiybbJtsm2ybbJtsm2yUkXtlz/gSWq06sUF77+QMR3OJLGNGj1p7xWrZQUaEdtY/46kvMzf6s5wNC3ZSEQ0gADAwiDRuoSidp0+LzyfaR1e5FjrVb9/OFgsWuW3PjQuurPYp2Y4JWYDPGGv1RD78yMpEuJXRseQRs8KlJeBUTEyRZ1wuBcuj7YgBDttqEyS1srVNPsAAAUGMx16qpwB+C4LDm8Dq7D+werPuucTuSu8zp4W/cK8p/rhd+rhdYjt+qiUFkqqnK6UkKx/xBnC/wqRw9w7B9bCnO61gd0cl+Xz9M1zwNURfrtIy6aDmjpHpWtHXWOtmUEYczWY4OjI3svEn7Ix9NG+Nf8hxbyN5baEu9Tf4ztXsOaYdWXEkLStwLV7T2GcStEQ6S0puWbSFfT56qtpuvV2H1I5G7RE/OeyR+YmkpxQuoTR7kgF5XACPWCoUsUc/pif5JQcbe16nUiZHaXn+sqyyOOyrgoPDDKvP3fzCgPrY5mAiUdhbhaDHWB4DGUBKr2uqbh39h2hon2GpMeFUHszsxicyEHIW6Z9MWttURBehSngh4sbATXkm/RlfRle+fCrWugfJrUaTnLyAsn7hsLnNnm7Ruf79Ea+yDuehCiFfMH4N3f8Tx3DG1Ztay/wwR3hfoOcH9TDccuxyFYzFfYd5IbX4qmCaDadh05IhdXlp4Y6JwwqkUaKusLpHT4XvfLPmmmVP/aWnNjGrNaQNFHjaZ3XRgHdC9By//3DgDD1oZMKsKI/atp7DyQY0T42T6FQ6QTuNs50Jd94NQCBq3nGtVKd9D0OVyv5ETbVX6hUMHOOX2zq9MpBQkrbJ9/+vM4DHHuAmmrhhDw+xAeAs4LySFEWRAJbWsu0wPwzAhFNiB/fj9yOM8cipTy5lKxq0gfgyP8cWogBLiDVl1omU9fkh4PwrWT6zIwGtZmYXfNVQ3Rx/xjnrj/jHPXH/jT2GDDHQ35mK9NQrlfQl0C1pkMvz2fOdwsWNBGOSC2cL6fpTzX6TibMaYNOfS+TFpVGC6OoyPGhM3lmWRjoSlJR02iGVzFkwvpDBBIIxGrtJ9zAUmvJukMgAz+KO6YjxrjYRXoeuwnU/Ge1zDEh+R8avrvbyLjLPrgsWpGAT5bZlXLDPb0utNtJAFTuADPtmvkBtUM4h7xJCchlWBavPnUYgoevDGo5BLSyRNnKdbgOLiglGgWqqe0T+Gnl3FbnExlKgU3HRli9JstyLpVi/xY7yVBXMNj3TB7UWodxO3R1xqt9NCjr4D7Vs1HH6WRpXNYOf+bNbP3/e6YzG1zkxPytaLCEGzV4YVu8W+msIT+FzRLnZH8IGvSyGaPZ9gt1ws2NcmPp09vrM//1gkHSTOI1cv1RqMudoX3FuSZxxYC/uXyoewG+/FXpJJffUGp4NnmGsmFhAYc6dQNH7VKy3TB7cqOFq2DeZQNTW2+M4819b4Ne9WGIh0ZU2XXr28nzLYL+DnPvBl27Jb/Il9WzMrh5dc26i5d9+8s/ewnqrhuCScmFlDOKC9DzjHCkIcC5FFW/VHub2LZ3ssHysZd6wgUE23uqsyEUtHW9AeHUuX/iX+6HOOZmNaM7zZdtxmQPQP0i/7HB1fJtxbaOvseuYALIa/YNTuYwx6E2bKgOCuBj94b+ngYd3DXqsL62hl2RNAJkgb30h4+/9HH56AxCMQfArcWUazu4ZnJTtS6KN5Y0eekUJPYakAO40jbcg9WDO6RJvC2/pO6GghXX9uHd7Zy7vSq0XXQluRcFVT6rzsK4KKDC5r4AOkWD7gGsxC0tZSm3fnxKvT5rGH4OO4xI3g6f4BtSmeAAAAAAAAAAAAAAAAAAAAAAAAAAA=="


def computer_icon(plain) -> None:
    """His decision: the mark is a desktop computer, and it is the agent's own face too.

    A monitor on its stand with the box beside it, blue and black on white, drawn as vectors so
    it stays crisp from the notification bar to the launcher; the same drawing becomes the
    agent's avatar so the assistant carries his symbol, not the dragon it shipped with.
    """
    import base64 as _b64
    app = plain.JAVA.parents[2]
    res = app / "src/main/res"
    drawable = res / "drawable"
    if not drawable.is_dir():
        plain.missing.append("res/drawable (the icon)")
        return
    (drawable / "ic_launcher_foreground_nm.xml").write_text(COMPUTER_FOREGROUND, encoding="utf-8")
    (drawable / "ic_launcher_foreground_nm_dark.xml").write_text(COMPUTER_FOREGROUND, encoding="utf-8")
    (drawable / "ic_launcher_monochrome.xml").write_text(COMPUTER_MONOCHROME, encoding="utf-8")
    (drawable / "ic_stat_sufyanxpower.xml").write_text(COMPUTER_SMALL, encoding="utf-8")
    (res / "values" / "ic_launcher_background.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
        '    <color name="ic_launcher_background">#FFFFFF</color>\n</resources>\n',
        encoding="utf-8",
    )
    # the night copies still pointed at the old raster foreground; the vector is the mark now
    night = res / "mipmap-night-anydpi-v26"
    if night.is_dir():
        import re as _re
        for f in night.glob("*.xml"):
            t2 = f.read_text(encoding="utf-8")
            if "ic_launcher_foreground_light" in t2:
                vec = "@drawable/ic_launcher_foreground_nm_dark"
            elif "ic_launcher_foreground_dark" in t2:
                vec = "@drawable/ic_launcher_foreground_nm_dark"
            else:
                vec = "@drawable/ic_launcher_foreground_nm"
            out, n = _re.subn(r"<foreground>.*?</foreground>",
                              '<foreground android:drawable="' + vec + '" />', t2, count=1, flags=_re.S)
            if n:
                plain.write(f, out)

    # the agent's face: his mark, in every mood slot the avatar reads
    nodpi = res / "drawable-nodpi"
    if nodpi.is_dir():
        data = _b64.b64decode(AVATAR_MARK)
        for name in ("idle", "happy", "waiting", "working", "error"):
            (nodpi / ("nm_avatar_%s.webp" % name)).write_bytes(data)


ANDROID_ONLY_STRINGS = {
    "nm_intro_how_i_work": "شوية على كيفاش كنخدم:\\n\\n- عندي بيئة خدمة داخل التطبيق (طيرمينال ومتصفح)، داكشي علاش نقدر ننفّذ أوامر، نحل مواقع ونعمّر الفورميلارات.\\n- نقدر نقرا وننظّم الملفات والتصاور اللي كتحط ليا، ونتكلف بالتذكيرات والمهام المبرمجة.\\n- قبل أي خطوة مهمة، كنسولك الأول.\\n- كلشي كيخدم ف هاد التيليفون.",
    "rootfs_about_description": "نظام الملفات فيه نظام التشغيل الداخلي اللي كيستعملو الصندوق الرملي. التصفير كيحيّد كل البيانات ويرجّعو لحالة المصنع.",
    "shared_folders_info_banner": "هاد المجلدات كتبان داخل الصندوق الداخلي. المهارات والذاكرة كتديرهم أدوات الوكيل — ما تعدّلهمش بيدك.",
    "browser_settings_ua_desktop_chrome": "كروم ديال الديسكتوب",
    "webpreview_desktop_site": "نسخة الديسكتوب",
    "nm_media_clips_sub": "هز الراس ف الراحة، كورة بلورية ف الانتظار، نجوم ملي يفرح، شاشة ملي كتخدم",
    "nm_setup_password_sub": "الحساب ديالك دخل. بكلمة السر، التيليفونات الأخرى كيدخلو دغيا بلا ما يتسناو كود.",
    "nm_devices_intro": "كل تيليفون داخل ف هاد الحساب يقدر يطلب من الآخرين حوايج، ف أي شبكة.",
    "nm_devices_none": "ما كاين حتى جهاز آخر. من تيليفون آخر، دخل بنفس الحساب؛ كيبان هنا ف شي ثواني.",
    "nm_devices_how": "ف الدردشة، غير سول: «وريني مجلد التنزيلات»، «بني المشروع وصيفط ليا اللوغ». الموافقات كايبانو ف هاد التيليفون.",
    "nm_risk_desc_on_computer": "فهاد التيليفون «%1$s».",
    "nm_risk_preview_computer": "الأمر فالتيليفون",
    "nm_ways_computer_body": "كتب @ وسمية الجهاز ف الدردشة؛ الدور كيدوز تماك، بالمزوّدين اللي محطوطين فيه.",
    "nm_risk_preview_scheduled": "الخطوة فالجهاز",
    "nm_hub_err_timeout": "الجهاز ما جاوبش ف الوقت.",
    "nm_hub_err_device_offline": "داك الجهاز ماشي متصل.",
    "nm_hub_err_busy": "الجهاز مشغول بدورة أخرى؛ عاود من بعد شوية.",
    "nm_hub_err_unknown_agent": "داك الوكيل ماشي فالجهاز.",
    "nm_hub_err_no_session": "داك الجلسة ما بقاتش فالجهاز.",
    "nm_hub_err_unknown_action": "الجهاز كيشغّل نسخة قديمة ما كتعرفش هاد العملية.",
    "nm_hub_err_generic": "الجهاز ما قدرش يديرها.",
    "nm_network_proxy_caption": "غير الطلبات للمزوّدين اللي زدتيهم بالمفتاح ديالك، ولخطة ChatGPT، كيدوزو منو. الحساب، والأجهزة الأخرى، والشبكة المحلية عمرهم ما كيدوزو منو. كيتخزّن ف هاد التيليفون غير.",
    "nm_ways_local_body": "%1$s ف جهاز ف الشبكة ديالك: زيدو بالعنوان ديالو. خاص هاد التيليفون يوصل لداك الجهاز (نفس الشبكة، ولا tunnel).",
    "nm_ways_computer_title": "جهاز ف الشبكة ديالك",
}


def android_only(plain) -> None:
    """His decision: the app is an Android app, and nothing in it offers to pair a computer.

    The computers screen, the coding-agents screen and every row that led to them leave; so do
    the words that promised a Mac, Windows or Linux build, and the pairing copy. What the agent
    needs to run — the sandbox, its terminal, its browser — stays, and stays unnamed.
    """
    import re as _re
    app = plain.JAVA.parents[2]
    java = app / "src/main/java"

    # 1. the two screens themselves
    for rel in ("com/sufyanxpower/engine/ui/reach/ComputersScreen.kt",
                "com/sufyanxpower/engine/ui/coding/CodingScreen.kt"):
        f = java / rel
        if f.exists():
            f.unlink()

    def cut(name, pattern, label, keep=""):
        f = None
        for path in java.rglob(name):
            f = path
            break
        if f is None:
            plain.missing.append(label + ": the file is gone")
            return
        t = f.read_text(encoding="utf-8")
        out, n = _re.subn(pattern, keep, t, count=1, flags=_re.S)
        if n == 0:
            plain.missing.append(label + ": the block moved")
            return
        plain.write(f, out)

    # 2. the rows and menu items that led to them
    cut("SettingsScreen.kt",
        r"\n    onComputersClick: \(\) -> Unit = \{\},[^\n]*\n    onCodingClick: \(\) -> Unit = \{\},[^\n]*\n",
        "SettingsScreen.kt: the two params", "\n")
    cut("SettingsScreen.kt",
        r"\n                // Sufyan: the account's computers, over the hub\..*?onClick = \{ if \(signedInCloud\) onComputersClick\(\) else onTerminalClick\(\) \},\n                    \)\n                \}\n                com\.sufyanxpower\.engine\.ui\.muse\.MuseRowDivider\(\)\n",
        "SettingsScreen.kt: the computers row")
    cut("SettingsScreen.kt",
        r"\s*// Sufyan: the coding agents on the account's computers, over the hub\..*?MuseRowDivider\(\)\n",
        "SettingsScreen.kt: the coding row", "\n")
    cut("AppNavigation.kt",
        r"\n                onComputersClick = \{[^\n]*\n                onCodingClick = \{[^\n]*\n",
        "AppNavigation.kt: the two callbacks")
    cut("AppNavigation.kt",
        r"\n        // Sufyan: the account's computers, and how one joins\.\n        composable\(com\.sufyanxpower\.engine\.ui\.reach\.ROUTE_COMPUTERS\).*?\n        \}\n",
        "AppNavigation.kt: the computers route")
    cut("AppNavigation.kt",
        r"\n        // Sufyan: the coding agents \(Cursor, Codex, Claude Code\) on the account's computers\.\n        composable\(com\.sufyanxpower\.engine\.ui\.coding\.ROUTE_CODING\).*?\n        \}\n",
        "AppNavigation.kt: the coding route")
    cut("SufyanHome.kt",
        r"\n                    onCoding = \{ closeDrawer\(\); navController\.safeNavigate\(com\.sufyanxpower\.engine\.ui\.coding\.ROUTE_CODING\) \},",
        "SufyanHome.kt: the drawer callback")
    cut("SufyanHome.kt",
        r"\n                        DropdownMenuItem\(\n                            text = \{ Text\(stringResource\(R\.string\.nm_coding_title\)\) \},\n                            onClick = \{ menu = false; navController\.safeNavigate\(com\.sufyanxpower\.engine\.ui\.coding\.ROUTE_CODING\) \},\n                        \)",
        "SufyanHome.kt: the coding menu item")
    cut("SufyanHome.kt",
        r"\n                    DropdownMenuItem\(\n                        text = \{ Text\(stringResource\(R\.string\.nm_pc_title\)\) \},\n                        onClick = \{ menu = false; navController\.safeNavigate\(com\.sufyanxpower\.engine\.ui\.reach\.ROUTE_COMPUTERS\) \},\n                    \)",
        "SufyanHome.kt: the computers menu item")
    cut("SideChatDrawer.kt",
        r"\n    onCoding: \(\(\) -> Unit\)\? = null,",
        "SideChatDrawer.kt: the callback")
    cut("SideChatDrawer.kt",
        r"\n\n        // Sufyan: Coding — the coding agents on the account's computers, shown once one is online\n        if \(onCoding != null && codingComputers > 0\) \{.*?\n        \}\n",
        "SideChatDrawer.kt: the coding row")
    cut("DeepLinkHandler.kt",
        r"\n            \"computers\", \"pc\" -> [^\n]*",
        "DeepLinkHandler.kt: the computers link")
    cut("DeepLinkHandler.kt",
        r"\n            \"coding\", \"agents\" -> [^\n]*",
        "DeepLinkHandler.kt: the coding link")

    # 3. the welcome screen stops promising a desktop build
    cut("FirstRunSetup.kt",
        r"\n        Spacer\(Modifier\.height\(10\.dp\)\)\n        FeatureRow\(Icons\.Outlined\.Computer, stringResource\(R\.string\.nm_welcome_feat_reach\), stringResource\(R\.string\.nm_welcome_feat_reach_sub\)\)",
        "FirstRunSetup.kt: the reach row")

    # 3b. the web-console card on the devices page (a browser on a computer)
    cut("DevicesSection.kt",
        r"\n    MuseCard \{\n        MuseRow\(\n            title = stringResource\(R\.string\.nm_devices_web\),.*?MuseCaption\(stringResource\(R\.string\.nm_devices_web_sub, consoleUrl\)\)\n",
        "DevicesSection.kt: the web console card")

    # 3c. the strings only those screens used
    dead = ("nm_pc_", "nm_welcome_feat_reach", "nm_devices_web_sub", "nm_devices_web_copy")
    for f in (app / "src/main/res").rglob("*.xml"):
        if "values" not in str(f.parent.name):
            continue
        t2 = f.read_text(encoding="utf-8")
        out2 = t2
        for prefix in dead:
            out2 = _re.sub(r'\n?\s*<string name="' + prefix + r'[^"]*"[^>]*>.*?</string>', "", out2, flags=_re.S)
        if out2 != t2:
            plain.write(f, out2)

    # 3d. two literals a person reads: the rootfs paragraph and the tool's own label
    for f in java.rglob("RootfsManagementScreen.kt"):
        t3 = f.read_text(encoding="utf-8")
        out3 = t3.replace('"النظام فيه ملفات Alpine Linux اللي كيستعملها "',
                          '"النظام فيه ملفات نظام التشغيل الداخلي اللي كيستعملها "')
        if out3 != t3:
            plain.write(f, out3)
    for f in java.rglob("ChatToolDetailUI.kt"):
        t3 = f.read_text(encoding="utf-8")
        out3 = t3.replace('text = "AI Agent Power Computer"', 'text = "AI Agent Power · الشاشة"')
        if out3 != t3:
            plain.write(f, out3)

    # 3e. the backup destination that named an OS: it is a network share
    for f in java.rglob("RcloneBackendCatalog.kt"):
        t4 = f.read_text(encoding="utf-8")
        out4 = (t4.replace('title = "SMB / Windows Share"', 'title = "مشاركة الشبكة (SMB)"')
                   .replace('subtitle = "NAS, Windows shared folder, Samba"', 'subtitle = "NAS، مجلد مشترك ف الشبكة، Samba"'))
        if out4 != t4:
            plain.write(f, out4)

    # 3f. the coding-session status words still said computer; and no locale keeps the OS name
    for f in (app / "src/main/res").rglob("*.xml"):
        if "values" not in str(f.parent.name):
            continue
        t5 = f.read_text(encoding="utf-8")
        out5 = (t5.replace("الحاسوب", "الجهاز").replace("الحواسيب", "الأجهزة").replace("حاسوب", "جهاز")
                   .replace("Alpine-Linux-", "").replace("Alpine Linux ", "").replace("Alpine Linux", "")
                   .replace("Linux", ""))
        out5 = _re.sub(r"  +", " ", out5)
        if out5 != t5:
            plain.write(f, out5)


    # 4. and the words: no Linux, Windows, Mac, no pairing copy on any screen
    for f in (app / "src/main/res").rglob("*.xml"):
        if "values" not in str(f.parent.name):
            continue
        t = f.read_text(encoding="utf-8")
        out = t
        for name, arabic in ANDROID_ONLY_STRINGS.items():
            pattern = r'(<string name="' + _re.escape(name) + r'"[^>]*>).*?(</string>)'
            out = _re.sub(pattern, lambda m: m.group(1) + arabic + m.group(2), out, count=1, flags=_re.S)
        if out != t:
            plain.write(f, out)


def copy_is_the_only_action(plain) -> None:
    """His decision: under an answer there is Copy, and nothing else.

    The two thumbs («جواب مزيان» / «ماشي جواب مزيان»), the reason pills behind them and the
    question that followed a Stop all leave, with the code that sent those votes to the relay.
    """
    import re as _re
    app = plain.JAVA.parents[2]
    java = app / "src/main/java"

    for rel in ("com/sufyanxpower/engine/ui/feedback/FeedbackCards.kt",
                "com/sufyanxpower/engine/ui/feedback/TurnFeedback.kt"):
        f = java / rel
        if f.exists():
            f.unlink()

    def cut(name, pattern, label, keep=""):
        f = None
        for path in java.rglob(name):
            f = path
            break
        if f is None:
            plain.missing.append(label + ": the file is gone")
            return
        t = f.read_text(encoding="utf-8")
        out, n = _re.subn(pattern, keep, t, count=1, flags=_re.S)
        if n == 0:
            plain.missing.append(label + ": the block moved")
            return
        plain.write(f, out)

    # the row itself
    cut("ChatFlatItems.kt",
        r"\n    /\*\* Sufyan: the two thumbs under a finished reply.*?contentType = \"nm_thumbs\"\n    \}\n",
        "ChatFlatItems.kt: the thumbs item")
    cut("ChatFlatItems.kt",
        r"\n            is FlatChatItem\.SufyanThumbs -> item\.copy\([^\n]*",
        "ChatFlatItems.kt: the dedupe line")
    cut("ChatFlatItems.kt",
        r"\n        // Sufyan: a finished reply with words in it takes the two thumbs[^\n]*\n        if \(message\.role == \"assistant\".*?\n        \}\n",
        "ChatFlatItems.kt: the producer")
    cut("ChatScreen.kt",
        r"\n                            // Sufyan: the two thumbs under the newest finished reply[^\n]*\n                            is FlatChatItem\.SufyanThumbs -> com\.sufyanxpower\.engine\.ui\.feedback\.ThumbsRow\(.*?\n                            \)\n",
        "ChatScreen.kt: the thumbs branch")
    cut("ChatScreen.kt",
        r"\n                    is FlatChatItem\.SufyanThumbs -> false // Sufyan",
        "ChatScreen.kt: the grayed line")
    # the question after a Stop
    cut("ChatScreen.kt",
        r"\n    // Sufyan: after a Stop in this chat, one question under the reply[^\n]*\n    val nmStopAsk by .*?\n    \}\n",
        "ChatScreen.kt: the stop-ask state")
    cut("ChatScreen.kt",
        r"\n                    // Sufyan: the question after a Stop, before the star's card[^\n]*\n                    nmStopAskHere\?\.let \{ ask ->.*?\n                    \}\n",
        "ChatScreen.kt: the stop-ask card", "\n")
    # and the votes that went out
    cut("ChatViewModel.kt",
        r"\n                // …and the record hears how it ended[^\n]*\n                // only a turn that ran here counts[^\n]*\n                if \(!streaming && nmWasStreaming\) com\.sufyanxpower\.engine\.ui\.feedback\.TurnFeedback\.turnEnded\([^\n]*\n",
        "ChatViewModel.kt: the turn-ended vote", "\n")
    cut("ChatViewModel.kt",
        r"\n        if \(_isStreaming\.value\) com\.sufyanxpower\.engine\.ui\.feedback\.TurnFeedback\.stopped\([^\n]*",
        "ChatViewModel.kt: the stopped vote")

    # the words behind them
    dead = ("nm_fb_", "nm_stop_why", "nm_stop_reason_")
    for f in (app / "src/main/res").rglob("*.xml"):
        if "values" not in str(f.parent.name):
            continue
        t2 = f.read_text(encoding="utf-8")
        out2 = t2
        for prefix in dead:
            out2 = _re.sub(r'\n?\s*<string name="' + prefix + r'[^"]*"[^>]*>.*?</string>', "", out2, flags=_re.S)
        if out2 != t2:
            plain.write(f, out2)


def composer_three(plain) -> None:
    """His decision: the composer row holds the attach control, the field and send, nothing else.

    The mic and the voice panel, the read-replies capsule, the language pill, the full-screen
    expander and the edit-exit pill all leave the row, so a screen reader walks three stops.
    """
    import re as _re
    app = plain.JAVA.parents[2]
    java = app / "src/main/java"

    f = None
    for path in java.rglob("ChatScreen.kt"):
        f = path
        break
    if f is None:
        plain.missing.append("ChatScreen.kt (the composer)")
        return
    t = f.read_text(encoding="utf-8")

    t = t.replace('contentDescription = "رفّق"', 'contentDescription = "ارفع ملف"')

    cuts = (
        (r"\s*if \(nmShowExpandComposer\) \{ // Sufyan: expand button.*?\n\s*\}\n\s*\}\n", "expand"),
        (r"\s*if \(com\.sufyanxpower\.app\.speech\.SpeechRecognitionManager\.hasMicrophoneHardware && nmVoiceToggleAllowed && !nmPillBusy\) \{.*?\n\s*\}\n", "mic"),
    )
    for item in cuts:
        pattern, label = item[0], item[1]
        keep = item[2] if len(item) > 2 else ""
        t2, n = _re.subn(pattern, keep, t, count=1, flags=_re.S)
        if n == 0:
            plain.missing.append("ChatScreen.kt: the " + label + " block moved")
            return
        t = t2
    plain.write(f, t)


def no_devices_no_invite(plain) -> None:
    """His decision, read off the screen reader: no devices screen, no invite, no usage, no telemetry.

    The account keeps sign-in, sign-out and account deletion. What goes: the devices section and
    every row behind it, the invite code and the share link, the usage panel, the yuan prices, the
    data-controls switch, and the hub that let other devices ask this phone for work.
    """
    import re as _re
    app = plain.JAVA.parents[2]

    # ---- no devices, no invite, no usage, no telemetry -------------------------------
    def _cut(text, marker, back_to_doc=False):
        """Delete from `marker` to the end of the block it opens (brace matched)."""
        i = text.index(marker)
        if back_to_doc:
            d = text.rfind("/**", 0, i)
            if d != -1 and text[d:i].count("*/") == 1:
                i = d
        j = text.index("{", i)
        depth = 0
        k = j
        while k < len(text):
            c = text[k]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    end = k + 1
                    while end < len(text) and text[end] in "\r\n":
                        end += 1
                    return text[:i] + text[end:]
            k += 1
        raise SystemExit("unbalanced block at " + marker)

    def _drop_lines(text, needle, keep=()):
        out = []
        for line in text.splitlines(True):
            if needle in line and not any(k in line for k in keep):
                continue
            out.append(line)
        return "".join(out)

    # the account screen: invitations, usage, the two ways, data controls, the devices section
    f = app / "src/main/java/com/sufyanxpower/engine/ui/cloud/CloudAccountScreen.kt"
    s = f.read_text(encoding="utf-8")
    s = _cut(s, "// -- invitations: the code, the link, what came of it")
    s = _cut(s, "// -- usage by kind and by model")
    s = _cut(s, "// -- the two ways on, when the pool is spent or nearly")
    s = _cut(s, "// -- data controls: the switch lives under Settings; here, how it stands")
    s = _drop_lines(s, "DevicesSection(onAsk")
    s = _cut(s, "private fun InviteCard(a: SufyanCloud.Account)", back_to_doc=True)
    plain.write(f, s)

    # settings: the data-controls row goes with its screen
    f = app / "src/main/java/com/sufyanxpower/app/ui/settings/SettingsScreen.kt"
    s = f.read_text(encoding="utf-8")
    s = _drop_lines(s, "R.string.nm_data_title")
    s = s.replace("""                // Sufyan: data controls — the one switch over what Sufyan Cloud keeps of the chats.\n""", "")
    s = s.replace("""onClick = onAppearanceClick)\n                com.sufyanxpower.engine.ui.muse.MuseRowDivider()\n                com.sufyanxpower.engine.ui.muse.MuseRowDivider()""",
                  """onClick = onAppearanceClick)\n                com.sufyanxpower.engine.ui.muse.MuseRowDivider()""")
    plain.write(f, s)

    # ---- no star beside the model the app picked ------------------------------------------
    sp = app / "src/main/java/com/sufyanxpower/engine/ui/models/SlotPickerScreen.kt"
    s = sp.read_text(encoding="utf-8")
    s = s.replace("leading = if (option.recommended) ({ RecommendedMark() }) else null", "leading = null")
    sp.write_text(s, encoding="utf-8")

    # ---- and a model the provider retired heals itself at runtime -------------------------
    heal = app / "src/main/java/com/sufyanxpower/engine/models/ModelHeal.kt"
    heal.write_text(r"""package com.sufyanxpower.engine.models

import android.content.Context
import com.sufyanxpower.app.data.repository.ProviderRepository

/**
 * A model id the provider no longer serves. Instead of showing the 404 to the person, the
 * live list is fetched again, a working id is chosen from it, the choice is saved, and the
 * same request runs once more.
 */
object ModelHeal {
    private val nmGone = listOf(
        "not_found", "not found", "no longer available", "decommissioned",
        "unknown model", "model_not_found", "does not exist",
    )
    private val nmPreferred = listOf("gemini-4-hydrogen", "gemini-3.5-flash-lite")

    fun looksGone(detail: String): Boolean {
        if (detail.contains("404")) return true
        val d = detail.lowercase()
        return nmGone.any { d.contains(it) }
    }

    /** The id the provider names as its replacement, when it names one. */
    fun replacementIn(detail: String): String? {
        val d = detail.lowercase()
        var from = -1
        val a = d.indexOf("to use ")
        if (a >= 0) from = a + 7
        else {
            val b = d.indexOf("use ")
            if (b >= 0) from = b + 4
        }
        if (from < 0 || from >= detail.length) return null
        val token = detail.drop(from).takeWhile { it.isLetterOrDigit() || it in "._:/-" }
        return token.ifBlank { null }
    }

    /** Fetches the provider's live list, picks a working id, saves it as the chat model. */
    suspend fun healChat(context: Context, repo: ProviderRepository, failingModelId: String, detail: String): Boolean {
        val cfg = repo.config.value
        val entry = ModelSlots.chatEntry(context)
            ?: cfg.modelEntries.firstOrNull { it.baseModel.id == failingModelId }
        val instanceId = entry?.providerInstanceId ?: return false
        val instance = cfg.instances.firstOrNull { it.id == instanceId } ?: return false
        runCatching { repo.refreshModels(instance) }
        val live = repo.config.value.modelEntries.filter { it.providerInstanceId == instanceId && !it.isHidden }
        if (live.isEmpty()) return false
        val wanted = replacementIn(detail)?.removePrefix("models/")
        val pick = live.firstOrNull { it.baseModel.id == wanted }
            ?: live.firstOrNull { it.baseModel.id.removePrefix("models/") == wanted }
            ?: nmPreferred.firstNotNullOfOrNull { p -> live.firstOrNull { it.baseModel.id == p } }
            ?: live.firstOrNull { e ->
                val id = e.baseModel.id.lowercase()
                !id.contains("image") && !id.contains("tts") && !id.contains("embed") && !id.contains("audio")
            }
            ?: live.first()
        if (pick.baseModel.id == failingModelId) return false
        ModelSlots.choose(context, ModelSlots.Slot.CHAT, ModelSlots.Option(instance, pick.baseModel.id))
        return true
    }
}
""", encoding="utf-8")

    cv = app / "src/main/java/com/sufyanxpower/app/ui/chat/ChatViewModel.kt"
    s = cv.read_text(encoding="utf-8")
    s = s.replace("            var retryAttempt = 0  // per-turn auto-retry counter (resets on each new turn)",
                  "            var retryAttempt = 0  // per-turn auto-retry counter (resets on each new turn)\n            var nmModelHealTried = false // Sufyan: one self-heal per turn", 1)
    nm_anchor = """                    // Sufyan: one server-overflow retry is allowed only after local work"""
    if nm_anchor in s:
        s = s.replace(nm_anchor, """                    // Sufyan: the provider retired this model id — heal from the live list, retry once
                    if (!nmModelHealTried && actual is com.sufyanxpower.app.data.model.LLMError.ProviderError &&
                        com.sufyanxpower.engine.models.ModelHeal.looksGone(actual.detail)
                    ) {
                        nmModelHealTried = true
                        val nmFailing = currentProvider?.model?.id ?: ""
                        val healed = withContext(Dispatchers.IO) {
                            runCatching {
                                com.sufyanxpower.engine.models.ModelHeal.healChat(
                                    context, providerRepository, nmFailing, actual.detail,
                                )
                            }.getOrDefault(false)
                        }
                        val nmGroup = providerRepository.defaultPrimaryGroupId
                        if (healed && nmGroup != null && resolveProviderFromGroup(nmGroup)) {
                            retryAttempt += 1
                            withContext(Dispatchers.Main) { clearInlineError() }
                            continue
                        }
                        withContext(Dispatchers.Main) {
                            setInlineError("الموديل «" + nmFailing + "» ما بقاش كيخدم عند المزوّد. بدّل الموديل من الإعدادات ← النماذج.")
                        }
                    }
""" + nm_anchor, 1)
    cv.write_text(s, encoding="utf-8")

    # ---- the model menu comes from the provider, never from a hardcoded list -------------
    gm = app / "src/main/java/com/sufyanxpower/app/provider/gemini/GeminiModelsApi.kt"
    s = gm.read_text(encoding="utf-8")
    s = s.replace("if (cloudCodeFallback) return@withContext LLMModel.allGemini",
                  "if (cloudCodeFallback) return@withContext NM_CLOUDCODE_FALLBACK", 1)
    s = s.replace("return@withContext LLMModel.allGemini", "return@withContext emptyList()")
    s = s.replace("NM_CLOUDCODE_FALLBACK", "LLMModel.allGemini")
    # a models array without supportedGenerationMethods is still a list of models, not a failure
    s = s.replace("} == true", "} != false", 1)
    gm.write_text(s, encoding="utf-8")

    for rel, pairs in (
        ("src/main/java/com/sufyanxpower/app/provider/anthropic/AnthropicModelsApi.kt", (
            ("return@withContext if (isCustomEndpoint) emptyList() else LLMModel.allAnthropic",
             "return@withContext emptyList()"),
            ("val fallback: List<LLMModel> = if (isCustomEndpoint) emptyList() else LLMModel.allAnthropic",
             "val fallback: List<LLMModel> = emptyList()"),
        )),
        ("src/main/java/com/sufyanxpower/app/provider/openai/OpenAIModelsApi.kt", (
            ("val fallback = if (isCustomBase) emptyList() else LLMModel.allOpenAI",
             "val fallback = emptyList<LLMModel>()"),
        )),
    ):
        f = app / rel
        s = f.read_text(encoding="utf-8")
        for old, new in pairs:
            s = s.replace(old, new)
        f.write_text(s, encoding="utf-8")

    # no registry list either: only what the provider itself answered
    pr = app / "src/main/java/com/sufyanxpower/app/data/repository/ProviderRepository.kt"
    s = pr.read_text(encoding="utf-8")
    i = s.index("        // Step 3: Fallback to models.dev by base URL.")
    j = s.index("    /**\n     * Auto-refresh variant", i)
    s = s[:i] + "    }\n\n" + s[j:]
    # and the pick the chat falls back to: a live general chat model first
    s = s.replace("""            if (models.isNotEmpty()) {
                replaceEntries(instance.id, models)""",
                  """            if (models.isNotEmpty()) {
                val nmOrdered = if (instance.providerType == ProviderType.gemini) {
                    val nmPref = listOf("gemini-4-hydrogen", "gemini-3.5-flash-lite")
                    models.sortedBy { m -> nmPref.indexOfFirst { it == m.id }.let { if (it < 0) nmPref.size else it } }
                } else models
                replaceEntries(instance.id, nmOrdered)""", 1)
    pr.write_text(s, encoding="utf-8")

    # an empty menu says so, instead of sending a request that 404s
    pd = app / "src/main/java/com/sufyanxpower/app/ui/settings/ProviderDetailScreen.kt"
    s = pd.read_text(encoding="utf-8")
    nm_anchor = """                showDivider = entries.isNotEmpty() || true,
            )
"""
    if nm_anchor in s:
        s = s.replace(nm_anchor, nm_anchor + """
            if (entries.isEmpty()) {
                Text(
                    text = "ما جاو حتى موديل من المزوّد. تأكد من المفتاح ومن الشبكة، ومن بعد دوس على «حدّث النماذج».",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(horizontal = 16.dp, vertical = 12.dp),
                )
            }
""", 1)
    pd.write_text(s, encoding="utf-8")

    # ---- no markdown in the answers: he hears them, a screen reader speaks every mark ----
    gd = app / "src/main/java/com/sufyanxpower/app/guard"
    gd.mkdir(parents=True, exist_ok=True)
    (gd / "SufyanPlain.kt").write_text(r"""package com.sufyanxpower.app.guard

/**
 * Sufyan: every answer is read aloud by a screen reader, and a screen reader speaks the marks
 * that make a text look like a document: a pair of stars is "star star", a hash is "hash".
 * This takes the words and drops the decoration, once, before the answer is shown or spoken.
 *
 * Code inside ``` fences keeps its characters; only the fence lines go.
 */
object SufyanPlain {

    /** The answer with its decoration gone. A text with nothing to strip comes back as it is. */
    fun of(text: String): String {
        if (text.isEmpty()) return text
        if (!decorated(text)) return text
        val kept = StringBuilder(text.length)
        var code = false
        for (line in text.split("\n")) {
            if (line.trim().startsWith("```")) {
                code = !code
                continue
            }
            if (code) {
                kept.append(line).append('\n')
                continue
            }
            var s = line
            s = s.replace(Regex("^\\s{0,3}#{1,6}\\s*"), "")
            s = s.replace(Regex("^\\s{0,3}>\\s?"), "")
            s = s.replace(Regex("^\\s{0,3}[-*+]\\s+"), "")
            s = s.replace(Regex("^\\s{0,3}\\d{1,2}[.)]\\s+"), "")
            if (Regex("^\\s*([-*_])\\1{2,}\\s*$").matches(s)) continue
            kept.append(s).append('\n')
        }
        var plain = kept.toString()
        plain = Regex("!\\[([^\\]]*)\\]\\([^)]*\\)").replace(plain) { it.groupValues[1] }
        plain = Regex("\\[([^\\]]*)\\]\\([^)]*\\)").replace(plain) { it.groupValues[1] }
        plain = plain.replace("**", "").replace("__", "").replace("~~", "")
        plain = plain.replace("*", "")
        plain = Regex("(?<![A-Za-z0-9])_|_(?![A-Za-z0-9])").replace(plain, "")
        plain = plain.replace("`", "")
        plain = Regex("\n{3,}").replace(plain, "\n\n")
        return plain.trim()
    }

    private fun decorated(text: String): Boolean =
        text.any { it == '*' || it == '`' || it == '#' || it == '_' || it == '~' }
}
""", encoding="utf-8")

    gf = gd / "SufyanGuard.kt"
    s = gf.read_text(encoding="utf-8")
    s = s.replace("        if (hits > 0) record(context, hits)\n        return out",
                  "        if (hits > 0) record(context, hits)\n        return SufyanPlain.of(out)", 1)
    gf.write_text(s, encoding="utf-8")

    # the Soul is told as well, so the model does not write the marks in the first place
    cvp = app / "src/main/java/com/sufyanxpower/app/ui/chat/ChatViewModel.kt"
    s = cvp.read_text(encoding="utf-8")
    nm_head = '        val base = identitySection + """You should proactively use shell commands'
    if nm_head in s:
        s = s.replace(nm_head, '''        val base = identitySection + """Answer in plain words, with no decoration at all: no asterisks, no hash marks, no backticks, no underscores around a word, no bullet symbols, no dashes as bullets. The person hears every answer through a screen reader, and it speaks those marks out loud. Short lines, plain sentences, one idea per line.

You should proactively use shell commands''', 1)
    cvp.write_text(s, encoding="utf-8")

    # and everything handed to speech is cleaned too
    lp = app / "src/main/java/com/sufyanxpower/app/ui/chat/LazyReadAloudPlayer.kt"
    s = lp.read_text(encoding="utf-8")
    s = s.replace("        p.speak(text)",
                  "        p.speak(com.sufyanxpower.app.guard.SufyanPlain.of(text))", 1)
    lp.write_text(s, encoding="utf-8")

    sh = app / "src/main/java/com/sufyanxpower/app/sandbox/offload/SpeakOffloadHandler.kt"
    s = sh.read_text(encoding="utf-8")
    s = s.replace("        tts.speak(text)",
                  "        tts.speak(com.sufyanxpower.app.guard.SufyanPlain.of(text))", 1)
    sh.write_text(s, encoding="utf-8")

    qt = app / "src/main/java/com/sufyanxpower/app/ui/components/QuickTestSheet.kt"
    s = qt.read_text(encoding="utf-8")
    s = s.replace("""        is QuickTestState.TextReply -> Text(
            s.text,""",
                  """        is QuickTestState.TextReply -> Text(
            com.sufyanxpower.app.guard.SufyanPlain.of(s.text),""", 1)
    qt.write_text(s, encoding="utf-8")

    # ---- the app picks its own model for each job, from the list the provider returned ----
    (app / "src/main/java/com/sufyanxpower/engine/models/AutoRoute.kt").write_text(r"""package com.sufyanxpower.engine.models

import android.content.Context
import com.sufyanxpower.app.SufyanApp
import com.sufyanxpower.app.data.model.ModelEntry
import com.sufyanxpower.engine.cloud.SufyanCloud

/**
 * Sufyan: the app picks its own model for each job, out of the list the provider itself
 * returned, so there is nothing for the person to choose.
 *
 *  - talking (a new chat): a model that answers in words;
 *  - working (the agent loop, the tasks): the first model that can think;
 *  - seeing (the screen, the hands): what [Hands.screenModel] answers, a model that takes pictures.
 *
 * Nothing here is written into the settings: these are the answers a slot gives when the
 * person has not chosen, and every one of them is a model of the fetched list.
 */
object AutoRoute {

    /** A model that answers in words: text out, and not one of the picture or clip makers. */
    fun speaks(entry: ModelEntry): Boolean {
        val m = entry.model
        if (!m.isTextOutput) return false
        val id = m.id.lowercase()
        if (id.contains("image") || id.contains("imagen") || id.contains("dall-e") ||
            id.contains("tts") || id.contains("embed") || id.contains("audio") ||
            id.contains("whisper") || id.contains("video") || id.contains("veo")
        ) return false
        return true
    }

    /** A model that can carry a task: it reasons, or its name says it is the big one, or it holds a long context. */
    private fun heavy(entry: ModelEntry): Boolean {
        if (entry.model.supportsReasoning == true) return true
        val id = entry.model.id.lowercase()
        if (id.contains("pro") || id.contains("max") || id.contains("opus") ||
            id.contains("sonnet") || id.contains("thinking")
        ) return true
        return (entry.model.contextWindow ?: 0) >= 200000
    }

    /** The models of the person's own providers, as the providers listed them. */
    private fun own(context: Context): List<ModelEntry> {
        val repo = (context.applicationContext as? SufyanApp)?.providerRepositoryOrNull ?: return emptyList()
        val cfg = repo.config.value
        val cloudId = SufyanCloud.instance(context)?.id
        val on = cfg.instances.filter { it.isEnabled && it.id != cloudId }.map { it.id }.toSet()
        if (on.isEmpty()) return emptyList()
        return cfg.modelEntries.filter { !it.isHidden && it.providerInstanceId in on && speaks(it) }
    }

    /** The model the agent loop works with when nothing was pinned: the first that can think. */
    fun workEntry(context: Context): ModelEntry? {
        val live = own(context)
        return live.firstOrNull { heavy(it) } ?: live.firstOrNull()
    }

    /** The model a new chat talks to when nothing was chosen: the first that answers in words. */
    fun talkEntry(context: Context): ModelEntry? = own(context).firstOrNull()
}
""", encoding="utf-8")

    # the chat slot speaks: a picture model leading the group is passed over
    ms = app / "src/main/java/com/sufyanxpower/engine/models/ModelSlots.kt"
    s = ms.read_text(encoding="utf-8")
    s = s.replace("""        return group.memberEntryIds.firstNotNullOfOrNull { id -> cfg.modelEntries.firstOrNull { it.id == id && !it.isHidden } }""",
                  """        val nmMembers = group.memberEntryIds.mapNotNull { id -> cfg.modelEntries.firstOrNull { it.id == id && !it.isHidden } }
        // Sufyan: the chat answers in words — a picture or clip model that leads the group is passed over
        return nmMembers.firstOrNull { AutoRoute.speaks(it) } ?: nmMembers.firstOrNull()""", 1)
    ms.write_text(s, encoding="utf-8")

    # the agent loop's first model, when nothing was pinned, is the one the app picked for the job
    pr2 = app / "src/main/java/com/sufyanxpower/app/data/repository/ProviderRepository.kt"
    s = pr2.read_text(encoding="utf-8")
    nm_tail = """        return out
    }

    fun group(id: String): ModelGroup? ="""
    if nm_tail in s:
        s = s.replace(nm_tail, """        // Sufyan: nothing pinned — the work runs on the one model the app picked for it
        if (config.agentLoopModelEntryIds.isEmpty()) {
            com.sufyanxpower.engine.models.AutoRoute.workEntry(context)?.let { nmWork ->
                out.removeAll { it.id == nmWork.id }
                out.add(0, nmWork)
            }
        }
        return out
    }

    fun group(id: String): ModelGroup? =""", 1)
    pr2.write_text(s, encoding="utf-8")

    # ---- sign-in is the only door: no key, no provider, one account ---------------------
    fr = app / "src/main/java/com/sufyanxpower/engine/ui/onboarding/FirstRunSetup.kt"
    s = fr.read_text(encoding="utf-8")
    s = s.replace("""        title = stringResource(R.string.nm_setup_title),
        subtitle = stringResource(R.string.nm_welcome_tagline),""",
                  """        title = "سجل الدخول باش تستخدم AI Agent Power",
        subtitle = "الحساب الجديد كيبدا بالرصيد اللي كيعطيه المسؤول.",""", 1)
    s = s.replace("""        primaryLabel = stringResource(R.string.nm_welcome_email),
        onPrimary = onSignIn,
        secondaryLabel = stringResource(R.string.nm_welcome_own_key),
        onSecondary = onOwnKey,
        finePrint = stringResource(R.string.nm_welcome_fine_print),""",
                  """        primaryLabel = "دخل للحساب",
        onPrimary = onSignIn,
        secondaryLabel = null,
        onSecondary = {},
        finePrint = "إلا كان الرصيد خاوي، طلب من المسؤول يعمّرو ليك.",""", 1)
    # nothing else on the first page: the two feature rows go
    s = s.replace("""        FeatureRow(Icons.Outlined.ChatBubbleOutline, stringResource(R.string.nm_welcome_feat_chat), stringResource(R.string.nm_welcome_feat_chat_sub))
        Spacer(Modifier.height(10.dp))
        FeatureRow(Icons.Outlined.TouchApp, stringResource(R.string.nm_welcome_feat_hands), stringResource(R.string.nm_welcome_feat_hands_sub))
        Spacer(Modifier.height(18.dp))
""", "", 1)
    # the page that asked "the account or a key of your own" is gone with the keys
    s = s.replace("        signedIn && !sourceChosen -> Stage.SOURCE\n", "", 1)
    fr.write_text(s, encoding="utf-8")

    # the provider row leaves Settings: no provider list, no add-provider, no key field
    st = app / "src/main/java/com/sufyanxpower/app/ui/settings/SettingsScreen.kt"
    s = st.read_text(encoding="utf-8")
    s = s.replace("""                com.sufyanxpower.engine.ui.muse.MuseRow(
                    title = stringResource(R.string.settings_manage_providers),
                    icon = Icons.Outlined.Lock,
                    onClick = onProvidersClick,
                )
                com.sufyanxpower.engine.ui.muse.MuseRowDivider()
""", "", 1)
    st.write_text(s, encoding="utf-8")

    # a spent pool is one sentence, not a card offering a key
    cva = app / "src/main/java/com/sufyanxpower/app/ui/chat/ChatViewModel.kt"
    s = cva.read_text(encoding="utf-8")
    s = s.replace("""        _messages.value = _messages.value.filterNot { it.id == nmAllowanceCardId } + ChatMessage(
            id = nmAllowanceCardId,
            role = "system",
            content = "",
            toolBlocks = listOf(AssistantBlock(id = "${nmAllowanceCardId}_block", kind = "nm_allowance", content = "")),
        )
""", "", 1)
    cva.write_text(s, encoding="utf-8")

    # the account page says an empty pool plainly, and where it comes from
    ca = app / "src/main/java/com/sufyanxpower/engine/ui/cloud/CloudAccountScreen.kt"
    s = ca.read_text(encoding="utf-8")
    s = s.replace("""                                    color = if (a.exhausted) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.onSurfaceVariant,
                                )
                            } else {""",
                  """                                    color = if (a.exhausted) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.onSurfaceVariant,
                                )
                                if (a.leftCny <= 0.0) {
                                    Spacer(Modifier.height(8.dp))
                                    Text(
                                        text = "الرصيد ديال هاد الحساب خاوي.\\nالرصيد كيجي من المسؤول. طلب منّو يعمّرو ليك.",
                                        style = MaterialTheme.typography.bodySmall,
                                        color = MaterialTheme.colorScheme.error,
                                    )
                                }
                            } else {""", 1)
    ca.write_text(s, encoding="utf-8")

    # the relay's own sentences, in his words
    ns = app / "src/main/res/values/nm_strings.xml"
    s = ns.read_text(encoding="utf-8")
    for key, text in (
        ("nm_cloud_err_allowance",
         "الرصيد ديال هاد الحساب تسالى. طلب من المسؤول يزيد ليك الرصيد."),
        ("nm_cloud_err_allowance_abroad",
         "الرصيد ديال هاد الحساب تسالى. طلب من المسؤول يزيد ليك الرصيد."),
        ("nm_cloud_err_allowance_paused",
         "الرصيد موقّف مؤقتا ف هاد السيرفر، ماشي سالى. الدخول ديالك باقي خدام."),
    ):
        s = _re.sub(r'<string name="%s">[^<]*</string>' % key,
                    '<string name="%s">%s</string>' % (key, text), s, count=1)
    ns.write_text(s, encoding="utf-8")

    # nothing of his own key survives: every provider that is not the relay is switched off
    # and its saved key removed, at every launch
    (app / "src/main/java/com/sufyanxpower/engine/cloud/RelayOnly.kt").write_text(r"""package com.sufyanxpower.engine.cloud

import android.content.Context
import com.sufyanxpower.app.SufyanApp

/**
 * Sufyan: the app runs on the account and on nothing else. A provider of one's own that an
 * older build saved is switched off and its key is removed, so no API key can be used
 * anywhere, the model list is the account's alone, and there is one door: the sign-in.
 */
object RelayOnly {

    fun apply(context: Context) {
        val app = context.applicationContext as? SufyanApp ?: return
        val repo = app.providerRepositoryOrNull ?: return
        val cloudId = SufyanCloud.instance(context)?.id
        for (inst in repo.config.value.instances) {
            if (inst.id == cloudId) continue
            if (inst.isEnabled) runCatching { repo.updateInstance(inst.copy(isEnabled = false)) }
            runCatching { repo.deleteApiKey(inst.id) }
        }
    }
}
""", encoding="utf-8")

    sa = app / "src/main/java/com/sufyanxpower/app/SufyanApp.kt"
    s = sa.read_text(encoding="utf-8")
    s = s.replace("        providerRepository = ProviderRepository(this)",
                  """        providerRepository = ProviderRepository(this)
        // Sufyan: the account is the only way in — any key an older build saved is retired here
        runCatching { com.sufyanxpower.engine.cloud.RelayOnly.apply(this) }""", 1)
    sa.write_text(s, encoding="utf-8")

    # the chat model is one the app can actually run: a member of a provider that is switched on
    ms2 = app / "src/main/java/com/sufyanxpower/engine/models/ModelSlots.kt"
    s = ms2.read_text(encoding="utf-8")
    s = s.replace("""        val nmMembers = group.memberEntryIds.mapNotNull { id -> cfg.modelEntries.firstOrNull { it.id == id && !it.isHidden } }
        // Sufyan: the chat answers in words — a picture or clip model that leads the group is passed over
        return nmMembers.firstOrNull { AutoRoute.speaks(it) } ?: nmMembers.firstOrNull()""",
                  """        val nmOn = cfg.instances.filter { it.isEnabled }.map { it.id }.toSet()
        val nmMembers = group.memberEntryIds.mapNotNull { id ->
            cfg.modelEntries.firstOrNull { it.id == id && !it.isHidden && it.providerInstanceId in nmOn }
        }
        // Sufyan: the chat answers in words — a picture or clip model that leads the group is passed over
        return nmMembers.firstOrNull { AutoRoute.speaks(it) }
            ?: nmMembers.firstOrNull()
            ?: cfg.modelEntries.firstOrNull { !it.isHidden && it.providerInstanceId in nmOn && AutoRoute.speaks(it) }""", 1)
    ms2.write_text(s, encoding="utf-8")

    # the account page keeps no door to a provider, and no model-groups-by-provider row
    ca2 = app / "src/main/java/com/sufyanxpower/engine/ui/cloud/CloudAccountScreen.kt"
    s = ca2.read_text(encoding="utf-8")
    s = s.replace("""                    MuseRowDivider(inset = 16.dp)
                    MuseRow(
                        title = stringResource(R.string.nm_cloud_open_provider),
                        icon = Icons.Outlined.Tune,
                        onClick = { SufyanCloud.instance(context)?.let { onOpenProvider(it.id) } },
                    )
                    MuseRowDivider()
""", """                    MuseRowDivider(inset = 16.dp)
""", 1)
    ca2.write_text(s, encoding="utf-8")

    # the proxy is for providers of one's own; with none, the section goes
    nw = app / "src/main/java/com/sufyanxpower/engine/ui/net/NetworkScreen.kt"
    s = nw.read_text(encoding="utf-8")
    start = s.find("            MuseCaption(stringResource(R.string.nm_network_proxy_section))")
    end_marker = """            MuseCaption(stringResource(R.string.nm_network_proxy_caption))
            val hosts = remember { OwnProviderProxy.routedHosts().sorted() }
            if (hosts.isNotEmpty()) {
                MuseCaption(stringResource(R.string.nm_network_hosts_caption, hosts.joinToString(", ")))
            }
"""
    end = s.find(end_marker)
    if start >= 0 and end > start:
        before = s[:start].count("{") - s[:start].count("}")
        block = s[start:end + len(end_marker)]
        bal = block.count("{") - block.count("}")
        if bal == 0:
            s = s[:start] + s[end + len(end_marker):]
            nw.write_text(s, encoding="utf-8")

    # the network row: what was in it was the proxy for a provider of one's own, and that is gone
    stn = app / "src/main/java/com/sufyanxpower/app/ui/settings/SettingsScreen.kt"
    s = stn.read_text(encoding="utf-8")
    s = s.replace("""                com.sufyanxpower.engine.ui.muse.MuseRow(title = stringResource(R.string.nm_network_title), icon = Icons.Outlined.Language, onClick = onNetworkClick)
""", "", 1)
    stn.write_text(s, encoding="utf-8")

    # a shared JSON is a file, never a provider to import: the app has no keys to add
    shr = app / "src/main/java/com/sufyanxpower/app/share/ShareReceiverActivity.kt"
    s = shr.read_text(encoding="utf-8")
    s = s.replace("""        val looksLikeProvider = obj.optString("providerType").isNotEmpty() &&
            obj.optString("credentialType").isNotEmpty() &&
            obj.optJSONArray("models") != null
        return if (looksLikeProvider) text else null""",
                  """        // Sufyan: the app has no providers and no keys — a shared JSON is a file, and the
        // attachment flow takes it. Nothing here offers to import a provider any more.
        return null""", 1)
    shr.write_text(s, encoding="utf-8")

    # ---- no way left to a provider screen ------------------------------------------------
    nav = app / "src/main/java/com/sufyanxpower/app/ui/navigation/AppNavigation.kt"
    s = nav.read_text(encoding="utf-8")
    # the hands and the media pages asked for a provider when a model was missing: they ask
    # the account's own model list now
    s = s.replace("onOpenProviders = { navController.safeNavigate(Routes.PROVIDER_LIST) }",
                  "onOpenProviders = { navController.safeNavigate(com.sufyanxpower.engine.ui.models.ROUTE_MODELS) }")
    # the empty conversation list's first step is the sign-in, not a provider
    s = s.replace("onAddProviderClick = { navController.safeNavigate(Routes.ADD_PROVIDER) }",
                  "onAddProviderClick = { navController.safeNavigate(com.sufyanxpower.engine.ui.cloud.ROUTE_CLOUD_SIGN_IN) }")
    s = s.replace("onProvidersClick = { navController.safeNavigate(Routes.PROVIDER_LIST) },",
                  "onProvidersClick = { navController.safeNavigate(com.sufyanxpower.engine.ui.models.ROUTE_MODELS) },")
    nav.write_text(s, encoding="utf-8")

    # the models page: no «add a provider» row, since there is nothing to add
    md = app / "src/main/java/com/sufyanxpower/engine/ui/models/ModelsScreen.kt"
    s = md.read_text(encoding="utf-8")
    s = s.replace("""                if (!hasOptions) {
                    SettingsRow(
                        title = stringResource(R.string.nm_media_add_provider),
                        titleColor = MuseTones.action,
                        onClick = onAddProvider,
                        showChevron = false,
                        showDivider = false,
                    )
                }
""", "", 1)
    s = s.replace("""            SettingsRow(
                title = stringResource(R.string.nm_media_add_provider),
                onClick = onAddProvider,
                showChevron = true,
            )
""", "", 1)
    md.write_text(s, encoding="utf-8")

    # ---- 71: rows that earn their place, and a line under each one -----------------------
    # four rows leave Settings; their pages stay in the app, just unreachable
    stx = app / "src/main/java/com/sufyanxpower/app/ui/settings/SettingsScreen.kt"
    s = stx.read_text(encoding="utf-8")
    for gone in (
        """                com.sufyanxpower.engine.ui.muse.MuseRow(title = stringResource(R.string.nm_sysfiles_title), icon = Icons.Outlined.Description, onClick = onSystemFilesClick)\n""",
        """                com.sufyanxpower.engine.ui.muse.MuseRow(title = stringResource(R.string.settings_env_vars), icon = Icons.Outlined.Terminal, onClick = onEnvVarsClick)\n""",
        """                com.sufyanxpower.engine.ui.muse.MuseRow(title = stringResource(R.string.settings_mount_external_folders), icon = Icons.Outlined.FolderShared, onClick = onMountedFoldersClick)\n""",
        """                com.sufyanxpower.engine.ui.muse.MuseRow(title = stringResource(R.string.settings_section_logs), icon = Icons.Outlined.Description, onClick = onLogsClick)\n""",
    ):
        s = s.replace(gone, "", 1)
    # and a plain line under every row that stays, saying what it does
    subs = {
        "nm_cloud_title": "الدخول، السمية، والخروج",
        "settings_token_usage": "شحال استعمل من الرموز",
        "settings_soul": "السمية وطريقة الهضرة",
        "nm_avatar_title": "شكل الوكيل والوضعيات",
        "settings_memory": "اللي كيتفكر عليك",
        "settings_skills": "اللي زدتي من مهارات",
        "nm_hands_title": "كيف يتحكم ف التطبيقات",
        "settings_section_permissions": "شنو مسموح ليه",
        "bg_section_header": "كيخدم ف الخلفية وكيعيّط عليك",
        "settings_section_storage": "شحال من مساحة كياخد",
        "settings_shared_folders": "الملفات اللي كيتقاسمها معاك",
        "settings_backup_restore": "نسخة ديال المحادثات والإعدادات",
        "settings_section_appearance": "الألوان والشكل",
        "nm_access_settings_title": "قفل بكلمة سر ولا بصمة",
        "settings_about_minis": "النسخة ومعلومات التطبيق",
    }
    out = []
    for ln in s.splitlines(True):
        m1 = _re.search(r'MuseRow\(title = stringResource\(R\.string\.(\w+)\),', ln)
        if m1 and m1.group(1) in subs:
            s_id = m1.group(1)
            out.append(ln.replace('title = stringResource(R.string.%s),' % s_id,
                                  'title = stringResource(R.string.%s), subtitle = "%s",' % (s_id, subs[s_id]), 1))
            continue
        out.append(ln)
        m2 = _re.search(r'title = stringResource\(R\.string\.(\w+)\),', ln)
        if m2 and m2.group(1) in subs:
            ind = ln[: len(ln) - len(ln.lstrip())]
            out.append('%ssubtitle = "%s",\n' % (ind, subs[m2.group(1)]))
            continue
        if 'title = "المشاركة ف تحسين الخدمة",' in ln:
            ind = ln[: len(ln) - len(ln.lstrip())]
            out.append('%ssubtitle = "واش كتشارك ولا لا",\n' % ind)
    s = "".join(out)
    stx.write_text(s, encoding="utf-8")

    # the row component learns the second line
    mr = app / "src/main/java/com/sufyanxpower/engine/ui/muse/MuseChrome.kt"
    s = mr.read_text(encoding="utf-8")
    s = s.replace("""fun MuseRow(
    title: String,
    onClick: () -> Unit,""", """fun MuseRow(
    title: String,
    onClick: () -> Unit,
    subtitle: String? = null,""", 1)
    s = s.replace("""        Text(
            text = title,
            fontSize = 16.sp,
            lineHeight = 21.sp,
            color = titleColor,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.weight(1f),
        )""", """        Column(modifier = Modifier.weight(1f)) {
            Text(
                text = title,
                fontSize = 16.sp,
                lineHeight = 21.sp,
                color = titleColor,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            if (subtitle != null) {
                Text(
                    text = subtitle,
                    fontSize = 12.5.sp,
                    lineHeight = 16.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }""", 1)
    mr.write_text(s, encoding="utf-8")

    # the labels that did not say what they do
    cs = app / "src/main/java/com/sufyanxpower/app/ui/chat/ChatScreen.kt"
    s = cs.read_text(encoding="utf-8")
    s = s.replace('contentDescription = "زيد"', 'contentDescription = "المزيد"')
    s = s.replace('contentDescription = "ارفع ملف"', 'contentDescription = "زيد ملف ولا تصويرة"')
    cs.write_text(s, encoding="utf-8")







    # the welcome screen's gear: there is no signed-in user there, so it goes
    f = app / "src/main/java/com/sufyanxpower/engine/ui/onboarding/FirstRunSetup.kt"
    s = f.read_text(encoding="utf-8")
    s = _re.sub(r"\n\s*// Muse keeps a gear at the top right[^\n]*\n\s*// where every OpenSufyan page[^\n]*\n", "\n", s, count=1)
    s = _re.sub(r"\n\s*IconButton\(onClick = onSettings, modifier = Modifier\.align\(Alignment\.CenterEnd\)[\s\S]*?\n\s*\}\n", "\n", s, count=1)
    f.write_text(s, encoding="utf-8")

    # one honest row for the account-side sharing flag, read from the server and set back on it
    f = app / "src/main/java/com/sufyanxpower/app/ui/settings/SettingsScreen.kt"
    s = f.read_text(encoding="utf-8")
    _anchor = "                    onClick = onCloudClick,\n                )\n"
    if _anchor in s:
        s = s.replace(_anchor, _anchor + """
                if (cloudAccount != null && com.sufyanxpower.engine.cloud.SufyanCloud.isSignedIn(context)) {
                    var shareOn by remember(cloudAccount.contribute) { mutableStateOf(cloudAccount.contribute) }
                    var shareBusy by remember { mutableStateOf(false) }
                    val shareScope = androidx.compose.runtime.rememberCoroutineScope()
                    val flip: (Boolean) -> Unit = { want ->
                        if (!shareBusy) {
                            shareBusy = true
                            shareScope.launch {
                                runCatching { com.sufyanxpower.engine.cloud.SufyanCloud.setContribute(context, want) }
                                    .onSuccess { acc ->
                                        shareOn = acc.contribute
                                        android.widget.Toast.makeText(
                                            context,
                                            if (acc.contribute) "المشاركة ولّات شاعلة" else "المشاركة ولّات مطفية",
                                            android.widget.Toast.LENGTH_SHORT,
                                        ).show()
                                    }
                                    .onFailure {
                                        shareOn = cloudAccount.contribute
                                        android.widget.Toast.makeText(context, "ما تبدلاتش؛ عاود من بعد", android.widget.Toast.LENGTH_SHORT).show()
                                    }
                                shareBusy = false
                            }
                        }
                    }
                    com.sufyanxpower.engine.ui.muse.MuseRowDivider()
                    com.sufyanxpower.engine.ui.muse.MuseRow(
                        title = "المشاركة ف تحسين الخدمة",
                        icon = Icons.Outlined.Share,
                        chevron = false,
                        value = if (shareOn) "شاعل" else "مطفي",
                        onClick = { flip(!shareOn) },
                        trailing = {
                            androidx.compose.material3.Switch(checked = shareOn, onCheckedChange = { flip(it) })
                        },
                    )
                }
""", 1)
    s = s.replace("import androidx.compose.material.icons.outlined.Storage",
                  "import androidx.compose.material.icons.outlined.Storage\nimport kotlinx.coroutines.launch", 1)
    s = s.replace("icon = Icons.Outlined.Share,", "icon = Icons.Outlined.Storage,", 1)
    f.write_text(s, encoding="utf-8")

    # the pill holds the library alone
    f = app / "src/main/java/com/sufyanxpower/engine/ui/home/MuseBottomBar.kt"
    s = f.read_text(encoding="utf-8")
    s = s.replace("HomeTab.entries.forEach { tab ->", "listOf(HomeTab.LIBRARY).forEach { tab ->", 1)
    f.write_text(s, encoding="utf-8")

    # the drawer's side-chats label
    f = app / "src/main/java/com/sufyanxpower/engine/ui/home/SideChatDrawer.kt"
    s = f.read_text(encoding="utf-8")
    s = _re.sub(r"\n\s*Row\(\s*\n\s*verticalAlignment = Alignment\.CenterVertically,\s*\n\s*modifier = Modifier\.padding\(start = 26\.dp, end = 12\.dp, top = 14\.dp, bottom = 4\.dp\),\s*\n\s*\) \{\s*\n\s*Text\(\s*\n\s*text = stringResource\(R\.string\.nm_drawer_side_chats\)[\s\S]*?\n\s*\}\n", "\n", s, count=1)
    f.write_text(s, encoding="utf-8")

    # the short account id under the server row — the one code-like line in the account card
    f = app / "src/main/java/com/sufyanxpower/engine/ui/cloud/CloudAccountScreen.kt"
    s = f.read_text(encoding="utf-8")
    s = _re.sub(r"\n\s*if \(a\?\.accountId\?\.isNotEmpty\(\) == true\) \{\s*\n\s*Text\(\s*\n\s*text = stringResource\(R\.string\.nm_cloud_account_id[\s\S]*?\n\s*\}\n", "\n", s, count=1)
    f.write_text(s, encoding="utf-8")

    # the chat screen's pill: «الجديد» and «أفكار» leave, «مكتبة» stays
    f = app / "src/main/java/com/sufyanxpower/engine/ui/home/HomeTab.kt"
    s = f.read_text(encoding="utf-8")
    s = "".join(ln for ln in s.splitlines(True)
                if "R.string.nm_tab_feed" not in ln and "R.string.nm_tab_ideas" not in ln)
    f.write_text(s, encoding="utf-8")

    f = app / "src/main/java/com/sufyanxpower/engine/ui/home/SufyanHome.kt"
    s = f.read_text(encoding="utf-8")
    s = "".join(ln for ln in s.splitlines(True)
                if "import com.sufyanxpower.engine.ui.feed.FeedTab" not in ln
                and "import com.sufyanxpower.engine.ui.ideas.IdeasTab" not in ln)
    s = s.replace("if (tab == HomeTab.CHAT) HomeTab.FEED else tab", "if (tab == HomeTab.CHAT) HomeTab.LIBRARY else tab")
    def _drop_call(text, marker):
        lines = text.splitlines(True)
        start = next(i for i, ln in enumerate(lines) if marker in ln)
        indent = len(lines[start]) - len(lines[start].lstrip())
        end = start
        for i in range(start + 1, len(lines)):
            if lines[i].strip() == ")" and (len(lines[i]) - len(lines[i].lstrip())) == indent:
                end = i
                break
        return "".join(lines[:start] + lines[end + 1:])

    s = _drop_call(s, "HomeTab.FEED -> FeedTab(")
    s = _drop_call(s, "HomeTab.IDEAS -> IdeasTab(")
    # the feed's own settings button in the header, and the else it left behind
    s = _cut(s, "if (tab == HomeTab.FEED) {")
    s = _re.sub(r"(?m)^\s*else Row\(horizontalArrangement", "            Row(horizontalArrangement", s, count=1)
    s = _drop_lines(s, "import com.sufyanxpower.engine.ui.feed.FeedUi")
    f.write_text(s, encoding="utf-8")

    f = app / "src/main/java/com/sufyanxpower/engine/ui/chat/SufyanBlock.kt"
    s = f.read_text(encoding="utf-8")
    s = s.replace("HomeBus.showTab(HomeTab.FEED)", "HomeBus.showTab(HomeTab.LIBRARY)")
    f.write_text(s, encoding="utf-8")

    f = app / "src/main/java/com/sufyanxpower/app/deeplink/DeepLinkHandler.kt"
    s = f.read_text(encoding="utf-8")
    s = s.replace("DeepLinkAction.OpenHomeTab(com.sufyanxpower.engine.ui.home.HomeTab.FEED)",
                  "DeepLinkAction.OpenHomeTab(com.sufyanxpower.engine.ui.home.HomeTab.LIBRARY)")
    f.write_text(s, encoding="utf-8")

    for rel in ("src/main/java/com/sufyanxpower/engine/ui/feed/FeedTab.kt",
                "src/main/java/com/sufyanxpower/engine/ui/feed/GoalDeadlineCard.kt",
                "src/main/java/com/sufyanxpower/engine/ui/ideas/IdeasTab.kt"):
        (app / rel).unlink(missing_ok=True)

    # the connectors row and its screen
    f = app / "src/main/java/com/sufyanxpower/app/ui/settings/SettingsScreen.kt"
    s = f.read_text(encoding="utf-8")
    s = "".join(ln for ln in s.splitlines(True)
                if "R.string.nm_connectors_title" not in ln
                and "// Sufyan: one entry for every service the agent can be let into" not in ln
                and "// catalogue, with the person's own MCP servers behind it" not in ln)
    # the browser row at the foot of the page, and the sheet it opened
    i = s.index("// SUFYAN: no voice feature. The browser row stays.")
    j = s.index("            }", s.index("onClick = { showBrowserSettings = true },", i))
    s = s[:i] + s[j:]
    k = s.index("// SUFYAN: the browser sheet this page opens.")
    e = s.index("    }", s.index("onDismiss = { showBrowserSettings = false },", k)) + len("    }\n")
    s = s[:k] + s[e:]
    s = s.replace("    // SUFYAN: the voice picker and the browser's own settings, both one tap from here.\n", "")
    s = s.replace("    var showBrowserSettings by remember { mutableStateOf(false) }\n", "")
    s = s.replace("    val browserSettingsPool = remember { com.sufyanxpower.app.browser.BrowserTabPool(context) }\n", "")
    s = s.replace("                // Sufyan: the installed build and the latest release, with Update when one is out.\n", "")
    s = s.replace("""                // Sufyan: dismissed notices remain available in Settings.\n                com.sufyanxpower.engine.ui.muse.MuseRowDivider()\n""", "")
    s = s.replace("""                com.sufyanxpower.engine.ui.muse.MuseRow(title = stringResource(R.string.settings_about_minis), icon = Icons.Outlined.Info, onClick = onAboutClick)\n                com.sufyanxpower.engine.ui.muse.MuseRowDivider()\n""",
                  """                com.sufyanxpower.engine.ui.muse.MuseRow(title = stringResource(R.string.settings_about_minis), icon = Icons.Outlined.Info, onClick = onAboutClick)\n""")
    f.write_text(s, encoding="utf-8")

    f = app / "src/main/java/com/sufyanxpower/app/ui/navigation/AppNavigation.kt"
    s = f.read_text(encoding="utf-8")
    s = _cut(s, "composable(com.sufyanxpower.engine.ui.connectors.ROUTE_CONNECTORS) {")
    s = _drop_lines(s, "onConnectorsClick = {")
    f.write_text(s, encoding="utf-8")

    (app / "src/main/java/com/sufyanxpower/engine/ui/connectors/ConnectorsScreen.kt").unlink(missing_ok=True)

    # the activity log's branches for events that can no longer happen
    f = app / "src/main/java/com/sufyanxpower/engine/ui/cloud/CloudAccountScreen.kt"
    s = f.read_text(encoding="utf-8")
    s = "".join(ln for ln in s.splitlines(True)
                if "nm_cloud_ev_contribute_" not in ln and "nm_cloud_ev_invite_accepted" not in ln)
    f.write_text(s, encoding="utf-8")

    # the daily-cap line, without the word the usage panel used
    f = app / "src/main/java/com/sufyanxpower/app/ui/chat/ChatViewModel.kt"
    s = f.read_text(encoding="utf-8")
    s = s.replace('"وصلتي للحد اليومي ديال الاستعمال؛ جرّب من بعد."', '"وصلتي للحد اليومي؛ جرّب من بعد."')
    f.write_text(s, encoding="utf-8")

    # the settings row that quoted the balance in yuan
    f = app / "src/main/java/com/sufyanxpower/app/ui/settings/SettingsScreen.kt"
    s = f.read_text(encoding="utf-8")
    s = _re.sub(r'cloudAccount\.pricesInMoney && cloudAccount\.limited -> [^\n]*\n',
                'cloudAccount.pricesInMoney && cloudAccount.limited -> "الحساب متصل"\n', s, count=1)
    s = _re.sub(r'cloudAccount\.pricesInMoney -> [^\n]*\n',
                'cloudAccount.pricesInMoney -> "الحساب متصل"\n', s, count=1)
    f.write_text(s, encoding="utf-8")

    # navigation: the data-controls route and its entry
    f = app / "src/main/java/com/sufyanxpower/app/ui/navigation/AppNavigation.kt"
    s = f.read_text(encoding="utf-8")
    s = _cut(s, "// Sufyan: Settings → Data controls")
    s = _drop_lines(s, "onDataControlsClick = {")
    s = _drop_lines(s, "onOpenDataControls = {")
    plain.write(f, s)

    # the drawer: the devices row and the device chats list
    f = app / "src/main/java/com/sufyanxpower/engine/ui/home/SideChatDrawer.kt"
    s = f.read_text(encoding="utf-8")
    i = s.index("    // Sufyan: the account's other devices, for the row under the main chat")
    j = s.index("    // Sufyan: a chat from another device of the account is the same chat here (contract C8)")
    s = s[:i] + '    var query by remember { mutableStateOf("") }\n' + s[j:]
    s = _cut(s, "// Sufyan: Devices — the account's other Muses, one tap away like a chat")
    s = _cut(s, "if (visibleDeviceChats.isNotEmpty()) {")
    s = s.replace("if (sideChats.isEmpty() && visibleDeviceChats.isEmpty()) {", "if (sideChats.isEmpty()) {")
    plain.write(f, s)

    # the home shell: the device conversation panel and the device chat picker
    f = app / "src/main/java/com/sufyanxpower/engine/ui/home/SufyanHome.kt"
    s = f.read_text(encoding="utf-8")
    s = _cut(s, "if (deviceChatId != null && phase == HomePhase.HOME) {")
    s = _cut(s, "if (newChatPickerOpen && phase == HomePhase.HOME) {")
    s = _drop_lines(s, "import com.sufyanxpower.engine.ui.cloud.DeviceConversationPanel")
    s = _drop_lines(s, "import com.sufyanxpower.engine.ui.home.DeviceChatStartDialog")
    s = _drop_lines(s, "onDevices = { closeDrawer()")
    plain.write(f, s)

    # the in-chat allowance card that offered the invite and the yuan balance
    f = app / "src/main/java/com/sufyanxpower/app/ui/chat/ChatScreen.kt"
    s = f.read_text(encoding="utf-8")
    i = s.index("// Sufyan: the relay refused the turn for a spent allowance")
    s = _cut(s, "// Sufyan: the relay refused the turn for a spent allowance")
    line_start = s.rindex("\n", 0, i) + 1
    indent = s[line_start:i]
    s = s[:line_start] + indent + "is FlatChatItem.SufyanAllowance -> Unit\n" + s[line_start:]
    f.write_text(s, encoding="utf-8")

    # a file row that named the devices screen
    f = app / "src/main/java/com/sufyanxpower/app/ui/chat/ChatScreen.kt"
    s = f.read_text(encoding="utf-8")
    s = s.replace("if (entry.nmDevice != null) stringResource(R.string.nm_devices_title) else entry.mountName ?: entry.scope.displayLabel, // Sufyan",
                  "entry.mountName ?: entry.scope.displayLabel, // Sufyan")
    plain.write(f, s)

    # the daily cap line, without the ways card it belonged to
    f = app / "src/main/java/com/sufyanxpower/app/ui/chat/ChatViewModel.kt"
    s = f.read_text(encoding="utf-8")
    s = s.replace("if (info.dailyCap) return context.getString(R.string.nm_ways_title_day)",
                  "if (info.dailyCap) return \"وصلتي للحد اليومي؛ جرّب من بعد.\"")
    plain.write(f, s)

    # the hub never joins, and its foreground service is gone with its screen
    f = app / "src/main/java/com/sufyanxpower/engine/hub/Hub.kt"
    s = f.read_text(encoding="utf-8")
    s = _drop_lines(s, "HubService.start(app)")
    s = _drop_lines(s, "HubService.stop(context.applicationContext)")
    s = s.replace("    fun autoStart(context: Context) {", "    fun autoStart(context: Context) {\n        if (true) return // Sufyan: no cross-device hub in this app")
    plain.write(f, s)

    mf = app / "src/main/AndroidManifest.xml"
    ms = mf.read_text(encoding="utf-8")
    ms = _re.sub(r"\s*<!-- Sufyan: keeps the phone on the hub in the background -->\s*<service[^>]*?/>", "", ms, count=1)
    plain.write(mf, ms)

    for rel in (
        "src/main/java/com/sufyanxpower/engine/ui/cloud/DevicesSection.kt",
        "src/main/java/com/sufyanxpower/engine/ui/cloud/DataControlsScreen.kt",
        "src/main/java/com/sufyanxpower/engine/ui/cloud/AllowanceWaysCard.kt",
        "src/main/java/com/sufyanxpower/engine/ui/cloud/DeviceConversationPanel.kt",
        "src/main/java/com/sufyanxpower/engine/ui/home/DeviceChatStartDialog.kt",
        "src/main/java/com/sufyanxpower/engine/hub/HubService.kt",
    ):
        (app / rel).unlink(missing_ok=True)

    # the invite sentence some chat lines appended
    f = app / "src/main/java/com/sufyanxpower/engine/cloud/SufyanCloud.kt"
    s = f.read_text(encoding="utf-8")
    i = s.index("fun inviteBonusText(context: Context): String {")
    j = s.index("\n    }", i)
    s = s[:i] + "fun inviteBonusText(context: Context): String = \"\"" + s[j + len("\n    }"):]
    plain.write(f, s)

    # ---- and the words themselves ----------------------------------------------------
    GONE = ("nm_devices_", "nm_device_chat", "nm_cloud_invite_", "nm_cloud_usage_", "nm_data_",
            "nm_ways_", "nm_hub_service", "nm_cloud_ev_contribute_", "nm_cloud_ev_invite_accepted",
            "nm_connectors_", "nm_drawer_side_chats", "nm_drawer_all_chats")
    KEEP = {"nm_devices_forget"}
    YUAN = {
        "nm_media_image_footer": (" (كيرسم وكيدير الوضعيات؛ ¥0.18 للتصويرة)", " (كيرسم وكيدير الوضعيات)"),
        "nm_media_video_footer": (" (منصوح بيه، ¥0.10 ف الثانية ف 480P)", " (منصوح بيه، 480P)"),
        "nm_cloud_err_allowance": (None, "الرصيد ديال هاد الحساب تسالى. طلب من المسؤول يزيد ليك الرصيد."),
        "nm_cloud_err_allowance_abroad": (None, "الرصيد ديال هاد الحساب تسالى. طلب من المسؤول يزيد ليك الرصيد."),
        "nm_cloud_warn_line": (None, "الرصيد قريب يسالي. طلب من المسؤول يزيد ليك."),
        "nm_face_cost_about": (None, "%1$s: هاد الطلب كيتحاسب من رصيد الحساب."),
        "nm_face_cost_left": (None, "رصيد الحساب كيكفي هاد الطلب."),
        "nm_face_cost_short": (None, "هاداك أكثر من اللي باقي ف الرصيد. طلب من المسؤول يزيد ليك."),
        "nm_cloud_spent_total": (None, "التصرف ف المجموع"),
        "nm_cloud_allowance_used": (None, "المستعمل"),
        "nm_cloud_allowance_of": (None, "من الرصيد، بشكل دائم"),
        "nm_cloud_allowance_left": (None, "باقي ف الرصيد"),
        "nm_cloud_allowance_why": (None, "الرصيد كيتزاد من عند المسؤول."),
        "nm_own_clip_local": (None, "المقطع كيبقى ف هاد التيليفون. ما كايتصيفطش ل الحساب وما كايتزامنش."),
        "nm_hands_wireless_forget_hint": (None, "هادشي كيحيّد المفتاح المحفوظ. تقدر تاني تحيّد التطبيق من عند اللي مقرون معاه."),
        "nm_hands_wireless_repair_sub": (None, "عاود القران إلا مسح Android المفتاح المقرون ولا الإذن سالى وقتو"),
        "nm_cloud_err_allowance_paused": (None, "الرصيد موقّف مؤقتا ف هاد السيرفر، ماشي سالى. الدخول ديالك باقي خدام."),
        "nm_cloud_err_sync_paused": (None, "مزامنة الهضرة موقّفة مؤقتا ف هاد السيرفر؛ اللي متخزّن محفوظ، والدردشات كتكمل بوحدها."),
        "nm_cloud_err_hub_paused": (None, "مركز الحساب موقّف مؤقتا ف هاد السيرفر؛ التطبيق كيكمل بوحدو."),
        "nm_cloud_devices_signed_in": (None, "الجلسات المفتوحة"),
        "nm_hub_task_prefix": (None, "هادي طلبوها من %1$s. ديرها ف هاد التيليفون وجاوب بلغة المستعمل."),
        "nm_sync_title": (None, "زامن الدردشات ف الحساب"),
        "nm_sync_media_sub": (None, "شاعل من الأصل. كيزامن التصاور والتصويرات والصوت والفيديو ف الدردشات. طفّيه باش يتزامن غير النص وسميات الملفات."),
        "nm_sync_delete_confirm": (None, "الدردشات اللي محفوظة ف الحساب كايتحيدو. الدردشات ف هاد التيليفون كتبقى كيما هي."),
        "nm_sync_side_sub": (None, "مطفي: الدردشات الجانبية كتبقى ف هاد الجهاز. شاعل: الدردشات الجانبية ديال هاد الجهاز كتمشي للحساب، واللي عند الحساب كيجيو هنا."),
        "nm_connectors_elsewhere_title": (None, "ف تطبيقات أخرى"),
        "nm_network_proxy_caption": (None, "ما كاين حتى مزوّد خارجي، هاد الإعداد ما كيأثرش على الحساب."),
        "nm_psync_title": (None, "زامن مزوّدي API ف الحساب"),
        "nm_psync_delete_confirm": (None, "مزوّدو API المتزامنين والمفاتيح المشفرة كايتحيدو من الحساب. المزوّدين المضبوطين ف هاد التيليفون كيبقاو كيما هوما."),
        "nm_remote_ambiguous": (None, "كاين أكثر من جهاز كيطابق. ختار جهاز."),
        "nm_welcome_notice": (None, "الحساب كيجي مع التطبيق. باش يجاوبك النموذج خاصك رصيد ف الحساب، والرصيد كيعطيه المسؤول."),
        "nm_cloud_not_signed_in_sub": (None, "دخل برقم تيليفون ولا بريد باش تدخل لحسابك."),
        "nm_cloud_err_allowance_paused": (None, "الرصيد موقّف مؤقتا ف هاد السيرفر، ماشي سالى. الدخول ديالك باقي خدام."),
        "nm_cloud_delete_account_confirm": (None, "الحساب، الدخولات والتاريخ كيتمسحو من السيرفر، والهضرات والذاكرة والخلاصة والأهداف والوجه ديال هاد الحساب كيتحيدو من هاد التيليفون. هادشي ما كيرجعش."),
    }
    for f in (app / "src/main/res").rglob("nm_strings.xml"):
        s = f.read_text(encoding="utf-8")
        out = []
        skip = False
        for line in s.splitlines(True):
            if skip:
                if "</plurals>" in line:
                    skip = False
                continue
            m = _re.search(r'<(?:string|plurals) name="([A-Za-z0-9_]+)"', line)
            if m:
                nm = m.group(1)
                if nm in YUAN and "</plurals>" in line or (nm in YUAN and "<string" in line):
                    if YUAN[nm][0] is not None:
                        line = line.replace(YUAN[nm][0], YUAN[nm][1])
                    else:
                        ind = line[: len(line) - len(line.lstrip())]
                        line = f'{ind}<string name="{nm}">{YUAN[nm][1]}</string>\n'
                elif nm not in KEEP and any(nm.startswith(g) for g in GONE):
                    if "<plurals" in line and "</plurals>" not in line:
                        skip = True
                    continue
            out.append(line)
        s = "".join(out)
        s = (s.replace("الأجهزة", "الحساب").replace("صحاب", "ناس")
               .replace("شارك الرابط", "شارك").replace("عاون ف تحسين", "عاون"))
        s = s.replace("¥", "")
        s = _re.sub(r"[ \t]{2,}", " ", s)
        plain.write(f, s)

    for f in (app / "src/main/res").glob("values*/strings.xml"):
        s = f.read_text(encoding="utf-8")
        out = s.replace("قبل الاستعمال.", "قبل ما تبدأ.")
        if out != s:
            f.write_text(out, encoding="utf-8")

    # the removed screens' copy: any string of theirs no longer referenced leaves with them
    _java = "\n".join(f.read_text(encoding="utf-8") for f in (app / "src/main/java").rglob("*.kt"))
    _xml = "\n".join(f.read_text(encoding="utf-8") for f in (app / "src/main/res").rglob("*.xml"))
    for f in (app / "src/main/res").rglob("nm_strings.xml"):
        s = f.read_text(encoding="utf-8")
        out, skip = [], False
        for line in s.splitlines(True):
            if skip:
                if "</plurals>" in line:
                    skip = False
                continue
            m = _re.search(r'<(?:string|plurals) name="([A-Za-z0-9_]+)"', line)
            if m and (m.group(1).startswith(("nm_feed_", "nm_ideas_", "nm_tab_feed", "nm_tab_ideas"))):
                nm = m.group(1)
                if ("R.string." + nm) not in _java and ("R.plurals." + nm) not in _java \
                        and ("@string/" + nm) not in _xml:
                    if "<plurals" in line and "</plurals>" not in line:
                        skip = True
                    continue
            out.append(line)
        f.write_text("".join(out), encoding="utf-8")

    # nothing may still point at a string that is gone
    gone = set()
    for f in (app / "src/main/res").rglob("nm_strings.xml"):
        pass
    keepnames = set()
    for f in (app / "src/main/res").rglob("nm_strings.xml"):
        keepnames |= set(_re.findall(r'<(?:string|plurals) name="([A-Za-z0-9_]+)"', f.read_text(encoding="utf-8")))
    want = {g for g in ("nm_devices_title", "nm_devices_join", "nm_device_chats", "nm_cloud_invite_code",
                        "nm_cloud_usage_title", "nm_data_title", "nm_data_improve", "nm_ways_invite_share",
                        "nm_ways_title_day", "nm_hub_service_alone_short") if g not in keepnames}
    dangling = []
    for f in (app / "src/main/java").rglob("*.kt"):
        s = f.read_text(encoding="utf-8")
        for w in want:
            if "R.string." + w in s or "R.plurals." + w in s:
                dangling.append(f"{f.name}: {w}")
    if dangling:
        raise SystemExit("dangling string refs: " + "; ".join(sorted(set(dangling))))



def rename_packages(plain) -> None:
    """The last upstream trace: the Java package paths themselves.

    `com.openminis.app` becomes `com.sufyanxpower.app`, `io.github.nanomuse.*` becomes
    `com.sufyanxpower.engine.*`, the native crash library stops calling itself minis, and the
    gradle namespace follows. Directories move, every source and resource file is rewritten,
    and the licence files are left exactly as they are.
    """
    import re as _re
    import shutil
    app = plain.JAVA.parents[2]
    src = app / "src"
    skip_dirs = (app / "src/main/assets/sufyanxpower/licenses",)

    for root in (src / "main/java", src / "test/java", src / "androidTest/java", src / "main/aidl"):
        if not root.exists():
            continue
        target = root / "com" / "sufyanxpower"
        old_app = root / "com" / "openminis"
        if old_app.exists():
            target.mkdir(parents=True, exist_ok=True)
            for child in sorted(old_app.iterdir()):
                dest = target / child.name
                if dest.exists():
                    for sub in sorted(child.iterdir()):
                        shutil.move(str(sub), str(dest / sub.name))
                    child.rmdir()
                else:
                    shutil.move(str(child), str(dest))
            shutil.rmtree(old_app, ignore_errors=True)
        old_nm = root / "io" / "github" / "nanomuse"
        if old_nm.exists():
            target.mkdir(parents=True, exist_ok=True)
            shutil.move(str(old_nm), str(target / "engine"))
            for empty in (root / "io" / "github", root / "io"):
                shutil.rmtree(empty, ignore_errors=True)

    pairs = (
        ("com.openminis.app", "com.sufyanxpower.app"),
        ("com.openminis", "com.sufyanxpower"),
        ("io.github.nanomuse", "com.sufyanxpower.engine"),
        ("minis_crash_handler", "sx_crash_handler"),
        ("minis-mcp-cli", "sx-mcp-cli"),
        ("minis-model-use", "sx-model-use"),
        ("minis-scheduled", "sx-scheduled"),
        ("minis-debug", "sx-debug"),
        ("minis-open", "sx-open"),
        ("minis.sh", "sx.sh"),
        ("minis_rpc_android", "sx_rpc_android"),
        ("NanoMuse", "Sufyan"),
        ("nanoMuse", "Sufyan"),
        ("nanomuse", "sufyan"),
        ("Reported as openminis/openminis#7.", ""),
        ("openminis", "sufyanxpower"),
        ("Shizuku UserService", "privileged service"),
        ("com.sufyanxpower.rclone.gomobile", "com.openminis.rclone.gomobile"),
    )
    suffixes = (".kt", ".java", ".aidl", ".xml", ".kts", ".gradle", ".pro", ".c", ".cpp", ".h",
                ".py", ".sh", ".js", ".json", ".md", ".txt", ".cmake", ".properties")

    def rewrite(path):
        try:
            t = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            return
        out = t
        for old, new in pairs:
            out = out.replace(old, new)
        # the UI class names carry their word too; the model named Ministral keeps its name
        out = _re.sub(r"Minis(?!tral)", "Sufyan", out)
        if out != t:
            path.write_text(out, encoding="utf-8")

    for path in sorted(src.rglob("*")):
        if not path.is_file():
            continue
        if any(str(path).startswith(str(d)) for d in skip_dirs):
            continue
        in_assets = "assets" in path.parts or "resources" in path.parts
        if in_assets or path.suffix.lower() in suffixes or path.name == "CMakeLists.txt":
            rewrite(path)
    # their privileged backend's name does not survive even in a comment
    for path in list(src.rglob("*.kt")) + list(src.rglob("*.aidl")):
        try:
            lines = path.read_text(encoding="utf-8").split("\n")
        except (UnicodeDecodeError, OSError):
            continue
        kept = [l for l in lines if not ("shizuku" in l.lower() and l.strip().startswith(("//", "*", "/*", "<!--", "&lt;!--")))]
        if len(kept) != len(lines):
            path.write_text("\n".join(kept), encoding="utf-8")

    for name in ("build.gradle.kts", "proguard-rules.pro", "consumer-rules.pro"):
        f = app / name
        if f.exists():
            rewrite(f)

    # the files themselves: nothing inside the APK or the sources keeps a name of theirs
    for path in sorted((src / "main/java").rglob("*"), key=lambda p: len(p.parts), reverse=True):
        if not path.is_file():
            continue
        name = path.name
        fixed = _re.sub(r"Minis(?!tral)", "Sufyan", name.replace("NanoMuse", "Sufyan"))
        if fixed != name:
            path.rename(path.with_name(fixed))
    assets = app / "src/main/assets"
    for path in sorted(assets.rglob("*"), reverse=True):
        if not path.is_file():
            continue
        name = path.name
        if "minis" not in name.lower() and "nanomuse" not in name.lower():
            continue
        fixed = name.replace("minis_crash_handler", "sx_crash_handler").replace("minis-mcp-cli", "sx-mcp-cli")
        fixed = fixed.replace("minis-model-use", "sx-model-use").replace("minis-scheduled", "sx-scheduled")
        fixed = fixed.replace("minis-debug", "sx-debug").replace("minis-open", "sx-open")
        fixed = fixed.replace("minis.sh", "sx.sh").replace("minis_rpc_android", "sx_rpc_android")
        fixed = fixed.replace("nanomuse", "sufyan")
        if fixed != name:
            path.rename(path.with_name(fixed))
    for path in sorted(assets.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        if path.is_dir() and ("minis" in path.name.lower() or "nanomuse" in path.name.lower()):
            fixed = path.name.replace("minis-mcp-cli", "sx-mcp-cli").replace("minis-model-use", "sx-model-use")
            fixed = fixed.replace("minis-scheduled", "sx-scheduled").replace("minis-debug", "sx-debug")
            fixed = fixed.replace("minis-open", "sx-open").replace("minis_rpc_android", "sx_rpc_android")
            fixed = fixed.replace("nanomuse", "sufyan")
            if fixed != path.name:
                path.rename(path.with_name(fixed))


def chat_header(plain) -> None:
    """The row at the top of the chat says «قائمة والخيارات», not «الدردشات»."""
    import re as _re
    app = plain.JAVA.parents[2]
    done = False
    for rel in ("src/main/res/values/nm_strings.xml", "src/main/res/values/strings.xml"):
        f = app / rel
        if not f.exists():
            continue
        t = f.read_text(encoding="utf-8")
        out = _re.subn(r'<string name="nm_open_drawer">[^<]*</string>',
                       '<string name="nm_open_drawer">قائمة والخيارات</string>', t, count=1)[0]
        if out != t:
            plain.write(f, out)
            done = True
    if not done:
        plain.missing.append("nm_strings.xml: the drawer label moved")


def composer_only_attach(plain) -> None:
    """Beside the composer: the field, the attach control, send. Nothing else.

    The attach menu held a fourth entry that had nothing to do with files — «أوامر» (the slash
    commands). It is gone, and so is the "/" button that sat beside the field in the wide
    layout: typing "/" still opens the same commands inline.
    """
    import re as _re
    app = plain.JAVA.parents[2]
    chat = None
    for path in (app / "src/main/java").rglob("ChatScreen.kt"):
        chat = path
        break
    if chat is None:
        plain.missing.append("ChatScreen.kt (the composer)")
        return
    t = chat.read_text(encoding="utf-8")
    out, n1 = _re.subn(
        r"\n                                // nanoMuse: the \"/\" button has no seat in the pill,.*?\n                                \}\n",
        "\n", t, count=1, flags=_re.S,
    )
    out, n2 = _re.subn(
        r"\n                        // Left: \"/\" slash command button \(iOS: italic /, bold\)\n                        InputCircleButton\(onClick = \{.*?\n                        \}\n",
        "\n", out, count=1, flags=_re.S,
    )
    if n1 + n2 < 2:
        plain.missing.append("ChatScreen.kt: the composer buttons moved")
        return
    plain.write(chat, out)


def no_privacy_links(plain) -> None:
    """Their privacy policy link and their data-sharing row leave the data screen.

    The link opened their policy on their site, and the row above it asked him to send samples
    of his own use back to them. He wants neither: the screen keeps the delete control and
    nothing that points at them.
    """
    import re as _re
    app = plain.JAVA.parents[2]
    f = None
    for path in (app / "src/main/java").rglob("DataControlsScreen.kt"):
        f = path
        break
    if f is None:
        plain.missing.append("DataControlsScreen.kt (the privacy link)")
        return
    t = f.read_text(encoding="utf-8")
    out, n1 = _re.subn(
        r"\n            val privacy = a\?\.privacyUrl.*?\n            \)\n",
        "\n", t, count=1, flags=_re.S,
    )
    out, n2 = _re.subn(
        r"\n            val on = signedIn && a\?\.contribute == true\n            MuseCard \{\n                MuseRow\(\n                    title = stringResource\(R\.string\.nm_data_improve\),.*?\n            \}\n",
        "\n", out, count=1, flags=_re.S,
    )
    if n1 + n2 < 2:
        plain.missing.append("DataControlsScreen.kt: the privacy rows moved")
        return
    # the cut above took the record line with the privacy row; the delete card still counts it
    out = out.replace(
        "            val held = maxOf(a?.samples ?: 0, record?.turns ?: 0)",
        "            val record = a?.record?.takeIf { signedIn && it.on }\n"
        "            val held = maxOf(a?.samples ?: 0, record?.turns ?: 0)",
        1,
    )
    plain.write(f, out)


def signin_says_the_host(plain) -> None:
    """Before he types a password, the screen reader says which host he is signing in to.

    The host was only a small line of text under the field, easy to miss with a screen reader.
    Now the title itself carries it: the node he lands on first says «دخل للحساب ديالك» and the
    address of the server he is handing his credentials to.
    """
    app = plain.JAVA.parents[2]
    f = None
    for path in (app / "src/main/java").rglob("CloudSignInScreen.kt"):
        f = path
        break
    if f is None:
        plain.missing.append("CloudSignInScreen.kt (the sign-in host)")
        return
    t = f.read_text(encoding="utf-8")
    old = '''            Text(
                text = stringResource(R.string.nm_cloud_signin_title),
                fontSize = 22.sp,
                lineHeight = 28.sp,
                fontWeight = FontWeight.SemiBold,
                color = onSurface,
                textAlign = TextAlign.Center,
            )'''
    new = '''            // SUFYAN: he hears the host before he types a password.
            val nmHost = RelayAddress.display(SufyanCloud.baseUrl(context))
            val nmTitle = stringResource(R.string.nm_cloud_signin_title)
            val nmTitleSpoken = nmTitle + ". " + context.getString(R.string.nm_cloud_server_now, nmHost)
            Text(
                text = nmTitle,
                fontSize = 22.sp,
                lineHeight = 28.sp,
                fontWeight = FontWeight.SemiBold,
                color = onSurface,
                textAlign = TextAlign.Center,
                modifier = Modifier.semantics { contentDescription = nmTitleSpoken },
            )'''
    if old not in t:
        plain.missing.append("CloudSignInScreen.kt: the sign-in title moved")
        return
    t = t.replace(old, new, 1)
    # the server line itself becomes one readable node too
    old2 = '''            Text(
                text = stringResource(R.string.nm_cloud_server_now, RelayAddress.display(inUse)),
                fontSize = 12.sp,
                color = muted,
                modifier = Modifier.weight(1f).padding(start = 4.dp),
            )'''
    new2 = '''            Text(
                text = stringResource(R.string.nm_cloud_server_now, RelayAddress.display(inUse)),
                fontSize = 12.sp,
                color = muted,
                modifier = Modifier.weight(1f).padding(start = 4.dp)
                    .semantics { contentDescription = context.getString(R.string.nm_cloud_server_now, RelayAddress.display(inUse)) },
            )'''
    if old2 in t:
        t = t.replace(old2, new2, 1)
    if "import androidx.compose.ui.semantics.contentDescription" not in t:
        t = t.replace("import androidx.compose.ui.semantics.semantics",
                      "import androidx.compose.ui.semantics.contentDescription\nimport androidx.compose.ui.semantics.semantics", 1)
    if "import androidx.compose.ui.semantics.semantics" not in t:
        t = t.replace("import androidx.compose.ui.unit.dp",
                      "import androidx.compose.ui.semantics.contentDescription\nimport androidx.compose.ui.semantics.semantics\nimport androidx.compose.ui.unit.dp", 1)
    plain.write(f, t)


def arabic_labels(plain) -> None:
    """The approval gate learns his language.

    The three label lists that stop a tap were Chinese and English only. On an Arabic phone the
    button that sends, deletes or pays says «إرسال», «حذف», «ادفع» — and none of those matched,
    so the gate would have let them through. The Arabic and Darija words are added to all three.
    """
    import re as _re
    app = plain.JAVA.parents[2]
    f = None
    for path in (app / "src/main/java").rglob("TapWords.kt"):
        f = path
        break
    if f is None:
        plain.missing.append("TapWords.kt (the Arabic labels)")
        return
    t = f.read_text(encoding="utf-8")
    if "ادفع" in t:
        return
    money = "ادفع|أدفع|الدفع|دفع|خلّص|خلاص|شراء|اشتر|اشترك|اشتراك|سلة|اطلب|تأكيد الطلب|تحويل|حوالة|تبرع|حجز|احجز|تجديد|رصيد|فاتورة|"
    destructive = "حذف|احذف|مسح|امسح|إزالة|ازالة|حيّد|تحيد|إلغاء|الغاء|ألغ|تفريغ|استرجاع|تسجيل الخروج|"
    outbound = "إرسال|ارسال|أرسل|ابعث|صيفط|نشر|انشر|تعليق|مشاركة|شارك|تقديم|رد على|"
    for name, words in (("moneyTap", money), ("destructiveTap", destructive), ("outboundTap", outbound)):
        pattern = r'(val ' + name + r' = Regex\(\s*")'
        t, n = _re.subn(pattern, lambda m: m.group(1) + words, t, count=1)
        if n == 0:
            plain.missing.append("TapWords.kt: " + name + " moved")
            return
    plain.write(f, t)


# ------------------------------------------- the last words, after every other pass
# A handful of strings in the plain resource file still talk about providers and keys, on
# screens that survive: the backup page, the usage page, the model pages, the empty session
# list, the model test. His app has neither, so they are rewritten here, last of all.
FINAL_WORDS = {
    "settings_token_usage_subtitle": "تتبّع الاستخدام ديال الحساب",
    "usage_attr_removed": "ما بقاش",
    "model_picker_configure_hint": "النماذج كيجيو من الحساب؛ حل «النماذج» وختار.",
    "agent_loop_models_add_a_provider_and_refresh_its_model_list_first": "ما كاين حتى نموذج ف الحساب. حدّث النماذج من الإعدادات ← النماذج.",
    "scheduled_task_run_now_failed_body": "المهمة المجدولة ما قدرتش تخدم. شوف واش الحساب داخل وواش عندو رصيد.",
    "sessionlist_welcome_step1_title": "دخل للحساب",
    "sessionlist_welcome_step1_subtitle": "سجل الدخول باش تستعمل AI Agent Power",
    "quicktest_image_unsupported": "هاد النموذج ما كيدعمش توليد الصور.",
    "quicktest_voice_unsupported": "هاد النموذج ما كيدعمش الصوت.",
    "backup_category_providers": "الإعدادات",
    "backup_encrypt_footer_on": "هاد كلمة السر كتشفّر النسخة كاملة، بما فيها المحادثات والملفات.",
    "backup_encrypt_footer_off_creds": "هاد النسخة فيها المحادثات والملفات وقيم متغيرات البيئة، وماشي مشفّرة — أي واحد عندو الملف يقدر يقراهم.",
    "backup_count_providers": "%2$s",
    "backup_count_providers_rules": "%2$d قاعدة تفكير · %3$s",
    "backup_creds_restored": "الإعدادات ترجعت.",
    "backup_creds_kept": "الإعدادات اللي فهاد الجهاز بقاو كيفما هوما.",
    "backup_creds_none": "هاد النسخة تصاوبت.",
    "model_entry_provider": "السيرفر",
    "modeldetail_provider_default": "افتراضي السيرفر",
    "modeldetail_identity_footer_builtin": "نموذج مدمج. الاسم المعروض كيبدّل الافتراضي ديال السيرفر.",
    "modeldetail_capabilities_footer": "نافذة السياق وأقصى رموز للإخراج (بالرموز). خليهم خاويين باش تستعمل الافتراضي ديال السيرفر.",
    "modeldetail_max_tokens_exceeds_warning": "كيفوت الحد اللي كيعلنو السيرفر (%1$d). القيمة كتتسجل ولكن يمكن تسبب أخطاء.",
    "model_entry_restores_the_provider_reported_display_name_and_token_limits": "كيرجّع الاسم وحدود الرموز اللي كيعلنهم السيرفر، وكيورّي النموذج من جديد.",
    "nm_useit_body_signed_out": "ختار شنو تدير.",
}


def final_words(plain) -> None:
    import re as _re
    for f in list((plain.RES / "values").glob("strings.xml")) + list((plain.RES / "values").glob("nm_strings.xml")):
        s = f.read_text(encoding="utf-8")
        for key, text in FINAL_WORDS.items():
            s = _re.sub(r'<string name="%s"[^>]*>.*?</string>' % key,
                        '<string name="%s">%s</string>' % (key, text), s, count=1, flags=_re.S)
        f.write_text(s, encoding="utf-8")


def settings_last_lines(plain) -> None:
    """The one Settings row whose title is a literal (the sharing switch) gets its line too."""
    f = plain.MAIN / "java" / "com" / "sufyanxpower" / "app" / "ui" / "settings" / "SettingsScreen.kt"
    if not f.exists():
        plain.missing.append("SettingsScreen.kt (the sharing row)")
        return
    s = f.read_text(encoding="utf-8")
    old = '                        title = "المشاركة ف تحسين الخدمة",\n'
    if old in s and 'subtitle = "واش كتشارك ولا لا"' not in s:
        s = s.replace(old, old + '                        subtitle = "واش كتشارك ولا لا",\n', 1)
        f.write_text(s, encoding="utf-8")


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
    pin_remotes(plain)                      # no update check, no remote policy, no remote catalogue
    soul(plain)                             # the assistant itself is his product
    no_trace(plain)                         # no link, no address, no sentence of theirs
    rename_their_files(plain)               # and no file name either
    no_voices(plain)                        # no voice feature at all
    simplify(plain)                         # talk, copy, attach, Settings
    legal_line(plain)                       # the row and the line go
    drop_licence_screen(plain)              # and the screen itself
    output_guard(plain)                     # and the answer cannot name it either
    hands_page(plain)                       # the one screen he must leave the app for
    hands_auto(plain)                       # and the switch flips itself on
    restricted_note(plain)                  # and where Android hides the switch
    hands_persist(plain)                    # and the hands stay on, said to the model
    hands_no_ask(plain)                     # and Enter in a search box is just a search
    chat_header(plain)                      # and the row on the chat reads «قائمة والخيارات»
    composer_only_attach(plain)             # and beside the composer: field, attach, send
    no_privacy_links(plain)                 # and their privacy link and data-sharing row go
    signin_says_the_host(plain)             # and the sign-in screen says the host out loud
    arabic_labels(plain)                    # and the approval gate reads his language
    no_shizuku(plain)                       # and Shizuku leaves the app
    no_their_channels(plain)                # and their feedback channels leave too
    licences_in_apk(plain)                  # and the licence and notice files travel inside
    no_their_ads(plain)                     # and their announcements and star nudge leave
    no_upstream_handles(plain)              # and the deep links, the debug client and the token
    one_scheme(plain)                       # and one scheme the app writes and reads
    rename_packages(plain)                  # and the package paths stop naming them
    sandbox_prompt(plain)                   # and the prompt in the sandbox shell
    their_server_contract(plain)            # his call: the sign-in is the original connection
    arabic_leftovers(plain)                 # and the buttons and spoken labels still in English
    visible_name(plain)                     # and the name on the icon is AI Agent Power
    models_carry_his_name(plain)            # and the model names are the real ones
    computer_icon(plain)                    # and the mark is a desktop computer
    android_only(plain)                     # and nothing in it offers to pair a computer
    copy_is_the_only_action(plain)          # and under an answer there is Copy alone
    composer_three(plain)                   # and the composer holds attach, field, send
    no_devices_no_invite(plain)             # and no devices, invite, usage or telemetry screen
    final_words(plain)                      # and the last words about providers and keys
    settings_last_lines(plain)             # and the sharing row's line

    print("== Sufyan X Power AI · their server, the original app with his branding")
    if plain.missing:
        print("== anchors that moved (fix before building):", file=sys.stderr)
        for m in plain.missing:
            print("  " + m, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
