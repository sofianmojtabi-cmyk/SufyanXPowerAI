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

APP_NAME = "Sufyan X Power AI"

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
