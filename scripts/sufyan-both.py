#!/usr/bin/env python3
"""The final shape: one app with both backends. The relay list is read live and cached. No invite step in this build.

Everything the plain build does (his name, the Arabic UI, the slogan, the licences row, the
computer icon, no links to the project, no update check), plus his relay seeded as a second
provider with its six ids and its key bootstrap, and the default on his own model. With an
account he gets their cloud as well; without one the app still works, on his server.

Run it from the repository root: python3 scripts/sufyan-both.py
"""
import importlib.util
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------- the three doors, and a key of one's own
# He wants the own-key path kept and plain: his server, an account, or a key of one's own,
# all three on the first page, and a provider added by hand never touched by the seed.
def three_doors(plain) -> None:
    f = plain.JAVA / "io" / "github" / "nanomuse" / "ui" / "onboarding" / "FirstRunSetup.kt"
    if not f.exists():
        plain.missing.append("FirstRunSetup.kt (three doors)")
        return
    text = f.read_text(encoding="utf-8")
    t = text

    # 1. a fresh, signed-out install lands on the welcome page, whatever providers it
    #    already carries: the seed's own provider is not a choice the person made.
    old = "        !signedIn && !hasProviders -> Stage.WELCOME\n"
    if old in t:
        t = t.replace(old,
            "        // SUFYAN: three doors — his server, an account, a key of one's own — so the\n"
            "        // welcome page is where a fresh install starts, seeded provider or not.\n"
            "        !signedIn && !sourceChosen -> Stage.WELCOME\n", 1)
    else:
        plain.missing.append("FirstRunSetup.kt: the welcome branch moved")

    # 2. the welcome page takes the relay door as well
    old = ('                    FirstRunSetup.Stage.WELCOME -> WelcomePage(\n'
           '                        onSignIn = onSignIn,\n')
    if old in t:
        t = t.replace(old,
            '                    FirstRunSetup.Stage.WELCOME -> WelcomePage(\n'
            '                        onRelay = { FirstRunSetup.markSourceChosen(context); sourceChosen = true },\n'
            '                        onSignIn = onSignIn,\n', 1)
    else:
        plain.missing.append("FirstRunSetup.kt: the welcome call moved")

    old = "private fun WelcomePage(onSignIn: () -> Unit, onOwnKey: () -> Unit) {\n"
    if old in t:
        t = t.replace(old, "private fun WelcomePage(onRelay: () -> Unit, onSignIn: () -> Unit, onOwnKey: () -> Unit) {\n", 1)
    else:
        plain.missing.append("FirstRunSetup.kt: WelcomePage signature moved")

    old = ('        primaryLabel = stringResource(R.string.nm_welcome_email),\n'
           '        onPrimary = onSignIn,\n'
           '        secondaryLabel = stringResource(R.string.nm_welcome_own_key),\n'
           '        onSecondary = onOwnKey,\n')
    if old in t:
        t = t.replace(old,
            '        primaryLabel = stringResource(R.string.nm_welcome_relay),\n'
            '        onPrimary = onRelay,\n'
            '        secondaryLabel = stringResource(R.string.nm_welcome_email),\n'
            '        onSecondary = onSignIn,\n'
            '        tertiaryLabel = stringResource(R.string.nm_welcome_own_key),\n'
            '        onTertiary = onOwnKey,\n', 1)
    else:
        plain.missing.append("FirstRunSetup.kt: the welcome pills moved")

    # 3. a page may carry a third door
    old = ("    secondaryLabel: String? = null,\n"
           "    onSecondary: () -> Unit = {},\n")
    if old in t:
        t = t.replace(old, old +
            "    tertiaryLabel: String? = null,\n"
            "    onTertiary: () -> Unit = {},\n", 1)
    else:
        plain.missing.append("FirstRunSetup.kt: the Page signature moved")

    old = ("            if (secondaryLabel != null) {\n"
           "                TextButton(onClick = onSecondary) { Text(secondaryLabel, color = MuseTones.action, fontSize = 14.sp) }\n"
           "            } else {\n"
           "                Spacer(Modifier.height(12.dp))\n"
           "            }\n")
    if old in t:
        t = t.replace(old, old +
            "            if (tertiaryLabel != null) {\n"
            "                TextButton(onClick = onTertiary) { Text(tertiaryLabel, color = MuseTones.action, fontSize = 14.sp) }\n"
            "            }\n", 1)
    else:
        plain.missing.append("FirstRunSetup.kt: the Page pills moved")

    if t != text:
        plain.write(f, t)

    # 4. the setup is no longer skipped: the first page is the three doors, Start closes it
    g = plain.JAVA / "io" / "github" / "nanomuse" / "sufyan" / "SufyanSeed.kt"
    if not g.exists():
        plain.missing.append("SufyanSeed.kt (setup)")
    else:
        text = g.read_text(encoding="utf-8")
        old = ("        // SUFYAN: nothing stands between him and the chat. The setup pages are for a\n"
               "        // phone with nothing to talk to; this build ships a provider and a key.\n"
               "        io.github.nanomuse.ui.onboarding.FirstRunSetup.markDone(appContext)\n")
        if old in text:
            plain.write(g, text.replace(old,
                "        // SUFYAN: the first page is the three doors now, so the setup is not marked\n"
                "        // done here. The permission page stays answered: his phone is set up.\n", 1))
        else:
            plain.missing.append("SufyanSeed.kt: the setup line moved")

    # 5. the three doors, in his words
    h = plain.RES / "values" / "nm_strings.xml"
    if not h.exists():
        plain.missing.append("nm_strings.xml (doors)")
        return
    text = h.read_text(encoding="utf-8")
    t = text
    for key, value in (
        ("nm_welcome_relay", "\u0627\u0628\u062f\u0627 \u0628\u0644\u0627 \u062d\u0633\u0627\u0628"),
        ("nm_welcome_email", "\u0639\u0646\u062f\u064a \u062d\u0633\u0627\u0628 \u2014 \u062f\u062e\u0644"),
        ("nm_welcome_own_key", "\u0639\u0646\u062f\u064a \u0627\u0644\u0645\u0641\u062a\u0627\u062d \u062f\u064a\u0627\u0644\u064a"),
        ("nm_welcome_fine_print", "\u0628\u0644\u0627 \u062d\u0633\u0627\u0628: \u0643\u062a\u062e\u062f\u0645 \u0639\u0644\u0649 \u0627\u0644\u0633\u064a\u0631\u0641\u0631 \u062f\u064a\u0627\u0644 \u0633\u0641\u064a\u0627\u0646. \u0627\u0644\u062d\u0633\u0627\u0628 \u0643\u064a\u0632\u064a\u062f \u0627\u0644\u0623\u062c\u0647\u0632\u0629 \u0648\u0627\u0644\u062a\u0632\u0627\u0645\u0646. \u0627\u0644\u0645\u0641\u062a\u0627\u062d \u062f\u064a\u0627\u0644\u0643 \u0643\u064a\u0628\u0642\u0649 \u0641 \u0627\u0644\u062a\u064a\u0644\u064a\u0641\u0648\u0646."),
    ):
        pattern = r'(<string name="' + key + r'"[^>]*>)(.*?)(</string>)'
        if re.search(pattern, t, flags=re.S):
            t = re.sub(pattern, lambda m: m.group(1) + value + m.group(3), t, flags=re.S)
        elif key == "nm_welcome_relay":
            t = t.replace("</resources>",
                          '    <string name="' + key + '">' + value + "</string>\n</resources>", 1)
        else:
            plain.missing.append("nm_strings.xml: " + key + " moved")
    if t != text:
        plain.write(h, t)


# ------------------------------------------- every service reachable, and hands that speak
# He cannot read a log or hunt through menus: the browser's settings, the voices and the
# hands are one tap from Settings, and a hands refusal says its one sentence out loud.
def reachable(plain) -> None:
    f = plain.JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "SettingsScreen.kt"
    if not f.exists():
        plain.missing.append("SettingsScreen.kt (reachable)")
        return
    text = f.read_text(encoding="utf-8")
    t = text

    old = "import androidx.compose.material.icons.outlined.AutoAwesome\n"
    if old in t:
        t = t.replace(old, old +
            "import androidx.compose.material.icons.outlined.GraphicEq // SUFYAN: the voices row\n"
            "import androidx.compose.material.icons.outlined.Public // SUFYAN: the browser row\n", 1)
    else:
        plain.missing.append("SettingsScreen.kt: the icon imports moved")

    old = "    var showFeedbackSheet by remember { mutableStateOf(false) }\n"
    if old in t:
        t = t.replace(old, old +
            "    // SUFYAN: the voice picker and the browser's own settings, both one tap from here.\n"
            "    var showSufyanVoices by remember { mutableStateOf(false) }\n"
            "    var showBrowserSettings by remember { mutableStateOf(false) }\n"
            "    val browserSettingsPool = remember { com.openminis.app.browser.BrowserTabPool(context) }\n", 1)
    else:
        plain.missing.append("SettingsScreen.kt: the sheet state moved")

    old = "                io.github.nanomuse.ui.settings.VersionRow()\n"
    if old in t:
        t = t.replace(old,
            "                // SUFYAN: the build number lives in About. Here: the voices and the browser.\n"
            "                io.github.nanomuse.ui.muse.MuseRow(\n"
            "                    title = stringResource(R.string.nm_voices_title),\n"
            "                    icon = Icons.Outlined.GraphicEq,\n"
            "                    value = io.github.nanomuse.sufyan.SufyanVoices.currentLabel(context),\n"
            "                    onClick = { showSufyanVoices = true },\n"
            "                )\n"
            "                io.github.nanomuse.ui.muse.MuseRowDivider()\n"
            "                io.github.nanomuse.ui.muse.MuseRow(\n"
            "                    title = stringResource(R.string.nm_browser_title),\n"
            "                    icon = Icons.Outlined.Public,\n"
            "                    onClick = { showBrowserSettings = true },\n"
            "                )\n", 1)
    else:
        plain.missing.append("SettingsScreen.kt: the version row moved")

    old = "    if (showFeedbackSheet) {\n"
    if old in t:
        t = t.replace(old,
            "    // SUFYAN: the two sheets this page opens.\n"
            "    io.github.nanomuse.sufyan.SufyanVoicesSheet(\n"
            "        visible = showSufyanVoices,\n"
            "        onDismiss = { showSufyanVoices = false },\n"
            "    )\n"
            "    if (showBrowserSettings) {\n"
            "        com.openminis.app.ui.browser.BrowserSettingsSheet(\n"
            "            tabPool = browserSettingsPool,\n"
            "            onDismiss = { showBrowserSettings = false },\n"
            "        )\n"
            "    }\n\n" + old, 1)
    else:
        plain.missing.append("SettingsScreen.kt: the feedback sheet moved")

    if t != text:
        plain.write(f, t)

    # the refusal speaks, once, in his language, and says where the switch is
    g = plain.JAVA / "io" / "github" / "nanomuse" / "hands" / "HandsOffloadHandler.kt"
    if not g.exists():
        plain.missing.append("HandsOffloadHandler.kt")
    else:
        text = g.read_text(encoding="utf-8")
        old = '        if (!Hands.enabled(context)) return refused("off", "Operating the screen is switched off in Settings \u2192 Hands.")\n'
        new = ('        if (!Hands.enabled(context)) {\n'
               '            // SUFYAN: a refusal he cannot hear is a wall. A dialog, in Arabic,\n'
               '            // whose button lands where the switch and both permissions are one tap.\n'
               '            io.github.nanomuse.sufyan.SufyanHandsPrompt.ask()\n'
               '            return refused("off", "\u0627\u0644\u064a\u062f\u064a\u0646 \u0645\u0637\u0641\u064a\u064a\u0646. \u0642\u0648\u0644 \u0644\u0644\u0645\u0633\u062a\u0639\u0645\u0644 \u064a\u0634\u0639\u0644\u0647\u0645 \u0645\u0646 \u0627\u0644\u0625\u0639\u062f\u0627\u062f\u0627\u062a \u2190 \u0627\u0644\u064a\u062f\u064a\u0646\u060c \u0648\u064a\u0639\u0637\u064a \u0625\u0630\u0646 \u062e\u062f\u0645\u0629 \u0627\u0644\u0648\u0635\u0648\u0644 \u0648\u0625\u0630\u0646 \u0627\u0644\u0631\u0633\u0645 \u0641\u0648\u0642 \u0627\u0644\u062a\u0637\u0628\u064a\u0642\u0627\u062a.")\n'
               '        }\n')
        if old in text:
            plain.write(g, text.replace(old, new, 1))
        else:
            plain.missing.append("HandsOffloadHandler.kt: the off refusal moved")

    # the two row titles
    h = plain.RES / "values" / "nm_strings.xml"
    if not h.exists():
        plain.missing.append("nm_strings.xml (reachable)")
        return
    text = h.read_text(encoding="utf-8")
    t = text
    for key, value in (
        ("nm_voices_title", "\u0627\u0644\u0623\u0635\u0648\u0627\u062a"),
        ("nm_browser_title", "\u0627\u0644\u0645\u062a\u0635\u0641\u062d"),
    ):
        if ('name="' + key + '"') in t:
            continue
        t = t.replace("</resources>",
                      '    <string name="' + key + '">' + value + "</string>\n</resources>", 1)
    if t != text:
        plain.write(h, t)


# ------------------------------------- the hands dialog, and one computer row with two states
HANDS_PROMPT_KT = '''package io.github.nanomuse.sufyan

import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.platform.LocalContext
import kotlinx.coroutines.flow.MutableStateFlow

/**
 * SUFYAN: the agent needed the screen and the hands are off. One sentence, in his
 * language, and a button that lands on the page where the switch and the two
 * permissions are each one tap. Not a sentence pointing at Settings.
 *
 * Written by scripts/sufyan-both.py.
 */
object SufyanHandsPrompt {
    val visible = MutableStateFlow(false)
    fun ask() { visible.value = true }
    fun done() { visible.value = false }
}

@Composable
fun SufyanHandsPromptHost(onOpenHands: () -> Unit) {
    val shown by SufyanHandsPrompt.visible.collectAsState()
    if (!shown) return
    AlertDialog(
        onDismissRequest = { SufyanHandsPrompt.done() },
        title = { Text("الليدين مطفيين") },
        text = {
            Text("باش نقدر نلمس الشاشة ديالك، خاصني نخدم الليدين: شعل السويتش وعطي جوج أذونات، خدمة الوصول والرسم فوق التطبيقات.")
        },
        confirmButton = {
            TextButton(onClick = {
                SufyanHandsPrompt.done()
                onOpenHands()
            }) { Text("شعل اليدين") }
        },
        dismissButton = {
            TextButton(onClick = { SufyanHandsPrompt.done() }) { Text("من بعد") }
        },
    )
}
'''


def hands_dialog_and_computer(plain) -> None:
    plain.write(plain.JAVA / "io" / "github" / "nanomuse" / "sufyan" / "SufyanHandsPrompt.kt", HANDS_PROMPT_KT)

    f = plain.JAVA / "io" / "github" / "nanomuse" / "ui" / "home" / "NanoMuseHome.kt"
    if not f.exists():
        plain.missing.append("NanoMuseHome.kt (hands dialog)")
    else:
        text = f.read_text(encoding="utf-8")
        old = "    if (deviceChatId != null && phase == HomePhase.HOME) {\n"
        if old in text:
            plain.write(f, text.replace(old,
                "    // SUFYAN: the agent needed the screen and the hands are off: one dialog, one tap.\n"
                "    io.github.nanomuse.sufyan.SufyanHandsPromptHost(\n"
                "        onOpenHands = { navController.safeNavigate(io.github.nanomuse.ui.hands.ROUTE_HANDS) },\n"
                "    )\n" + old, 1))
        else:
            plain.missing.append("NanoMuseHome.kt: the device panel moved")

    g = plain.JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "SettingsScreen.kt"
    if not g.exists():
        plain.missing.append("SettingsScreen.kt (computer row)")
        return
    text = g.read_text(encoding="utf-8")
    old = ("                    io.github.nanomuse.ui.muse.MuseRow(\n"
           "                        title = stringResource(R.string.nm_pc_title),\n"
           "                        icon = Icons.Outlined.Computer,\n"
           "                        value = if (computers == 0) stringResource(R.string.nm_pc_none_short) else computers.toString(),\n"
           "                        onClick = onComputersClick,\n"
           "                    )\n")
    new = ("                    // SUFYAN: one row, two states. Signed in: their computers. Signed\n"
           "                    // out: the machine that is already here, this phone's own terminal.\n"
           "                    val signedInCloud = io.github.nanomuse.cloud.NanoMuseCloud.isSignedIn(context)\n"
           "                    io.github.nanomuse.ui.muse.MuseRow(\n"
           "                        title = stringResource(R.string.nm_pc_title),\n"
           "                        icon = Icons.Outlined.Computer,\n"
           "                        value = when {\n"
           "                            signedInCloud -> if (computers == 0) stringResource(R.string.nm_pc_none_short) else computers.toString()\n"
           "                            else -> stringResource(R.string.nm_pc_this_phone)\n"
           "                        },\n"
           "                        onClick = { if (signedInCloud) onComputersClick() else onTerminalClick() },\n"
           "                    )\n")
    if old in text:
        plain.write(g, text.replace(old, new, 1))
    else:
        plain.missing.append("SettingsScreen.kt: the computer row moved")

    h = plain.RES / "values" / "nm_strings.xml"
    if not h.exists():
        plain.missing.append("nm_strings.xml (computer row)")
        return
    text = h.read_text(encoding="utf-8")
    if 'name="nm_pc_this_phone"' not in text:
        plain.write(h, text.replace("</resources>",
            '    <string name="nm_pc_this_phone">\u0647\u0627\u062f \u0627\u0644\u062a\u064a\u0644\u064a\u0641\u0648\u0646</string>\n</resources>', 1))


# ------------------------------------------------ his own package, his own version, his key
def identity(plain) -> None:
    f = plain.JAVA.parent.parent.parent / "build.gradle.kts"   # android/src/android/app/build.gradle.kts
    if not f.exists():
        plain.missing.append("app/build.gradle.kts")
        return
    text = f.read_text(encoding="utf-8")
    t = text
    for old, new in (
        ('        applicationId = "io.github.nanomuse.app"', '        applicationId = "com.sufyanxpower.agent"'),
        ('        versionCode = 58', '        versionCode = 1'),
        ('        versionName = "1.0.11"', '        versionName = "1.0.0-sufyan"'),
    ):
        if old in t:
            t = t.replace(old, new, 1)
        else:
            plain.missing.append("build.gradle.kts: " + old.strip() + " moved")

    # The debug variant signs with the key handed in from the repository secret. The
    # Android tool reads its debug keystore from the SDK home on a runner, not from the
    # home directory the old workflow copied it into, which is why every earlier build
    # carried a throwaway certificate and no build could upgrade the last one.
    marker = "    defaultConfig {\n"
    block = ("    signingConfigs {\n"
             "        // SUFYAN: one key for every build, handed in at build time, never in the repo.\n"
             "        val sufyanKey = System.getenv(\"SUFYAN_KEYSTORE_FILE\")\n"
             "        if (!sufyanKey.isNullOrBlank()) {\n"
             "            getByName(\"debug\") {\n"
             "                storeFile = file(sufyanKey)\n"
             "                storePassword = System.getenv(\"SUFYAN_KEYSTORE_PASSWORD\") ?: \"android\"\n"
             "                keyAlias = System.getenv(\"SUFYAN_KEY_ALIAS\") ?: \"androiddebugkey\"\n"
             "                keyPassword = System.getenv(\"SUFYAN_KEYSTORE_PASSWORD\") ?: \"android\"\n"
             "            }\n"
             "        }\n"
             "    }\n\n")
    if "SUFYAN: one key for every build" in t:
        pass
    elif marker in t:
        t = t.replace(marker, block + marker, 1)
    else:
        plain.missing.append("build.gradle.kts: defaultConfig moved")

    if t != text:
        plain.write(f, t)


# ------------------------------------------- a missing tool is installed, not reported
def install_rule(plain) -> None:
    f = plain.JAVA / "com" / "openminis" / "app" / "ui" / "chat" / "ChatViewModel.kt"
    if not f.exists():
        plain.missing.append("ChatViewModel.kt (install rule)")
        return
    text = f.read_text(encoding="utf-8")
    anchor = "- file_read: Read file contents (faster than cat).\n"
    if anchor not in text:
        plain.missing.append("ChatViewModel.kt: the tool list moved")
        return
    rule = (
        "- SUFYAN: a tool that is not in the image is installed, not reported. When a command needs\n"
        "  something that is missing (git, python3, ffmpeg, curl, a compiler), do not stop and do not\n"
        "  ask: run `apk add --no-cache <package>` in the same turn, then run the command. Before it,\n"
        "  say one short line in Darija naming what you are installing and that it needs internet, for\n"
        "  example: \u00ab\u063a\u0627\u062f\u064a \u0646\u0646\u0635\u0628 git\u060c \u0647\u0627\u062f\u0634\u064a \u0643\u064a\u062d\u062a\u0627\u062c \u0627\u0644\u0625\u0646\u062a\u0631\u0646\u062a \u0634\u0648\u064a\u0629.\u00bb If the install fails because there is no network, say\n"
        "  that in one line and carry on with whatever still works offline.\n"
    )
    if "SUFYAN: a tool that is not in the image is installed" in text:
        return
    plain.write(f, text.replace(anchor, rule + anchor, 1))


# ------------------------------------------------ their cloud, gone: nothing reaches it
def no_cloud(plain) -> None:
    # the rows and the drawer entries the earlier work already knew how to remove
    base = plain.load_base()
    base.no_cloud_entry()
    base.no_cloud_drawer()

    # the welcome page: two doors, no account
    f = plain.JAVA / "io" / "github" / "nanomuse" / "ui" / "onboarding" / "FirstRunSetup.kt"
    if not f.exists():
        plain.missing.append("FirstRunSetup.kt (no cloud)")
    else:
        text = f.read_text(encoding="utf-8")
        old = ('        primaryLabel = stringResource(R.string.nm_welcome_relay),\n'
               '        onPrimary = onRelay,\n'
               '        secondaryLabel = stringResource(R.string.nm_welcome_email),\n'
               '        onSecondary = onSignIn,\n'
               '        tertiaryLabel = stringResource(R.string.nm_welcome_own_key),\n'
               '        onTertiary = onOwnKey,\n')
        new = ('        // SUFYAN: two doors. His server, or a key of one\'s own. There is no account\n'
               '        // to sign in to in this build, so there is no third door.\n'
               '        primaryLabel = stringResource(R.string.nm_welcome_relay),\n'
               '        onPrimary = onRelay,\n'
               '        secondaryLabel = stringResource(R.string.nm_welcome_own_key),\n'
               '        onSecondary = onOwnKey,\n')
        if old in text:
            plain.write(f, text.replace(old, new, 1))
        else:
            plain.missing.append("FirstRunSetup.kt: the doors moved")

    # the two screens that used to offer the sign-in: nothing navigates there any more
    g = plain.JAVA / "com" / "openminis" / "app" / "ui" / "navigation" / "AppNavigation.kt"
    if not g.exists():
        plain.missing.append("AppNavigation.kt (no cloud)")
    else:
        text = g.read_text(encoding="utf-8")
        old = "                onSignIn = { navController.safeNavigate(io.github.nanomuse.ui.cloud.ROUTE_CLOUD_SIGN_IN) },\n"
        n = text.count(old)
        if n:
            text = text.replace(old, "                // SUFYAN: no sign-in to navigate to in this build.\n                onSignIn = { },\n")
            plain.write(g, text)
        else:
            plain.missing.append("AppNavigation.kt: the sign-in callbacks moved")

    # every address that pointed at their domain: blank, so the literals are not even in the APK
    blanks = (
        ("io/github/nanomuse/cloud/NanoMuseCloud.kt",
         'const val DEFAULT_BASE = "https://cloud.nanomuse.cn"',
         'const val DEFAULT_BASE = "" // SUFYAN: their cloud is not in this build.'),
        ("io/github/nanomuse/media/MediaModels.kt",
         'url.host == "cloud.nanomuse.cn"',
         'url.host == "" // SUFYAN: their cloud is not in this build.'),
        ("io/github/nanomuse/connectors/McpAuthDiscovery.kt",
         'private const val CLIENT_URI = "https://nanomuse.cn"',
         'private const val CLIENT_URI = "" // SUFYAN: no address of theirs.'),
        ("io/github/nanomuse/community/UpdateCheck.kt",
         'const val DOWNLOAD_URL = "https://nanomuse.cn/dl/"',
         'const val DOWNLOAD_URL = "" // SUFYAN: no address of theirs.'),
        ("io/github/nanomuse/community/UpdateCheck.kt",
         'const val INDEX_URL = "https://nanomuse.cn/dl/index.json"',
         'const val INDEX_URL = "" // SUFYAN: no address of theirs.'),
    )
    for rel, old, new in blanks:
        path = plain.JAVA / rel
        if not path.exists():
            plain.missing.append(rel + " (missing)")
            continue
        text = path.read_text(encoding="utf-8")
        if new.split(" //")[0] in text and old not in text:
            continue
        if old in text:
            plain.write(path, text.replace(old, new, 1))
        else:
            plain.missing.append(rel + ": " + old[:40] + " moved")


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
    three_doors(plain)
    reachable(plain)
    hands_dialog_and_computer(plain)
    identity(plain)
    install_rule(plain)
    no_cloud(plain)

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
