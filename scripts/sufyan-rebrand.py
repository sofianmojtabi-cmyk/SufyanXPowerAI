#!/usr/bin/env python3
"""Turn nanoMuse into «Sufyan X Power AI» for Sufyan X Power. Idempotent: run it
after every upstream pull, exactly like scripts/rebrand.py.

    python3 scripts/sufyan-rebrand.py            # apply
    python3 scripts/sufyan-rebrand.py --check    # report only, write nothing

WHAT IT CHANGES
- The app id: applicationId io.github.nanomuse.app -> com.sufyanxpower.ai, and the
  three places res/xml/shortcuts.xml hard-codes it. The Kotlin package and the Gradle
  namespace stay com.openminis.app, exactly as upstream's own rebrand.py keeps them;
  moving them would be a rename of 1,100 files for no user-visible gain.
- The product name in the strings: nanoMuse -> Sufyan X Power AI, in the display text
  of res/values*/strings.xml only. URLs, hosts, copyright lines and source code are
  never touched.
- Arabic: res/values-ar/strings.xml with the screens that matter, the "ar" entry in
  res/xml/locales_config.xml, and the Arabic row in the language picker.
- The launcher icon: the nanoMuse mark is theirs, so it is replaced with a plain
  placeholder (a white X on deep navy) until Sufyan drops his own logo in.
- The version: versionName 1.0.11-sufyan.N, versionCode 591.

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
VERSION_NAME = "1.0.11-sufyan.1"
VERSION_CODE = 591
REPO_URL = "https://github.com/sofianmojtabi-cmyk/SufyanXPowerAI"
MODIFIED = "2026-12-16"

CHECK = "--check" in sys.argv
changed: list[str] = []
missing: list[str] = []


def write(path: Path, text: str) -> None:
    """Write only when the bytes differ, so a second run prints nothing."""
    rel = str(path.relative_to(ROOT))
    old = path.read_text(encoding="utf-8") if path.exists() else None
    if old == text:
        return
    changed.append(rel)
    if not CHECK:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def sub(path: Path, pattern: str, repl: str, required: bool = True) -> None:
    """Regex replace inside one file. `required` makes a miss loud: an upstream pull
    that moved the anchor should stop the build, not ship a half-rebrand."""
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
        changed.append(str(path.relative_to(ROOT)))
        if not CHECK:
            path.write_text(new, encoding="utf-8")


# ---------------------------------------------------------------- app id, version
def gradle() -> None:
    f = APP / "build.gradle.kts"
    sub(f, r'applicationId = "[^"]+"', f'applicationId = "{APP_ID}"')
    sub(f, r"versionCode = \d+", f"versionCode = {VERSION_CODE}")
    sub(f, r'versionName = "[^"]+"', f'versionName = "{VERSION_NAME}"')
    # The Kotlin namespace is deliberately left alone; assert it, so a silent upstream
    # move of the namespace cannot turn into a mystery compile error later.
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

        new = re.sub(
            r'(<string name="[^"]+"[^>]*>)(.*?)(</string>)', one, text, flags=re.S
        )
        if f.name == "strings.xml" and f.parent.name == "values":
            new = re.sub(
                r'(<string name="app_name"[^>]*>)(.*?)(</string>)',
                lambda m: m.group(1) + NAME + m.group(3),
                new,
                flags=re.S,
            )
        if new != text:
            write(f, new)


# ---------------------------------------------------------------------- Arabic
# Only keys that already exist in res/values/strings.xml: a resource that lives only
# in values-ar would compile and then throw on a phone set to any other language.
AR: dict[str, str] = {
    # common
    "common_on": "مفعّل",
    "common_off": "مطفي",
    "common_yes": "إيه",
    "common_no": "لا",
    "common_close": "سدّ",
    "common_skip": "تخطّى",
    "common_next": "التالي",
    "common_back": "رجوع",
    "common_cancel": "إلغاء",
    "common_delete": "حذف",
    "common_save": "حفظ",
    "common_edit": "تعديل",
    "common_share": "مشاركة",
    "common_copy": "نسخ",
    "common_change": "تغيير",
    "common_remove": "إزالة",
    "common_default": "افتراضي",
    # settings, top level
    "settings_title": "الإعدادات",
    "settings_back": "رجوع",
    "settings_section_llm_providers": "مزوّدو النماذج",
    "settings_manage_providers": "إدارة المزوّدين",
    "settings_manage_providers_subtitle": "مفاتيح API وتسجيل الدخول",
    "settings_model_groups": "مجموعات النماذج",
    "settings_model_groups_subtitle": "البدائل وتوزيع الحمل",
    "settings_token_usage": "استهلاك الرموز",
    "settings_token_usage_subtitle": "تتبّع الاستخدام عند كل مزوّد",
    "settings_section_appearance": "المظهر",
    "settings_appearance_subtitle": "الثيم وحجم الخط والعرض",
    "settings_section_agent_runtime": "تشغيل الوكيل",
    "settings_skills": "المهارات",
    "settings_skills_subtitle": "إدارة مهارات وتعليمات الوكيل",
    "settings_memory": "الذاكرة",
    "settings_memory_subtitle": "معرفة كتبقى بين الجلسات",
    "settings_mcp": "تكاملات MCP",
    "settings_mcp_subtitle": "ربط خوادم بروتوكول سياق النموذج",
    "settings_soul": "الشخصية",
    "settings_soul_subtitle": "الشخصية والهوية الدائمة (SOUL.md)",
    "settings_env_vars": "متغيّرات البيئة",
    "settings_env_vars_subtitle": "متغيّرات كتمشي للصندوق الرملي",
    "settings_section_storage": "التخزين",
    "settings_storage_subtitle": "إدارة نظام Alpine والملفات",
    "settings_shared_folders": "المجلدات المشتركة",
    "settings_shared_folders_subtitle": "تصفّح المجلدات المشتركة والمهارات والذاكرة",
    "settings_mount_external_folders": "تركيب مجلدات خارجية",
    "settings_backup_restore": "النسخ الاحتياطي والاستعادة",
    "settings_backup_restore_subtitle": "صدّر نسخة مشفّرة أو رجّع منها",
    "settings_section_permissions": "الأذونات",
    "settings_permissions_subtitle": "تحكّم في وصول الوكيل للميزات الحسّاسة",
    "settings_section_logs": "السجلات",
    "settings_logs_subtitle": "شوف وصدّر سجلات التطبيق",
    "settings_section_about": "حول التطبيق",
    "settings_about_minis": "حول Sufyan X Power AI",
    "settings_about_subtitle": "الإصدار ومعلومات المشروع",
    "settings_privacy_policy": "سياسة الخصوصية",
    "settings_feedback": "الملاحظات",
    "settings_section_notifications": "الإشعارات",
    "settings_task_notifications": "إشعارات المهام",
    # soul
    "soul_settings_title": "الشخصية",
    "soul_section_preview": "معاينة",
    "soul_section_identity": "الهوية",
    "soul_section_personality": "تعليمات الشخصية",
    "soul_field_name": "الاسم",
    "soul_field_style": "الأسلوب",
    "soul_field_lang": "اللغة",
    "soul_lang_auto": "تلقائي",
    "soul_save": "حفظ",
    "soul_cancel": "إلغاء",
    "soul_ok": "حسناً",
    "soul_restore_default": "رجّع الافتراضي",
    "soul_discard_confirm_title": "تتخلّى على التعديلات؟",
    "soul_discard_confirm_body": "التعديلات ديالك على الشخصية ما تحفظوش.",
    "soul_discard_confirm": "إيه، تخلّى",
    "soul_discard_cancel": "لا، كمّل التعديل",
    "soul_restore_confirm_title": "ترجّع SOUL.md الافتراضي؟",
    "soul_icon_choose_emoji": "اختر رمز",
    "soul_icon_choose_image": "اختر صورة",
    "soul_icon_use_default": "استعمل الافتراضي",
    "soul_icon_set": "عيّن",
    # chat
    "chat_typing_indicator": "%1$s كايفكّر",
    "chat_error_stream_dropped_partial": "الاتصال تقطع، يمكن هاد الجواب ناقص. دوس على «إعادة» باش تكمّل.",
    "chat_input_placeholder": "كتب رسالة لـ%1$s (@ لمنشن ملف)",
    "chat_input_placeholder_hint_1": "جرّب @ باش تمنشن ملفات يقراها %1$s",
    "chat_input_placeholder_hint_2": "كتب / للمهارات والأوامر السريعة",
    "chat_menu_new_chat": "محادثة جديدة",
    "chat_menu_clear_chat": "فرّغ المحادثة",
    "chat_menu_open_terminal": "فتح الطرفية",
    "chat_menu_open_browser": "فتح المتصفح",
    "chat_menu_browse_chat_files": "ملفات المحادثة",
    "chat_menu_fast_mode": "الوضع السريع",
    "chat_menu_auto_compact": "الضغط التلقائي",
    "chat_longpress_copy": "نسخ",
    "chat_longpress_retry": "إعادة",
    "chat_longpress_edit": "تعديل",
    "chat_longpress_delete_from_here": "حذف من هنا",
    "chat_attach_take_photo": "خذ صورة",
    "chat_attach_choose_photos_videos": "اختر صور أو فيديوهات",
    "chat_attach_add_file": "زيد ملف",
    "chat_clear_dialog_body": "تحذف كل الرسائل من هاد الجلسة؟ الملفات والمرفقات كيبقاو.",
    "chat_clear_dialog_confirm": "فرّغ",
    "chat_show_sidebar": "وري قائمة المحادثات",
    "chat_hide_sidebar": "خبّي قائمة المحادثات",
    "chat_title_pill_session_default": "بلا عنوان",
    "chat_new_chat_stop_dialog_body": "كاينة مهمة خدّامة فهاد المحادثة. محادثة جديدة غادي توقّفها.",
    "chat_new_chat_stop_dialog_confirm": "وقّف وابدا محادثة جديدة",
    "chat_load_older_messages": "↑ حمّل رسائل أقدم",
    "chat_message_large_expand": "دوس باش توسّع",
    "chat_message_large_export": "صدّر لملف",
    "chat_message_large_export_ok": "تصدّر",
    "chat_message_large_export_fail": "التصدير فشل",
    "chat_edit_exit_button": "خروج من وضع التعديل",
    # session list
    "sessionlist_section_pinned": "مثبّتة",
    "sessionlist_section_today": "اليوم",
    "sessionlist_section_yesterday": "البارح",
    "sessionlist_section_this_week": "هاد السيمانة",
    "sessionlist_section_this_month": "هاد الشهر",
    "sessionlist_section_earlier": "قبل",
    "sessionlist_settings": "الإعدادات",
    "sessionlist_shell": "الطرفية",
    "sessionlist_shell_terminal": "طرفية النظام",
    "sessionlist_rootfs_management": "إدارة نظام الملفات",
    "sessionlist_open_browser": "فتح المتصفح",
    "sessionlist_browser_settings": "إعدادات المتصفح",
    "sessionlist_pin": "ثبّت",
    "sessionlist_unpin": "حيّد التثبيت",
    "sessionlist_export": "صدّر",
    "sessionlist_edit_title_category": "عدّل العنوان والتصنيف",
    "sessionlist_regenerate_title": "ولّد عنوان جديد",
    "sessionlist_duplicate": "نسخة",
    "sessionlist_search_action": "قلّب",
    "sessionlist_dismiss": "خبّي",
    "sessionlist_delete_one_title": "تحذف المحادثة؟",
    "sessionlist_delete_message": "ما يمكنش ترجع.",
    "sessionlist_select_all": "اختر الكل",
    "sessionlist_deselect_all": "ألغي الاختيار",
    "sessionlist_scheduled_tasks": "مهام مجدولة",
    "sessionlist_welcome_title": "مرحبا في Sufyan X Power AI",
    "sessionlist_welcome_subtitle": "تلات خطوات ويكون عندك مساعد ساكن فالتليفون ديالك.",
    "sessionlist_welcome_step1_title": "زيد مزوّد",
    "sessionlist_welcome_step1_subtitle": "حط مفتاح API ولا دخل بـOAuth",
    "sessionlist_welcome_step2_title": "اختر النماذج",
    "sessionlist_welcome_step2_subtitle": "اختر النماذج اللي بغيتي",
    "sessionlist_welcome_step2_locked": "كمّل الخطوة 1 قبل",
    "sessionlist_welcome_step3_title": "ابدا محادثة",
    "sessionlist_welcome_step3_subtitle": "دوس باش تبدا",
    "sessionlist_welcome_step3_locked": "كمّل الخطوة 2 قبل",
    "sessionlist_welcome_step_done": "سالا",
    # onboarding
    "onboarding_welcome_title": "مرحبا في Sufyan X Power AI",
    "onboarding_welcome_subtitle": "مساعد عندو طرفية ومتصفح خاص بيه، كيخدم فهاد التليفون.",
    "onboarding_get_started": "يالله نبداو",
    "onboarding_provider_title": "زيد مزوّد",
    "onboarding_provider_subtitle": "دخّل مفتاح API ديال مزوّد واحد على الأقل باش تبدا.",
    "onboarding_save_api_key": "حفظ المفتاح",
    "onboarding_saved": "محفوظ",
    "onboarding_select_models_title": "اختر النماذج",
    "onboarding_select_models_subtitle": "اختر حتى 3 نماذج للمجموعة الافتراضية.",
    "onboarding_search_models": "قلّب على نماذج",
    "onboarding_loading_models": "كنحمّل النماذج…",
    # permissions
    "perm_title": "الأذونات",
    "perm_reset_all": "صفّر الكل",
    "perm_reset_confirm_title": "تصفّر كل الأذونات؟",
    "perm_reset_confirm_text": "هادشي غادي يرجّع كل الأذونات للحالة الأصلية. نكمّل؟",
    "perm_reset_confirm": "صفّر",
    "perm_level_bypass": "بلا سؤال",
    "perm_level_ask_once": "مرة فكل تشغيل",
    "perm_level_not_allowed": "ممنوع",
    "perm_section_a11y": "الوصولية",
    "perm_section_privacy": "الخصوصية",
    "perm_section_media": "الوسائط",
    "perm_section_system": "النظام",
    "perm_tool_calendar": "التقويم",
    "perm_tool_location": "الموقع",
    "perm_tool_clipboard": "الحافظة",
    "perm_tool_contacts": "جهات الاتصال",
    "perm_tool_photos": "الصور",
    "perm_system_authorization": "إذن النظام",
    "perm_agent_policy": "إذن الوكيل",
    "perm_a11y_system_ready": "الخدمة خدّامة",
    "perm_a11y_system_disabled": "الخدمة ماشي خدّامة",
    "perm_a11y_open_settings": "فتح إعدادات الوصولية",
    # accessibility repair
    "a11y_repair_dialog_title": "الوصولية تطفت",
    "a11y_repair_action_repair": "صلّح دابا",
    "a11y_repair_action_open_settings": "فتح الإعدادات",
    "a11y_repair_cancel": "ماشي دابا",
    "a11y_repair_section_header": "محتاج انتباه",
    "a11y_repair_row_shizuku": "صلّح إذن الوصولية",
    "a11y_repair_row_manual": "عاود شغّل الوصولية",
    "a11y_repair_row_sub": "الإذن تحيّد، غالباً من وقف قسري",
    "a11y_repair_in_progress": "كنصلّح…",
    "a11y_repair_failed": "التصليح فشل، جرّب من الإعدادات",
    # composer
    "composer_swipe_release_to_send": "خلي باش تصيفط",
    "composer_swipe_release_to_queue": "خلي باش تحط فالصف",
}


def arabic() -> None:
    default = RES / "values" / "strings.xml"
    if not default.exists():
        missing.append("res/values/strings.xml")
        return
    text = default.read_text(encoding="utf-8")
    have = set(re.findall(r'<string name="([^"]+)"', text))

    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        "<!-- Arabic (Moroccan). Added by scripts/sufyan-rebrand.py; only keys that exist",
        "     in values/strings.xml, so every other language keeps its own fallback. -->",
        "<resources>",
    ]
    for key, value in AR.items():
        if key not in have:
            missing.append(f"values-ar: {key} is not a string in values/strings.xml")
            continue
        lines.append(f'    <string name="{key}">{value}</string>')
    lines.append("</resources>")
    write(RES / "values-ar" / "strings.xml", "\n".join(lines) + "\n")

    # Android offers a per-app language only when locales_config.xml names it.
    cfg = RES / "xml" / "locales_config.xml"
    if cfg.exists() and 'android:name="ar"' not in cfg.read_text(encoding="utf-8"):
        sub(
            cfg,
            r'(<locale android:name="en"/>)',
            r'\1\n    <!-- Arabic: added by scripts/sufyan-rebrand.py. -->\n'
            r'    <locale android:name="ar"/>',
        )

    # The in-app language picker is a hard-coded list, so it needs its own row.
    picker = JAVA / "com" / "openminis" / "app" / "ui" / "settings" / "AppearanceScreen.kt"
    if picker.exists() and '"ar"' not in picker.read_text(encoding="utf-8"):
        sub(
            picker,
            r'(    LanguageOption\("en", "[^"]+", "English"\),\n)',
            r'\1    // Arabic: added by scripts/sufyan-rebrand.py. Flag MA, self-name العربية.\n'
            r'    LanguageOption("ar", "\\uD83C\\uDDF2\\uD83C\\uDDE6", "العربية"),\n',
        )


# ------------------------------------------------------------------------ icon
FOREGROUND = """<?xml version="1.0" encoding="utf-8"?>
<!-- Sufyan X Power AI: placeholder mark written by scripts/sufyan-rebrand.py.
     Replace with your own logo: drop a 1024x1024 PNG at assets/brand/sufyan-icon.png
     and run the script again. The nanoMuse mark is theirs and must not be reused. -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:pathData="M41,41 L67,67"
        android:strokeColor="#FFFFFF"
        android:strokeWidth="11"
        android:strokeLineCap="round" />
    <path
        android:pathData="M67,41 L41,67"
        android:strokeColor="#FFFFFF"
        android:strokeWidth="11"
        android:strokeLineCap="round" />
</vector>
"""

MONOCHROME = FOREGROUND.replace("#FFFFFF", "#000000").replace(
    "placeholder mark written", "monochrome layer written"
)

BG = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <!-- Sufyan X Power AI: written by scripts/sufyan-rebrand.py. -->
    <color name="ic_launcher_background">#0B1220</color>
</resources>
"""


def icon() -> None:
    for name in ("ic_launcher_foreground_nm.xml", "ic_launcher_foreground_nm_dark.xml"):
        p = RES / "drawable" / name
        if p.exists():
            write(p, FOREGROUND)
    p = RES / "drawable" / "ic_launcher_monochrome.xml"
    if p.exists():
        write(p, MONOCHROME)
    for d in ("values", "values-night"):
        p = RES / d / "ic_launcher_background.xml"
        if p.exists():
            write(p, BG)

    # Legacy launchers (API < 26) read the PNGs, not the adaptive XML.
    try:
        from PIL import Image, ImageDraw  # noqa: PLC0415
    except Exception:
        print("! pillow is not installed: the old PNG launcher icons still carry the "
              "upstream mark. `pip install pillow` and run again.", file=sys.stderr)
        return
    SIZES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    for d in sorted(RES.glob("mipmap-*")):
        size = SIZES.get(d.name.split("-")[-1])
        p = d / "ic_launcher.png"
        if size is None or not p.exists():
            continue
            s = size * 4
            img = Image.new("RGBA", (s, s), (11, 18, 32, 255))
            dr = ImageDraw.Draw(img)
            w = int(s * 0.11)
            a, b = int(s * 0.30), int(s * 0.70)
            for x0, y0, x1, y1 in ((a, a, b, b), (b, a, a, b)):
                dr.line((x0, y0, x1, y1), fill=(255, 255, 255, 255), width=w)
                for x, y in ((x0, y0), (x1, y1)):
                    dr.ellipse((x - w // 2, y - w // 2, x + w // 2, y + w // 2),
                               fill=(255, 255, 255, 255))
            img = img.resize((size, size), Image.LANCZOS)
            out = io.BytesIO()
            img.save(out, "PNG")
            data = out.getvalue()
            if p.read_bytes() == data:
                continue
            changed.append(str(p.relative_to(ROOT)))
            if not CHECK:
                p.write_bytes(data)


# --------------------------------------------------------------------- notices
NOTICE_BLOCK = f"""
--------------------------------------------------------------------------

Sufyan X Power AI is a renamed and modified version of nanoMuse.

Modified by Sufyan X Power ({REPO_URL}) on {MODIFIED}, from nanoMuse
{VERSION_NAME.split("-")[0]} by the nanoMuse contributors.

Every copyright notice above, the LICENSE file and this NOTICE stay exactly
as the nanoMuse contributors wrote them: this version is distributed under
the GNU General Public License version 3 or later, like the original, and
the complete corresponding source of every build is {REPO_URL}
together with the submodules android/deps/proot and android/deps/ish.

The nanoMuse name, the nanoMuse mark and the OpenMinis name are not used by
this version and do not endorse it.
"""

SUFYAN_MD = f"""# Sufyan X Power AI

A renamed, Arabic-first build of [nanoMuse](https://github.com/nano-muse/nanoMuse),
made by Sufyan X Power.

- App id: `{APP_ID}`
- Version: `{VERSION_NAME}` (versionCode {VERSION_CODE})
- Modified: {MODIFIED}
- Source of this build: {REPO_URL}
- Upstream: nanoMuse 1.0.11, GPL-3.0-or-later

## What changed

Only what `scripts/sufyan-rebrand.py` does, and nothing else: the app id, the
product name in the display strings, an Arabic translation of the main screens,
the launcher icon, and the version.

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

    # The APK carries its licences; the modification notice belongs there too.
    lic = MAIN / "assets" / "nanomuse" / "licenses"
    if lic.exists():
        write(lic / "SUFYAN-NOTICE.txt", NOTICE_BLOCK.lstrip("\n"))
        src = (ROOT / "LICENSE").read_text(encoding="utf-8")
        write(lic / "GPL-3.0.txt", src)


def main() -> int:
    if not (APP / "build.gradle.kts").exists():
        print("run me from the repository root (app/build.gradle.kts not found)", file=sys.stderr)
        return 2
    gradle()
    strings()
    arabic()
    icon()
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
