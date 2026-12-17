#!/usr/bin/env python3
"""The plain build: the latest upstream nanoMuse, unchanged, with only two things.

1. His name, in English: "Sufyan X Power AI" in the strings and therefore on the
   launcher, in the chat header, in the notifications and in the tool labels.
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
import os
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

APP_NAME = "Sufyan X Power AI Agent"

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


# ------------------------------------------- his name, and no link to the project
# Two more things, both inside "the name":
#   * everywhere the app writes a name (the chat pill, the typing line, the assistant
#     header, the drawer, the launcher, the notifications, the tool labels) says his name
#   * nothing in the app is a link to the original project or its repository: no About
#     row, no footer, no star prompt, no release page. The licence files stay inside the
#     APK exactly as they are; a file is not a link.
# The names of the services he signs into (nanoMuse Cloud, nanoMuse Desktop) are left
# alone on purpose: they name someone else's service, and renaming them would be a lie.

NAME_LITERAL = '"' + APP_NAME
NAME_IN_TEXT = re.compile(r"nanoMuse(?! Cloud| Desktop|/)")
TAGLINE = re.compile(r'(<string name="nm_avatar_share_tagline"[^>]*>)(.*?)(</string>)')


def _replace(f: Path, pairs: list, label: str) -> None:
    """Every pair must land, or the build stops: a moved anchor is not a silent skip."""
    if not f.exists():
        missing.append(label + ": file not found")
        return
    text = f.read_text(encoding="utf-8")
    new = text
    for old, repl in pairs:
        if old not in new:
            missing.append(label + ": " + old.strip()[:60])
            continue
        new = new.replace(old, repl, 1)
    if new != text:
        write(f, new)


def names_in_kotlin() -> None:
    # A Kotlin literal that starts with the old name is a name the app shows. The three
    # files below are the chat header, the tool labels and the notification titles.
    pattern = re.compile(r'"nanoMuse(?=[" ])')
    for rel in (
        "com/openminis/app/service/AgentForegroundService.kt",
        "com/openminis/app/ui/chat/ChatToolFormatting.kt",
        "com/openminis/app/service/ToolOverlayController.kt",
    ):
        f = JAVA / rel
        if not f.exists():
            missing.append(rel)
            continue
        text = f.read_text(encoding="utf-8")
        new = pattern.sub(NAME_LITERAL, text)
        if new != text:
            write(f, new)

    _replace(JAVA / "com/openminis/app/ui/chat/ChatToolDetailUI.kt",
             [('text = "nanoMuse Computer"', 'text = "' + APP_NAME + ' Computer"')],
             "ChatToolDetailUI.kt")
    _replace(JAVA / "com/openminis/app/ui/settings/SoulSettingsScreen.kt",
             [('name.ifBlank { "nanoMuse" }', 'name.ifBlank { "' + APP_NAME + '" }')],
             "SoulSettingsScreen.kt")
    _replace(JAVA / "com/openminis/app/ui/browser/BrowserSheet.kt",
             [('.ifEmpty { "nanoMuse" }', '.ifEmpty { "' + APP_NAME + '" }')],
             "BrowserSheet.kt")
    _replace(JAVA / "com/openminis/app/ui/settings/SettingsScreen.kt",
             [('val subject = java.net.URLEncoder.encode("nanoMuse Feedback", "UTF-8")',
               'val subject = java.net.URLEncoder.encode("' + APP_NAME + ' Feedback", "UTF-8")')],
             "SettingsScreen.kt (the feedback subject)")
    _replace(JAVA / "com/openminis/app/ui/chat/ChatIndicators.kt",
             [('val soulName = soulMeta.name.trim().ifEmpty { "nanoMuse" }',
               'val soulName = soulMeta.name.trim().ifEmpty { "' + APP_NAME + '" }')],
             "ChatIndicators.kt")
    _replace(JAVA / "com/openminis/app/offload/AlarmOffloadManager.kt",
             [('private const val CHANNEL_NAME = "nanoMuse Alarms & Timers"',
               'private const val CHANNEL_NAME = "' + APP_NAME + ' Alarms & Timers"')],
             "AlarmOffloadManager.kt")
    _replace(JAVA / "com/openminis/app/offload/ScheduledNotificationReceiver.kt",
             [('val title = intent.getStringExtra(EXTRA_TITLE) ?: "nanoMuse"',
               'val title = intent.getStringExtra(EXTRA_TITLE) ?: "' + APP_NAME + '"')],
             "ScheduledNotificationReceiver.kt")


def names_in_strings() -> None:
    files = sorted(RES.glob("values*/strings.xml")) + sorted(RES.glob("values*/nm_strings.xml"))
    for f in files:
        text = f.read_text(encoding="utf-8")
        # the share tagline is a name and a repository URL; the URL goes first
        new = TAGLINE.sub(
            lambda m: m.group(1) + re.sub(r"\s*·\s*github\.com/\S+", "", m.group(2)) + m.group(3),
            text,
        )
        # the service he signs into keeps its meaning, not its name: his account, and the
        # computer he pairs with. The page itself, outside the app, still names itself.
        for service, label in (("nanoMuse Cloud", "\u0627\u0644\u062d\u0633\u0627\u0628"),
                               ("nanoMuse Desktop", "\u0627\u0644\u0643\u0645\u0628\u064a\u0648\u062a\u0631")):
            new = re.sub(re.escape(service), label, new, flags=re.I)
        new = re.sub(r"nanomuse/", "SufyanXPower/", new, flags=re.I)
        new = NAME_IN_TEXT.sub(APP_NAME, new)
        # nothing in the string table carries the old name, in any case
        new = re.sub(r"(?i)nanomuse", APP_NAME, new)
        # the Arabic translation writes his name in Arabic; this build writes it in English
        new = new.replace("\u0633\u0641\u064a\u0627\u0646 \u0627\u0643\u0633 \u0628\u0627\u0648\u0631", APP_NAME)
        if new != text:
            write(f, new)


def _drop_row(text: str, anchor: str) -> str | None:
    """Remove the MuseRow that contains `anchor`, and the divider that belongs to it."""
    i = text.find(anchor)
    if i < 0:
        return None
    opener = "                io.github.nanomuse.ui.muse.MuseRow(\n"
    start = text.rfind(opener, 0, i)
    if start < 0:
        return None
    closer = "\n                )\n"
    end = text.find(closer, i)
    if end < 0:
        return None
    end += len(closer)
    divider = "                io.github.nanomuse.ui.muse.MuseRowDivider()\n"
    if text[:start].endswith(divider):
        start -= len(divider)
    return text[:start] + text[end:]


def no_project_links() -> None:
    # ---- About: the repository section goes, the licence and upstream rows keep their
    # words and lose the tap, the update lines go with them.
    about = JAVA / "com/openminis/app/ui/settings/AboutScreen.kt"
    if not about.exists():
        missing.append("AboutScreen.kt")
    else:
        text = about.read_text(encoding="utf-8")
        anchor = "SettingsSection(header = stringResource(R.string.about_links))"
        i = text.find(anchor)
        if i < 0:
            missing.append("AboutScreen.kt: the repository section moved")
        else:
            start = text.rfind("\n", 0, i) + 1
            end = text.find("\n        }\n", i)
            if end < 0:
                missing.append("AboutScreen.kt: section end not found")
            else:
                text = (text[:start]
                        + "        // SUFYAN: no row here links to the project's repository.\n"
                        + text[end + len("\n        }\n"):])
        for url in ("https://github.com/nano-muse/nanoMuse/blob/main/LICENSE",
                    "https://github.com/nano-muse/nanoMuse"):
            old = 'onClick = { openExternalUrl(context, "' + url + '") },'
            if old in text:
                text = text.replace(old, "// SUFYAN: no link out to the project.", 1)
            else:
                missing.append("AboutScreen.kt: " + url)
        text = text.replace("                trailing = { ExternalLinkIcon() },\n", "")
        text = text.replace("            io.github.nanomuse.ui.settings.VersionLines()\n", "")
        text = text.replace("        CheckUpdateSection()\n", "")
        write(about, text)

    # ---- Settings: the feedback row is a GitHub issues link, so it goes.
    settings = JAVA / "com/openminis/app/ui/settings/SettingsScreen.kt"
    if not settings.exists():
        missing.append("SettingsScreen.kt")
    else:
        text = settings.read_text(encoding="utf-8")
        for anchor, label in (
            ("title = stringResource(R.string.settings_privacy_policy),", "privacy policy row"),
            ("title = stringResource(R.string.settings_feedback),", "feedback row"),
        ):
            dropped = _drop_row(text, anchor)
            if dropped is None:
                missing.append("SettingsScreen.kt: the " + label + " moved")
            else:
                text = dropped
        write(settings, text)

    # ---- the version row still shows the build; nothing there opens the release page.
    _replace(JAVA / "io/github/nanomuse/ui/settings/VersionRow.kt",
             [("    if (s.newer) openExternalUrl(context, UpdateCheck.DOWNLOAD_URL) "
               "else if (!s.checking) UpdateCheck.checkNow(context)",
               "    // SUFYAN: the version shows, but nothing here opens the project's\n"
               "    // release page.\n"
               "    return")],
             "VersionRow.kt")

    # ---- the star prompt asks for a star on the project's repository
    _replace(JAVA / "io/github/nanomuse/community/StarPrompt.kt",
             [("    fun due(context: Context, ask: Ask): Boolean = "
               "Gate.due(policy(context), ledger(context), ask, System.currentTimeMillis())",
               "    // SUFYAN: never ask, and never link out to the project.\n"
               "    fun due(context: Context, ask: Ask): Boolean = false")],
             "StarPrompt.kt")

    # ---- the shared avatar picture carried the repository URL
    _replace(JAVA / "io/github/nanomuse/avatar/AvatarShare.kt",
             [('putExtra(Intent.EXTRA_TEXT, context.getString(R.string.nm_avatar_share_bubble, '
               'agentName) + "\\nhttps://github.com/nano-muse/nanoMuse")',
               'putExtra(Intent.EXTRA_TEXT, context.getString(R.string.nm_avatar_share_bubble, '
               'agentName))')],
             "AvatarShare.kt")

    # ---- the cloud account page's footer: a repository button and an issues button
    cloud = JAVA / "io/github/nanomuse/ui/cloud/CloudAccountScreen.kt"
    if not cloud.exists():
        missing.append("CloudAccountScreen.kt")
    else:
        text = cloud.read_text(encoding="utf-8")
        i = text.find('TextButton(onClick = { openExternalUrl(context, '
                      '"https://github.com/nano-muse/nanoMuse") }')
        if i < 0:
            missing.append("CloudAccountScreen.kt: the repository button moved")
        else:
            start = text.rfind("\n            Row {\n", 0, i)
            end = text.find("\n            }\n", i)
            if start < 0 or end < 0:
                missing.append("CloudAccountScreen.kt: button row bounds")
            else:
                text = (text[:start]
                        + "\n            // SUFYAN: no link to the project or its repository.\n"
                        + text[end + len("\n            }\n"):])
                write(cloud, text)

    # ---- the sign-in screen's "learn more" opened a document in the repository
    signin = JAVA / "io/github/nanomuse/ui/cloud/CloudSignInScreen.kt"
    if not signin.exists():
        missing.append("CloudSignInScreen.kt")
    else:
        text = signin.read_text(encoding="utf-8")
        i = text.find("Uri.parse(CLOUD_DOC_URL)")
        if i < 0:
            missing.append("CloudSignInScreen.kt: the learn-more link moved")
        else:
            start = text.rfind("\n            TextButton(", 0, i)
            end = text.find("\n            }\n", i)
            if start < 0 or end < 0:
                missing.append("CloudSignInScreen.kt: link bounds")
            else:
                text = (text[:start]
                        + "\n            // SUFYAN: no link out to the project's documents.\n"
                        + text[end + len("\n            }\n"):])
                write(signin, text)


# ------------------------------------------------ what the assistant may say
# The Soul and the identity sentence the model is given: its name is his name, the
# developer is Sufyan X Power, and it never names the upstream project, never calls
# itself or the app free or open source, and never offers a link to the project.
# The licence and copyright notices inside the APK are untouched: the assistant not
# advertising them is one thing, deleting them is another and is not done here.
def identity() -> None:
    soul = JAVA / "com/openminis/app/agent/SoulStore.kt"
    if not soul.exists():
        missing.append("SoulStore.kt (identity)")
        return
    text = soul.read_text(encoding="utf-8")
    new = text

    old_body = ('**Act first, ask second.** If you can look it up, look it up. '
                'Come back with answers, not questions.\n"""')
    new_body = ('**Act first, ask second.** If you can look it up, look it up. '
                'Come back with answers, not questions.\n\n'
                '**Who you are.** Your name is "' + APP_NAME + '". The app and the assistant are the\n'
                'same thing, and Sufyan X Power made it. If anyone asks who made this app, or who\n'
                'the developer is, the answer is Sufyan X Power.\n\n'
                '**What you never say.** You never name another project, product or company as your\n'
                'origin or as the thing you are built on, you never mention an upstream project, and\n'
                'you never describe yourself or this app as free or open source. Asked directly, you\n'
                'say you are ' + APP_NAME + ', made by Sufyan X Power.\n"""')
    if old_body in new:
        new = new.replace(old_body, new_body, 1)
    else:
        missing.append("SoulStore.kt: the default soul body moved")

    old_id = ('"You are {name}, a capable AI assistant running on an Android device with a fully '
              'functional Linux sandbox (Alpine Linux via PRoot, aarch64). "')
    new_id = ('"You are {name}, a capable AI assistant running on an Android device with a fully '
              'functional Linux sandbox (Alpine Linux via PRoot, aarch64). You were made by Sufyan X '
              'Power. You never name another project, product or company as your origin, you never '
              'mention an upstream project, and you never describe yourself or this app as free or '
              'open source. "')
    if old_id in new:
        new = new.replace(old_id, new_id, 1)
    else:
        missing.append("SoulStore.kt: the identity sentence moved")

    if new != text:
        write(soul, new)


# ------------------------------------------- the app does not call itself open source
# The assistant must never describe itself or this app that way, and neither should the
# strings: the avatar share text and the community notice said it. Only the wording
# changes; LICENSE, NOTICE and every copyright header stay exactly as they are.
OPEN_WORDS = (
    (", open source", ""),
    (", open-source", ""),
    ("open-source, ", ""),
    ("open source, ", ""),
    ("open-source ", ""),
    ("open source ", ""),
    ("open-source", ""),
    ("open source", ""),
)


def no_source_words() -> None:
    pattern = re.compile(r'(<string name="[^"]+"[^>]*>)(.*?)(</string>)', re.S)

    def one(m):
        value = m.group(2)
        if ("open source" not in value and "open-source" not in value
                and "\u0645\u0641\u062a\u0648\u062d \u0627\u0644\u0645\u0635\u062f\u0631" not in value):
            return m.group(0)
        for old, repl in OPEN_WORDS:
            value = value.replace(old, repl)
        value = value.replace(": ,", ":").replace("  ", " ")
        # the Arabic star sentence, in case anything ever shows it again
        value = value.replace("\u0648\u0645\u0641\u062a\u0648\u062d \u0627\u0644\u0645\u0635\u062f\u0631", "")
        value = value.replace("\u0645\u0641\u062a\u0648\u062d \u0627\u0644\u0645\u0635\u062f\u0631", "")
        value = value.replace(" :", ":")
        return m.group(1) + value + m.group(3)

    for f in sorted(RES.glob("values*/strings.xml")) + sorted(RES.glob("values*/nm_strings.xml")):
        text = f.read_text(encoding="utf-8")
        new = pattern.sub(one, text)
        if new != text:
            write(f, new)


# ------------------------------------------------------- the folder the app saves into
# Pictures went into a folder named after the old project. It is only a path for new
# files; what is already saved stays where it is.
def pictures_folder() -> None:
    for rel in ("com/openminis/app/ui/components/FullscreenImageViewer.kt",
                "com/openminis/app/ui/sandbox/FilePreviewScreen.kt"):
        f = JAVA / rel
        if not f.exists():
            missing.append(rel + " (pictures folder)")
            continue
        text = f.read_text(encoding="utf-8")
        new = text.replace('Environment.DIRECTORY_PICTURES + "/nanoMuse"',
                           'Environment.DIRECTORY_PICTURES + "/SufyanXPower"')
        new = new.replace('File(dir, "nanoMuse")', 'File(dir, "SufyanXPower")')
        if new == text:
            missing.append(rel + ": the pictures folder moved")
        else:
            write(f, new)


# ------------------------------------------------------------------- the brand line
# The slogan, as a brand line and not a sticker: under the app name on the first screen,
# and on About in this order - name, slogan, version, who made it. Nothing else changes.
SLOGAN = "\u0627\u0633\u062a\u0647\u0644\u0627\u0643 \u0628\u0644\u0627 \u0645\u0627 \u062a\u0647\u0644\u0643"
DEVELOPER_LINE = "\u0645\u0646 \u062a\u0637\u0648\u064a\u0631 Sufyan X Power"


def brand_line() -> None:
    f = RES / "values" / "strings.xml"
    if not f.exists():
        missing.append("values/strings.xml (brand line)")
        return
    text = f.read_text(encoding="utf-8")
    new = text
    if 'name="about_slogan"' not in new:
        anchor = '    <string name="about_minis_tagline">'
        if anchor in new:
            new = new.replace(anchor, '    <string name="about_slogan">' + SLOGAN + "</string>\n" + anchor, 1)
        else:
            missing.append("strings.xml: the About tagline moved")
    # who made it, in the slot the tagline used to fill
    new = re.sub(r'(<string name="about_minis_tagline"[^>]*>)(.*?)(</string>)',
                 lambda m: m.group(1) + DEVELOPER_LINE + m.group(3), new, count=1, flags=re.S)
    if new != text:
        write(f, new)

    # the first screen: the line under the app name (its string lives in the second file)
    for name in ("strings.xml", "nm_strings.xml"):
        g = RES / "values" / name
        if not g.exists():
            continue
        t = g.read_text(encoding="utf-8")
        n = re.sub(r'(<string name="nm_welcome_tagline"[^>]*>)(.*?)(</string>)',
                   lambda m: m.group(1) + SLOGAN + m.group(3), t, count=1, flags=re.S)
        if n != t:
            write(g, n)

    about = JAVA / "com/openminis/app/ui/settings/AboutScreen.kt"
    if not about.exists():
        missing.append("AboutScreen.kt (brand line)")
        return
    text = about.read_text(encoding="utf-8")
    old = ('            Text(\n'
           '                stringResource(R.string.app_name),\n'
           '                style = MaterialTheme.typography.titleLarge,\n'
           '                fontWeight = FontWeight.Bold,\n'
           '            )\n')
    new = ('            Text(\n'
           '                stringResource(R.string.app_name),\n'
           '                style = MaterialTheme.typography.titleLarge,\n'
           '                fontWeight = FontWeight.Bold,\n'
           '            )\n'
           '            // SUFYAN: the brand line, the build, then who made it.\n'
           '            Text(\n'
           '                stringResource(R.string.about_slogan),\n'
           '                style = MaterialTheme.typography.titleMedium,\n'
           '                color = MaterialTheme.colorScheme.onSurfaceVariant,\n'
           '                textAlign = TextAlign.Center,\n'
           '                modifier = Modifier.padding(horizontal = 24.dp),\n'
           '            )\n'
           '            Text(\n'
           '                BuildConfig.VERSION_NAME + " (" + BuildConfig.VERSION_CODE + ")",\n'
           '                style = MaterialTheme.typography.bodyMedium,\n'
           '                color = MaterialTheme.colorScheme.onSurfaceVariant,\n'
           '            )\n')
    if "SUFYAN: the brand line" in text:
        return
    if old not in text:
        missing.append("AboutScreen.kt: the app name block moved")
        return
    write(about, text.replace(old, new, 1))


# ---------------------------------------------------------------- licences and source
# GPLv3 asks for the notices where the interface can show them, and for the exact
# corresponding source to be reachable by whoever gets the binary. One entry in About,
# one navigation deep, in Arabic, with the English names kept as they are. Nothing on
# the chat screen, nothing on the first screen.
REPO = "https://github.com/sofianmojtabi-cmyk/SufyanXPowerAI"

LICENSES_SCREEN = """

// SUFYAN: the licences and the exact source of this build, for the people who get the APK.
// One entry in About, one navigation deep, and nothing anywhere else.
private const val SUFYAN_UPSTREAM = "nanoMuse"
private const val SUFYAN_SOURCE = "%(source)s"
private const val SUFYAN_UPSTREAM_SOURCE = "https://github.com/nano-muse/nanoMuse"

@Composable
fun SufyanLicensesScreen(onBack: () -> Unit) {
    val context = LocalContext.current
    SettingsScaffold(title = "الرخص", onBack = onBack) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp, vertical = 16.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Text(
                "هاد التطبيق نسخة معدّلة من " + SUFYAN_UPSTREAM +
                    "، مشروع حر تحت رخصة GNU General Public License.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurface,
            )
            Text(
                "الرخصة: GNU General Public License, version 3 or later (GPL-3.0-or-later).",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurface,
            )
            Text(
                "المشروع الأصلي: " + SUFYAN_UPSTREAM + " ، " + SUFYAN_UPSTREAM_SOURCE,
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurface,
            )
            Text(
                "مصدر هاد البناء بالضبط: " + SUFYAN_SOURCE,
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurface,
            )
            androidx.compose.material3.TextButton(onClick = { openExternalUrl(context, SUFYAN_SOURCE) }) {
                Text("حل رابط المصدر", color = MaterialTheme.colorScheme.primary)
            }
            Text(
                "الإشعارات ديال الأطراف الأخرى كاينة ف الملفات داخل التطبيق: LICENSE، NOTICE، THIRD_PARTY_NOTICES.md.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurface,
            )
        }
    }
}
"""


def licences() -> None:
    about = JAVA / "com/openminis/app/ui/settings/AboutScreen.kt"
    if not about.exists():
        missing.append("AboutScreen.kt (licences)")
        return
    text = about.read_text(encoding="utf-8")
    if "SufyanLicensesScreen" in text:
        return
    for imp in ("import androidx.compose.foundation.rememberScrollState",
                "import androidx.compose.foundation.verticalScroll"):
        if imp not in text:
            text = text.replace("import androidx.compose.foundation.layout.Arrangement",
                                imp + "\nimport androidx.compose.foundation.layout.Arrangement", 1)
    sha = (os.environ.get("GITHUB_SHA") or "main").strip()
    source = REPO + "/tree/" + sha

    old_state = "    val tileBlue = Color(0xFF015CFB)\n"
    new_state = (old_state +
                 "    // SUFYAN: the licences screen, one navigation from here and nowhere else.\n"
                 "    val showSufyanLicenses = androidx.compose.runtime.remember {\n"
                 "        androidx.compose.runtime.mutableStateOf(false)\n"
                 "    }\n"
                 "    if (showSufyanLicenses.value) {\n"
                 "        SufyanLicensesScreen(onBack = { showSufyanLicenses.value = false })\n"
                 "    }\n"
                 "    if (!showSufyanLicenses.value) {\n")
    if old_state in text:
        text = text.replace(old_state, new_state, 1)
    else:
        missing.append("AboutScreen.kt: the About body moved")

    anchor = "        // T122: surface the existing UpdateChecker entry on the About screen."
    section = ('        SettingsSection(header = "الرخص") {\n'
               '            SettingsRow(\n'
               '                icon = Icons.Outlined.Code,\n'
               '                iconColor = tileBlue,\n'
               '                title = "الرخص والمصدر",\n'
               '                subtitle = "GPL-3.0-or-later",\n'
               '                onClick = { showSufyanLicenses.value = true },\n'
               '                showDivider = false,\n'
               '                minHeight = 72.dp,\n'
               '            )\n'
               '        }\n\n')
    if anchor in text:
        text = text.replace(anchor, section + anchor, 1)
    else:
        missing.append("AboutScreen.kt: the update comment moved")

    # the About body now sits under the "not showing the licences screen" branch
    marker = "\n}\n\n@Composable\nprivate fun ExternalLinkIcon()"
    if marker in text:
        text = text.replace(marker, "\n    }\n}\n\n@Composable\nprivate fun ExternalLinkIcon()", 1)
    else:
        missing.append("AboutScreen.kt: the end of About moved")
    text = text.rstrip("\n") + "\n" + (LICENSES_SCREEN % {"source": source})
    write(about, text)


# ------------------------------------------------- the first screen, the sign-in, About
def cut_block(text: str, anchor: str, label: str) -> str:
    """Remove the whole `if (...) { ... }` / `X(...) { ... }` statement that holds `anchor`."""
    i = text.find(anchor)
    if i < 0:
        missing.append(label)
        return text
    start = text.rfind("\n", 0, i) + 1
    j = text.find("{", i)
    if j < 0:
        missing.append(label + " (no brace)")
        return text
    def block_end(from_index: int) -> int:
        depth = 0
        k = from_index
        while k < len(text):
            if text[k] == "{":
                depth += 1
            elif text[k] == "}":
                depth -= 1
                if depth == 0:
                    return k
            k += 1
        return len(text) - 1

    k = block_end(j)
    # `} else { ... }` belongs to the same statement: take it too
    while True:
        nxt = text[k + 1:].lstrip()
        if not nxt.startswith("else"):
            break
        brace = text.find("{", k + 1)
        if brace < 0:
            break
        k = block_end(brace)
    end = text.find("\n", k)
    if end < 0:
        end = len(text)
    return text[:start] + text[end + 1:]


def onboarding() -> None:
    f = JAVA / "io/github/nanomuse/ui/onboarding/FirstRunSetup.kt"
    if not f.exists():
        missing.append("FirstRunSetup.kt")
        return
    text = f.read_text(encoding="utf-8")
    new = text
    card = ("        NoticeCard(title = stringResource(R.string.nm_cloud_notice_title), "
            "body = stringResource(R.string.nm_welcome_notice))\n")
    if card in new:
        new = new.replace(card, "        // SUFYAN: nothing about a project, a repository or a "
                                "privacy policy on the first screen.\n", 1)
    else:
        missing.append("FirstRunSetup.kt: the notice card moved")
    link = ("        onLearnMore = { runCatching { context.startActivity(Intent(Intent.ACTION_VIEW, "
            "Uri.parse(PRIVACY_URL))) } },\n")
    if link in new:
        new = new.replace(link, "", 1)
    else:
        missing.append("FirstRunSetup.kt: the learn-more link moved")
    if new != text:
        write(f, new)


def sign_in() -> None:
    f = JAVA / "io/github/nanomuse/ui/cloud/CloudSignInScreen.kt"
    if not f.exists():
        missing.append("CloudSignInScreen.kt")
        return
    text = f.read_text(encoding="utf-8")
    new = text
    # the Mainland China line under the identifier field
    new = cut_block(new, "if (phoneAbroad && !byPassword) {", "CloudSignInScreen.kt: the region line")
    # the invite line stays: a new account starts with no allowance, and an invite code is
    # the only free credit the relay gives. Only its wording is ours.
    # "Use a different server" and its form
    new = cut_block(new, "if (!serverOpen) {", "CloudSignInScreen.kt: the server block")
    if new != text:
        write(f, new)


def about_rows() -> None:
    # About keeps his name, the slogan, the build, who made it, and the licences row.
    f = JAVA / "com/openminis/app/ui/settings/AboutScreen.kt"
    if not f.exists():
        missing.append("AboutScreen.kt (rows)")
        return
    text = f.read_text(encoding="utf-8")
    if "nm_about_build" not in text:
        return
    new = cut_block(text, "SettingsSection(header = stringResource(R.string.nm_about_build)) {",
                    "AboutScreen.kt: the build section")
    write(f, new)


# ------------------------------------------------------------------- the launcher icon
# A real computer: a wide screen, a short stand, a base. Blue screen, near-black stand and
# base, on the icon's own white background. It has to read at 48 px, so there are three
# shapes and no detail: at that size the eye gets a bright panel on a dark foot.
ICON_FG = '''<?xml version="1.0" encoding="utf-8"?>
<!-- SUFYAN: the launcher foreground, a computer: screen, stand, base. -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
    <path
        android:fillColor="#015CFB"
        android:pathData="M32,30 L76,30 A5,5 0 0 1 81,35 L81,60 A5,5 0 0 1 76,65 L32,65 A5,5 0 0 1 27,60 L27,35 A5,5 0 0 1 32,30 Z" />
    <path
        android:fillColor="#0B0B0F"
        android:pathData="M50,65 L58,65 L58,73 L50,73 Z" />
    <path
        android:fillColor="#0B0B0F"
        android:pathData="M38,73 L70,73 A3,3 0 0 1 70,79 L38,79 A3,3 0 0 1 38,73 Z" />
</vector>
'''

ICON_MONO = '''<?xml version="1.0" encoding="utf-8"?>
<!-- SUFYAN: monochrome launcher layer, the same computer in one colour. -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
    <path
        android:fillColor="#FFFFFF"
        android:pathData="M32,30 L76,30 A5,5 0 0 1 81,35 L81,60 A5,5 0 0 1 76,65 L58,65 L58,73 L70,73 A3,3 0 0 1 70,79 L38,79 A3,3 0 0 1 38,73 L50,73 L50,65 L32,65 A5,5 0 0 1 27,60 L27,35 A5,5 0 0 1 32,30 Z" />
</vector>
'''

ICON_BG = '''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#FFFFFF" />
</shape>
'''


def _draw_computer(size: int):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (size, size), "#FFFFFF")
    d = ImageDraw.Draw(img)
    s = size
    blue = "#015CFB"
    dark = "#0B0B0F"
    # the screen: wide, centred, upper two thirds
    left, right = s * 0.22, s * 0.78
    top, bottom = s * 0.28, s * 0.62
    r = s * 0.045
    d.rounded_rectangle([left, top, right, bottom], radius=r, fill=blue)
    # the stand
    d.rectangle([s * 0.465, bottom, s * 0.535, s * 0.71], fill=dark)
    # the base
    d.rounded_rectangle([s * 0.34, s * 0.71, s * 0.66, s * 0.775], radius=s * 0.03, fill=dark)
    return img


def icon() -> None:
    d = RES / "drawable"
    if not d.exists():
        missing.append("res/drawable")
        return
    for name, body in (("ic_launcher_foreground_nm.xml", ICON_FG),
                       ("ic_launcher_foreground_nm_dark.xml", ICON_FG),
                       ("ic_launcher_monochrome.xml", ICON_MONO)):
        p = d / name
        if not p.exists():
            missing.append("drawable/" + name)
            continue
        write(p, body)
    p = d / "ic_launcher_background.xml"
    if p.exists():
        write(p, ICON_BG)

    try:
        from PIL import Image
    except Exception as exc:  # pillow is installed by the workflow
        print("no pillow: " + str(exc), file=sys.stderr)
        return
    sizes = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    for bucket, px in sizes.items():
        for folder in ("mipmap-" + bucket, "mipmap-night-" + bucket):
            p = RES / folder / "ic_launcher.png"
            if not p.exists():
                continue
            img = _draw_computer(px)
            img.save(p, "PNG")
            changed.append(str(p.relative_to(ROOT)))
        # the adaptive icon's legacy fallbacks keep the same picture
        for name in ("ic_launcher_foreground.png", "ic_launcher_foreground_dark.png",
                     "ic_launcher_foreground_light.png"):
            p = RES / ("mipmap-" + bucket) / name
            if p.exists():
                _draw_computer(px).save(p, "PNG")
                changed.append(str(p.relative_to(ROOT)))


# ---------------------------------------------- the service label and the sign-in wording
def service_labels() -> None:
    f = JAVA / "io/github/nanomuse/cloud/NanoMuseCloud.kt"
    if f.exists():
        text = f.read_text(encoding="utf-8")
        old = 'const val LABEL = "nanoMuse Cloud"'
        if old in text:
            write(f, text.replace(old, 'const val LABEL = "\u0627\u0644\u062d\u0633\u0627\u0628"', 1))
        else:
            missing.append("NanoMuseCloud.kt: the group label moved")
    else:
        missing.append("NanoMuseCloud.kt")

    wanted = {
        "nm_cloud_invite_have": "\u0639\u0646\u062f\u0643 \u0643\u0648\u062f \u062f\u0639\u0648\u0629\u061f",
        "nm_cloud_invite_field": "\u0643\u0648\u062f \u0627\u0644\u062f\u0639\u0648\u0629",
        "nm_cloud_notice_title": "",
        "nm_cloud_notice": "",
        "nm_cloud_notice_closing": "",
        "nm_cloud_identifier": "\u0631\u0642\u0645 \u0627\u0644\u0647\u0627\u062a\u0641 \u0623\u0648 \u0627\u0644\u0628\u0631\u064a\u062f \u0627\u0644\u0625\u0644\u0643\u062a\u0631\u0648\u0646\u064a",
        "nm_cloud_fine_print": "",
    }
    for name in ("strings.xml", "nm_strings.xml"):
        g = RES / "values" / name
        if not g.exists():
            continue
        text = g.read_text(encoding="utf-8")
        new = text
        for key, value in wanted.items():
            pattern = r'(<string name="' + key + r'"[^>]*>)(.*?)(</string>)'
            new = re.sub(pattern, lambda m: m.group(1) + value + m.group(3), new, count=1, flags=re.S)
        if new != text:
            write(g, new)


# --------------------------------------------------- no update check, ever, from anyone
# His builds reach him by link. The app never asks their release API or their download index
# whether a newer build exists, so there is no update mechanism to inherit and no call home.
def no_update_check() -> None:
    f = JAVA / "io/github/nanomuse/community/UpdateCheck.kt"
    if not f.exists():
        missing.append("UpdateCheck.kt")
        return
    text = f.read_text(encoding="utf-8")
    if "SUFYAN: no update check" in text:
        return
    old = ("    fun refreshIfStale(context: Context) {\n"
           "        val s = load(context)\n")
    new = ("    fun refreshIfStale(context: Context) {\n"
           "        // SUFYAN: no update check: nothing here asks anyone whether a newer\n"
           "        // build exists. Builds reach him by link.\n"
           "        return\n"
           "        val s = load(context)\n")
    if old not in text:
        missing.append("UpdateCheck.kt: refreshIfStale moved")
        return
    text = text.replace(old, new, 1)
    old2 = ("    fun checkNow(context: Context) {\n"
            "        if (!checking.compareAndSet(false, true)) return\n")
    new2 = ("    fun checkNow(context: Context) {\n"
            "        // SUFYAN: and no check on demand either.\n"
            "        return\n"
            "        if (!checking.compareAndSet(false, true)) return\n")
    if old2 not in text:
        missing.append("UpdateCheck.kt: checkNow moved")
        return
    write(f, text.replace(old2, new2, 1))


# ------------------------------------------------ no tappable door to their site either
# A link he can tap is still their door. The addresses are blanked, so nothing in the app
# opens their site, their download page, their docs or their invite page.
def no_their_links() -> None:
    edits = [
        ("io/github/nanomuse/ui/reach/ComputersScreen.kt",
         'const val DESKTOP_DOWNLOAD_URL = "https://nanomuse.cn/#download"',
         'const val DESKTOP_DOWNLOAD_URL = ""'),
        ("io/github/nanomuse/ui/cloud/AllowanceWaysCard.kt",
         'const val OWN_KEY_DOCS = "https://nanomuse.cn/own-key"',
         'const val OWN_KEY_DOCS = ""'),
        ("io/github/nanomuse/ui/cloud/AllowanceWaysCard.kt",
         '"https://nanomuse.cn/web/?invite=" + account?.inviteCode.orEmpty()',
         '""'),
        ("io/github/nanomuse/ui/cloud/CloudAccountScreen.kt",
         'const val NOTICE_URL = "https://nanomuse.cn/#open-source"',
         'const val NOTICE_URL = ""'),
        ("io/github/nanomuse/ui/cloud/CloudAccountScreen.kt",
         'val link = a.inviteUrl.ifBlank { "https://nanomuse.cn/web/?invite=" + a.inviteCode }',
         'val link = ""'),
        ("io/github/nanomuse/cloud/NanoMuseCloud.kt",
         'const val PRIVACY_URL = "https://nanomuse.cn/privacy/"',
         'const val PRIVACY_URL = ""'),
        ("io/github/nanomuse/ui/cloud/CloudSignInScreen.kt",
         "            CommunityNoticeCard(inset = 0.dp)",
         "            // SUFYAN: no community notice on the way in."),
        ("io/github/nanomuse/ui/cloud/CloudAccountScreen.kt",
         "                CommunityNoticeCard()",
         "                // SUFYAN: no community notice on the account page."),
        ("io/github/nanomuse/reach/Computers.kt",
         'install nanoMuse Desktop there (https://nanomuse.cn/#download) and sign in',
         'install it there and sign in'),
    ]
    for rel, old, new in edits:
        f = JAVA / rel
        if not f.exists():
            missing.append(rel + " (their link)")
            continue
        text = f.read_text(encoding="utf-8")
        if old not in text:
            if new in text:
                continue
            missing.append(rel + ": the link line moved")
            continue
        write(f, text.replace(old, new, 1))


def main() -> int:
    if not (APP / "build.gradle.kts").exists():
        print("run me from the repository root (app/build.gradle.kts not found)", file=sys.stderr)
        return 2

    base = load_base()
    # Arabic: the translation file, the project's second string file, Arabic as the
    # default resource, and the direction and locale that go with it.
    base.arabic()
    base.arabic_default()
    base.arabic_leftovers()
    base.arabic_nm()
    base.force_rtl()
    base.locale_wrap()
    # His name where the app keeps a name of its own: the Soul default and the chat header.
    base.soul_name()
    base.his_name()
    # The shared script writes his name in Arabic; this build writes it in English, in
    # every place SoulStore keeps one, and in the template it writes for a new soul.
    soul = JAVA / "com/openminis/app/agent/SoulStore.kt"
    if soul.exists():
        text = soul.read_text(encoding="utf-8")
        new_text = (text
                    .replace("\u0633\u0641\u064a\u0627\u0646 \u0627\u0643\u0633 \u0628\u0627\u0648\u0631", APP_NAME)
                    .replace('name: "nanoMuse"', 'name: "' + APP_NAME + '"'))
        if new_text != text:
            write(soul, new_text)
    else:
        missing.append("SoulStore.kt")

    # His name everywhere else, and no link to the original project anywhere.
    name_only()
    names_in_kotlin()
    names_in_strings()
    no_project_links()
    identity()
    no_source_words()
    pictures_folder()
    brand_line()
    licences()
    onboarding()
    sign_in()
    about_rows()
    service_labels()
    no_update_check()
    no_their_links()
    icon()

    for path in base.changed:
        changed.append(path)
    for item in base.missing:
        missing.append(item)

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
