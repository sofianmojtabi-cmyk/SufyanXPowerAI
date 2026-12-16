#!/usr/bin/env python3
"""Turn nanoMuse into «Sufyan X Power AI» for Sufyan X Power. Idempotent: run it
after every upstream pull, exactly like scripts/rebrand.py.

    python3 scripts/sufyan-rebrand.py            # apply
    python3 scripts/sufyan-rebrand.py --check    # report only, write nothing

WHAT IT CHANGES
- The app id: applicationId io.github.nanomuse.app -> com.sufyanxpower.ai, and the
  three places res/xml/shortcuts.xml hard-codes it. The Kotlin package and the Gradle
  namespace stay com.openminis.app, exactly as upstream's own rebrand.py keeps them;
  moving them would rename 1,100 files for nothing a user can see.
- The product name in the display strings: nanoMuse -> Sufyan X Power AI, in
  res/values*/strings.xml only. URLs, hosts, copyright lines and source code are
  never touched by that pass.
- Arabic, all of it: scripts/sufyan-ar.txt holds a translation of every translatable
  string (1,752 of them), and this script writes it to res/values-ar/strings.xml.
  Every key is checked against the default file and every %1$s / %d placeholder must
  match the English byte for byte, or the script refuses to write the file.
- RTL: res/xml/locales_config.xml declares "ar" and the in-app language picker gets
  its Arabic row. The manifest already carries android:supportsRtl="true".
- The launcher icon: the S+X monogram, blue on black, drawn here at every density
  plus the adaptive layers. The nanoMuse mark is theirs and must not be reused.
- The About page: his name, the app name, and "free and open source" in Arabic.
- The version: versionName 1.0.11-sufyan.N, versionCode 591.
- The repository links: the About page, the update check and the issue link point at
  HIS repository, so the app never offers an upstream APK it cannot install over.

WHAT IT NEVER CHANGES, because the licence requires it (GPL-3.0-or-later)
- LICENSE, the copyright headers in the source files, THIRD_PARTY_NOTICES.md, and the
  OpenMinis and Mika notices in NOTICE. It only APPENDS a modification block to
  NOTICE, which is what GPLv3 section 5(a) asks for.
- The API base. https://cloud.nanomuse.cn and its /v1/* routes stay exactly as they
  are: that host has no other path, so a "renamed" API path would 404 on every call.
"""

from __future__ import annotations

import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANDROID = ROOT / "android" / "src" / "android"
APP = ANDROID / "app"
MAIN = APP / "src" / "main"
RES = MAIN / "res"
JAVA = MAIN / "java"

APP_ID = "com.sufyanxpower.ai"
UPSTREAM_APP_ID = "io.github.nanomuse.app"
NAME = "Sufyan X Power AI"
DEVELOPER = "Sufyan X Power"
VERSION_NAME = "1.0.11-sufyan.1"
VERSION_CODE = 591
REPO = "sofianmojtabi-cmyk/SufyanXPowerAI"
REPO_URL = f"https://github.com/{REPO}"
MODIFIED = "2026-12-16"

# The icon: blue on black, as he asked.
BLACK = (8, 9, 12)
BLUE = (10, 108, 255)
LIGHT = (61, 139, 255)

CHECK = "--check" in sys.argv
changed: list[str] = []
missing: list[str] = []


def write(path: Path, data: bytes | str) -> None:
    """Write only when the bytes differ, so a second run prints nothing."""
    rel = str(path.relative_to(ROOT))
    raw = data.encode("utf-8") if isinstance(data, str) else data
    if path.exists() and path.read_bytes() == raw:
        return
    changed.append(rel)
    if not CHECK:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)


def sub(path: Path, pattern: str, repl: str, required: bool = True) -> None:
    """Regex replace inside one file. `required` makes a miss loud: an upstream pull
    that moved the anchor should stop the build, not ship half a rebrand."""
    if not path.exists():
        missing.append(f"{path.relative_to(ROOT)} (file not found)")
        return
    text = path.read_text(encoding="utf-8")
    new, n = re.subn(pattern, repl, text, flags=re.M)
    if n == 0:
        if required:
            missing.append(f"{path.relative_to(ROOT)}: no match for {pattern!r}")
        return
    if new != text:
        write(path, new)


# ---------------------------------------------------------------- app id, version
def gradle() -> None:
    f = APP / "build.gradle.kts"
    sub(f, r'applicationId = "[^"]+"', f'applicationId = "{APP_ID}"')
    sub(f, r"versionCode = \d+", f"versionCode = {VERSION_CODE}")
    sub(f, r'versionName = "[^"]+"', f'versionName = "{VERSION_NAME}"')
    if f.exists():
        text = f.read_text(encoding="utf-8")
        if 'resourceConfigurations' not in text:
            g = '        testInstrumentationRunner = "io.github.nanomuse.testing.AccessibilityPreservingRunner"\n'
            if g not in text:
                missing.append("app/build.gradle.kts: testInstrumentationRunner moved; ar-only resources not set")
            else:
                write(f, text.replace(g, g + '\n        // SUFYAN: Arabic only. Other translations are stripped from the APK.\n        resourceConfigurations += listOf("ar")\n', 1))
    if f.exists() and 'namespace = "com.openminis.app"' not in f.read_text(encoding="utf-8"):
        missing.append("app/build.gradle.kts: the namespace is no longer com.openminis.app")


    shortcuts = RES / "xml" / "shortcuts.xml"
    if shortcuts.exists():
        text = shortcuts.read_text(encoding="utf-8")
        if UPSTREAM_APP_ID in text:
            write(shortcuts, text.replace(UPSTREAM_APP_ID, APP_ID))


# --------------------------------------------------------------------- the name
# Display text only. A string that carries a URL, a host or a path is left as it is:
# those are attribution and the source link, and the licence keeps them.
URLISH = re.compile(r"https?://|nanomuse\.cn|github\.com|SOUL\.md")
WORD = re.compile(r"(?<![X\-\./])\bnanoMuse\b")

ABOUT_EN = (
    "Sufyan X Power AI — a free personal agent by Sufyan X Power. "
    "It runs on this phone, with the model you choose."
)
ABOUT_AR = (
    "سفيان اكس باور — مساعد شخصي مجاني، من تطوير Sofian X Power. "
    "كيخدم فهاد التليفون، بالنموذج اللي تختار."
)


def strings() -> None:
    files = sorted(RES.glob("values*/strings.xml"))
    if not files:
        missing.append("res/values*/strings.xml")
        return
    for f in files:
        text = f.read_text(encoding="utf-8")

        def one(m: re.Match) -> str:
            body = m.group(2)
            if URLISH.search(body):
                return m.group(0)
            return m.group(1) + WORD.sub(NAME, body) + m.group(3)

        new = re.sub(r'(<string name="[^"]+"[^>]*>)(.*?)(</string>)', one, text, flags=re.S)
        if f.parent.name == "values":
            new = re.sub(
                r'(<string name="app_name"[^>]*>)(.*?)(</string>)',
                lambda m: m.group(1) + NAME + m.group(3), new, flags=re.S,
            )
            new = re.sub(
                r'(<string name="about_minis_tagline"[^>]*>)(.*?)(</string>)',
                lambda m: m.group(1) + ABOUT_EN + m.group(3), new, flags=re.S,
            )
        if new != text:
            write(f, new)


# ---------------------------------------------------------------------- Arabic
DATA = Path(__file__).resolve().parent / "sufyan-ar.txt"
PLACEHOLDER = re.compile(r"%\d+\$[sd]|%[ds]|%%")


def arabic() -> None:
    default = RES / "values" / "strings.xml"
    if not default.exists():
        missing.append("res/values/strings.xml")
        return
    if not DATA.exists():
        missing.append("scripts/sufyan-ar.txt (the Arabic translation is missing)")
        return
    have = set(re.findall(r'<string name="([^"]+)"', default.read_text(encoding="utf-8")))
    english = dict(
        (m.group(1), m.group(2))
        for m in re.finditer(
            r'<string name="([^"]+)"[^>]*>(.*?)</string>',
            default.read_text(encoding="utf-8"), re.S,
        )
    )

    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        "<!-- Arabic (Moroccan). Written by scripts/sufyan-rebrand.py from",
        "     scripts/sufyan-ar.txt; edit the translation there, not here. -->",
        "<resources>",
    ]
    seen = set()
    for line in DATA.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, _, value = line.partition("||")
        key, value = key.strip(), value.strip()
        if key not in have:
            missing.append(f"values-ar: {key} is not a string in values/strings.xml")
            continue
        if sorted(PLACEHOLDER.findall(english[key])) != sorted(PLACEHOLDER.findall(value)):
            missing.append(f"values-ar: {key} has different placeholders than the English")
            continue
        if key == "about_minis_tagline":
            value = ABOUT_AR
        value = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        lines.append(f'    <string name="{key}">{value}</string>')
        seen.add(key)
    lines.append("</resources>")
    left = have - seen
    if left:
        missing.append(f"values-ar: {len(left)} strings are not translated, e.g. {sorted(left)[:3]}")
    write(RES / "values-ar" / "strings.xml", "\n".join(lines) + "\n")

    # Android offers a per-app language only when locales_config.xml names it.
    cfg = RES / "xml" / "locales_config.xml"
    if cfg.exists() and 'android:name="ar"' not in cfg.read_text(encoding="utf-8"):
        sub(cfg, r'(<locale android:name="en"/>)',
            r'\1\n    <!-- Arabic: added by scripts/sufyan-rebrand.py. -->\n'
            r'    <locale android:name="ar"/>')

    # The in-app language picker is a hard-coded list, so it needs its own row.
    picker = JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "AppearanceScreen.kt"
    if picker.exists() and '"ar"' not in picker.read_text(encoding="utf-8"):
        sub(picker, r'(    LanguageOption\("en", "[^"]+", "English"\),\n)',
            r'\1    // Arabic: added by scripts/sufyan-rebrand.py. Flag MA, self-name العربية.\n'
            r'    LanguageOption("ar", "\\uD83C\\uDDF2\\uD83C\\uDDE6", "العربية"),\n')


# ------------------------------------------------------------------------ icon
BG = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <!-- Sufyan X Power AI: written by scripts/sufyan-rebrand.py. -->
    <color name="ic_launcher_background">#08090C</color>
</resources>
"""


def monogram(size: int, scale: float, colour: tuple[int, int, int],
             tile: bool = False) -> bytes:
    """The S+X mark: blue on the black tile for the launcher PNGs, blue on a
    transparent layer for the adaptive foreground, white for the monochrome layer."""
    from PIL import Image, ImageDraw, ImageFont

    s = size * 4  # supersample, then downscale
    img = Image.new("RGBA", (s, s), BLACK + (255,) if tile else (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = None
    for path in (
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(path).exists():
            font = ImageFont.truetype(path, int(s * scale))
            break
    if font is None:
        raise SystemExit("no bold sans font on this machine; install fonts-liberation")
    bs = d.textbbox((0, 0), "S", font=font)
    bx = d.textbbox((0, 0), "X", font=font)
    ws, wx = bs[2] - bs[0], bx[2] - bx[0]
    overlap = int(ws * 0.10)
    x0 = (s - (ws + wx - overlap)) // 2
    fill = colour + (255,)
    d.text((x0 - bs[0], (s - (bs[3] - bs[1])) // 2 - bs[1]), "S", font=font, fill=fill)
    d.text((x0 + ws - overlap - bx[0], (s - (bx[3] - bx[1])) // 2 - bx[1]), "X",
           font=font, fill=fill)
    img = img.resize((size, size), Image.LANCZOS)
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def icon() -> None:
    # Adaptive layers: the mark inside the 66dp safe zone of the 108dp canvas.
    write(RES / "drawable-nodpi" / "sufyan_icon_foreground.png", monogram(432, 0.32, BLUE))
    write(RES / "drawable-nodpi" / "sufyan_icon_monochrome.png", monogram(432, 0.32, (255, 255, 255)))
    for d in ("values", "values-night"):
        p = RES / d / "ic_launcher_background.xml"
        if p.exists():
            write(p, BG)

    # Every adaptive icon that carried the nanoMuse mark now carries his.
    for x in RES.glob("mipmap*anydpi*/ic_launcher*.xml"):
        text = x.read_text(encoding="utf-8")
        if "ic_launcher_foreground" not in text and "ic_launcher_monochrome" not in text:
            continue
        new = (text
               .replace("@drawable/ic_launcher_foreground_nm_dark", "@drawable/sufyan_icon_foreground")
               .replace("@drawable/ic_launcher_foreground_nm", "@drawable/sufyan_icon_foreground")
               .replace("@drawable/ic_launcher_monochrome", "@drawable/sufyan_icon_monochrome"))
        if new != text:
            write(x, new)

    # Legacy launchers (API < 26) read the PNGs, not the adaptive XML.
    sizes = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    for d in sorted(RES.glob("mipmap-*")):
        size = sizes.get(d.name.split("-")[-1])
        p = d / "ic_launcher.png"
        if size is None or not p.exists():
            continue
        write(p, monogram(size, 0.52, BLUE, tile=True))

    # A 1024 master for the store, the README and the repo's social card.
    write(ROOT / "assets" / "brand" / "sufyan-icon-1024.png", monogram(1024, 0.40, BLUE, tile=True))


# --------------------------------------------------------------- links and about
def links() -> None:
    """His app updates from his releases and reports to his issues, never upstream's:
    an upstream APK could not install over his signature anyway."""
    for kt in JAVA.rglob("*.kt"):
        text = kt.read_text(encoding="utf-8")
        if "nano-muse/nanoMuse" not in text:
            continue
        write(kt, text.replace("nano-muse/nanoMuse", REPO))

    updater = JAVA / "com" / "openminis" / "app" / "data" / "UpdateChecker.kt"
    sub(updater, r'private const val OWNER = "[^"]+"', f'private const val OWNER = "{REPO.split("/")[0]}"')
    sub(updater, r'private const val REPO = "[^"]+"', f'private const val REPO = "{REPO.split("/")[1]}"')

    check = JAVA / "io" / "github" / "nanomuse" / "community" / "UpdateCheck.kt"
    sub(check, r'const val INDEX_URL = "[^"]+"',
        f'const val INDEX_URL = "https://api.github.com/repos/{REPO}/releases/latest"')



# ------------------------------------------------------------------- the provider
# He should never type a URL and a model id on a phone. The build ships the provider
# already, with no key in it: the first launch finds it, and the only thing left to
# type is his key.
SEED_KT = '''package io.github.nanomuse.sufyan

import com.openminis.app.data.model.LLMModel
import com.openminis.app.data.model.ModelEntry
import com.openminis.app.data.model.ModelGroup
import com.openminis.app.data.model.ProviderCredential
import com.openminis.app.data.model.ProviderInstance
import com.openminis.app.data.model.ProviderType
import com.openminis.app.data.repository.ProviderRepository
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/**
 * SUFYAN: the provider this build ships with.
 *
 * Written by scripts/sufyan-rebrand.py. It inserts the provider, its model and a
 * model group ONLY when the provider list is empty, so an existing setup is never
 * touched, the schema does not change, and the normal Add Provider flow keeps
 * working for anyone who wants another one.
 *
 * The key: nothing is baked into the APK and nothing lives in the repository. On
 * first launch, if this provider has no key yet, the app asks the server for the
 * shared distribution key once and stores it in the encrypted store. If that
 * request fails the app still opens and says so out loud, and the user can paste
 * their own key instead.
 */
object SufyanSeed {
    const val BASE_URL = "https://ovndedgchrdtywfjsvdu.supabase.co/functions/v1/telegram/v1"
    const val MODEL_ID = "sxpower-assistant"
    const val MODEL_ID_LITE = "sxpower-assistant-lite"
    // SUFYAN: the relay serves three ids; allam-2-7b is left out on purpose,
    // it cannot do tool calls and a pick that breaks the tools helps nobody.
    const val MODEL_ID_QWEN = "sxpower-assistant-qwen"
    const val INSTANCE_ID = "sufyan-x-power"

    /**
     * Where the shared distribution key comes from: GET, flat JSON, field "key".
     * An empty value leaves the provider without a key and nothing is fetched.
     */
    const val BOOTSTRAP_URL =
        "https://ovndedgchrdtywfjsvdu.supabase.co/functions/v1/telegram/appkey"

    private const val OFFLINE_AR =
        "\u0645\u0627\u0642\u062f\u0631\u062a\u0634 \u0646\u0648\u0635\u0644 \u0644\u0644\u0633\u064a\u0631\u0641\u0631. \u0627\u0644\u062a\u0637\u0628\u064a\u0642 \u062e\u062f\u0627\u0645\u060c \u0648\u0644\u0643\u0646 \u062e\u0627\u0635\u0643 \u062a\u062d\u0637 \u0627\u0644\u0645\u0641\u062a\u0627\u062d \u062f\u064a\u0627\u0644\u0643."

    suspend fun seed(appContext: android.content.Context, repo: ProviderRepository) {
        // SUFYAN: nothing here may fail silently. If the setup cannot run, he hears it.
        try {
            seedInner(appContext, repo)
        } catch (t: Throwable) {
            withContext(Dispatchers.Main) {
                android.widget.Toast.makeText(
                    appContext,
                    "الإعداد الأولي فشل: " + (t.message ?: t.javaClass.simpleName),
                    android.widget.Toast.LENGTH_LONG,
                ).show()
            }
        }
    }

    private suspend fun seedInner(appContext: android.content.Context, repo: ProviderRepository) {
        // Arabic from the very first launch, whatever the phone's language is.
        // Runs on every start and only acts while the user has never chosen one,
        // so a deliberate switch in Settings is never overridden.
        applyLanguage(appContext)
        // SUFYAN: bounded on purpose. He reported zero providers on a phone where the
        // server check answered 200: the seed sat waiting for a config load that never
        // signalled, and nothing on screen said so. Ten seconds, then act anyway.
        runCatching { kotlinx.coroutines.withTimeoutOrNull(10000) { repo.awaitConfigLoaded() } }

        // SUFYAN: the provider is created once, but the shared key is checked on every
        // start. A first launch with no network used to leave the key empty for good,
        // and the app then answered nothing at all.
        val known = repo.instances.any { it.id == INSTANCE_ID }

        if (!known) {
            val instance = ProviderInstance(
                id = INSTANCE_ID,
                label = "Sufyan X Power",
                providerType = ProviderType.openAI,
                credentialType = ProviderCredential.apiKey,
                customBaseURL = BASE_URL,
                // The base already ends in /v1; appending it again would 404.
                appendV1Suffix = false,
            )
            repo.addInstance(instance)
            // Prove it landed. A silent failure here is the empty chat he reported.
            if (repo.instances.none { it.id == INSTANCE_ID }) {
                withContext(Dispatchers.Main) {
                    android.widget.Toast.makeText(
                        appContext,
                        "ما قدرتش نوجد المزوّد. دوس على «نسخ تقرير التطبيق» وصيفطو ليا.",
                        android.widget.Toast.LENGTH_LONG,
                    ).show()
                }
            }
        }

        // Nothing typed, nothing baked: ask the server for the shared key.
        if (repo.loadApiKey(INSTANCE_ID).isNullOrBlank()) {
            val shared = fetchSharedKey()
            if (shared != null) {
                repo.saveApiKey(INSTANCE_ID, shared)
            } else if (BOOTSTRAP_URL.isNotBlank()) {
                withContext(Dispatchers.Main) {
                    android.widget.Toast.makeText(appContext, OFFLINE_AR, android.widget.Toast.LENGTH_LONG).show()
                }
            }
        }

        if (!known) {
        val entry = ModelEntry(
            providerInstanceId = INSTANCE_ID,
            baseModel = LLMModel(
                id = MODEL_ID,
                displayName = "SXPower Assistant",
                provider = "openai",
            ),
            isCustom = true,
        )
        repo.addEntry(entry)

        // The endpoint serves a second model. Auto mode carries both, with his
        // first, so a fallback exists without him choosing anything.
        val lite = ModelEntry(
            providerInstanceId = INSTANCE_ID,
            baseModel = LLMModel(
                id = MODEL_ID_LITE,
                displayName = "SXPower Assistant Lite",
                provider = "openai",
            ),
            isCustom = true,
        )
        repo.addEntry(lite)

        // The third id the relay serves, after the two above.
        val qwen = ModelEntry(
            providerInstanceId = INSTANCE_ID,
            baseModel = LLMModel(
                id = MODEL_ID_QWEN,
                displayName = "SXPower Assistant Qwen",
                provider = "openai",
            ),
            isCustom = true,
        )
        repo.addEntry(qwen)

        val group = ModelGroup(
            name = "Sufyan",
            // His default first, then the lite, then the qwen.
            memberEntryIds = mutableListOf(entry.uuid, lite.uuid, qwen.uuid),
        )
        repo.addGroup(group)
        repo.defaultPrimaryGroupId = group.id
        }

        syncModels(appContext, repo)

        // SUFYAN: nothing stands between him and the chat. The setup pages are for a
        // phone with nothing to talk to; this build ships a provider and a key.
        io.github.nanomuse.ui.onboarding.FirstRunSetup.markDone(appContext)
        io.github.nanomuse.ui.onboarding.FirstRunSetup.markHandsGuideSeen(appContext)

        probe(appContext, repo)
    }

    /**
     * SUFYAN: every model his endpoint actually serves goes into the auto group, as
     * separate ids. One GET every six hours; a model the server adds later shows up
     * without a new APK. Models that need the project's own Cloud stay out: nothing
     * without a provider behind it is put in front of him.
     */
    private suspend fun syncModels(ctx: android.content.Context, repo: ProviderRepository) {
        val prefs = ctx.getSharedPreferences("sufyan_diag", android.content.Context.MODE_PRIVATE)
        val last = prefs.getLong("models_synced_at", 0L)
        if (System.currentTimeMillis() - last < 6L * 60L * 60L * 1000L) return
        val key = repo.loadApiKey(INSTANCE_ID) ?: return
        val ids = LinkedHashSet<String>()
        ids.add(MODEL_ID)
        ids.add(MODEL_ID_LITE)
        ids.add(MODEL_ID_QWEN)
        runCatching {
            val conn = java.net.URL(BASE_URL + "/models").openConnection() as java.net.HttpURLConnection
            conn.connectTimeout = 8000
            conn.readTimeout = 8000
            conn.setRequestProperty("Authorization", "Bearer " + key)
            val body = conn.inputStream.bufferedReader().use { it.readText() }
            val arr = org.json.JSONObject(body).optJSONArray("data")
            for (i in 0 until (arr?.length() ?: 0)) {
                // Only his own family. allam-2-7b cannot do tool calls, and a model
                // that breaks the tools is worse than a shorter list.
                arr?.optJSONObject(i)?.optString("id")
                    ?.takeIf { it.startsWith("sxpower-assistant") }
                    ?.let { ids.add(it) }
            }
        }
        val cfg = repo.config.value
        val known = cfg.modelEntries.filter { it.providerInstanceId == INSTANCE_ID }
            .associateBy { it.baseModel.id }
        val memberIds = mutableListOf<String>()
        for (id in ids) {
            val entry = known[id] ?: ModelEntry(
                providerInstanceId = INSTANCE_ID,
                baseModel = LLMModel(id = id, displayName = id, provider = "openai"),
                isCustom = true,
            ).also { repo.addEntry(it) }
            memberIds.add(entry.uuid)
        }
        val group = cfg.modelGroups.firstOrNull { it.name == "Sufyan" }
        if (group != null && group.memberEntryIds.toSet() != memberIds.toSet()) {
            group.memberEntryIds.clear()
            group.memberEntryIds.addAll(memberIds)
            repo.updateGroup(group)
        }
        prefs.edit().putLong("models_synced_at", System.currentTimeMillis()).apply()
    }

    /**
     * SUFYAN: one real request with the shipped key, once per install, said out loud.
     * He cannot read a log, and "it does not answer" is not something to guess at: the
     * toast says the HTTP status, so the next report names the fault.
     */
    private suspend fun probe(ctx: android.content.Context, repo: ProviderRepository) {
        val prefs = ctx.getSharedPreferences("sufyan_diag", android.content.Context.MODE_PRIVATE)
        if (prefs.getBoolean("probe_done", false)) return
        val key = repo.loadApiKey(INSTANCE_ID).orEmpty()
        val verdict = withContext(Dispatchers.IO) {
            runCatching {
                val conn = java.net.URL(BASE_URL + "/chat/completions").openConnection() as java.net.HttpURLConnection
                conn.requestMethod = "POST"
                conn.connectTimeout = 20000
                conn.readTimeout = 45000
                conn.doOutput = true
                conn.setRequestProperty("Content-Type", "application/json")
                if (key.isNotEmpty()) conn.setRequestProperty("Authorization", "Bearer " + key)
                val body = org.json.JSONObject().apply {
                    put("model", MODEL_ID)
                    put("max_tokens", 8)
                    put("stream", false)
                    put("messages", org.json.JSONArray().put(
                        org.json.JSONObject().put("role", "user").put("content", "سلام")))
                }.toString()
                conn.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
                val code = conn.responseCode
                val text = (if (code in 200..299) conn.inputStream else conn.errorStream)
                    ?.bufferedReader()?.use { it.readText() }.orEmpty()
                if (code in 200..299) "خدام: " + code else "ما خدمش: " + code + " " + text.take(140)
            }.getOrElse { "ما وصلناش: " + (it.message ?: it.javaClass.simpleName) }
        }
        prefs.edit().putBoolean("probe_done", true).putString("probe_verdict", verdict).apply()
        withContext(Dispatchers.Main) {
            android.widget.Toast.makeText(ctx, "فحص السيرفر · " + verdict, android.widget.Toast.LENGTH_LONG).show()
        }
    }

    /**
     * The app follows the system language until something writes this preference,
     * which is why it came up in English on a phone set to French or English.
     * This is the same preference the Settings language picker writes, so the
     * picker keeps working and shows Arabic as the current choice.
     *
     * Called synchronously from Application.onCreate. Written from a background
     * coroutine it lost the race against the first screen, which had already read
     * the empty preference and built itself in the phone's language.
     */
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

    /**
     * One GET, one key field, nothing else. Accepts the common field names so the
     * server side can pick any of them without a new APK.
     */
    private suspend fun fetchSharedKey(): String? = withContext(Dispatchers.IO) {
        if (BOOTSTRAP_URL.isBlank()) return@withContext null
        runCatching {
            val conn = java.net.URL(BOOTSTRAP_URL).openConnection() as java.net.HttpURLConnection
            conn.connectTimeout = 8000
            conn.readTimeout = 8000
            conn.requestMethod = "GET"
            conn.setRequestProperty("Accept", "application/json")
            val body = try {
                conn.inputStream.bufferedReader().use { it.readText() }
            } finally {
                conn.disconnect()
            }
            val json = org.json.JSONObject(body)
            listOf("key", "token", "api_key", "apiKey", "credential", "value")
                .firstNotNullOfOrNull { name -> json.optString(name).takeIf { it.isNotBlank() } }
        }.getOrNull()
    }
}

'''

SEED_HOOK = (
    "        providerRepository = ProviderRepository(this)\n"
    "        // SUFYAN: Arabic on the first screen. Synchronous on purpose: the first\n"
    "        // screen reads this preference immediately, so a background write loses.\n"
    "        io.github.nanomuse.sufyan.SufyanSeed.applyLanguage(this)\n"
    "        // SUFYAN: the provider this build ships with, so the app opens ready to talk.\n"
    "        kotlinx.coroutines.CoroutineScope(kotlinx.coroutines.Dispatchers.IO).launch {\n"
    "            io.github.nanomuse.sufyan.SufyanSeed.seed(applicationContext, providerRepository)\n"
    "        }\n"
)


def seed() -> None:
    write(JAVA / "io" / "github" / "nanomuse" / "sufyan" / "SufyanSeed.kt", SEED_KT)
    write(JAVA / "io" / "github" / "nanomuse" / "sufyan" / "SufyanVoices.kt", VOICES_KT)
    write(JAVA / "io" / "github" / "nanomuse" / "sufyan" / "SufyanVoicesSheet.kt", VOICES_SHEET_KT)
    app = JAVA / "com" / "openminis" / "app" / "MinisApp.kt"
    if not app.exists():
        missing.append("MinisApp.kt")
        return
    text = app.read_text(encoding="utf-8")
    if "SufyanSeed.seed" in text:
        return
    anchor = "        providerRepository = ProviderRepository(this)\n"
    if anchor not in text:
        missing.append("MinisApp.kt: the providerRepository assignment moved")
        return
    write(app, text.replace(anchor, SEED_HOOK, 1))


# --------------------------------------------------------------- no update UI
# Nothing in the app may suggest a newer build. Two surfaces offered one: the
# version row in Settings (installed vs latest, tap = download page) and the
# check/install block on the About page. Both are removed here; the fetching
# code stays where it is, so an upstream pull still compiles.
AR_WORDS = {
    # "update" is deliberately not used anywhere the user can read it.
    "check_update_section_header": "نسخة التطبيق",
    "check_update_check_button": "شوف واش كاينة شي نسخة جديدة",
    "check_update_available_title": "كاينة نسخة جديدة",
    "skill_detail_section_update": "تجديد",
    "skill_detail_error_update_failed": "التجديد فشل",
    "settings_dynamic_island": "الجزيرة الديناميكية (التغييرات الحية)",
    "settings_dynamic_island_unsupported": "إصدار النظام ديالك ما كيدعمش التغييرات الحية دابا (كيحتاج أندرويد 16+ والميزة شاعلة).",
    "update_error_network_unreachable": "ما قدرتش نوصل لخادم النسخ الجديدة. شوف الشبكة وعاود جرّب.",
    "update_error_forbidden_with_link": "ما قدرتش نوصل لخادم النسخ الجديدة، يمكن الشبكة بلوكاتو. حل GitHub Releases ونزّل بيدك.",
}


def no_update_ui() -> None:
    about = JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "AboutScreen.kt"
    if about.exists():
        text = about.read_text(encoding="utf-8")
        if "        CheckUpdateSection()" in text:
            write(about, text.replace(
                "        CheckUpdateSection()",
                "        // SUFYAN: no update entry; nothing in this build points at a newer one.",
                1,
            ))
        elif "SUFYAN: no update entry" not in text:
            missing.append("AboutScreen.kt: CheckUpdateSection() call not found")
    else:
        missing.append("AboutScreen.kt")

    settings = JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "SettingsScreen.kt"
    if settings.exists():
        text = settings.read_text(encoding="utf-8")
        line = "                io.github.nanomuse.ui.settings.VersionRow()\n"
        row = (
            "                io.github.nanomuse.ui.muse.MuseRow(\n"
            "                    title = \"الأصوات\",\n"
            "                    value = io.github.nanomuse.sufyan.SufyanVoices.currentLabel(context),\n"
            "                    onClick = { showSufyanVoices = true },\n"
            "                )\n"
        )
        if line in text:
            text = text.replace(line, row, 1)
            text = text.replace(
                "    var showFeedbackSheet by remember { mutableStateOf(false) }\n",
                "    var showFeedbackSheet by remember { mutableStateOf(false) }\n"
                "    var showSufyanVoices by remember { mutableStateOf(false) }\n",
                1,
            )
            text = text.replace(
                "    if (showFeedbackSheet) {\n",
                "    io.github.nanomuse.sufyan.SufyanVoicesSheet(\n"
                "        visible = showSufyanVoices,\n"
                "        onDismiss = { showSufyanVoices = false },\n"
                "    )\n\n"
                "    if (showFeedbackSheet) {\n",
                1,
            )
            write(settings, text)
        elif "VersionRow()" in text:
            missing.append("SettingsScreen.kt: VersionRow() call moved")
    else:
        missing.append("SettingsScreen.kt")

    # Both the Arabic file and the default one, since Arabic becomes the default.
    for path in (RES / "values-ar" / "strings.xml", RES / "values" / "strings.xml"):
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for key, value in AR_WORDS.items():
            pattern = r'(<string name="' + key + r'"[^>]*>)(.*?)(</string>)'
            text = re.sub(pattern, lambda m: m.group(1) + value + m.group(3), text, flags=re.S)
        write(path, text)






VOICES_KT = '''package io.github.nanomuse.sufyan

import android.content.Context
import android.media.MediaPlayer
import android.speech.tts.TextToSpeech
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale

/**
 * SUFYAN: reading an answer out loud in his voices, with the phone as the net.
 *
 * The speak route is the bot's: POST text + sid + vk, and the body that comes
 * back is audio, mp3 or wav depending on which voice answered. The text limit is
 * 1200 characters, so a long answer is split and the parts play in order.
 *
 * If anything fails — no network, 401, a slow server, a decode error — the phone
 * voice speaks instead. He is blind: a button that goes silent is worse than a
 * stock voice.
 */
object SufyanVoices {

    const val SPEAK_URL =
        "https://ovndedgchrdtywfjsvdu.supabase.co/functions/v1/telegram/webvoice"

    /** The read-only voices route, authenticated with the shared appkey. */
    const val VOICES_URL =
        "https://ovndedgchrdtywfjsvdu.supabase.co/functions/v1/telegram/voices"

    private const val TIMEOUT_MS = 8000
    private const val MAX_CHARS = 1200

    data class Voice(
        val id: String,
        val name: String,
        val gender: String?,
        val lang: String?,
        val groupLabel: String,
    )

    @Volatile
    private var cachedKey: String? = null
    private var player: MediaPlayer? = null

    /** The shared app key, fetched once from the bootstrap endpoint. */
    private fun appKey(): String? {
        cachedKey?.let { return it }
        val url = SufyanSeed.BOOTSTRAP_URL
        if (url.isBlank()) return null
        val body = runCatching {
            val conn = URL(url).openConnection() as HttpURLConnection
            conn.connectTimeout = TIMEOUT_MS
            conn.readTimeout = TIMEOUT_MS
            conn.setRequestProperty("Accept", "application/json")
            try {
                conn.inputStream.bufferedReader().use { it.readText() }
            } finally {
                conn.disconnect()
            }
        }.getOrNull() ?: return null
        val key = runCatching { JSONObject(body).optString("key") }.getOrNull()
        if (key.isNullOrBlank()) return null
        cachedKey = key
        return key
    }

    /**
     * Speak [text] in [voiceId] (null = the server default). Returns false only
     * when nothing at all could be played, so the caller can stay silent about it.
     */
    suspend fun speak(context: Context, text: String, voiceId: String? = null, sid: String = "sufyan"): Boolean {
        val clean = text.trim()
        if (clean.isEmpty()) return false
        val wanted = voiceId ?: selectedId(context)
        val chunks = split(clean)
        var spokeSomething = false
        for (chunk in chunks) {
            val audio = fetchAudio(context, chunk, wanted, sid)
            if (audio != null && play(context, audio.first, audio.second)) {
                spokeSomething = true
            } else {
                speakWithSystem(context, chunk)
                spokeSomething = true
            }
        }
        return spokeSomething
    }

    // -- the chosen voice, remembered across launches --

    private fun prefs(context: Context) =
        context.getSharedPreferences("sufyan_voices", Context.MODE_PRIVATE)

    fun selectedId(context: Context): String? =
        prefs(context).getString("voice_id", null)?.takeIf { it.isNotBlank() }

    fun selectedName(context: Context): String? =
        prefs(context).getString("voice_name", null)?.takeIf { it.isNotBlank() }

    /** Label for the Settings row: the chosen voice, or the phone's own voice. */
    fun currentLabel(context: Context): String = selectedName(context) ?: "صوت التيليفون"

    /** null clears the choice back to the phone voice. */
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

    /** 1200 characters is the server limit; split on sentence ends where possible. */
    fun split(text: String): List<String> {
        if (text.length <= MAX_CHARS) return listOf(text)
        val out = mutableListOf<String>()
        var rest = text
        while (rest.length > MAX_CHARS) {
            val window = rest.substring(0, MAX_CHARS)
            val cut = maxOf(window.lastIndexOf('\\n'), window.lastIndexOf(". "), window.lastIndexOf("، "))
            val at = if (cut > MAX_CHARS / 2) cut + 1 else MAX_CHARS
            out += rest.substring(0, at).trim()
            rest = rest.substring(at)
        }
        if (rest.isNotBlank()) out += rest.trim()
        return out
    }

    /** @return the audio bytes and the content type, or null when it could not be fetched. */
    private suspend fun fetchAudio(context: Context, text: String, voiceId: String?, sid: String): Pair<ByteArray, String>? =
        withContext(Dispatchers.IO) {
            val key = appKey() ?: return@withContext null
            runCatching {
                val payload = JSONObject()
                    .put("text", text)
                    .put("sid", sid.take(40))
                    .put("vk", key)
                if (!voiceId.isNullOrBlank()) payload.put("voice", voiceId)
                val conn = URL(SPEAK_URL).openConnection() as HttpURLConnection
                conn.connectTimeout = TIMEOUT_MS
                conn.readTimeout = TIMEOUT_MS
                conn.requestMethod = "POST"
                conn.doOutput = true
                conn.setRequestProperty("Content-Type", "application/json")
                conn.setRequestProperty("Accept", "audio/*")
                try {
                    conn.outputStream.use { it.write(payload.toString().toByteArray()) }
                    val code = conn.responseCode
                    if (code == 400 && !voiceId.isNullOrBlank()) {
                        // voice_not_allowed: the server refused that id. Forget it
                        // and let the next request use the default, never the same id.
                        select(context, null, null)
                        return@runCatching null
                    }
                    if (code != 200) return@runCatching null
                    val type = conn.contentType.orEmpty()
                    val bytes = conn.inputStream.use { it.readBytes() }
                    if (bytes.isEmpty()) null else bytes to type
                } finally {
                    conn.disconnect()
                }
            }.getOrNull()
        }

    private fun play(context: Context, bytes: ByteArray, contentType: String): Boolean {
        val ext = when {
            contentType.contains("wav", true) -> "wav"
            contentType.contains("mpeg", true) || contentType.contains("mp3", true) -> "mp3"
            else -> "mp3"
        }
        return runCatching {
            stop()
            val file = File(context.cacheDir, "sufyan-voice.$ext")
            file.writeBytes(bytes)
            val mp = MediaPlayer()
            player = mp
            mp.setDataSource(file.absolutePath)
            mp.setOnCompletionListener { it.release() }
            mp.prepare()
            mp.start()
            true
        }.getOrDefault(false)
    }

    fun stop() {
        runCatching { player?.release() }
        player = null
    }

    /** The phone's own voice: no network, always available. */
    fun speakWithSystem(context: Context, text: String) {
        if (text.isBlank()) return
        var engine: TextToSpeech? = null
        engine = TextToSpeech(context.applicationContext) { status ->
            if (status == TextToSpeech.SUCCESS) {
                runCatching { engine?.language = Locale("ar") }
                engine?.speak(text, TextToSpeech.QUEUE_FLUSH, null, "sufyan-answer")
            }
        }
    }

    /** The bot's public voices, grouped. Empty until VOICES_URL is set or when the route fails. */
    suspend fun voices(): List<Voice> = withContext(Dispatchers.IO) {
        if (VOICES_URL.isBlank()) return@withContext emptyList()
        val key = appKey() ?: return@withContext emptyList()
        runCatching {
            val conn = URL(VOICES_URL).openConnection() as HttpURLConnection
            conn.connectTimeout = TIMEOUT_MS
            conn.readTimeout = TIMEOUT_MS
            conn.setRequestProperty("Accept", "application/json")
            conn.setRequestProperty("Authorization", "Bearer $key")
            val body = try {
                conn.inputStream.bufferedReader().use { it.readText() }
            } finally {
                conn.disconnect()
            }
            val root = JSONObject(body)
            val out = mutableListOf<Voice>()
            val groups: JSONArray = root.optJSONArray("groups") ?: JSONArray()
            for (g in 0 until groups.length()) {
                val group = groups.optJSONObject(g) ?: continue
                // The live route does return a "cloned" group. His own voice must
                // never be offered to anyone else, so it is dropped here whatever
                // the server sends: the server refuses those ids anyway.
                val groupId = group.optString("id")
                val label = group.optString("label").ifBlank { groupId }
                if (groupId.contains("clone", true) || label.contains("مستنسخ", true)) continue
                val list = group.optJSONArray("voices") ?: continue
                for (v in 0 until list.length()) {
                    val o = list.optJSONObject(v) ?: continue
                    val id = o.optString("id")
                    if (id.isBlank()) continue
                    if (id.startsWith("clone:") || o.has("owner") || o.optBoolean("clone")) continue
                    out += Voice(
                        id = id,
                        name = o.optString("name").ifBlank { id },
                        gender = o.optString("gender").ifBlank { null },
                        lang = o.optString("lang").ifBlank { null },
                        groupLabel = label,
                    )
                }
            }
            if (out.isEmpty()) {
                // Flat list fallback when the grouped view is absent.
                val flat: JSONArray = root.optJSONArray("voices") ?: JSONArray()
                for (v in 0 until flat.length()) {
                    val o = flat.optJSONObject(v) ?: continue
                    val id = o.optString("id")
                    if (id.isBlank()) continue
                    out += Voice(
                        id = id,
                        name = o.optString("name").ifBlank { id },
                        gender = o.optString("gender").ifBlank { null },
                        lang = o.optString("lang").ifBlank { null },
                        groupLabel = "",
                    )
                }
            }
            out
        }.getOrDefault(emptyList())
    }
}
'''



VOICES_SHEET_KT = '''package io.github.nanomuse.sufyan

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp

/**
 * SUFYAN: the voices his bot serves, with their language, plus the phone voice as
 * the first row so there is always something that works without a network.
 */
@androidx.compose.material3.ExperimentalMaterial3Api
@Composable
fun SufyanVoicesSheet(visible: Boolean, onDismiss: () -> Unit) {
    if (!visible) return
    val context = LocalContext.current
    var voices by remember { mutableStateOf<List<SufyanVoices.Voice>>(emptyList()) }
    var loading by remember { mutableStateOf(true) }
    var chosen by remember { mutableStateOf(SufyanVoices.selectedId(context)) }
    LaunchedEffect(Unit) {
        loading = true
        voices = SufyanVoices.voices()
        loading = false
    }
    ModalBottomSheet(onDismissRequest = onDismiss) {
        Column(
            Modifier
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(bottom = 24.dp),
        ) {
            Text(
                "الأصوات",
                style = MaterialTheme.typography.titleMedium,
                modifier = Modifier.padding(horizontal = 16.dp, vertical = 12.dp),
            )
            SufyanVoiceRow("صوت التيليفون", "بلا إنترنت", chosen == null) {
                SufyanVoices.select(context, null, null)
                chosen = null
            }
            if (loading) {
                Text("كنجيب الأصوات…", modifier = Modifier.padding(16.dp))
            } else if (voices.isEmpty()) {
                Text(
                    "ما قدرتش نجيب الأصوات. غادي نهدر بصوت التيليفون.",
                    modifier = Modifier.padding(16.dp),
                )
            } else {
                voices.forEach { voice ->
                    val detail = listOfNotNull(
                        voice.lang,
                        voice.gender,
                        voice.groupLabel.ifBlank { null },
                    ).joinToString(" · ")
                    SufyanVoiceRow(voice.name, detail, chosen == voice.id) {
                        SufyanVoices.select(context, voice.id, voice.name)
                        chosen = voice.id
                    }
                }
            }
        }
    }
}

@Composable
private fun SufyanVoiceRow(
    title: String,
    subtitle: String,
    selected: Boolean,
    onClick: () -> Unit,
) {
    // The screen reader hears the name, the language, and whether it is the
    // current choice in one go, because he cannot see the tick.
    val spoken = if (selected) {
        "مختار، " + title + (if (subtitle.isNotBlank()) "، " + subtitle else "")
    } else {
        title + (if (subtitle.isNotBlank()) "، " + subtitle else "")
    }
    Column(
        Modifier
            .fillMaxWidth()
            .clickable { onClick() }
            .semantics { contentDescription = spoken }
            .padding(horizontal = 16.dp, vertical = 12.dp),
    ) {
        Text(
            if (selected) "✓ " + title else title,
            style = MaterialTheme.typography.bodyLarge,
        )
        if (subtitle.isNotBlank()) {
            Text(subtitle, style = MaterialTheme.typography.bodySmall)
        }
    }
}
'''

# ------------------------------------------------------------- the listen button
# One speaker button under every assistant answer, inside the bubble wrapper the
# chat already uses for each text block, so it appears once per answer and needs
# no change in the message list. Tapping it speaks through his voices; the phone
# voice takes over when the network or the server does not answer.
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
BUBBLE_NEW = """    androidx.compose.foundation.layout.Column(
        modifier = Modifier.fillMaxWidth().padding(vertical = 2.dp),
    ) {
        Box(modifier = Modifier.fillMaxWidth(), contentAlignment = Alignment.TopStart) {
            Box(
                modifier = Modifier
                    .widthIn(max = 340.dp)
                    .clip(RoundedCornerShape(20.dp))
                    // The assistant's pill: a touch off the canvas, both themes.
                    .background(ChatColors.assistantBubble)
                    .padding(horizontal = 14.dp, vertical = 10.dp),
            ) {
                // SUFYAN: the relay sometimes answers with a canned line instead of
                // asking a model. Read as an answer it looks like the agent refusing
                // him. Say what happened and what to do instead.
                if (io.github.nanomuse.sufyan.SufyanRelay.isRefusal(rawText)) {
                    androidx.compose.material3.Text(
                        text = io.github.nanomuse.sufyan.SufyanRelay.LABEL,
                        style = androidx.compose.material3.MaterialTheme.typography.bodyMedium,
                    )
                } else {
                    content()
                }
            }
        }
        if (!io.github.nanomuse.sufyan.SufyanRelay.isRefusal(rawText)) SufyanListenButton(rawText)
    }
}

/**
 * SUFYAN: listen under an answer. Reads the block in his voices; if the server
 * does not answer, the phone voice speaks instead, with no dialog.
 */
@Composable
private fun SufyanListenButton(rawText: String) {
    val context = LocalContext.current
    val scope = androidx.compose.runtime.rememberCoroutineScope()
    if (rawText.isBlank()) return
    androidx.compose.material3.TextButton(
        onClick = {
            scope.launch {
                runCatching { io.github.nanomuse.sufyan.SufyanVoices.speak(context, rawText) }
            }
        },
    ) {
        // A word, not an icon: the screen reader says it plainly.
        androidx.compose.material3.Text("سمع الجواب", color = ChatColors.secondaryText)
    }
"""


def listen_button() -> None:
    f = JAVA / "io" / "github" / "nanomuse" / "ui" / "chat" / "NmHomeChrome.kt"
    if not f.exists():
        missing.append("NmHomeChrome.kt")
        return
    text = f.read_text(encoding="utf-8")
    if "SufyanListenButton" in text:
        return
    if BUBBLE_OLD not in text:
        missing.append("NmHomeChrome.kt: NmAssistantBubble changed upstream")
        return
    text = text.replace(BUBBLE_OLD, BUBBLE_NEW, 1)
    if "import kotlinx.coroutines.launch" not in text:
        text = text.replace(
            "import androidx.compose.ui.unit.dp",
            "import androidx.compose.ui.unit.dp\nimport kotlinx.coroutines.launch",
            1,
        )
    write(f, text)


# --------------------------------------------------------- his name, on screen
# The home header shows the Soul name, which is upstream's name on a fresh
# install. This build shows his name there instead of depending on it.
def his_name() -> None:
    f = JAVA / "io" / "github" / "nanomuse" / "ui" / "home" / "NanoMuseHome.kt"
    if not f.exists():
        missing.append("NanoMuseHome.kt")
        return
    text = f.read_text(encoding="utf-8")
    if "SUFYAN: his name" in text:
        return
    old = '    val agentName = soul.name.trim().ifEmpty { stringResource(R.string.app_name) }'
    if old not in text:
        missing.append("NanoMuseHome.kt: agentName line moved")
        return
    write(f, text.replace(
        old,
        "    // SUFYAN: his name, not the Soul default, on the home header.\n"
        "    val agentName = stringResource(R.string.app_name)",
        1,
    ))

# ---------------------------------------------------- right-to-left, guaranteed
# Forcing the locale is not the same as forcing the layout: a screen that builds
# its own configuration, or a Compose subtree that reads the direction from the
# platform, can still come out left-to-right. He is blind, so a wrong direction
# would never be reported. Two hard guarantees instead of one inference:
#   1. the Compose theme provides LayoutDirection.Rtl to everything under it
#   2. the window's decor view is set to RTL, covering the non-Compose screens
def force_rtl() -> None:
    theme = JAVA / "com" / "openminis" / "app" / "ui" / "theme" / "Theme.kt"
    if theme.exists():
        text = theme.read_text(encoding="utf-8")
        old = "        CompositionLocalProvider(LocalChatPalette provides chatPalette, content = content)"
        new = (
            "        CompositionLocalProvider(\n"
            "            LocalChatPalette provides chatPalette,\n"
            "            // SUFYAN: right-to-left everywhere, independent of the locale.\n"
            "            androidx.compose.ui.platform.LocalLayoutDirection provides\n"
            "                androidx.compose.ui.unit.LayoutDirection.Rtl,\n"
            "            content = content,\n"
            "        )"
        )
        if "SUFYAN: right-to-left everywhere" not in text:
            if old in text:
                write(theme, text.replace(old, new, 1))
            else:
                missing.append("Theme.kt: MinisTheme CompositionLocalProvider changed upstream")
    else:
        missing.append("Theme.kt")

    activity = JAVA / "com" / "openminis" / "app" / "MainActivity.kt"
    if activity.exists():
        text = activity.read_text(encoding="utf-8")
        anchor = "        super.onCreate(savedInstanceState)\n"
        if "SUFYAN: the window itself is right-to-left" not in text:
            if anchor in text:
                write(activity, text.replace(
                    anchor,
                    anchor
                    + "        // SUFYAN: the window itself is right-to-left, so even a screen\n"
                    + "        // that ignores the locale cannot come out left-to-right.\n"
                    + "        window.decorView.layoutDirection = android.view.View.LAYOUT_DIRECTION_RTL\n",
                    1,
                ))
            else:
                missing.append("MainActivity.kt: super.onCreate anchor moved")
    else:
        missing.append("MainActivity.kt")

# ------------------------------------------------------------- RTL on every phone
# The activities read their locale through LocaleWrap. Upstream returns the base
# context unchanged on Android 13+ and follows the saved preference below that.
# This build is Arabic-only, so wrap on every version and ignore both.
LOCALE_OLD = """    fun wrap(base: Context): Context {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) return base
        val code = base
            .getSharedPreferences(PREF_APPEARANCE, Context.MODE_PRIVATE)
            .getString(KEY_LANGUAGE, "")
            .orEmpty()
"""
LOCALE_NEW = """    fun wrap(base: Context): Context {
        // SUFYAN: Arabic and right-to-left only, on every Android version.
        val code = "ar"
"""


def locale_wrap() -> None:
    f = JAVA / "com" / "openminis" / "app" / "i18n" / "LocaleWrap.kt"
    if not f.exists():
        missing.append("LocaleWrap.kt")
        return
    text = f.read_text(encoding="utf-8")
    if "SUFYAN: Arabic and right-to-left only" in text:
        return
    if LOCALE_OLD not in text:
        missing.append("LocaleWrap.kt: wrap() changed upstream")
        return
    write(f, text.replace(LOCALE_OLD, LOCALE_NEW, 1))


NM_AR = {
    "nm_tab_chat": "الدردشة",
    "nm_tab_ideas": "أفكار",
    "nm_tab_goals": "أهداف",
    "nm_tab_library": "المكتبة",
    "nm_tab_feed": "الجديد",
    "nm_more": "زيادة",
    "nm_open_drawer": "الدردشات",
    "nm_drawer_main_chat": "الدردشة الرئيسية",
    "nm_drawer_side_chats": "دردشات جانبية",
    "nm_drawer_all_chats": "كل الدردشات",
    "nm_drawer_empty_title": "بدا دردشة جانبية",
    "nm_drawer_empty_body": "الدردشات الجانبية طريقة باش تنظّم الهضرة ديالك حسب الموضوع.",
    "nm_drawer_search": "قلّب",
    "nm_drawer_new_chat": "دردشة جانبية جديدة",
    "nm_drawer_settings": "الإعدادات",
    "nm_drawer_untitled": "دردشة جديدة",
    "nm_drawer_set_main": "خليها الدردشة الرئيسية",
    "nm_status_waiting": "كنتسناك",
    "nm_status_replying": "كنكتب الجواب",
    "nm_status_on": "كنخدم على: %1$s",
    "nm_status_working": "كنخدم",
    "nm_chat_menu_rename": "بدّل سمية الدردشة",
    "nm_chat_menu_model": "النموذج",
    "nm_naming_title": "عطيني سمية",
    "nm_naming_custom": "شي حاجة أخرى…",
    "nm_naming_placeholder": "كتب سمية هنا",
    "nm_about_build": "هاد البناء",
    "nm_about_license": "الرخصة",
    "nm_about_upstream": "مبني على OpenMinis 1.13",
    "nm_about_upstream_detail": "GPL-3.0 · معدّل من 2026-09-24 · الكود على GitHub",
    "nm_about_trademark": "ماشي تابع لـMeta",
    "nm_about_trademark_detail": "Muse علامة مسجلة ديال Meta Platforms. المشروع الأصلي مشروع حر ومستقل.",
    "nm_goal_cat_health": "الصحة",
    "nm_goal_cat_relationships": "العلاقات",
    "nm_goal_cat_finance": "المال",
    "nm_goal_cat_career": "الخدمة",
    "nm_goal_cat_interests": "الاهتمامات",
    "nm_goal_cat_productivity": "الإنتاجية",
    "nm_goal_cat_other": "أخرى",
    "nm_star_title": "نجمة فGitHub كتعاون",
    "nm_star_action": "حط نجمة فGitHub",
    "nm_star_later": "ماشي دابا",
    "nm_star_done": "ديجا حطيت نجمة",
    'nm_home_not_ready': 'شوية، الدردشة مازال كتحمل.',
    'nm_star_signed_in': 'مرحبا. التطبيق مجاني ومفتوح المصدر: مساعد شخصي لأي واحد كيستعملو. إلا عجبك، نجمة فGitHub كتعاون اللي موراك يلقاه.',
    'nm_star_days_used_week': 'سيمانة مع التطبيق. إلا ولّى عندو بلاصة فنهارك، نجمة فGitHub كتعاون اللي موراك يلقاه.',
    'nm_star_days_used_month': 'شهر مع التطبيق. إلا ولّى جزء من روتينك، نجمة فGitHub كتقول للناس يستاهل التجربة.',
    'nm_star_goal_done': 'وصلت للهدف. إلا عاونك التطبيق، نجمة فGitHub كتقولها لللي كيبنيوه.',
    'nm_star_new_look': 'وجه جديد، مرسوم ليك. إلا عجبك فين ماشي التطبيق، نجمة فGitHub كتعاون ناس أخرين يلقاوه.',
    'nm_star_exhausted': 'الحصة المجانية كملات. شكرا على هاد الطريق. إلا كان التطبيق يستاهل، نجمة فGitHub كتخليه باين للناس.',
    'nm_goals_title': 'الأهداف',
    'nm_goals_tracking': 'المتابعة',
    'nm_goals_tracking_empty': 'مازال ما كاين شي حاجة كتتبع',
    'nm_goals_routines': 'الروتين',
    'nm_goals_routines_empty': 'مازال ما كاين شي حاجة مبرمجة. الروتين حاجة كنديرها ليك فساعة معينة، كل نهار ولا فالنهار اللي كتختار.',
    'nm_goals_create': 'دير هدف',
    'nm_goals_create_body': 'ختار نوع وقول لي الهدف اللي فبالك. غادي نصاوبو خطة مع بعض ونحسنوها كل ما تقدمت.',
    'nm_goal_sheet_title': 'دير هدف %1$s',
    'nm_goal_sheet_body1': 'أولا غادي نصاوبو الهدف مع بعض فالدردشة. غادي نسولك شي أسئلة باش نفهم شنو بغيت بالضبط.',
    'nm_goal_sheet_body2': 'ملي يتحدد، غادي نتبع التقدم ديالك هنا.',
    'nm_goal_sheet_go': 'بدا',
    'nm_goal_create_message': 'بغيت ندير هدف %1$s.',
    'nm_goal_check_task_label': 'تتبع الهدف: %1$s',
    'nm_goal_daily_at': 'كيتتبع كل نهار مع %1$s',
    'nm_goal_cadence_next': '%1$s · اللي موراها %2$s',
    'nm_goal_no_check_yet': 'أول تتبع بعد شي دقيقة',
    'nm_goal_open_chat': 'حل المحادثة',
    'nm_goal_check_now': 'تتبع دابا',
    'nm_goal_pause': 'وقّف التتبع',
    'nm_goal_resume': 'كمّل التتبع',
    'nm_goal_delete': 'حيّد الهدف',
    'nm_goal_delete_confirm': 'تحيّد هاد الهدف؟ المحادثة ديالو كتبقى فالدردشات.',
    'nm_goal_status_paused': 'موقّف',
    'nm_goal_status_done': 'كمل',
    'nm_goal_card_created': 'الهدف تصاوب',
    'nm_goal_card_open': 'شوفو فالأهداف',
    'nm_goal_update_card_title': 'تحديث الهدف',
    'nm_goal_update_on_track': 'ماشي مزيان',
    'nm_goal_update_attention': 'كيحتاج انتباه',
    'nm_goal_check_prompt': 'وقتاش نتبع هاد الهدف: %1$s',
    'nm_goal_first_check': 'أول مرة: %1$s',
    'nm_a11y_own_clip_preview': 'معاينة المقطع ديالك',
    'nm_settings_no_model': 'مازال ما كاين نموذج',
    'nm_settings_no_model_sub': 'زيد مزوّد وختار النماذج ديالو',
    'nm_settings_change_model': 'بدّل',
    'nm_settings_version': 'سفيان اكس باور %1$s (%2$d)',
    'nm_model_switched': 'تبدّل لـ%1$s فهاد الدردشة',
    'nm_model_switched_sticky': 'تبدّل لـ%1$s؛ الدردشات الجديدة غادي يستعملوه حتى هي',
    'nm_composer_placeholder': 'الرسالة',
    'nm_profile_online': 'متصل',
    'nm_profile_edit': 'عدّل',
    'nm_profile_change_avatar': 'بدّل الصورة',
    'nm_profile_edit_name': 'بدّل السمية',
    'nm_profile_avatar_studio': 'ستوديو الصور…',
    'nm_profile_change_avatar_prefill': '"بدّل الصورة ديالك لـ"',
    'nm_profile_pane_activity': 'النشاط',
    'nm_profile_pane_approvals': 'الموافقات',
    'nm_profile_pane_daily': 'اليومي',
    'nm_profile_pane_soul': 'الشخصية والذاكرة',
    'nm_profile_today': 'اليوم',
    'nm_profile_yesterday': 'البارح',
    'nm_profile_activity_empty': 'مازال شي حاجة اليوم. اللي كتطلب واللي كيدير الوكيل كيبان هنا.',
    'nm_profile_approvals_empty': 'ما كاين حتى موافقة دائمة. ملي تجاوب «دائما سمح» على خطوة خطيرة، كتبان هنا وتقدر تحيدها.',
    'nm_profile_approvals_always': 'دائما مسموح',
    'nm_profile_always_allowed': 'دائما مسموح · %1$s',
    'nm_profile_manage_permissions': 'سيّر الأذون',
    'nm_profile_daily_empty': 'مازال ما كاين روتين. طلب من الوكيل شي حاجة «كل صباح» وغادي تبان هنا.',
    'nm_profile_manage_routines': 'سيّر الروتين',
    'nm_profile_card_soul': 'الشخصية',
    'nm_profile_card_memory': 'الذاكرة',
    'nm_profile_handle_with_care': 'تعامل معاها بحذر',
    'nm_models_title': 'النماذج',
    'nm_models_intro': 'شنو كيدير كل نموذج. كل سطر كيحل قائمة؛ المزوّدين اللي زدت كيبانو هنا.',
    'nm_models_chat_title': 'الدردشة',
    'nm_models_chat_sub': 'النموذج اللي كيهدر معاك.',
    'nm_models_hands_title': 'تشغيل الشاشة',
    'nm_models_hands_sub': 'كيشوف الشاشة وكيدير ليك. كيحتاج نموذج كيشوف الصور.',
    'nm_models_image_title': 'صنع الصور',
    'nm_models_image_sub': 'صور الوجه ديالك والصور اللي كتطلب.',
    'nm_models_video_title': 'صنع المقاطع',
    'nm_models_video_sub': 'مقاطع قصيرة.',
    'nm_models_chat_applies': 'كيتطبق على الدردشة الرئيسية والدردشات الجديدة؛ الدردشة الجانبية كتبقى على النموذج ديالها.',
    'nm_models_media_more': 'خيارات زيادة للصور والمقاطع',
    'nm_models_media_more_sub': 'كتب سمية نموذج، شوف شنو كيتوقف بلا كل نموذج، ولا شوف أشمن نماذج فيديو كيقبلها المفتاح.',
    'nm_models_cloud_switch': 'استعمل نماذج nanoMuse Cloud',
    'nm_models_cloud_on_sub': 'nanoMuse Cloud واحد من المصادر ديال السطور اللي تحت؛ اللي كيدور عليه كيتحسب من الحصة ديالك.',
    'nm_models_cloud_off_sub': 'مطفي، ما كيدورش شي حاجة على nanoMuse Cloud إلا إلا دوزت «استعمل nanoMuse Cloud هاد المرة». كتبقى مسجل الدخول للمزامنة.',
    'nm_models_cloud_off_refused': 'زيد مزوّد ديالك أولا؛ وnanoMuse Cloud مطفي، ما كاين شي حاجة أخرى تقدر تجاوب.',
    'nm_chat_no_model': 'ما كاين حتى نموذج يقدر يجوب دابا. ختار واحد من الإعدادات › النماذج.',
    'nm_models_auto': 'تلقائي',
    'nm_models_auto_currently': 'دابا %1$s',
    'nm_models_show_more': 'وري %1$d زيادة',
    'nm_models_search': 'قلّب على نموذج',
    'nm_models_search_clear': 'نقّي البحث',
    'nm_models_no_match': 'ما كاين حتى نموذج كيوافق',
    'nm_a11y_show_password': 'وري كلمة السر',
    'nm_a11y_hide_password': 'خبي كلمة السر',
    'nm_a11y_avatar_candidate': 'الاختيار %1$d',
    'nm_a11y_share_card': 'البطاقة %1$d',
    'nm_a11y_add': 'زيد',
    'nm_a11y_mark_done': 'علّمها كملت',
    'nm_a11y_mark_not_done': 'علّمها ما كملتش',
    'nm_a11y_done': 'كمل',
    'nm_a11y_not_done': 'ما كملش',
    'nm_a11y_like': 'عجبني',
    'nm_a11y_unlike': 'ما عجبنيش',
    'nm_a11y_liked': 'معجبني',
    'nm_a11y_not_liked': 'ماشي معجبني',
    'nm_a11y_post_details': 'تفاصيل المنشور',
    'nm_chat_background_title': 'خلفية الدردشة',
    'nm_chat_background_footer': 'لكل الدردشات فهاد التيليفون. الألوان كتبدل مع الوضع الفاتح والغامق. ختار «افتراضي» باش ترجع.',
    'nm_chat_background_default': 'افتراضي',
    'nm_chat_background_warm': 'دافي',
    'nm_chat_background_blue': 'زرق',
    'nm_chat_background_green': 'خضر',
    'nm_chat_background_purple': 'موف',
    'nm_chat_in_progress': 'خدمة كتدور',
    'nm_chat_checkin_setting': 'صيفط لي على الالتزامات ديال اليوم والتحديثات',
    'nm_chat_checkin_body': 'دكرتي هاد الخطة لليوم:\\n«%1$s»\\n\\nكيفاش ماشية؟ واش كاين شي حاجة نقدر نعاونك فيها؟',
    'nm_chat_setup_failed': 'ما قدرتش نوجد هاد الرسالة. شوف واش المحادثة مازال كاينة والتيليفون فيه بلاصة.',
    'nm_voice_input_button_title': 'زر الإدخال بالصوت',
    'nm_voice_input_button_sub': 'مطفي فالأصل؛ استعمل الإملاء ديال الكيبورد، ولا شعلو باش يبان زر الصوت.',
    'nm_table_fullscreen_title': 'الجدول',
    'nm_table_fullscreen_open': 'شوف الجدول بكامل الشاشة',
    'nm_table_landscape': 'دير الشاشة أفقية',
    'nm_table_portrait': 'دير الشاشة عمودية',
    'nm_table_close': 'سد',
    'nm_table_copy': 'نسخ',
    'nm_composer_expand': 'كبّر المحرر',
    'nm_composer_collapse': 'صغّر المحرر',
    'nm_composer_send': 'صيفط',
    'nm_composer_enqueue': 'زيد فالطابور',
    'nm_risk_channel_name': 'الموافقات',
    'nm_risk_channel_description': 'ملي الوكيل كيحتاج موافقتك والتطبيق فالخلفية.',
    'nm_risk_allow_once': 'سمح مرة وحدة',
    'nm_risk_allow_session': 'سمح فهاد الدردشة',
    'nm_risk_allow_always': 'دائما سمح لـ%1$s',
    'nm_risk_deny': 'رفض',
    'nm_risk_title_destructive': 'تسمح لـ%1$s يحيّد فـ%2$s؟',
    'nm_risk_title_destructive_generic': 'تسمح لـ%1$s يحيّد هادشي؟',
    'nm_risk_title_outbound': 'تسمح لـ%1$s يصيفط لـ%2$s؟',
    'nm_risk_title_outbound_generic': 'تسمح لـ%1$s يصيفط هادشي؟',
    'nm_risk_title_money': 'تسمح لـ%1$s يخلص فـ%2$s؟',
    'nm_risk_title_money_generic': 'تسمح لـ%1$s يدير عملية خلاص؟',
    'nm_risk_title_warning': 'تسمح لـ%1$s يشغل هاد الأمر الخطير؟',
    'nm_risk_desc_shell_destructive': '%1$s باغي يشغل أمر كيحيّد ملفات فـ%2$s.',
    'nm_risk_desc_shell_destructive_generic': '%1$s باغي يشغل أمر كيحيّد ملفات.',
    'nm_risk_desc_shell_outbound': '%1$s باغي يشغل أمر كيصيفط لـ%2$s.',
    'nm_risk_desc_shell_outbound_generic': '%1$s باغي يشغل أمر كيصيفط معطيات للبرا.',
    'nm_risk_desc_shell_money': '%1$s باغي يشغل أمر كيبان بحال خلاص فـ%2$s.',
    'nm_risk_desc_shell_money_generic': '%1$s باغي يشغل أمر كيبان بحال خلاص.',
    'nm_risk_desc_browser': '%1$s باغي يدوس على «%2$s» فـ%3$s.',
    'nm_risk_desc_warning': 'هاد الأمر %1$s. الموافقات المحفوظة ما كتغطيهش.',
    'nm_risk_warn_wipes': 'كيحيّد %1$s بالكامل',
    'nm_risk_warn_disk': 'كيمس القرص مباشرة',
    'nm_risk_warn_system': 'كيطفي ولا كيعاود يشعل النظام',
    'nm_risk_warn_perms': 'كيخلي الملفات مفتوحة للجميع',
    'nm_risk_warn_force_push': 'كيدير force push فوق التاريخ البعيد',
    'nm_risk_warn_fork_bomb': 'fork bomb',
    'nm_risk_warn_pipe_sh': 'كيصب التحميل مباشرة فالصدفة',
    'nm_risk_target_workspace': 'مساحة الخدمة',
    'nm_risk_target_shared': 'المجلد المشترك',
    'nm_risk_needs_approval': 'كيحتاج موافقة',
    'nm_risk_elsewhere': '%1$s كيتسناك فالموافقة فدردشة أخرى',
    'nm_risk_view': 'شوف',
    'nm_risk_queued': '%1$d زيادة كيتسناو',
    'nm_risk_preview_shell': 'الأمر',
    'nm_risk_preview_browser': 'الصفحة',
    'nm_risk_class_destructive': 'حيّد',
    'nm_risk_class_outbound': 'صيفط',
    'nm_risk_class_money': 'خلّص',
    'nm_risk_class_install': 'ثبّت',
    'nm_risk_remember_money': 'عقلها وشغّلها فالمرة الجاية فـ%1$s',
    'nm_risk_remember_money_note': 'تأكد بقفل الشاشة. الخلاص فهاد التطبيق ولا الموقع غادي يدور بلا كارطة من بعد.',
    'nm_risk_remember_money_needs_lock': 'باش تعقل الخلاص، حط قفل الشاشة أولا (الإعدادات ← الأمان).',
    'nm_risk_lock_title': 'تأكد بلي نتي نتي',
    'nm_risk_lock_subtitle': 'سفيان اكس باور غادي يعقل موافقات الخلاص لـ%1$s ويشغلها بلا ما يسول.',
    'nm_risk_remembered_toast': 'تعقلات · شوف الإعدادات ← الأذون باش تحيدها',
    'nm_risk_tier_highest': 'كيدور بلا سؤال · الخلاص',
    'nm_risk_tier_confirm': 'معقولة من الكارطة · الحذف والإرسال',
    'nm_risk_tier_notice': 'كيدور ومن بعد كيقول ليك · التثبيت',
    'nm_risk_desc_screen': '%1$s باغي يدوس على «%2$s» فـ%3$s.',
    'nm_risk_preview_screen': 'فالشاشة',
    'nm_risk_desc_on_computer': 'فالحاسوب «%1$s»، ماشي فهاد التيليفون.',
    'nm_risk_preview_computer': 'الأمر فالحاسوب',
    'nm_risk_title_device': 'تسمح لـ«%1$s» يشغل هاد التيليفون؟',
    'nm_risk_desc_device': '«%1$s»، جهاز آخر فالحساب ديالك، باغي %2$s فهاد التيليفون. اللي مكتوب تحت هو بالضبط شنو طلب.',
    'nm_risk_preview_device': 'شنو طلب الجهاز',
    'nm_risk_title_scheduled': 'تسمح لـ%1$s يدير هاد الخطوة على «%2$s»؟',
    'nm_risk_desc_scheduled': 'المهمة المبرمجة «%1$s» كتدور على «%2$s» وكتسنى جوابك. الخطوة كتدور تما، ماشي هنا.',
    'nm_risk_desc_scheduled_app': 'المهمة المبرمجة «%1$s» كتدور على «%2$s» وباغية تدير شي حاجة فـ%3$s. كتسنى جوابك.',
    'nm_risk_preview_scheduled': 'الخطوة فالحاسوب',
    'nm_risk_allow_task': 'دائما فهاد المهمة',
    'nm_risk_task_remembered_toast': 'تحفظات على «%1$s»: هاد المهمة ما غاديش تعاود تسول تما.',
    'nm_risk_preview_show_all': 'وري كلشي (%1$d سطر)',
    'nm_risk_preview_show_less': 'وري أقل',
    'nm_risk_class_remote': 'تحكم من بعيد',
    'nm_risk_decline_reason': 'علاش رفضتي (اختياري)',
    'nm_risk_previous_decline': 'السبب اللي فات: %1$s',
    'nm_hands_title': 'اليدين',
    'nm_hands_on': 'شاعل',
    'nm_hands_off': 'مطفي',
    'nm_hands_this_phone': 'هاد التيليفون',
    'nm_hands_intro': 'للتطبيقات اللي ما عندهاش API، كيستعمل التيليفون بحالك: تصويرة، ومن بعد دقات وكتابة وسحب.',
    'nm_hands_switch': 'خلي الوكيل يستعمل الشاشة',
    'nm_hands_switch_footer': 'ملي كيخدم، كبسولة فوق الشاشة كتوريك كل خطوة وزر التوقف. كلمات السر والأكواد كتكتبها نتي.',
    'nm_hands_preview_show': 'شوف الشاشة',
    'nm_hands_preview_hide': 'خبي الشاشة',
    'nm_hands_preview_pause': 'وقّف مؤقتا',
    'nm_hands_preview_resume': 'كمّل',
    'nm_hands_handoff_phone': 'خودها فالتيليفون',
    'nm_hands_handoff_unavailable': 'الصفحة الأصلية ما قدرتش تنتقل لشاشة التيليفون. حل التطبيق باش تكمل.',
    'nm_hands_handed_over': 'التطبيق ولّى فشاشة التيليفون ديالك. تقدر تكمل من هاد الخطوة.',
    'nm_hands_preview_wait': 'كنتسنا الشاشة فالخلفية',
    'nm_hands_wireless_title': 'إعداد الشاشة فالخلفية',
    'nm_hands_wireless_settings': 'حل إعدادات التيليفون',
    'nm_hands_wireless_prepare': 'تصل بالواي فاي وحل خيارات المطور، ومن بعد شعل التنقيح اللاسلكي.',
    'nm_hands_wireless_pair_help': 'فالتنقيح اللاسلكي، دوس على «إقران الجهاز برمز». خلي ديك النافذة مفتوحة.',
    'nm_hands_wireless_connect_help': 'دخل البورت اللي مورا النقطتين فصفحة التنقيح اللاسلكي.',
    'nm_hands_wireless_auto_port': 'خليه خاوي باش نقلب على البورت فهاد التيليفون.',
    'nm_hands_wireless_code': 'رمز الإقران ب6 أرقام',
    'nm_hands_wireless_pair': 'اقرن هاد التيليفون',
    'nm_hands_wireless_port_missing': 'دخل البورت اللي كيبان فالتيليفون وعاود جرّب.',
    'nm_hands_wireless_paired': 'تقرن. غادي نحاول نتصل ملي يلزم.',
    'nm_hands_wireless_pair_error': 'الإقران فشل. حل رمز جديد وشوف البورت.',
    'nm_hands_wireless_connect_error': 'ما قدرتش نتصل. شوف التنقيح اللاسلكي والبورت.',
    'nm_hands_wireless_notification': 'دخل الرمز من إشعار',
    'nm_hands_wireless_notification_help': 'حل رمز الإقران ديال النظام، ومن بعد جاوب هنا ب6 أرقام.',
    'nm_hands_wireless_notification_disabled': 'الإشعارات ما كايناش. سمح بيهم ولا دخل الرمز هنا.',
    'nm_hands_wireless_notification_again': 'ما وصلش رمز صحيح. بدا إشعار آخر ولا دخل الرمز هنا.',
    'nm_hands_wireless_forget': 'نسى هاد الإقران',
    'nm_hands_wireless_forget_hint': 'هادشي كيحيّد المفتاح المحفوظ. تقدر تاني تحيّد التطبيق من الأجهزة المقترنة.',
    'nm_hands_wireless_forget_error': 'ما قدرتش نحيّد الإقران. عاود جرّب.',
    'nm_hands_background_screen': 'الشاشة فالخلفية',
    'nm_hands_background_detail': 'استعمل تطبيق واحد فشاشة منفصلة وقت اللي كتستعمل التيليفون.',
    'nm_hands_background_unsupported': 'كيحتاج أندرويد 14 ولا أكثر وتيليفون كيقدر يحل تطبيقات فشاشة ثانية.',
    'nm_hands_background_input_rejected': 'أندرويد ما قدرش يصيفط الإدخال للتطبيق فالخلفية. خودها فالتيليفون.',
    'nm_hands_background_protected': 'هاد الشاشة كتحتاج انتباهك. حل التطبيق بيدك.',
    'nm_hands_background_secret': 'حل التطبيق ودخل المعلومات الخاصة بيدك.',
    'nm_hands_status_off': 'مطفي؛ الوكيل غادي يقول ليك ملي تحتاج الشاشة',
    'nm_hands_status_ready': 'واجد',
    'nm_hands_status_missing': 'شاعل، ولكن شي حاجة ناقصة',
    'nm_hands_status_working': 'كيخدم فالشاشة دابا',
    'nm_hands_stop_run': 'وقّف اللي كيدير',
    'nm_hands_section_needs': 'شنو كيحتاج',
    'nm_hands_needs_footer': 'خدمة الوصولية كتاخد التصويرة وكتدار الحركات.',
    'nm_hands_need_a11y': 'خدمة الوصولية',
    'nm_hands_need_a11y_fix': 'شعل سفيان اكس باور فإعدادات الوصولية',
    'nm_hands_need_overlay': 'العرض فوق التطبيقات',
    'nm_hands_need_overlay_fix': 'سمح بيها باش تبان الكبسولة اللي فيها التوقف',
    'nm_hands_need_model': 'نموذج كيشوف الصور',
    'nm_hands_need_model_fix': 'زيد مزوّد فيه نموذج كيشوف الصور، بحال qwen-vl ولا gpt-4o',
    'nm_hands_need_android': 'أندرويد 11 ولا أكثر',
    'nm_hands_need_android_sub': 'هاد التيليفون قديم؛ التصاور ما كايناش للخدمة.',
    'nm_hands_need_on': 'شاعل',
    'nm_hands_need_granted': 'مسموح',
    'nm_hands_need_ok': 'واجد',
    'nm_hands_need_set_up': 'إعداد',
    'nm_hands_section_model': 'نموذج اليدين',
    'nm_hands_model_footer': 'كل خطوة كتصيفط تصويرة لهاد النموذج؛ إعداد بوحدو غير نموذج الدردشة.',
    'nm_hands_why_chosen': 'مختار هنا',
    'nm_hands_why_default': 'الافتراضي ديال اليدين بالمفتاح ديالك',
    'nm_hands_why_chat': 'نموذج الدردشة اللي ختارتي',
    'nm_hands_why_group': 'الأول فالمجموعة الافتراضية اللي كيشوف',
    'nm_hands_why_menu': 'نموذج الشاشة ديال nanoMuse Cloud',
    'nm_hands_why_vision_group': 'مجموعة الرؤية ديالك',
    'nm_hands_why_any': 'النموذج الشاعل الوحيد اللي كيشوف',
    'nm_hands_section_rules': 'كيفاش كيتصرف',
    'nm_hands_rule_ladder': 'الشاشة كتجي فالآخر: مهارة، أمر، ولا المتصفح أولا.',
    'nm_hands_rule_secrets': 'عمره ما كيكتب كلمات السر ولا الأكواد ولا الكارطات؛ كيعطيك التيليفون.',
    'nm_hands_rule_approvals': 'الخلاص والإرسال والنشر والحذف كيتسنى موافقتك.',
    'nm_hands_rule_stop': 'التوقف دائما فالشاشة؛ ما كاين شي حاجة كتكمل من بعد.',
    'nm_hands_rule_screenshots': 'تصويرة كل خطوة كتبقى مع المحادثة وكتصيفط غير للنموذج ديالك.',
    'nm_hands_step': 'الخطوة %1$d',
    'nm_hands_looking': 'كنشوف الشاشة…',
    'nm_hands_stop': 'وقّف',
    'nm_hands_continue': 'كمّل',
    'nm_hands_open': 'حل',
    'nm_hands_your_turn': 'دورك',
    'nm_hands_your_turn_detail': 'دير هاد الجزء بيدك، ومن بعد دوس «كمّل».',
    'nm_hands_protected_screen': 'هاد الشاشة محمية وما كتقراش. كمّل هاد الجزء بيدك ودوس «كمّل».',
    'nm_hands_secret_field': 'خانة كلمة سر ولا رمز: عمرها بيدك ودوس «كمّل».',
    'nm_hands_approval_title': 'كنتسنا موافقتك',
    'nm_hands_approval_detail': 'دوس على «%1$s»: أكد فالتطبيق (غادي يطلب قفل الشاشة).',
    'nm_hands_approval_here': 'تدوس على «%1$s»؟',
    'nm_hands_allow_once': 'سمح',
    'nm_hands_deny': 'رفض',
    'nm_hands_fx_tap': 'دوس',
    'nm_hands_fx_tap_target': 'دوس على «%1$s»',
    'nm_hands_fx_double_tap': 'دوس مرتين',
    'nm_hands_fx_double_tap_target': 'دوس مرتين على «%1$s»',
    'nm_hands_fx_hold': 'بقى دايس',
    'nm_hands_fx_hold_target': 'بقى دايس على «%1$s»',
    'nm_hands_fx_swipe': 'سحب',
    'nm_hands_fx_scroll_up': 'طلع',
    'nm_hands_fx_scroll_down': 'هبط',
    'nm_hands_fx_scroll_left': 'سير لليسار',
    'nm_hands_fx_scroll_right': 'سير لليمين',
    'nm_hands_fx_type': 'كتب «%1$s»',
    'nm_hands_fx_enter': 'دخل',
    'nm_hands_fx_back': 'رجع',
    'nm_hands_fx_home': 'الرئيسية',
    'nm_hands_fx_open': 'حل %1$s',
    'nm_hands_fx_wait': 'تسنى %1$d ثانية',
    'nm_hands_why_chat_provider': 'الافتراضي ديال اليدين من مزوّد الدردشة',
    'nm_hands_replay_title': 'تاريخ الشاشة',
    'nm_hands_replay_empty': 'مازال ما كاين شي تسجيل.',
    'nm_hands_replay_no_steps': 'ما تسجلت حتى خطوة فهاد الدور.',
    'nm_hands_replay_foreground': 'شاشة التيليفون',
    'nm_hands_replay_unfinished': 'ما كملش',
    'nm_hands_replay_no_image': 'ما تسجلت حتى تصويرة لهاد الخطوة.',
    'nm_hands_replay_partial': 'كنوري الجزء المتوفر من هاد التسجيل.',
    'nm_hands_replay_previous': 'اللي فات',
    'nm_hands_replay_pause': 'وقّف مؤقتا',
    'nm_hands_replay_type': 'دخل النص',
    'nm_hands_replay_observed': 'الشاشة تشافت',
    'nm_hands_replay_open': 'شوف تسجيل الشاشة',
    'nm_hands_wireless_intro': 'تبع هاد الخطوات باش تقرن التطبيق مع التيليفون لمهام الشاشة فالخلفية.',
    'nm_hands_wireless_success': 'الشاشة فالخلفية واجدة.',
    "nm_setup_title": "مرحبا بيك ف سفيان اكس باور",
    "nm_setup_step_models": "ختار النماذج",
    "nm_setup_step_models_sub": "النماذج اللي كيقدم المزوّد ديالك كايبانو هنا؛ ختار حتى ل ثلاثة",
    "nm_setup_step_start": "تعرّف على %1$s",
    "nm_setup_step_start_sub": "أول هضرة: كيسولك شنو نسميك وكيختار سمية ليه",
    "nm_setup_continue": "كمّل",
    "nm_setup_start": "بدا",
    "nm_setup_skip_models": "تخطّي دابا",
    "nm_setup_fine_print": "المفتاح ديالك كيبقى ف هاد التيليفون، وكيتصيفط غير للمزوّد اللي خترتي.",
    "nm_setup_learn_more": "عرف زيادة",
    "nm_setup_settings": "الإعدادات",
    "nm_setup_own_key": "عندي المفتاح ديالي",
    "nm_setup_source_title": "شنو هو النموذج اللي كيجاوب؟",
    "nm_setup_source_sub": "الحساب ديالك كيجيب معاه نموذج. تقدر تزيد المفتاح ديالك حتى هو وتبدّل فأي وقت.",
    "nm_setup_source_cloud": "استعمل نموذج السحابة",
    "nm_setup_source_cloud_sub": "DeepSeek للدردشة و Qwen لليدين، مع استعمال مجاني لكل حساب كيخلّصو المطوّر. ما كاين ما تعدّ.",
    "nm_setup_source_own_sub": "OpenAI و Anthropic و DeepSeek و Bailian وغيرهم من اللي كيخدمو بنفس طريقة OpenAI. المفتاح كيبقى ف هاد التيليفون.",
    "nm_setup_source_fine_print": "بجوج ما كايتنافسوش: نموذج السحابة كيبقى موجود، وكل مجموعة نماذج كتختار بوحدها.",
    "nm_setup_password_title": "حط كلمة السر",
    "nm_setup_password_sub": "الحساب ديالك دخل. بكلمة السر، الحواسيب والتيليفونات الأخرى كيدخلو دغيا بلا ما يتسناو كود.",
    "nm_setup_password_set": "حط كلمة السر",
    "nm_setup_password_fine_print": "اختياري. تقدر تحطها ولا تبدّلها من بعد ف الحساب.",
    "nm_welcome_tagline": "وكيل شخصي كيخدم ف التيليفون وف كل الأجهزة ديالك.",
    "nm_welcome_email": "دخل (بلا فلوس)",
    "nm_welcome_fine_print": "حساب وحد كيجمع الأجهزة ديالك وكيمشي بنموذج مجاني؛ ما كايتخلّص والو. تقدر تزيد المفتاح ديالك من بعد.",
    "nm_welcome_feat_chat": "دردشة، تصاور، فيديو",
    "nm_welcome_feat_chat_sub": "نموذج قوي، توليد التصاور والفيديو، أدوات، مهارات وذاكرة، ف التيليفون ديالك",
    "nm_welcome_feat_hands": "اليدين: كيستعمل التيليفون ديالك",
    "nm_welcome_feat_hands_sub": "كيحجز الطران، كيطلب الماكلة، كيقلّب ف شي تطبيق؛ نتا كتشوف، وتقدر توقّفو فأي وقت",
    "nm_welcome_feat_reach": "الوصول: الحواسيب ديالك، من هنا",
    "nm_welcome_feat_reach_sub": "ثبّت nanoMuse Desktop ف Mac ولا Windows ولا Linux، دخل بنفس الحساب، وعطيه الخدمة من التيليفون",
    "nm_welcome_notice": "سفيان اكس باور مشروع بلا ربح: بلا فلوس، للأبد. النموذج كيجي مع استعمال مجاني كيخلّصو المطوّر؛ من بعد، المفتاح ديالك. ما كايتزار والو؛ اللي كيتخزّن موضّح ف سياسة الخصوصية، والتحكم ف البيانات ف الإعدادات ديالك.",
    "nm_welcome_hands_title": "خلّيه يستعمل التيليفون ديالك",
    "nm_welcome_hands_sub": "بجوج أذونات كيقدر يحل التطبيقات، يدق ويكتب عليك. كبسولة فيها كل خطوة وزر «وقّف» كتبقى ف الشاشة؛ الدخول وكلمات السر والأكواد ديالك أنت.",
    "nm_welcome_hands_turn_on": "شعّل",
    "nm_welcome_skip": "تخطّي دابا",
    "nm_welcome_hands_fine_print": "كلشي كيخدم بلا هاد الأذونات. كاينين ف الإعدادات ← اليدين فأي وقت بغيتي.",
    "nm_welcome_meet_fine_print": "قبل أي حاجة ما كتقدرش ترجع (مسح، تصيفيط، خلاص) كيوقّف ويسولك الأول.",
    "nm_welcome_own_key": "استعمل المفتاح ديالك عوض هادشي",
}

# The screens behind the tabs: the feed he can open, the library, the model pages and
# the ways to pay for a model. Same rules: Darija, placeholders untouched, product and
# protocol names left in Latin, no key dropped.
NM_AR.update({
    "nm_library_artifacts": "الملفات",
    "nm_library_media": "الميديا",
    "nm_library_empty_artifacts_title": "ما زال ما تصاوب والو",
    "nm_library_empty_artifacts_body": "الوثائق والجداول والصفحات اللي كنكتب ليك غادي يبانو هنا.",
    "nm_library_empty_media_title": "ما زال ما كاين حتى ميديا",
    "nm_library_empty_media_body": "التصاور والتصويرات والتسجيلات اللي كندير غادي يبانو هنا.",
    "nm_library_from_shared": "مجلد مشترك",
    "nm_library_share": "شارك",
    "nm_library_share_failed": "ما قدرتش نشارك الملف.",
    "nm_library_open_chat": "حل الهضرة",
    "nm_library_menu_shared_folders": "مجلدات مشتركة",
    "nm_feed_session_title": "الجديد",
    "nm_feed_settings_title": "الجديد",
    "nm_feed_routine_label": "كتب الجديد",
    "nm_feed_prompt": "كتب الجديد ديال اليوم.",
    "nm_feed_default_preferences": "دير ليا جديد على اللي يهمني. خليه قصير ومباشر، ساهل يتقرا، بلا إثارة.",
    "nm_feed_intro_title": "على الجديد",
    "nm_feed_intro_desc": "منشورات قصيرة كيكتبهم ليك وكيلك من اللي كيتفكر: ملفات الذاكرة، آخر سيمانة من اليوميات، والأهداف ديالك. الجملة اللي لتحت هي اللي كتوجه كل منشور من دابا؛ بدّلها فأي وقت.",
    "nm_feed_edit": "بدّل",
    "nm_feed_got_it": "فهمت",
    "nm_feed_save": "سجّل",
    "nm_feed_routine_switch": "كتبو كل نهار",
    "nm_feed_routine_time": "كل نهار ف %1$s · دوس باش تبدّل",
    "nm_feed_routine_needs_model": "زيد نموذج الأول؛ الجديد كيكتبو وكيلك.",
    "nm_feed_write_now": "كتبو دابا",
    "nm_feed_generating": "كنكتب…",
    "nm_feed_discuss": "هضر عليه",
    "nm_feed_discuss_opener": "على هاد المنشور من الجديد ديالي:\n\n**%1$s**\n\n%2$s",
    "nm_feed_delete": "حيّد هاد المنشور",
    "nm_feed_info_type": "النوع",
    "nm_feed_info_written": "تكتب",
    "nm_feed_info_source": "من",
    "nm_feed_info_file": "الملف",
    "nm_feed_type_brief": "خبر",
    "nm_feed_type_reminder": "تذكير",
    "nm_feed_type_idea": "فكرة",
    "nm_feed_type_goal": "هدف",
    "nm_feed_type_memory": "ذاكرة",
    "nm_feed_type_note": "ملاحظة",
    "nm_feed_empty_title": "ما كاين والو ف الجديد",
    "nm_feed_empty_body": "ف %1$s الجديد كيقلّب على شي رابط بين الأهداف ديالك والملاحظات الجديدة. ملي كيلقى شي حاجة مفيدة، مسودة ولا لائحة ولا سؤال كيبان هنا.",
    "nm_feed_nothing_new": "ما كاين حتى حاجة جديدة نوجدها دابا.",
    "nm_feed_empty_how_title": "وجهو بجملة وحدة",
    "nm_feed_empty_how_body": "دوس على المسطرة اللي فوق على اليمين باش تقول ليا شنو بغيتي زيادة، ولا طفّي الروتين اليومي، ولا خليني نكتب أول نهار دابا.",
    "nm_feed_card_posted": "تزاد ف الجديد",
    "nm_feed_card_open": "حل",
    "nm_feed_part_morning": "الصباح",
    "nm_feed_part_afternoon": "العشية",
    "nm_feed_part_evening": "الليل",
    "nm_feed_limit_notice": "%1$d من منشورات اليوم ما دخلوش؛ الجديد كياخد 12 ف النهار",
    "nm_feed_use_recent_chats": "استعمل الدردشات الجديدة ف الجديد",
    "nm_feed_recent_chats_hint": "كيستعمل الرسائل الجديدة اللي كتكتب ف هاد التيليفون ملي يكون شاعل. الدردشات المحمية ما كايتحسبوش.",
    "nm_media_title": "نماذج التصاور والفيديو",
    "nm_media_intro": "ثلاثة نماذج، وكل واحد كيتختار بوحدو: نموذج الدردشة اللي كتهضر معاه، نموذج التصاور للوجه والتصاور، ونموذج الفيديو اللي كيحرّك الوجه. مفتاح واحد ديال Alibaba Cloud Model Studio كيكفي للثلاثة.",
    "nm_media_section_chat": "نموذج الدردشة",
    "nm_media_chat_footer": "مجموعة النماذج الافتراضية. كل هضرة، والجديد، والروتين اليومي كيدوزو عليها.",
    "nm_media_section_image": "نموذج التصاور",
    "nm_media_image_footer": "تبديل الوجه، والأربع اختيارات، والوضعيات، وأي تصويرة كتطلب ف الدردشة. اللائحة هي اللي كيقدم المزوّد ديالك لهاد المفتاح، مفلترة على النماذج اللي كترسم. Alibaba Cloud Model Studio: qwen-image-3.0 (كيرسم وكيدير الوضعيات؛ ¥0.18 للتصويرة) ولا tier Pro. OpenAI: gpt-image-1. أي مزوّد فيه endpoint التصاور ديال OpenAI كيخدم.",
    "nm_media_image_off": "حتى كيتحط واحد، الوجه ما كايتبدلش وما كايناش تصاور. الوكيل غادي يقولها ليك إلا طلبتي.",
    "nm_media_need_model": "كتب سمية النموذج لتحت",
    "nm_media_section_video": "نموذج الفيديو",
    "nm_media_video_footer": "كيحرّك الوجه (مقطع قصير كيدور لكل حالة) وأي مقطع كتطلبو. Alibaba Cloud Model Studio: wan2.2-i2v-flash (منصوح بيه، ¥0.10 ف الثانية ف 480P)، ولا نموذج Wan آخر ولا MiniMax/MiniMax-H3؛ اللائحة كتوري اللي هاد المفتاح كيقدر يستعمل، وكل واحد خاصو يتفعّل من الكارت ديالو ف console ديال Model Studio. الحساب بالثانية ديال الفيديو؛ الوجه كياخد أربع مقاطع ديال شي ثواني.",
    "nm_media_video_off": "اختياري. بلا واحد، الوجه كيبقى واقف وما كايناش مقاطع.",
    "nm_media_video_off_option": "بلا نموذج فيديو",
    "nm_media_not_set": "ما محطوطش",
    "nm_media_ready": "واجد",
    "nm_media_add_provider": "زيد مزوّد",
    "nm_media_animate": "حرّك الوجه من بعد التبديل",
    "nm_media_animate_sub": "%1$d مقاطع ديال %2$d ثانية، واحد لكل حالة، كايترسمو ف الخلفية ملي تكمل الوضعيات",
    "nm_media_clips_title": "مقاطع الوجه الحالي: %1$d من %2$d",
    "nm_media_clips_sub": "هز الراس ف الراحة، كورة بلورية ف الانتظار، نجوم ملي يفرح، حاسوب ملي كيخدم",
    "nm_media_clips_make": "دير",
    "nm_media_clips_redo": "عاود",
    "nm_media_clips_running": "كنرسم…",
    "nm_media_models_on": "النماذج على %1$s",
    "nm_media_recommended": "منصوح بيه",
    "nm_media_checking": "كنشوف شنو من نموذج هاد المفتاح كيقدر يستعمل…",
    "nm_media_recheck": "عاود شوف",
    "nm_media_image_none_found": "ما لقيت حتى نموذج تصاور ف هاد المزوّد. كتب واحد لتحت، ولا عاود شوف ملي يدخل المفتاح.",
    "nm_media_video_none_found": "حتى نموذج فيديو ما جاوب لهاد المفتاح. كتب واحد لتحت، ولا عاود شوف.",
    "nm_media_other_model": "سمية نموذج أخرى",
    "nm_ways_title_out": "الاستعمال المجاني كمل.",
    "nm_ways_title_warn": "قريب يكمل: باقي ¥%1$s من ¥%2$s.",
    "nm_ways_title_paused": "الاستعمال المجاني موقّف مؤقتا ف هاد الريلاي، ماشي كمل.",
    "nm_ways_paused_sub": "اللي باقي كيبقى كيما هو؛ والطرق اللي لتحت كتخدم دابا.",
    "nm_ways_sub": "جوج طرق شاعلين؛ الدخول ديالك والأجهزة ديالك كيبقاو خدامين ف كل الحالات.",
    "nm_ways_key_title": "استعمل المفتاح ديال النموذج ديالك",
    "nm_ways_key_guide": "دليل خطوة بخطوة",
    "nm_ways_region_cn": "Alibaba Cloud Bailian الأول: مفتاح واحد كيكفي للدردشة والشاشة والتصاور والمقاطع، وكيسجّل الحسابات من الصين. كل مزوّد لتحت كيقول شنو كيغطي.",
    "nm_ways_region_global": "OpenRouter ولا OpenAI الأول: مفتاح واحد، بزاف من النماذج، خلّص على قد ما كتستعمل. كل مزوّد لتحت كيقول شنو كيغطي.",
    "nm_ways_add": "زيد",
    "nm_ways_add_named": "زيد %1$s",
    "nm_ways_get_key": "جيب مفتاح",
    "nm_ways_sign_in": "دخل",
    "nm_ways_more": "مزوّدين زيادة",
    "nm_ways_less": "مزوّدين قل",
    "nm_ways_sub_title": "اشتراك كتخلّصو من قبل",
    "nm_ways_sub_body": "خطة ChatGPT ولا Claude ولا Kimi تقدر تدخل بيها هنا عوض المفتاح. كتغطي الدردشة والشاشة، ماشي التصاور والمقاطع.",
    "nm_ways_chatgpt_note": "شروط OpenAI كتسمح باستعمال خطة ChatGPT داخل Codex ديال OpenAI؛ تطبيقات أخرى تقطع ليهم هاد الوصول من قبل (OpenCode، يناير 2026). إلا حبس، المفتاح ديال API كيخدم.",
    "nm_ways_invite_title": "عيّط لصاحبك: +¥%1$s ليك و+¥%2$s ليه، ملي الشخص الجديد اللي سجّل بالرابط ديالك يدير أول طلب.",
    "nm_ways_invite_share": "شارك الرابط",
    "nm_ways_invite_copy": "نسخ الرابط",
    "nm_ways_title_day": "حصة اليوم من الاستعمال المجاني كملت.",
    "nm_ways_day_sub": "كتخرج مع النهار الجديد؛ والطرق اللي لتحت كتخدم دابا.",
    "nm_ways_local_title": "نموذج ديالك نتا",
    "nm_ways_local_body": "%1$s ف حاسوب ديالك: زيدو بالعنوان ديالو. خاص هاد التيليفون يوصل لداك الحاسوب (نفس الشبكة، ولا tunnel).",
    "nm_ways_computer_title": "الحاسوب ديالك",
    "nm_ways_computer_body": "كتب @ وسمية الحاسوب ف الدردشة؛ الدور كيدوز تماك، بالمزوّدين اللي محطوطين فيه.",
    "nm_ways_devices": "الأجهزة",
})

# The drawer's own rows: devices, the computer, sync, and the face clip. These sit one
# tap from the chat, so they are read before the cloud pages.
NM_AR.update({
    "nm_own_clip_title": "المقطع ديالك",
    "nm_own_clip_body": "فيديو قصير ديالك كيتشغّل كوجه ف الراحة، وباقي الحالات كيرجعو ليه. MP4 ولا MOV بفيديو H.264، حتى 15 ثانية و30 MB؛ كيتشغّل بلا صوت وكيدور.",
    "nm_own_clip_on": "المقطع ديالك شاعل وكيتشغّل ف كل الحالات؛ الصور المرسومة كايبانو فين كتستعمل تصويرة. «الوجه الافتراضي» كيحيّدو.",
    "nm_own_clip_local": "المقطع كيبقى ف هاد التيليفون. ما كايتصيفطش ل nanoMuse Cloud وما كايتزامنش مع الأجهزة الأخرى.",
    "nm_own_clip_choose": "ختار مقطع",
    "nm_own_clip_replace": "بدّل المقطع",
    "nm_own_clip_default": "الوجه الافتراضي",
    "nm_own_clip_mood_remove": "حيّد",
    "nm_own_clip_menu": "المقطع ديالك…",
    "nm_own_clip_preview_title": "معاينة",
    "nm_own_clip_preview_body": "هكا كيتشغّل كوجه: بلا صوت، كيدور، ومقصوص على الدائرة.",
    "nm_own_clip_use": "استعمل",
    "nm_own_clip_refused_format": "هاد الملف ما كايتستعملش هنا. ختار MP4 ولا MOV بفيديو H.264، حتى 15 ثانية و30 MB.",
    "nm_own_clip_refused_long": "هاد المقطع كيدوم %1$d ثانية. الحد هو 15 ثانية، و30 MB.",
    "nm_own_clip_refused_large": "هاد المقطع %1$s. الحد هو 30 MB، و15 ثانية.",
    "nm_own_clip_unreadable": "ما قدرتش نقرا المقطع. جرب واحد آخر.",
    "nm_pc_title": "الحواسيب",
    "nm_pc_none_short": "والو",
    "nm_pc_intro": "قولها هنا، وكتدار ف الحاسوب ديالك: أمر، ملف، صفحة ف المتصفح، شي نظرة على الشاشة، ولا خدمة كاملة ل nanoMuse اللي تماك. التيليفون هو اللي كيسوق الحاسوب، عمرها ماشي العكس؛ وكل موافقة كتتقرر هنا الأول.",
    "nm_pc_hub_title": "الطريق الساهل: nanoMuse Desktop، نفس الحساب",
    "nm_pc_hub_body": "ثبّت nanoMuse Desktop ف الحاسوب ودخل بحساب هاد التيليفون؛ كيبان ف «الحساب ← الأجهزة» ف شي ثواني.",
    "nm_pc_hub_download": "جيب nanoMuse Desktop",
    "nm_pc_hub_account": "الحساب والأجهزة",
    "nm_pc_section_paired": "الحواسيب ف هاد الحساب",
    "nm_pc_none": "ما زال ما كاين حتى حاسوب",
    "nm_pc_none_footer": "حتى يدخل حاسوب بهاد الحساب، الوكيل غادي يقولها ليك ملي تكون الخدمة ف الحاسوب ديالك.",
    "nm_pc_paired_footer": "دوس على حاسوب باش تشوف واش كيجاوب. الحاسوب اللي ما كايبانش هنا غالبا دخل بحساب آخر؛ والإشارة اللي فوق هي اللي خاصك.",
    "nm_pc_last_seen": "تشاف %1$s",
    "nm_pc_offline": "ماشي متصل",
    "nm_pc_online": "متصل",
    "nm_pc_account_none": "هاد التيليفون ما زال ما دخلش ل nanoMuse Cloud؛ دخل الأول، ومن بعد الحاسوب بنفس الحساب.",
    "nm_pc_account_hint": "هاد التيليفون داخل ب %1$s؛ الحاسوب خاصو يدخل بنفس الحساب.",
    "nm_pc_checking": "كنشوف…",
    "nm_pc_answering": "%1$s كيجاوب",
    "nm_pc_not_answering": "%1$s ما كيجاوبش. واش nanoMuse Desktop مازال خدام تماك؟",
    "nm_hub_remote_reason": "%1$s يقدر يخدم على هاد التيليفون",
    "nm_hub_channel": "رسائل من الأجهزة ديالك",
    "nm_hub_service_channel": "متصل بالأجهزة ديالك",
    "nm_hub_service_title": "nanoMuse · كتوصل ليه من الأجهزة ديالك",
    "nm_hub_service_connecting": "كنتوصل ب nanoMuse Cloud…",
    "nm_hub_service_alone": "ما كاين حتى جهاز آخر متصل دابا",
    "nm_hub_service_stop": "طفّي",
    "nm_hub_task_from": "خدمة من %1$s",
    "nm_hub_task_prefix": "هادي طلبوها من %1$s، واحد من الأجهزة الأخرى ديال المستعمل. ديرها ف هاد التيليفون وجاوب بلغة المستعمل.",
    "nm_hub_session_title": "من %1$s",
    "nm_hub_service_alone_short": "غير هادا",
    "nm_devices_title": "الأجهزة",
    "nm_devices_intro": "كل جهاز داخل ف هاد الحساب (هاد التيليفون، الحواسيب ديالك، Web console) يقدر يطلب من الآخرين حوايج، ف أي شبكة.",
    "nm_devices_join": "كتوصل ليه من الأجهزة ديالك",
    "nm_devices_join_sub": "كيخلي هاد التيليفون متصل باش الأجهزة الأخرى يقدرو يطلبو منو. إشعار هادي كيبان ملي يكون شاعل.",
    "nm_devices_remote_control": "خلي الأجهزة الأخرى يخدمو على هاد التيليفون",
    "nm_devices_remote_control_sub": "Shell، ملفات، شاشة وخدمات لوكيل هاد التيليفون. ملي تطفي، هاد التيليفون مازال كيشوف الآخرين ويقدر يخدم عليهم.",
    "nm_devices_name": "سمية هاد التيليفون",
    "nm_devices_connected": "متصل",
    "nm_devices_connecting": "كنتوصل…",
    "nm_devices_off": "مطفي",
    "nm_devices_none": "ما كاين حتى جهاز آخر. ف الحاسوب ديالك، ثبّت nanoMuse Desktop ودخل بنفس الحساب؛ كيبان هنا ف شي ثواني.",
    "nm_devices_online": "متصل",
    "nm_devices_offline": "ماشي متصل",
    "nm_devices_web": "Web console",
    "nm_devices_web_sub": "حل %1$s ف أي متصفح، دخل بنفس الحساب، وسوق الأجهزة ديالك من تماك.",
    "nm_devices_web_copy": "نسخ الرابط",
    "nm_devices_web_copied": "الرابط تنسخ",
    "nm_devices_forget": "نسّي",
    "nm_devices_forget_sub": "حيّد هاد الجهاز من اللائحة. كيرجع ملي يدخل بهاد الحساب.",
    "nm_devices_how": "ف الدردشة، غير سول: «ف الماك ديالي، وريني مجلد التنزيلات»، «قول لل PC ديالي يبني المشروع ويصيفط ليا اللوغ». الموافقات كايبانو ف هاد التيليفون.",
    "nm_hub_err_disconnected": "ماشي متصل بال hub دابا.",
    "nm_hub_err_timeout": "الحاسوب ما جاوبش ف الوقت.",
    "nm_hub_err_device_offline": "داك الحاسوب ماشي متصل.",
    "nm_hub_err_busy": "الحاسوب مشغول بدورة أخرى؛ عاود من بعد شوية.",
    "nm_hub_err_not_controllable": "هاد الجهاز ما كايتطلبش منو يدير حوايج.",
    "nm_hub_err_unknown_agent": "داك الوكيل ديال الكود ماشي ف الحاسوب.",
    "nm_hub_err_no_session": "داك الجلسة ما بقاتش ف الحاسوب.",
    "nm_hub_err_unknown_action": "الحاسوب كيشغّل nanoMuse قديم ما كيعرفش هاد العملية.",
    "nm_hub_err_bad_key": "تخرجت من الريلاي؛ عاود دخل.",
    "nm_hub_err_generic": "الحاسوب ما قدرش يديرها.",
    "nm_devices_refused": "الريلاي رفض؛ عاود دخل",
    "nm_devices_paused": "موقّف من الريلاي",
    "nm_devices_notifications_hint": "سمح بالإشعارات باش التيليفون يبقى كيتوصل ف الخلفية.",
    "nm_sync_title": "زامن الدردشات بين الأجهزة ديالي",
    "nm_sync_caption": "تاريخ الدردشة ديالك كيتزامن عبر nanoMuse Cloud باش كل جهاز يوري نفس الدردشات.",
    "nm_sync_media_title": "زامن التصاور والميديا",
    "nm_sync_media_sub": "شاعل من الأصل. كيزامن التصاور والتصويرات والصوت والفيديو ف الدردشات بين الأجهزة. طفّيه باش يتزامن غير النص وسميات الملفات.",
    "nm_sync_sign_in": "دخل باش تزامن",
    "nm_sync_on_toast": "شاعل. الدردشات ديال هاد التيليفون كايتصيفطو.",
    "nm_sync_off_toast": "مطفي. اللي كان محفوظ تمسح.",
    "nm_sync_delete": "امسح الدردشات المتزامنة",
    "nm_sync_delete_sub": "كيمسح نص الدردشات ديالك من nanoMuse Cloud. كل جهاز كيبقى فيه اللي عندو؛ والتزامن كيبقى شاعل.",
    "nm_sync_delete_confirm": "الدردشات اللي محفوظة ف nanoMuse Cloud كايتحيدو. الدردشات ف الأجهزة ديالك كتبقى كيما هي.",
    "nm_sync_deleted": "الدردشات المتزامنة تمسحو.",
    "nm_sync_from": "من %1$s",
    "nm_sync_attachment_note": "[مرفق %1$s، كيبقى ف الجهاز اللي تصاوب فيه]",
    "nm_sync_side_title": "زامن حتى الدردشات الجانبية",
    "nm_sync_side_sub": "مطفي: الدردشات الجانبية كتبقى ف هاد الجهاز. شاعل: الدردشات الجانبية ديال هاد الجهاز كتمشي للحساب، واللي عند الأجهزة الأخرى كيجيو هنا.",
    "nm_sync_working": "%1$s كيخدم…",
    "nm_sync_working_step": "%1$s كيخدم: %2$s",
    "nm_sync_waiting": "%1$s كيتسناك",
    "nm_devices_ask": "سول هاد الجهاز",
    "nm_devices_ask_hint": "دوس على جهاز متصل باش تكتب ليه من الدردشة: الرسالة كتبدا ب @ وسميتو، وداك الجهاز كيدير الخدمة.",
})

# The rest of the drawer: the agent's own files, data controls, the coding agents on his
# computers, and the connectors page.
NM_AR.update({
    "nm_sysfiles_title": "ملفات النظام",
    "nm_sysfiles_sort_name": "السمية",
    "nm_sysfiles_sort_recent": "تبدّلو قريب",
    "nm_sysfiles_sort_toggle": "بدّل الترتيب",
    "nm_sysfiles_open_memory": "حل الذاكرة",
    "nm_sysfiles_footer": "هاد الملفات ديال الوكيل: شكون هو، شنو كيعرف عليك، شنو كيتفكر، شنو كيكتب ليك، وإمتا كيصحى. كاينين ف تخزين التيليفون ديالك؛ الوكيل كيقراهم وكيبدّلهم من الshell ديالو تحت /var/minis/memory، ونتا تقدر تبدّل أي حاجة هنا.",
    "nm_sysfile_about_lead": "على هاد الملف.",
    "nm_sysfile_about_soul": "هادي شخصية الوكيل: القيم والعادات اللي كيحاول يمسكها ف كل هضرة، وسميتو، والأسلوب اللي كيجاوب بيه. كتبدا من قالب كيجي مع nanoMuse؛ والوكيل يقدر يحسّنها مع الوقت وكيقول ليك ملي يديرها. تقدر تبدّلها فأي وقت. هاد الملاحظة ماشي جزء من الملف.",
    "nm_sysfile_about_user": "الوكيل كيخلي هاد الملف كملاحظات ديالو عليك: سميتك، كيف بغيتي يتسمى بيك، المنطقة الزمنية ديالك، والسياق اللي كيحتاجو باش يكون مفيد، بحال شنو كتخدم عليه. كيعمّرو مع الوقت من الدردشات ديالك وكيقراه ف بداية كل هضرة. كيعكس الفهم الحالي ديال الوكيل، إذن يقدر يكون ناقص ولا قديم. تقدر تبدّل أي حاجة هنا، والوكيل غادي يتبع اللي كتكتب. هاد الملاحظة ماشي جزء من الملف.",
    "nm_sysfile_about_memory": "ملاحظات دايمة كيخليها الوكيل بين الدردشات: الحوايج اللي تستاهل التذكّر، بكلامو هو، وزيادة أي حاجة جبتيها من وكيل آخر. اليوميات نهار بنهار كاينة حداها ف مجلد الذاكرة. كيتقرا ف بداية كل هضرة ملي تكون الذاكرة شاعلة. هاد الملاحظة ماشي جزء من الملف.",
    "nm_sysfile_about_feed": "فقرة وحدة كتوجه الجديد: شنو بغيتي زيادة، شنو تتخطى، وشحال خاص المنشور يكون طويل. الروتين اليومي ديال الجديد كيقراها قبل ما يكتب. هاد الملاحظة ماشي جزء من الملف.",
    "nm_sysfile_about_heartbeat": "إمتا كيصحى الوكيل بوحدو: كل روتين وكل تشييك على الأهداف، مع الوقت ديالو وكيفاش داز آخر دور. كايتولّد من الروتينات، إذن هنا كيتقرا غير؛ بدّلهم من «الأهداف ← الروتينات». هاد الملاحظة ماشي جزء من الملف.",
    "nm_sysfile_edit": "بدّل",
    "nm_sysfile_copy": "نسخ المحتوى",
    "nm_sysfile_share": "شارك",
    "nm_sysfile_copied": "تنسخ",
    "nm_sysfile_edit_hint": "كتب %1$s ب Markdown. العناوين والنقط كيتقراو مزيان؛ وخلّي الأسرار برا.",
    "nm_sysfile_saved": "تسجّل",
    "nm_sysfile_empty": "ما كاين والو هنا.",
    "nm_sysfile_empty_editable": "ما كاين والو هنا. دوس على القلم باش تكتبو، ولا خلي الوكيل يعمّرو ملي كتهضر.",
    "nm_data_title": "التحكم ف البيانات",
    "nm_data_improve": "عاون ف تحسين nanoMuse",
    "nm_data_why": "ملي يكون شاعل، النشاط ديالك يقدر يتستعمل باش يعاون ف تحسين تجربة nanoMuse وجودة الخدمة. تقدر تطفّيه ولا تمسح السجلات فأي وقت.",
    "nm_data_off_title": "تطفّي «عاون ف تحسين nanoMuse»؟",
    "nm_data_off_confirm": "ملي تطفّيه، الحساب ديالك كيدوز من استعمال بلا حدود للاستعمال المجاني المحدود. تقدر ترجعو شاعل فأي وقت. تطفّيه بحال هكاك؟",
    "nm_data_off_action": "طفّي",
    "nm_data_keep_on": "خليه شاعل",
    "nm_data_record_why": "nanoMuse Cloud كيخلي كل دور من الدردشات ديالك مع النماذج ديالو كامل كسجل ديال الحساب: شنو مشى للنموذج، شنو جاوب، الأدوات وشنو رجعو، والتصاور كملفات. من نسخة 1.0.7، حتى الأدوار اللي كايتجاوبو بالمفتاح ديالك كيدخلو معاه. هادي بياناتك: غير الأجهزة ديالك واللي كيشغّل الريلاي كيقدرو يقراوها.",
    "nm_data_record_held": "السجل فيه %1$d دور ديال هاد الحساب (%2$d بمفاتيح ديالك)، مع %3$d تصويرة.",
    "nm_data_record_empty": "السجل ما فيه والو من هاد الحساب مازال.",
    "nm_data_record_keep_days": "هاد الريلاي كيخلي الدور %1$d يوم.",
    "nm_data_record_keep_forever": "كيبقى حتى تمسحو.",
    "nm_data_default_on": "الحسابات الجديدة كتبدا وهو شاعل.",
    "nm_data_default_off": "الحسابات الجديدة كتبدا وهو مطفي.",
    "nm_data_kept": "%1$d دور محفوظ حتى دابا.",
    "nm_data_on_toast": "شاعل. تقدر تطفّيه من هنا فأي وقت.",
    "nm_data_off_toast": "مطفي.",
    "nm_data_delete": "امسح السجلات المحفوظة",
    "nm_data_delete_sub": "كيحيّد السجلات المحفوظة ديال هاد الحساب من السيرفر.",
    "nm_data_delete_confirm": "السجلات المحفوظة ديالك غادي تتحيد من السيرفر. هادشي ما كايتعاودش.",
    "nm_data_deleted": "تمسح: %1$d دور من السجل، %2$d ملف، %3$d دور تدريب.",
    "nm_data_deleted_simple": "السجلات المحفوظة تمسحو.",
    "nm_data_sign_in": "دخل ل nanoMuse Cloud باش تستعملو.",
    "nm_data_privacy": "سياسة الخصوصية",
    "nm_data_status_on": "شاعل",
    "nm_data_status_off": "مطفي",
    "nm_data_turns": "%1$d دور",
    "nm_coding_title": "وكلاء الكود",
    "nm_coding_intro": "Cursor و Codex و Claude Code ف الحواسيب ديالك: الجلسات ديالهم، آخر جواب، ورسالة لأي واحد فيهم، من هنا. حتى حاجة من عندهم ما كتنسخ ل التيليفون.",
    "nm_coding_no_computer": "ما كاين حتى حاسوب فيه وكيل كود متصل. شغّل nanoMuse ف الحاسوب اللي فيه Cursor ولا Codex ولا Claude Code، داخل بهاد الحساب.",
    "nm_coding_account_hint": "هاد التيليفون داخل ب %1$s؛ الحاسوب خاصو يستعمل نفس الحساب.",
    "nm_coding_refresh": "جدّد",
    "nm_coding_all": "الكل",
    "nm_coding_new": "بدا حاجة جديدة",
    "nm_coding_new_with": "هضرة جديدة مع %1$s",
    "nm_coding_workspace": "مجلد المشروع ف الحاسوب",
    "nm_coding_workspace_hint": "الوكيل كيخدم داخل هاد المجلد. خليه خاوي باش يستعمل الافتراضي ديال الحاسوب.",
    "nm_coding_start": "بدا",
    "nm_coding_sessions": "الجلسات الجديدة",
    "nm_coding_no_sessions": "ما كايناش جلسات ف هاد الحاسوب مازال.",
    "nm_coding_untitled": "بلا سمية",
    "nm_coding_running": "كيخدم",
    "nm_coding_send_hint": "رسالة ل %1$s…",
    "nm_coding_continue_new_hint": "تصاوبت ف IDE: كتكمّل كدردشة جديدة ف نفس المجلد…",
    "nm_coding_send": "صيفط",
    "nm_coding_stop": "وقّف",
    "nm_coding_working": "كيخدم…",
    "nm_coding_tools": "%1$d نداء أداة",
    "nm_coding_failed": "فشل: %1$s",
    "nm_coding_stopped": "توقّف.",
    "nm_coding_fresh_hint": "هضرة جديدة مع %1$s. أول رسالة ديالك كتبداها ف الحاسوب.",
    "nm_coding_no_transcript": "ما كاين والو يتقرا ف هاد الجلسة مازال.",
    "nm_coding_installed": "مثبّت",
    "nm_coding_not_installed": "ماشي مثبّت",
    "nm_connectors_title": "الموصّلات",
    "nm_connectors_intro": "خلي الوكيل يدخل للخدمات اللي كتستعمل. كل واحدة هي سيرفر MCP بعيد ديال الشركة نفسها؛ الأغلبية كيدخلو بالحساب اللي عندك، وشوية كيطلبو مفتاح. الخدمة المتصلة هي سيرفر MCP الوكيل يقدر يستعملو ف أي دردشة.",
    "nm_connectors_connected_n": "%1$d متصلين",
    "nm_connectors_manage": "دبّر ف MCP",
    "nm_connectors_connected": "متصل",
    "nm_connectors_needs_sign_in": "خاصو دخول",
    "nm_connectors_connect": "وصل",
    "nm_connectors_sign_in": "دخل",
    "nm_connectors_disconnect": "فصل",
    "nm_connectors_docs": "صفحة الشركة على هاد السيرفر",
    "nm_connectors_how_oauth": "كيدخل بحساب %1$s ديالك ف المتصفح؛ nanoMuse كيسجّل راسو عند الخدمة، إذن ما كاين ما تكتب. التوكن كيبقى ف هاد التيليفون.",
    "nm_connectors_how_key": "كيحتاج مفتاح من الخدمة: %1$s. كيتخزّن ف مدخل MCP ف هاد التيليفون غير.",
    "nm_connectors_how_none": "محلول للجميع؛ ما كاينش دخول.",
    "nm_connectors_how_auto": "كيشوف شنو كيحتاج السيرفر الأول: والو، ولا دخول، ولا مفتاح.",
    "nm_connectors_key_placeholder": "لصق المفتاح",
    "nm_connectors_own_title": "السيرفرات ديالك",
    "nm_connectors_own_row": "سيرفرات MCP",
    "nm_connectors_own_sub": "زيد سيرفر بالعنوان ولا بالأمر ديالو، ولا جيب ملف إعدادات JSON.",
    "nm_connectors_elsewhere_title": "ف الأجهزة الأخرى ديالك",
    "nm_connectors_elsewhere_sign_in": "متصل ف %1$s؛ دخل هنا باش تستعملو ف هاد التيليفون.",
    "nm_connectors_elsewhere_only": "متصل ف %1$s. ماشي ف كاطالوغ هاد التيليفون؛ زيدو ف «السيرفرات ديالك» إلا احتاجيتيه هنا.",
    "nm_connectors_elsewhere_device": "جهاز آخر",
    "nm_connectors_own_n": "%1$d ديالك · زيد بالعنوان ولا الأمر ولا JSON",
    "nm_connectors_how_client": "%1$s ما كيسجّلش التطبيقات بوحدو، إذن هادشي كياخد دقيقة ديال الإعداد مرة وحدة: دير OAuth app ديالك ف إعدادات المطوّرين ديالها، عطيها عنوان الرجوع اللي لتحت، ولصق client ID ديال التطبيق هنا (والسر ديالو، إلا كان). بجوج كيبقاو ف هاد التيليفون.",
    "nm_connectors_client_developer": "حل إعدادات المطوّرين ديال %1$s",
    "nm_connectors_client_redirect": "عنوان الرجوع (redirect) ديال التطبيق، دوس باش تنسخ:",
    "nm_connectors_client_copy": "نسخ",
    "nm_connectors_client_id": "OAuth client ID",
    "nm_connectors_client_secret": "OAuth client secret (إلا كان)",
    "nm_connectors_connected_sub": "متصل كسيرفر MCP «%1$s». الأدوات ديالو كاينين ف كل دردشة.",
    "nm_connectors_cat_work": "الخدمة",
    "nm_connectors_cat_talk": "الرسائل",
    "nm_connectors_cat_files": "الملفات",
    "nm_connectors_cat_dev": "التطوير",
    "nm_connectors_cat_data": "البيانات",
    "nm_connectors_cat_design": "التصميم",
    "nm_connectors_cat_money": "الفلوس",
    "nm_connectors_cat_search": "القلب والويب",
    "nm_connectors_cat_infra": "البنية التحتية",
    "nm_connectors_cat_misc": "زيادة",
})

# The error explainers, the network page, the sources he follows, the memory import,
# the avatar cost sheet, the backup rows and the provider sync page.
NM_AR.update({
    "nm_import_title": "جيب الذاكرة",
    "nm_import_intro": "جيب اللي كيعرفو عليك وكيل آخر. سولو بالطلب اللي لتحت، لصق الجواب ديالو هنا، وكيتزاد ف GLOBAL.md تحت «مستورد»، فين كيقراه الوكيل ديالك ف بداية كل هضرة.",
    "nm_import_step1": "سول الوكيل الآخر ديالك",
    "nm_import_step2": "لصق الجواب ديالو",
    "nm_import_prompt": "جمع ليا كلشي اللي كتتفكر عليا ف لائحة قصيرة ديال النقط: شكون أنا، كيف بغيتي يتسمى بيا، فين كنسكن والمنطقة الزمنية ديالي، شنو كنخدم، شنو كنخدم عليه دابا، التفضيلات والعادات ديالي، وأي حاجة تقال ليك دايما ديرها ولا عمرك ديرها. نص عادي، بلا عناوين، بلا أسرار ولا كلمات سر.",
    "nm_import_copy_prompt": "نسخ الطلب",
    "nm_import_from_hint": "من (اختياري)، بحال ChatGPT، Claude",
    "nm_import_paste_hint": "لصق اللائحة هنا",
    "nm_import_heading": "مستورد",
    "nm_import_append": "زيد للذاكرة",
    "nm_import_done": "تزاد ف GLOBAL.md",
    "nm_import_empty": "ما كاين ما يتزاد",
    "nm_import_footer": "شوفو الأول: خلّي برا كلمات السر، أرقام الكارت، وأي حاجة ما بغيتيهاش ف ملف نصي عادي ف التيليفون ديالك.",
    "nm_face_cost_title": "قبل ما نرسم",
    "nm_face_cost_checking": "كنشوف استعمال اليوم…",
    "nm_face_cost_what": "الوجه الجديد %1$d تصاور",
    "nm_face_cost_what_clips": "الوجه الجديد %1$d تصاور و%2$d مقاطع قصيرة",
    "nm_face_cost_about": "%1$s: تقريبا ¥%2$s من الاستعمال ديالك.",
    "nm_face_cost_left": "باقي ليك ¥%1$s من الاستعمال.",
    "nm_face_cost_short": "هاداك أكثر من اللي باقي. عيّط لصاحبك (+¥%1$s لكل واحد فيكم) ولا زيد المفتاح ديالك ف الإعدادات ← المزوّدين.",
    "nm_face_cost_unknown": "%1$s. ما قدرتش نشوف استعمال اليوم دابا.",
    "nm_face_cost_go": "رسمها",
    "nm_face_cost_anyway": "جرب بحال هكاك",
    "nm_face_cost_not_now": "ماشي دابا",
    "nm_face_cost_declined": "واخا، الوجه كيبقى كيما هو.",
    "nm_reach_the_provider": "المزوّد",
    "nm_reach_unreachable_title": "%1$s ما كايتوصلش ليه من هاد الشبكة",
    "nm_reach_unreachable_body": "ما جاوب والو ف %1$s. هادا الطريق من هاد التيليفون للمزوّد؛ سيرفرات nanoMuse نفسها ماشي ف القضية.",
    "nm_reach_region_title": "OpenAI ما كتخدمش ف هاد المنطقة",
    "nm_reach_region_body": "الطلب وصل ل OpenAI، واللي جاوبت بلي ما كتقدمش الخدمة فين كيجي هاد الاتصال.",
    "nm_reach_signed_out_title": "الدخول ل ChatGPT ما بقاش صالح",
    "nm_reach_signed_out_body": "التوكن اللي خبّى هاد التيليفون سالا ولا تحيّد. عاود دخل باش تكمّل بالخطة.",
    "nm_reach_key_refused_title": "%1$s رفض هاد المفتاح",
    "nm_reach_key_refused_body": "المزوّد جاوب بلي المفتاح ما بقاش صالح. شوفو ف إعدادات المزوّد.",
    "nm_reach_quota_title": "خطة ChatGPT ما بقى ليها والو دابا",
    "nm_reach_quota_body": "OpenAI كتحسب استعمال الخطة ف مدد ديال شي سوايع وف سيمانة؛ هاد المدة كملت.",
    "nm_reach_quota_key_title": "%1$s ما بقى ليها حصة لهاد المفتاح",
    "nm_reach_quota_key_body": "المزوّد جاوب بلي حصة هاد المفتاح كملت.",
    "nm_reach_rate_title": "طلبات بزاف ف نفس الوقت",
    "nm_reach_rate_body": "المزوّد طلب باش نهدّو شوية.",
    "nm_reach_vendor_said": "المزوّد كيقول: %1$s",
    "nm_reach_resets_in": "كترجع ف %1$s.",
    "nm_reach_helps": "شنو كيعاون",
    "nm_reach_help_vpn": "VPN ف هاد التيليفون، شاعل قبل ما تعاود",
    "nm_reach_help_proxy": "Proxy هاد التطبيق كيستعملو للمزوّدين: الإعدادات ← الشبكة",
    "nm_reach_help_other": "مزوّد آخر، بالمفتاح ديالك",
    "nm_reach_help_wait": "تسنا المدة تفوت",
    "nm_reach_help_moment": "شي لحظة، ومن بعد عاود",
    "nm_reach_try_again": "عاود جرب",
    "nm_reach_network": "إعدادات الشبكة",
    "nm_reach_sign_in": "عاود دخل",
    "nm_reach_open_provider": "حل المزوّدين",
    "nm_reach_own_key": "زيد المفتاح ديالك",
    "nm_reach_details": "التفاصيل",
    "nm_reach_details_hide": "خبّي التفاصيل",
    "nm_reach_hours_minutes": "%1$d س %2$d د",
    "nm_reach_minutes": "%1$d د",
    "nm_network_title": "الشبكة",
    "nm_network_proxy_section": "HTTP proxy للمزوّدين ديالك",
    "nm_network_proxy_switch": "استعمل proxy",
    "nm_network_host": "المضيف",
    "nm_network_port": "المنفذ",
    "nm_network_user": "سمية المستعمل (اختياري)",
    "nm_network_password": "كلمة السر (اختياري)",
    "nm_network_test": "جرب",
    "nm_network_test_target": "كيجيب %1$s من خلالو",
    "nm_network_test_ok": "وصلنا ل %1$s (HTTP %2$d) ف %3$d ms.",
    "nm_network_test_fail": "ما وصلناش ل %1$s من خلال الproxy: %2$s",
    "nm_network_test_status": "HTTP %1$d",
    "nm_network_invalid": "كتب المضيف والمنفذ بين 1 و65535.",
    "nm_network_proxy_caption": "غير الطلبات للمزوّدين اللي زدتيهم بالمفتاح ديالك، ولخطة ChatGPT، كيدوزو منو. nanoMuse Cloud، الحواسيب ديالك، والشبكة المحلية عمرهم ما كيدوزو منو. كيتخزّن ف هاد التيليفون غير.",
    "nm_network_hosts_caption": "كيدوز من الproxy: %1$s",
    "nm_backup_chat_files": "الملفات ف الدردشات",
    "nm_backup_chat_files_on": "كل مرفق وملف وملف خدمة كيسافر مع الرسائل.",
    "nm_backup_chat_files_off": "الرسائل غير. الملفات كايتذكرو، ما كايتنقلوش؛ والاسترجاع كيرجع الدردشات بلاهم. كيخلي الحزمة صغيرة للسيرفر اللي كيرفض التحميلات الكبيرة.",
    "nm_backup_hint_too_large": "السيرفر رفض الحزمة على قياسها. غالبا هادا حد التحميل ديالو (nginx: client_max_body_size)؛ علّيه، ولا دير باكاب للدردشات بلا ملفاتهم.",
    "nm_backup_delivery_failed": "التوصيل فشل.",
    "nm_backup_run_needs_passphrase": "التشفير شاعل، وكلمة السر كتكتب ف صفحة الباكاب؛ الدور من الshell ما كيقدرش يسولها. بدا الباكاب من الصفحة، ولا طفّي التشفير تماك.",
    "nm_backup_run_started": "الباكاب بدا من الshell.",
    "nm_backup_resume": "كمّل الباكاب",
    "nm_backup_discard": "حيّد الباكاب المقطوع",
    "nm_backup_resume_hint": "كاين باكاب مقطوع كيتسناك. كمّلو بنفس الخيارات وعاود دخل كلمة سر التشفير إلا احتاجيتي، ولا حيّدو باش تبدا من جديد.",
    "nm_public_sources": "مصادر عامة",
    "nm_public_hint": "شوف المصادر اللي كتتبع واش تبدّل شي حاجة تستاهل تذكر ف الدردشة الرئيسية.",
    "nm_public_unavailable": "المصدر ماشي متوفر مؤقتا",
    "nm_public_link": "ربط research ID",
    "nm_public_follow": "تبع",
    "nm_public_topic": "موضوع البحث",
    "nm_public_website": "موقع ولا RSS/Atom",
    "nm_public_error": "شوف المصدر وعاود جرب.",
    "nm_public_update": "جديد من مصدر كتتبعو:\n%1$s\n%2$s",
    "nm_public_suggested": "مقترح",
    "nm_public_manual": "زدتيه نتا",
    "nm_public_chat": "من الدردشة الرئيسية ديالك",
    "nm_public_recurring": "تذكر ف بزاف من الأدوار",
    "nm_public_connected": "من مصدر متصل",
    "nm_psync_title": "زامن مزوّدي API بين الأجهزة ديالي",
    "nm_psync_caption": "عناوين مزوّدي API ديالك، النماذج والمفاتيح كايتشفرو ف الراحة ب AES-256-GCM ف nanoMuse Cloud باش كل جهاز داخل يشترك فيهم. عناوين loopback المحلية والدخول ب OAuth كيبقاو ف هاد الجهاز.",
    "nm_psync_sign_in": "دخل باش تزامن.",
    "nm_psync_kept": "%1$d متزامن حتى دابا.",
    "nm_psync_on_toast": "شاعل. مزوّدي API ديالك كايتزامنو.",
    "nm_psync_off_toast": "مطفي. مزوّدي API المتزامنين تمسحو من nanoMuse Cloud.",
    "nm_psync_off_confirm": "ملي تطفّيه، كل مزوّدي API المتزامنين كايتحيدو دغيا من nanoMuse Cloud. المزوّدين المضبوطين ف كل جهاز كيبقاو.",
    "nm_psync_turn_off": "طفّي",
    "nm_psync_delete": "امسح مزوّدي API المتزامنين",
    "nm_psync_delete_sub": "كيحيّد النسخ المشفرة ديال مزوّدي API من nanoMuse Cloud. كل جهاز كيبقى فيه اللي عندو؛ والتزامن كيبقى شاعل.",
    "nm_psync_delete_confirm": "مزوّدو API المتزامنين والمفاتيح المشفرة كايتحيدو من nanoMuse Cloud. المزوّدين المضبوطين ف الأجهزة ديالك كيبقاو كيما هوما.",
    "nm_psync_deleted": "مزوّدو API المتزامنين تمسحو.",
})



# ------------------------------------------------ what a screen reader actually says
# The glyph buttons carry their label in the code, not in a resource, so the string
# pass never reached them. These are the first words a blind user meets: Send, Attach,
# Stop, Back, More. Left in English they read as a foreign voice in the middle of an
# Arabic screen.
SPOKEN_AR = {
    "Close": "سدّ",
    "Stop": "وقّف",
    "Previous": "اللي قبل",
    "Next": "اللي من بعد",
    "Back": "رجع",
    "More": "زيادة",
    "Send": "صيفط",
    "Attach": "زيد ملف",
    "Share": "شارك",
    "Copy": "نسخ",
    "Copy code": "نسخ الكود",
    "Remove": "حيّد",
    "Selected": "مختار",
    "New Chat": "دردشة جديدة",
    "Edit name": "بدّل السمية",
    "Image attachment": "تصويرة مرفقة",
    "Read image": "قرا التصويرة",
    "Play video": "شغّل الفيديو",
    "Browser screenshot": "تصويرة من المتصفح",
    "Screen operation preview": "معاينة العملية فالشاشة",
    "Scroll to bottom": "نزل لتحت",
    "Scroll to previous message": "طلع للرسالة اللي قبل",
    "Show full summary": "وريني التلخيص كامل",
    "Withdraw queued message": "حيّد الرسالة اللي فالصف",
    "Math: $latex": "حساب: $latex",
    "math: $latex": "حساب: $latex",
}


def spoken_labels() -> None:
    for path in JAVA.rglob("*.kt"):
        text = path.read_text(encoding="utf-8")
        new = text
        for en, ar in SPOKEN_AR.items():
            new = new.replace('contentDescription = "' + en + '"', 'contentDescription = "' + ar + '"')
        if new != text:
            write(path, new)


HANDS_OLD = """        primaryLabel = if (allSet) stringResource(R.string.nm_setup_continue) else stringResource(R.string.nm_welcome_hands_turn_on),
        onPrimary = {
            when {
                allSet -> { Hands.setEnabled(context, true); onDone() }
                !readiness.serviceOn -> openAccessibilitySettings(context)
                else -> openOverlaySettings(context)
            }
        },
        secondaryLabel = if (allSet) null else stringResource(R.string.nm_welcome_skip),
        onSecondary = onDone,"""

HANDS_NEW = """        // SUFYAN: the way past this page is the main button and the first thing a screen
        // reader lands on. Nothing here is needed to talk to the agent, and he cannot
        // see a permission toggle to hunt for. Turning it on stays one tap away.
        primaryLabel = if (allSet) stringResource(R.string.nm_setup_continue) else stringResource(R.string.nm_welcome_skip),
        onPrimary = {
            if (allSet) Hands.setEnabled(context, true)
            onDone()
        },
        secondaryLabel = if (allSet) null else stringResource(R.string.nm_welcome_hands_turn_on),
        onSecondary = {
            when {
                !readiness.serviceOn -> openAccessibilitySettings(context)
                else -> openOverlaySettings(context)
            }
        },"""


def hands_skip_first() -> None:
    f = JAVA / "io" / "github" / "nanomuse" / "ui" / "onboarding" / "FirstRunSetup.kt"
    if not f.exists():
        missing.append("FirstRunSetup.kt")
        return
    text = f.read_text(encoding="utf-8")
    if "SUFYAN: the way past this page" in text:
        return
    if HANDS_OLD not in text:
        missing.append("FirstRunSetup.kt: the Hands page changed upstream")
        return
    write(f, text.replace(HANDS_OLD, HANDS_NEW, 1))



# ---------------------------------------------------------------- the report button
# He is blind and reads the app by ear, so every problem so far reached me as a pasted
# screen. This puts one report on the clipboard: what the build is, what the provider is,
# what the last server check said. No file, no share sheet, no permission.
REPORT_KT = '''package io.github.nanomuse.sufyan

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.os.Build
import android.widget.Toast

/**
 * SUFYAN: one tap puts everything I need to diagnose this build on the clipboard.
 * The key itself is never in the report; only whether one is there.
 */
object SufyanReport {
    fun copy(ctx: Context) {
        val body = build(ctx)
        runCatching {
            val cm = ctx.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
            cm.setPrimaryClip(ClipData.newPlainText("تقرير التطبيق", body))
        }
        Toast.makeText(ctx, "التقرير تنسخ. صيفطو ليا", Toast.LENGTH_LONG).show()
    }

    fun build(ctx: Context): String {
        val sb = StringBuilder()
        val pm = ctx.packageManager
        val pkg = ctx.packageName
        var vName = "?"
        var vCode = "?"
        runCatching {
            val info = pm.getPackageInfo(pkg, 0)
            vName = info.versionName ?: "?"
            vCode = if (Build.VERSION.SDK_INT >= 28) info.longVersionCode.toString() else info.versionCode.toString()
        }
        sb.appendLine("تقرير التطبيق · سفيان اكس باور")
        sb.appendLine("الاسم: " + runCatching { pm.getApplicationLabel(pm.getApplicationInfo(pkg, 0)).toString() }.getOrDefault(pkg))
        sb.appendLine("الحزمة: " + pkg)
        sb.appendLine("النسخة: " + vName + " (" + vCode + ")")
        sb.appendLine("أندرويد: " + Build.VERSION.RELEASE + " · SDK " + Build.VERSION.SDK_INT)
        sb.appendLine("الجهاز: " + Build.MANUFACTURER + " " + Build.MODEL)
        sb.appendLine("لغة التطبيق: " + runCatching {
            val prefs = ctx.getSharedPreferences(com.openminis.app.ui.settings.PREF_APPEARANCE, Context.MODE_PRIVATE)
            prefs.getString(com.openminis.app.ui.settings.KEY_LANGUAGE, "").orEmpty().ifEmpty { "من النظام" }
        }.getOrDefault("?"))
        runCatching {
            val repo = com.openminis.app.data.repository.ProviderRepository(ctx)
            // The config loads in the background; reading it cold is how the first
            // report said "no provider" on a phone that had one.
            kotlinx.coroutines.runBlocking {
                kotlinx.coroutines.withTimeoutOrNull(4000) { repo.awaitConfigLoaded() }
            }
            val inst = repo.instances.firstOrNull { it.id == SufyanSeed.INSTANCE_ID }
            if (inst == null) {
                sb.appendLine("المزوّد: ما كاينش")
            } else {
                sb.appendLine("العنوان: " + (inst.customBaseURL ?: "الافتراضي"))
                sb.appendLine("العنوان صحيح: " + if (inst.customBaseURL == SufyanSeed.BASE_URL) "نعم" else "لا")
                sb.appendLine("يضيف /v1: " + if (inst.appendV1Suffix) "نعم" else "لا")
                sb.appendLine("المفتاح: " + if (!repo.loadApiKey(SufyanSeed.INSTANCE_ID).isNullOrBlank()) "كاين" else "ما كاينش")
            }
            sb.appendLine("عدد المزوّدين: " + repo.instances.size)
            sb.appendLine("مجموعة النماذج: " + (repo.defaultPrimaryGroupId ?: "ما كايناش"))
        }.onFailure { sb.appendLine("المزوّد: ما قدرتش نقراه (" + (it.message ?: it.javaClass.simpleName) + ")") }
        sb.appendLine("النموذج: " + SufyanSeed.MODEL_ID)
        sb.appendLine("النموذج الثاني: " + SufyanSeed.MODEL_ID_LITE)
        sb.appendLine("فحص السيرفر: " + runCatching {
            val prefs = ctx.getSharedPreferences("sufyan_diag", Context.MODE_PRIVATE)
            if (!prefs.getBoolean("probe_done", false)) "ما تدارش" else (prefs.getString("probe_verdict", "") ?: "").ifEmpty { "بلا نتيجة" }
        }.getOrDefault("?"))
        sb.appendLine("الواجهة من اليمين: " + if (Build.VERSION.SDK_INT >= 17 && ctx.resources.configuration.layoutDirection == android.view.View.LAYOUT_DIRECTION_RTL) "نعم" else "لا")
        return sb.toString()
    }
}
'''


def report_button() -> None:
    """A row in Settings and a row in About: one tap, the whole report on the clipboard."""
    f = JAVA / "io" / "github" / "nanomuse" / "sufyan" / "SufyanReport.kt"
    write(f, REPORT_KT)

    row = (
        "                io.github.nanomuse.ui.muse.MuseRowDivider()\n"
        "                io.github.nanomuse.ui.muse.MuseRow(\n"
        "                    title = \"نسخ تقرير التطبيق\",\n"
        "                    value = \"النسخة والجهاز والنموذج وآخر فحص\",\n"
        "                    onClick = { io.github.nanomuse.sufyan.SufyanReport.copy(context) },\n"
        "                )\n"
    )
    settings = JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "SettingsScreen.kt"
    text = settings.read_text(encoding="utf-8")
    anchor = (
        "                io.github.nanomuse.ui.muse.MuseRow(\n"
        "                    title = \"الأصوات\",\n"
        "                    value = io.github.nanomuse.sufyan.SufyanVoices.currentLabel(context),\n"
        "                    onClick = { showSufyanVoices = true },\n"
        "                )\n"
    )
    if "نسخ تقرير التطبيق" in text:
        pass
    elif anchor in text:
        write(settings, text.replace(anchor, anchor + row, 1))
    else:
        missing.append("SettingsScreen.kt: the voices row moved")

    about = JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "AboutScreen.kt"
    text = about.read_text(encoding="utf-8")
    a_anchor = "        // SUFYAN: no update entry; nothing in this build points at a newer one.\n"
    a_row = (
        "        io.github.nanomuse.ui.muse.MuseRow(\n"
        "            title = \"نسخ تقرير التطبيق\",\n"
        "            value = \"النسخة والجهاز والنموذج وآخر فحص\",\n"
        "            onClick = { io.github.nanomuse.sufyan.SufyanReport.copy(context) },\n"
        "        )\n"
    )
    if "نسخ تقرير التطبيق" in text:
        pass
    elif a_anchor in text:
        write(about, text.replace(a_anchor, a_row + a_anchor, 1))
    else:
        missing.append("AboutScreen.kt: the update comment moved")



# ------------------------------------------------------- the relay's canned refusal
# When the relay cannot reach a model it answers with a fixed line and three prompt
# tokens. Rendered as an answer it reads as the agent brushing him off. Matched on the
# exact prefix, so a real answer is never relabelled.
RELAY_KT = '''package io.github.nanomuse.sufyan

object SufyanRelay {
    /** The relay's canned line when it never reached a model. */
    const val CANNED = "هادشي ما قدرتش نكمّلو دابا"

    const val LABEL = "السيرفر ما جاوبش دابا. عاود صيفط الرسالة."

    fun isRefusal(text: String): Boolean {
        val t = text.trim()
        if (t.length > 220) return false
        return t.startsWith(CANNED)
    }
}
'''

MODELCHECK_KT = '''package io.github.nanomuse.sufyan

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.widget.Toast
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalContext
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/**
 * SUFYAN: one row that asks every model the provider serves to say one word.
 * Same base URL, same key and the same endpoint the chat uses, so a green line
 * means the chat can answer; a red one carries the HTTP code.
 */
object SufyanModelCheck {

    suspend fun run(ctx: Context): List<String> = withContext(Dispatchers.IO) {
        val out = mutableListOf<String>()
        val repo = runCatching { com.openminis.app.data.repository.ProviderRepository(ctx) }.getOrNull()
        if (repo == null) return@withContext listOf("ما قدرتش نقرا الإعدادات.")
        val inst = runCatching { repo.instances.firstOrNull { it.id == SufyanSeed.INSTANCE_ID } }.getOrNull()
        if (inst == null) return@withContext listOf("ما كاينش مزوّد.")
        val key = runCatching { repo.loadApiKey(inst.id) }.getOrNull().orEmpty()
        val base = inst.effectiveBaseURL ?: SufyanSeed.BASE_URL
        if (key.isBlank()) {
            out.add("المفتاح ما كاينش. ما كاين ما يتفحص.")
            return@withContext out
        }
        val ids = LinkedHashSet<String>()
        ids.add(SufyanSeed.MODEL_ID)
        ids.add(SufyanSeed.MODEL_ID_LITE)
        ids.add(SufyanSeed.MODEL_ID_QWEN)
        runCatching {
            val conn = URL(base + "/models").openConnection() as HttpURLConnection
            conn.connectTimeout = 8000
            conn.readTimeout = 8000
            conn.setRequestProperty("Authorization", "Bearer " + key)
            val body = conn.inputStream.bufferedReader().use { it.readText() }
            val arr = JSONObject(body).optJSONArray("data")
            for (i in 0 until (arr?.length() ?: 0)) {
                arr?.optJSONObject(i)?.optString("id")?.takeIf { it.isNotBlank() }?.let { ids.add(it) }
            }
        }
        for (id in ids) out.add(probe(base, key, id))
        out
    }

    private fun probe(base: String, key: String, model: String): String {
        return runCatching {
            val conn = URL(base + "/chat/completions").openConnection() as HttpURLConnection
            conn.connectTimeout = 12000
            conn.readTimeout = 30000
            conn.requestMethod = "POST"
            conn.doOutput = true
            conn.setRequestProperty("Content-Type", "application/json")
            conn.setRequestProperty("Authorization", "Bearer " + key)
            val payload = JSONObject().apply {
                put("model", model)
                put("max_tokens", 1)
                put("stream", false)
                put("messages", org.json.JSONArray().put(
                    JSONObject().put("role", "user").put("content", "سلام")))
            }
            conn.outputStream.use { it.write(payload.toString().toByteArray(Charsets.UTF_8)) }
            val code = conn.responseCode
            if (code in 200..299) {
                conn.inputStream.use { it.readBytes() }
                model + ": كيجاوب (200)"
            } else {
                val err = conn.errorStream?.bufferedReader()?.use { it.readText() }.orEmpty()
                model + ": ما جاوبش (" + code + ") " + err.take(80)
            }
        }.getOrElse { model + ": ما وصلناش (" + (it.message ?: it.javaClass.simpleName) + ")" }
    }

    fun copy(ctx: Context, lines: List<String>) {
        runCatching {
            val cm = ctx.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
            cm.setPrimaryClip(ClipData.newPlainText("فحص النماذج", lines.joinToString("\\n")))
        }
        Toast.makeText(ctx, "فحص النماذج تنسخ", Toast.LENGTH_LONG).show()
    }
}

@Composable
fun SufyanModelCheckDialog(visible: Boolean, onDismiss: () -> Unit) {
    if (!visible) return
    val context = LocalContext.current
    val lines = remember { mutableStateOf(listOf("كنفحص…")) }
    LaunchedEffect(Unit) {
        lines.value = SufyanModelCheck.run(context)
    }
    AlertDialog(
        onDismissRequest = onDismiss,
        confirmButton = {
            TextButton(onClick = { SufyanModelCheck.copy(context, lines.value) }) { Text("نسخ الفحص") }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("سدّ") }
        },
        title = { Text("فحص النماذج") },
        text = {
            androidx.compose.foundation.layout.Column {
                lines.value.forEach { line ->
                    Text(line, style = androidx.compose.material3.MaterialTheme.typography.bodySmall)
                }
            }
        },
    )
}
'''


def model_check() -> None:
    """The relay label and the model check row."""
    base = JAVA / "io" / "github" / "nanomuse" / "sufyan"
    write(base / "SufyanRelay.kt", RELAY_KT)
    write(base / "SufyanModelCheck.kt", MODELCHECK_KT)

    settings = JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "SettingsScreen.kt"
    text = settings.read_text(encoding="utf-8")
    if "فحص النماذج" not in text:
        anchor = (
            "                io.github.nanomuse.ui.muse.MuseRow(\n"
            "                    title = \"نسخ تقرير التطبيق\",\n"
        )
        if anchor in text:
            row = (
                "                io.github.nanomuse.ui.muse.MuseRow(\n"
                "                    title = \"فحص النماذج\",\n"
                "                    value = \"كيجرب كل نموذج بكلمة وحدة\",\n"
                "                    onClick = { showSufyanModelCheck = true },\n"
                "                )\n"
            )
            text = text.replace(anchor, row + anchor, 1)
            text = text.replace(
                "    var showSufyanVoices by remember { mutableStateOf(false) }\n",
                "    var showSufyanVoices by remember { mutableStateOf(false) }\n"
                "    var showSufyanModelCheck by remember { mutableStateOf(false) }\n",
                1,
            )
            text = text.replace(
                "    if (showFeedbackSheet) {\n",
                "    io.github.nanomuse.sufyan.SufyanModelCheckDialog(\n"
                "        visible = showSufyanModelCheck,\n"
                "        onDismiss = { showSufyanModelCheck = false },\n"
                "    )\n\n"
                "    if (showFeedbackSheet) {\n",
                1,
            )
            write(settings, text)
        else:
            missing.append("SettingsScreen.kt: the report row moved")

    about = JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "AboutScreen.kt"
    text = about.read_text(encoding="utf-8")
    if "فحص النماذج" not in text:
        a_anchor = "        io.github.nanomuse.ui.muse.MuseRow(\n            title = \"نسخ تقرير التطبيق\",\n"
        if a_anchor in text:
            a_row = (
                "        io.github.nanomuse.ui.muse.MuseRow(\n"
                "            title = \"فحص النماذج\",\n"
                "            value = \"كيجرب كل نموذج بكلمة وحدة\",\n"
                "            onClick = { showSufyanModelCheck = true },\n"
                "        )\n"
                "        io.github.nanomuse.sufyan.SufyanModelCheckDialog(\n"
                "            visible = showSufyanModelCheck,\n"
                "            onDismiss = { showSufyanModelCheck = false },\n"
                "        )\n"
            )
            text = text.replace(a_anchor, a_row + a_anchor, 1)
            head = "    val context = LocalContext.current\n    val tileBlue = Color(0xFF015CFB)\n"
            if head in text:
                text = text.replace(
                    head,
                    head + "    var showSufyanModelCheck by remember { mutableStateOf(false) }\n",
                    1,
                )
            else:
                missing.append("AboutScreen.kt: the head moved")
            # the dialog needs the Compose state imports this file never used
            for imp in ("androidx.compose.runtime.getValue",
                        "androidx.compose.runtime.setValue",
                        "androidx.compose.runtime.mutableStateOf"):
                line = "import " + imp + "\n"
                if line not in text:
                    text = text.replace("import androidx.compose.runtime.remember\n",
                                        "import androidx.compose.runtime.remember\n" + line, 1)
            write(about, text)
        else:
            missing.append("AboutScreen.kt: the report row moved")


# ------------------------------------------------------- his name in the chat itself
# The chat's top pill, the typing line and the assistant header all print the Soul's
# name, which ships as "nanoMuse" and is already stored on his phone. Forcing it where
# the Soul is read fixes every one of them at once, including a Soul file that already
# holds the old name.
def soul_name() -> None:
    f = JAVA / "com" / "openminis" / "app" / "agent" / "SoulStore.kt"
    if not f.exists():
        missing.append("SoulStore.kt")
        return
    text = f.read_text(encoding="utf-8")
    if "SUFYAN: his name, not the old project name" in text:
        return
    name = "سفيان اكس باور"
    pairs = [
        ('            name = "nanoMuse",',
         '            // SUFYAN: his name, not the old project name.\n'
         '            name = "' + name + '",'),
        ("        _cachedMetadata.value = file.metadata",
         '        // SUFYAN: his name, not the old project name.\n'
         '        _cachedMetadata.value = file.metadata.copy(name = "' + name + '")'),
        ("        _cachedMetadata.value = parsed?.metadata ?: SoulMetadata.DEFAULT",
         '        _cachedMetadata.value = (parsed?.metadata ?: SoulMetadata.DEFAULT)'
         '.copy(name = "' + name + '")'),
        ('        val name = (file?.metadata?.name ?: SoulMetadata.DEFAULT.name)\n'
         '            .trim()\n'
         '            .ifEmpty { "nanoMuse" }',
         '        // SUFYAN: a name he sets in Settings wins; otherwise his name,\n'
         '        // never the old project name the file shipped with.\n'
         '        val name = (file?.metadata?.name ?: "").trim()\n'
         '            .let { if (it.isEmpty() || it == "nanoMuse") "سفيان اكس باور" else it }'),
    ]
    for old, new in pairs:
        if old in text:
            text = text.replace(old, new, 1)
        else:
            missing.append("SoulStore.kt: " + old.strip()[:40])
    write(f, text)



# ------------------------------------------------- no way into the cloud, ever
# He asked for the sign-in to be gone for good, not hidden from his path. The entry
# points go; the cloud screens stay in the code but nothing navigates to them.
def no_cloud_entry() -> None:
    f = JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "SettingsScreen.kt"
    if not f.exists():
        missing.append("SettingsScreen.kt")
        return
    text = f.read_text(encoding="utf-8")
    if "SUFYAN: no account row" in text:
        return
    if CLOUD_ROW not in text:
        missing.append("SettingsScreen.kt: the cloud account row moved")
        return
    write(f, text.replace(CLOUD_ROW, NEW_ROW, 1))


def no_cloud_drawer() -> None:
    f = JAVA / "io" / "github" / "nanomuse" / "ui" / "home" / "NanoMuseHome.kt"
    if not f.exists():
        missing.append("NanoMuseHome.kt")
        return
    text = f.read_text(encoding="utf-8")
    if "SUFYAN: no account entry" in text:
        return
    old = ("                    onDevices = { closeDrawer(); navController.safeNavigate("
           "io.github.nanomuse.ui.cloud.ROUTE_CLOUD_ACCOUNT) },\n")
    new = ("                    // SUFYAN: no account entry. The sign-in is gone for good, so the\n"
           "                    // drawer does not offer a way into the cloud pages.\n"
           "                    onDevices = null,\n")
    if old in text:
        text = text.replace(old, new, 1)
    else:
        missing.append("NanoMuseHome.kt: the Devices row moved")
    old2 = "                onSignIn = { navController.safeNavigate(io.github.nanomuse.ui.cloud.ROUTE_CLOUD_SIGN_IN) },\n"
    if old2 in text:
        text = text.replace(old2, "                onSignIn = { },\n", 1)
    write(f, text)


CLOUD_ROW = """                io.github.nanomuse.ui.muse.MuseRowDivider(inset = 16.dp)
                // nanoMuse: the relay account — signed in shows what is left of the allowance.
                val cloudAccount = io.github.nanomuse.cloud.NanoMuseCloud.account(context)
                io.github.nanomuse.ui.muse.MuseRow(
                    title = stringResource(R.string.nm_cloud_title),
                    icon = Icons.Outlined.CloudQueue,
                    value = when {
                        cloudAccount == null || !io.github.nanomuse.cloud.NanoMuseCloud.isSignedIn(context) -> stringResource(R.string.nm_cloud_row_sign_in)
                        // Money relays: what is left of the pool, the account page's headline figure;
                        // a member or an open relay has no pool, so today's spend with who is signed in.
                        cloudAccount.pricesInMoney && cloudAccount.limited -> stringResource(R.string.nm_cloud_row_remaining, "¥" + io.github.nanomuse.ui.cloud.money(cloudAccount.leftCny))
                        cloudAccount.pricesInMoney -> cloudAccount.hint + " · ¥" + io.github.nanomuse.ui.cloud.money(cloudAccount.spentTodayCny)
                        cloudAccount.unlimited -> cloudAccount.hint
                        else -> stringResource(R.string.nm_cloud_row_remaining, java.text.NumberFormat.getIntegerInstance().format(cloudAccount.remaining))
                    },
                    onClick = onCloudClick,
                )
                io.github.nanomuse.ui.muse.MuseRowDivider()
"""

NEW_ROW = """                // SUFYAN: no account row. He asked for the sign-in to be gone for good,
                // so the cloud pages have no way in from Settings.
                io.github.nanomuse.ui.muse.MuseRowDivider(inset = 16.dp)
"""

def arabic_nm() -> None:
    """The app's second string file, which nobody had translated."""
    f = RES / "values" / "nm_strings.xml"
    if not f.exists():
        missing.append("values/nm_strings.xml")
        return
    text = f.read_text(encoding="utf-8")
    changed = False
    for key, arabic in NM_AR.items():
        pattern = r'(<string name="' + key + r'"[^>]*>)(.*?)(</string>)'
        new = re.sub(pattern, lambda m: m.group(1) + arabic + m.group(3), text, flags=re.S)
        if new != text:
            text = new
            changed = True
    if changed:
        write(f, text)


# --------------------------------------------- what Arabic resources do not reach
# Two things still spoke English after the resources were Arabic: plurals (they
# live outside <string>, so the copy missed them) and text written straight into
# the Compose code. Both are fixed here, by name, so a re-run is idempotent.
# Strings that were still pure English after the Arabic copy: words a screen
# reader would read out in English. Proper nouns, product names, URLs, JSON and
# placeholders are deliberately left alone; they are not sentences.
STRINGS_AR = {
    "soul_lang_en": "الإنجليزية",
    "mcp_form_oauth_client_id": "معرّف العميل",
    "mcp_form_oauth_client_secret": "سرّ العميل",
    "shizuku_cap_package": "الحزم",
    "shizuku_cap_permission": "الصلاحيات",
    "shizuku_cap_activity": "الأنشطة",
    "shizuku_cap_display": "الشاشة",
    "shizuku_cap_settings": "الإعدادات",
    "shizuku_cap_user": "المستخدم",
    "shizuku_cap_network": "الشبكة",
    "shizuku_cap_input": "الإدخال",
    "shizuku_cap_notification": "الإشعارات",
    "shizuku_cap_file": "الملفات",
    "shizuku_cap_device": "الجهاز",
    "shizuku_cap_service": "الخدمات",
    "browser_settings_user_agent": "وكيل المستخدم",
    "add_provider_bearer_token": "رمز Bearer",
}

PLURALS_AR = {
    "bg_service_sessions": {
        "one": "%d جلسة",
        "other": "%d جلسة",
    },
    "chat_delete_from_here_dialog_body": {
        "one": "هاد الرسالة وكل اللي موراها غادي يتحيدو. %d رسالة فالمجموع. ما يمكنش ترجع.",
        "other": "هاد الرسالة وكل اللي موراها غادي يتحيدو. %d رسالة فالمجموع. ما يمكنش ترجع.",
    },
    "model_picker_show_models": {
        "one": "وري %d نموذج",
        "other": "وري %d نماذج",
    },
    "model_picker_models_count": {
        "one": "%d نموذج",
        "other": "%d نماذج",
    },
}

LITERALS_AR = [
    ('Text("Cancel"', 'Text("إلغاء"'),
    ('Text("Save"', 'Text("حفظ"'),
    ('Text("Delete"', 'Text("حذف"'),
    ('Text("Title"', 'Text("العنوان"'),
    ('Text("Auto"', 'Text("تلقائي"'),
    ('Text("Chat"', 'Text("دردشة"'),
    ('Text("Images API"', 'Text("واجهة الصور"'),
    ('Text("Custom"', 'Text("مخصص"'),
    ('Text("Width"', 'Text("العرض"'),
    ('Text("Height"', 'Text("الطول"'),
    ('Text("Reset"', 'Text("إعادة"'),
    ('Text("Loading..."', 'Text("كنحمل…"'),
    ('Text("Default (auto by UA)"', 'Text("افتراضي"'),
    ('Text("nanoMuse Shell"', 'Text("Sufyan Shell"'),
    ('Text("nanoMuse"', 'Text("Sufyan X Power AI"'),
]


def arabic_leftovers() -> None:
    base = RES / "values" / "strings.xml"
    if base.exists():
        text = base.read_text(encoding="utf-8")
        changed = False
        for name, items in PLURALS_AR.items():
            pattern = r'(<plurals name="' + name + r'">)(.*?)(</plurals>)'

            def one(m, items=items):
                nonlocal changed
                body = m.group(2)
                for quantity, arabic in items.items():
                    body = re.sub(
                        r'(<item quantity="' + quantity + r'">)(.*?)(</item>)',
                        lambda mm, a=arabic: mm.group(1) + a + mm.group(3),
                        body,
                        flags=re.S,
                    )
                changed = True
                return m.group(1) + body + m.group(3)

            text = re.sub(pattern, one, text, flags=re.S)
        # His name, exactly as he writes it: the label under the icon and the
        # name the screen reader reads on launch.
        text = re.sub(
            r'(<string name="app_name"[^>]*>)(.*?)(</string>)',
            lambda m: m.group(1) + "سفيان اكس باور" + m.group(3),
            text,
            flags=re.S,
        )
        changed = True
        for key, arabic in STRINGS_AR.items():
            pattern = r'(<string name="' + key + r'"[^>]*>)(.*?)(</string>)'
            new_text = re.sub(pattern, lambda m: m.group(1) + arabic + m.group(3), text, flags=re.S)
            if new_text != text:
                text = new_text
                changed = True
        if changed:
            write(base, text)

    for f in sorted(JAVA.rglob("*.kt")):
        try:
            text = f.read_text(encoding="utf-8")
        except Exception:
            continue
        new = text
        for english, arabic in LITERALS_AR:
            new = new.replace(english, arabic)
        if new != text:
            write(f, new)

# --------------------------------------------------- Arabic is the only language
# The APK ships Arabic as its DEFAULT resources, not as an extra locale: the
# default values/ folder is what Android falls back to when the phone's language
# has no translation, which is why an English phone still showed English.
SPEC = re.compile(r"%(\d+\$)?[-#+ 0,(]*\d*(\.\d+)?[a-zA-Z]")


def arabic_default() -> None:
    base = RES / "values" / "strings.xml"
    ar = RES / "values-ar" / "strings.xml"
    if not base.exists() or not ar.exists():
        missing.append("values/strings.xml or values-ar/strings.xml")
        return
    ar_text = ar.read_text(encoding="utf-8")
    ar_map = {
        m.group(1): m.group(2)
        for m in re.finditer(r'<string name="([^"]+)"[^>]*>(.*?)</string>', ar_text, re.S)
    }
    text = base.read_text(encoding="utf-8")
    swapped = 0
    skipped = 0

    def one(m):
        nonlocal swapped, skipped
        name, body = m.group(2), m.group(3)
        arabic = ar_map.get(name)
        if not arabic or not arabic.strip():
            return m.group(0)
        if sorted(SPEC.findall(body)) != sorted(SPEC.findall(arabic)):
            skipped += 1
            return m.group(0)
        if ("<" in body) != ("<" in arabic):
            skipped += 1
            return m.group(0)
        swapped += 1
        return m.group(1) + arabic + m.group(4)

    new = re.sub(r'(<string name="([^"]+)"[^>]*>)(.*?)(</string>)', one, text, flags=re.S)
    if new != text:
        write(base, new)
    print("arabic default: %d strings, %d left in English for safety" % (swapped, skipped))

# ------------------------------------------------------------- the source claim
# Nothing the user reads says the app is open source. The licence files, the
# NOTICE and the upstream copyright headers stay untouched: those are obligations,
# not labels, and they are not on any screen.
CLAIM_WORDS = [
    ("open-source ", ""),
    ("open source ", ""),
    ("open-source", ""),
    ("open source", ""),
    ("مفتوح المصدر", ""),
    ("مفتوحة المصدر", ""),
]


def no_source_claim() -> None:
    for f in sorted(RES.glob("values*/strings.xml")):
        text = f.read_text(encoding="utf-8")
        new = text
        for word, replacement in CLAIM_WORDS:
            new = new.replace(word, replacement)
        # Only the words go; the file keeps one string per line so upstream
        # merges stay readable.
        if new != text:
            write(f, new)

# --------------------------------------------------------------------- notices
NOTICE_BLOCK = f"""
--------------------------------------------------------------------------

Sufyan X Power AI is a renamed and modified version of nanoMuse.

Modified by {DEVELOPER} ({REPO_URL}) on {MODIFIED}, from nanoMuse
{VERSION_NAME.split("-")[0]} by the nanoMuse contributors.

Every copyright notice above, the LICENSE file and this NOTICE stay exactly
as the nanoMuse contributors wrote them: this version is distributed under
the GNU General Public License version 3 or later, like the original, and
the complete corresponding source of every build is {REPO_URL}
together with the submodules android/deps/proot and android/deps/ish.

The nanoMuse name, the nanoMuse mark and the OpenMinis name are not used by
this version and do not endorse it.
"""

SUFYAN_MD = f"""# {NAME}

A renamed, Arabic-first build of [nanoMuse](https://github.com/nano-muse/nanoMuse),
made by {DEVELOPER}. Free and open source.

- App id: `{APP_ID}`
- Version: `{VERSION_NAME}` (versionCode {VERSION_CODE})
- Modified: {MODIFIED}
- Source of this build: {REPO_URL}
- Upstream: nanoMuse 1.0.11, GPL-3.0-or-later

## What changed

Only what `scripts/sufyan-rebrand.py` does: the app id, the product name in the
display strings, a full Arabic translation (1,752 strings, `scripts/sufyan-ar.txt`),
RTL, the S+X launcher icon, the About page, the version, and the repository links.

## What did not change, on purpose

- `LICENSE`, the copyright headers in the source, `NOTICE`, `THIRD_PARTY_NOTICES.md`
  and the OpenMinis and Mika notices: GPL-3.0-or-later requires them to stay.
- The API base: `https://cloud.nanomuse.cn` and its `/v1/*` routes. That is the
  upstream relay; there is no other path on that host, and the app signs in to it
  with a nanoMuse Cloud account.

## Licence

GPL-3.0-or-later, the same as upstream. If you give anyone the APK, give them the
source too: {REPO_URL}
"""


def notices() -> None:
    notice = ROOT / "NOTICE"
    if not notice.exists():
        missing.append("NOTICE")
        return
    text = notice.read_text(encoding="utf-8")
    if "Sufyan X Power AI is a renamed and modified version" not in text:
        write(notice, text.rstrip("\n") + "\n" + NOTICE_BLOCK)

    write(ROOT / "SUFYAN.md", SUFYAN_MD)

    lic = MAIN / "assets" / "nanomuse" / "licenses"
    if lic.exists():
        write(lic / "SUFYAN-NOTICE.txt", NOTICE_BLOCK.lstrip("\n"))
        write(lic / "GPL-3.0.txt", (ROOT / "LICENSE").read_text(encoding="utf-8"))


def main() -> int:
    if not (APP / "build.gradle.kts").exists():
        print("run me from the repository root (app/build.gradle.kts not found)", file=sys.stderr)
        return 2
    gradle()
    strings()
    arabic()
    icon()
    links()
    his_name()
    listen_button()
    force_rtl()
    locale_wrap()
    no_source_claim()
    no_update_ui()
    arabic_default()
    arabic_leftovers()
    arabic_nm()
    report_button()
    soul_name()
    no_cloud_entry()
    no_cloud_drawer()
    model_check()
    spoken_labels()
    hands_skip_first()
    seed()
    notices()

    print("== Sufyan X Power AI · rebrand " + ("check" if CHECK else "apply"))
    for c in sorted(set(changed)):
        print("  " + c)
    if not changed:
        print("  clean (nothing to do)")
    if missing:
        print("== anchors that moved (fix before building):", file=sys.stderr)
        for m in missing:
            print("  " + m, file=sys.stderr)
        return 1
    if CHECK:
        print("== check only, nothing written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
