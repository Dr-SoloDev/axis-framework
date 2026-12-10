"""Tiny server-side i18n foundation for the app shell.

Scope of this first phase (2026-12-11): the shell chrome (sidebar/topbar)
and the whole Settings area ship in Thai, English and Simplified Chinese.
Page bodies elsewhere are still Thai-first and move over key by key — the
fallback chain below guarantees a missing key renders Thai, never a raw key
or a blank label.

Locale resolution: an explicit ``solocorp_lang`` cookie wins (set from the
Settings language picker), then the browser ``Accept-Language``, then Thai
(the Owner's default). User content, tool output and task text are never
translated — only app chrome strings live here.
"""

from __future__ import annotations

from typing import Any

LANG_COOKIE = "solocorp_lang"
DEFAULT_LOCALE = "th"
LOCALES: tuple[str, ...] = ("th", "en", "zh-CN")

# Native display names for the language picker (never translated).
LOCALE_LABELS: dict[str, str] = {
    "th": "ไทย",
    "en": "English",
    "zh-CN": "简体中文",
}

STRINGS: dict[str, dict[str, str]] = {
    "th": {
        "home": "หน้าแรก",
        "nav_modules": "MCP tools",
        "nav_catalog": "ตลาด MCP",
        "nav_tasks": "งาน",
        "nav_automations": "ออโตเมชั่น",
        "nav_live": "Live",
        "nav_settings": "ตั้งค่า",
        "new_chat": "New chat",
        "history": "ประวัติแชท",
        "search_history": "ค้นหาประวัติแชท...",
        "settings_title": "การตั้งค่า",
        "settings_lede": "ปรับแต่งแอปให้เข้ากับวิธีทำงานของคุณ — ตั้งค่าทุกอย่างอยู่ในเครื่องนี้ ไม่ส่งข้อมูลออกไปภายนอก",
        "language_title": "ภาษาและภูมิภาค",
        "language_desc": "ภาษาของหน้าจอแอป ภาษาอื่นในระบบ (เช่น ข้อความจากโมเดล) จะแสดงตามต้นฉบับ",
        "language_label": "ภาษาของหน้าจอ",
        "language_save": "บันทึกภาษา",
        "language_saved": "บันทึกภาษาเรียบร้อย — หน้าแอปจะแสดงตามภาษาที่เลือก",
        "language_zh_note": "เวอร์ชันภาษาจีนกำลังทยอยแปลหน้าอื่นๆ เพิ่มเติม",
        "model_title": "คอนฟิกโมเดล",
        "model_desc": "ผู้ให้บริการและโมเดล AI ที่แอปใช้คุยและทำงาน — ตั้งค่า provider, โมเดล, ลิงก์เชื่อมต่อ และ API key ได้จากหน้านี้",
        "model_open": "เปิดหน้าคอนฟิกโมเดล",
        "model_current": "ปัจจุบัน",
        "appearance_title": "หน้าตาและการเข้าถึง",
        "appearance_desc": "ธีมของแอป เลือกสว่าง มืด หรือตามระบบปฏิบัติการ",
        "theme_light": "สว่าง",
        "theme_dark": "มืด",
        "theme_system": "ตามระบบ",
        "data_title": "ข้อมูลและความเป็นส่วนตัว",
        "data_desc": "แอปนี้ทำงานบนเครื่องของคุณ ข้อมูลทั้งหมดอยู่ในโฟลเดอร์ข้อมูลด้านล่าง",
        "data_root_label": "โฟลเดอร์ข้อมูล",
        "config_dir_label": "โฟลเดอร์ตั้งค่า",
        "about_title": "เกี่ยวกับแอป",
        "about_desc": "SoloCorp App — แอปผู้ช่วยองค์กร AI แบบ local-first",
        "back_to_settings": "← กลับหน้าการตั้งค่า",
        "provider_page_title": "คอนฟิกโมเดล",
    },
    "en": {
        "home": "Home",
        "nav_modules": "MCP tools",
        "nav_catalog": "MCP Marketplace",
        "nav_tasks": "Tasks",
        "nav_automations": "Automations",
        "nav_live": "Live",
        "nav_settings": "Settings",
        "new_chat": "New chat",
        "history": "Chat history",
        "search_history": "Search chat history...",
        "settings_title": "Settings",
        "settings_lede": "Tune the app to how you work — every setting stays on this machine; nothing is sent out.",
        "language_title": "Language & region",
        "language_desc": "App interface language. Other in-app text (such as model output) stays as generated.",
        "language_label": "Interface language",
        "language_save": "Save language",
        "language_saved": "Language saved — the app will now render in the selected language.",
        "language_zh_note": "The Chinese version is rolling out page by page.",
        "model_title": "Model config",
        "model_desc": "The AI provider and model the app uses to talk and work — set the provider, model, endpoint and API key here.",
        "model_open": "Open model config",
        "model_current": "Current",
        "appearance_title": "Appearance & accessibility",
        "appearance_desc": "App theme — light, dark, or follow your operating system.",
        "theme_light": "Light",
        "theme_dark": "Dark",
        "theme_system": "System",
        "data_title": "Data & privacy",
        "data_desc": "This app runs on your machine. All data lives in the data folder below.",
        "data_root_label": "Data folder",
        "config_dir_label": "Config folder",
        "about_title": "About this app",
        "about_desc": "SoloCorp App — a local-first AI organisation assistant.",
        "back_to_settings": "← Back to Settings",
        "provider_page_title": "Model config",
    },
    "zh-CN": {
        "home": "主页",
        "nav_modules": "MCP tools",
        "nav_catalog": "MCP 市场",
        "nav_tasks": "任务",
        "nav_automations": "自动化",
        "nav_live": "Live",
        "nav_settings": "设置",
        "new_chat": "New chat",
        "history": "聊天历史",
        "search_history": "搜索聊天历史...",
        "settings_title": "设置",
        "settings_lede": "按你的工作方式调整应用 — 所有设置都保存在本机，不会发送到外部。",
        "language_title": "语言与地区",
        "language_desc": "应用界面语言。应用内的其他文本（例如模型输出）将保持原文显示。",
        "language_label": "界面语言",
        "language_save": "保存语言",
        "language_saved": "语言已保存 — 应用界面将按所选语言显示。",
        "language_zh_note": "中文版正在逐页翻译完善中。",
        "model_title": "模型配置",
        "model_desc": "应用用于对话和工作的 AI 服务商与模型 — 在此设置服务商、模型、接口地址和 API 密钥。",
        "model_open": "打开模型配置",
        "model_current": "当前",
        "appearance_title": "外观与无障碍",
        "appearance_desc": "应用主题 — 浅色、深色，或跟随操作系统。",
        "theme_light": "浅色",
        "theme_dark": "深色",
        "theme_system": "跟随系统",
        "data_title": "数据与隐私",
        "data_desc": "本应用运行在你的电脑上，所有数据都保存在下方的数据文件夹中。",
        "data_root_label": "数据文件夹",
        "config_dir_label": "配置文件夹",
        "about_title": "关于本应用",
        "about_desc": "SoloCorp App — 本地优先的 AI 组织助手。",
        "back_to_settings": "← 返回设置",
        "provider_page_title": "模型配置",
    },
}


def normalize_locale(value: str | None) -> str:
    """Map any BCP-47-ish tag to a supported locale (Thai fallback)."""

    raw = str(value or "").strip().lower().replace("_", "-")
    if not raw:
        return DEFAULT_LOCALE
    if raw in ("zh-cn", "zh-hans", "zh-hans-cn") or raw.startswith("zh"):
        return "zh-CN"
    if raw.startswith("en"):
        return "en"
    if raw.startswith("th"):
        return "th"
    return DEFAULT_LOCALE


def locale_from_request(request: Any) -> str:
    """Cookie first, then Accept-Language, then the Thai default."""

    cookies = getattr(request, "cookies", None) or {}
    cookie_value = cookies.get(LANG_COOKIE)
    if cookie_value:
        return normalize_locale(cookie_value)
    headers = getattr(request, "headers", None) or {}
    accept = headers.get("accept-language", "") if hasattr(headers, "get") else ""
    for part in str(accept).split(","):
        tag = part.split(";")[0].strip()
        if tag:
            return normalize_locale(tag)
    return DEFAULT_LOCALE


def strings_for(locale: str) -> dict[str, str]:
    """All strings for a locale, Thai filling every gap (never a raw key)."""

    merged = dict(STRINGS[DEFAULT_LOCALE])
    merged.update(STRINGS.get(normalize_locale(locale), {}))
    return merged


__all__ = [
    "DEFAULT_LOCALE",
    "LANG_COOKIE",
    "LOCALES",
    "LOCALE_LABELS",
    "STRINGS",
    "locale_from_request",
    "normalize_locale",
    "strings_for",
]
