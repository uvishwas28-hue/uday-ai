from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


@dataclass
class IntentResult:
    intent: str
    confidence: float
    params: dict[str, Any]
    response_text: str | None = None
    clarification_question: str | None = None
    action_id: str | None = None
    needs_action_preview: bool = False
    answer_text: str | None = None


_WAKE_PATTERNS = [
    r"^\s*hey\s+uday[\s,!.:-]*",
    r"^\s*hi\s+uday[\s,!.:-]*",
    r"^\s*hello\s+uday[\s,!.:-]*",
    r"^\s*uday[\s,!.:-]*",
    r"^\s*हे\s*उदय[\s,!.:-]*",
    r"^\s*अरे\s*उदय[\s,!.:-]*",
]


def normalize_text(text: str) -> str:
    t = (text or "").strip()
    for pat in _WAKE_PATTERNS:
        t = re.sub(pat, "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _contains_any(text: str, phrases: list[str]) -> bool:
    lt = text.lower()
    return any(p in lt for p in phrases)


def _extract_after(text: str, markers: list[str]) -> str:
    raw = text.strip()
    lower = raw.lower()
    for m in markers:
        idx = lower.find(m.lower())
        if idx != -1:
            candidate = raw[idx + len(m):].strip(" :,-.!?\"'“”")
            if candidate:
                return candidate
    return ""


def detect_intent(text: str, context: dict[str, Any] | None = None) -> IntentResult:
    context = context or {}
    raw = (text or "").strip()
    cleaned = normalize_text(raw)
    lt = cleaned.lower()

    if not cleaned:
        return IntentResult(
            intent="empty",
            confidence=1.0,
            params={},
            clarification_question="I didn't catch that. Please say or type your command again.",
        )

    # Greetings / identity / help
    if _contains_any(lt, ["who are you", "tum kaun ho", "aap kaun ho", "tum kya ho"]):
        return IntentResult(
            intent="identity",
            confidence=0.99,
            params={},
            answer_text="I am UDAY AI, your personal voice-controlled desktop assistant. I can help with safe, allowlisted computer actions and answer basic questions.",
        )
    if _contains_any(lt, ["what can you do", "kya kar sakte ho", "kya kar sakti ho", "help", "madad", "commands"]):
        return IntentResult(
            intent="help",
            confidence=0.98,
            params={},
            answer_text=(
                "I can help with allowlisted actions like opening apps (Chrome, Edge, Notepad, Calculator, VS Code, File Explorer), "
                "searching Google/YouTube, opening URLs, telling time, taking screenshots, listing/switching/minimizing windows, "
                "volume controls, creating folders in your user folders, and lock/shutdown/restart with confirmation. "
                "Say a command clearly, for example: 'open Chrome', 'search Google for React tutorials', or 'screenshot lo'."
            ),
        )
    if re.fullmatch(r"(hi|hello|namaste|namaskar|hey)\b[\s!.]*", lt):
        return IntentResult(intent="greeting", confidence=0.95, params={}, answer_text="Hello! How can I help you?")

    # Time/date
    if _contains_any(lt, ["current time", "what time", "time batao", "samay", "samay batao", "kitna baj", "time kya"]):
        return IntentResult(intent="automation", confidence=0.98, params={}, action_id="get_current_time", needs_action_preview=True,
                            response_text="I can show you the current time.")
    if _contains_any(lt, ["current date", "today's date", "aaj ki tareekh", "date batao", "tareekh"]):
        return IntentResult(intent="automation", confidence=0.97, params={}, action_id="get_current_time", needs_action_preview=True,
                            response_text="I can show you the current date and time.")

    # Volume
    if _contains_any(lt, ["volume up", "increase volume", "awaaz badhao", "volume badhao", "sound badhao"]):
        return IntentResult(intent="automation", confidence=0.97, params={}, action_id="volume_up", needs_action_preview=True)
    if _contains_any(lt, ["volume down", "decrease volume", "awaaz kam", "volume kam", "sound kam", "volume ghatao"]):
        return IntentResult(intent="automation", confidence=0.97, params={}, action_id="volume_down", needs_action_preview=True)
    if _contains_any(lt, ["mute", "unmute", "volume mute", "awaaz band", "mute karo"]):
        return IntentResult(intent="automation", confidence=0.97, params={}, action_id="volume_mute", needs_action_preview=True)

    # Screenshots / windows
    if _contains_any(lt, ["take screenshot", "screenshot", "screen shot", "screenshot lo", "screenshot le lo"]):
        return IntentResult(intent="automation", confidence=0.98, params={}, action_id="take_screenshot", needs_action_preview=True,
                            response_text="I can take a screenshot. Please review and confirm before execution.")
    if _contains_any(lt, ["list windows", "show windows", "open windows list", "khuli windows", "windows dikhao"]):
        return IntentResult(intent="automation", confidence=0.96, params={}, action_id="list_open_windows", needs_action_preview=True)
    if _contains_any(lt, ["minimize all", "show desktop", "minimise all", "sab windows minimize", "desktop dikhao"]):
        return IntentResult(intent="automation", confidence=0.97, params={}, action_id="minimize_all_windows", needs_action_preview=True,
                            response_text="I can minimize all windows. Please review and confirm.")
    if _contains_any(lt, ["switch window", "switch to", "window badlo", "app badlo"]):
        title = _extract_after(cleaned, ["switch window to", "switch to", "window badlo", "app badlo"])
        if not title and context.get("last_window_title"):
            title = str(context["last_window_title"])
        if not title:
            return IntentResult(intent="clarification", confidence=0.9, params={}, clarification_question="Which window should I switch to? Please tell me part of the window title.")
        return IntentResult(intent="automation", confidence=0.95, params={"title": title}, action_id="switch_window", needs_action_preview=True)

    # System power / lock (high risk)
    if _contains_any(lt, ["cancel shutdown", "cancel restart", "shutdown cancel", "restart cancel", "shutdown band karo", "abort shutdown"]):
        return IntentResult(intent="automation", confidence=0.99, params={}, action_id="cancel_shutdown", needs_action_preview=True)
    if _contains_any(lt, ["lock my computer", "lock computer", "lock pc", "computer lock", "system lock", "lock karo"]):
        return IntentResult(intent="automation", confidence=0.99, params={}, action_id="lock_computer", needs_action_preview=True,
                            response_text="Locking the computer is a sensitive action. I will show a preview and ask for confirmation.")
    if _contains_any(lt, ["shutdown", "shut down", "computer band karo", "pc band karo", "shutdown karo"]):
        return IntentResult(intent="automation", confidence=0.98, params={"delay_seconds": 60}, action_id="shutdown_computer", needs_action_preview=True,
                            response_text="Shutdown is a high-risk action. I will schedule it with a delay only after your confirmation.")
    if _contains_any(lt, ["restart", "reboot", "computer restart", "pc restart", "restart karo"]):
        return IntentResult(intent="automation", confidence=0.98, params={"delay_seconds": 60}, action_id="restart_computer", needs_action_preview=True,
                            response_text="Restart is a high-risk action. I will schedule it with a delay only after your confirmation.")

    # Search / open web
    if _contains_any(lt, ["search google for", "google search", "google par search", "google pe", "search on google"]):
        query = _extract_after(cleaned, ["search google for", "google search for", "google par search karo", "google par search", "google pe search", "search on google for", "search on google"])
        if not query:
            return IntentResult(intent="clarification", confidence=0.9, params={}, clarification_question="What should I search on Google?")
        return IntentResult(intent="automation", confidence=0.97, params={"query": query}, action_id="search_google", needs_action_preview=True)
    if _contains_any(lt, ["search youtube for", "youtube search", "youtube par search", "search on youtube"]):
        query = _extract_after(cleaned, ["search youtube for", "youtube search for", "youtube par search karo", "youtube par search", "search on youtube for", "search on youtube"])
        if not query:
            return IntentResult(intent="clarification", confidence=0.9, params={}, clarification_question="What should I search on YouTube?")
        return IntentResult(intent="automation", confidence=0.97, params={"query": query}, action_id="search_youtube", needs_action_preview=True)
    if _contains_any(lt, ["play music", "music chalao", "gaana chalao", "song chalao"]):
        query = _extract_after(cleaned, ["play music", "music chalao", "gaana chalao", "song chalao"])
        params = {"query": query} if query else {"query": "music"}
        return IntentResult(intent="automation", confidence=0.93, params=params, action_id="search_youtube", needs_action_preview=True,
                            response_text="I can open YouTube search for music. Please review and confirm.")

    # Open apps / URLs
    if _contains_any(lt, ["open chrome", "chrome kholo", "google chrome kholo"]):
        return IntentResult(intent="automation", confidence=0.99, params={}, action_id="open_chrome", needs_action_preview=True)
    if _contains_any(lt, ["open edge", "edge kholo", "microsoft edge kholo"]):
        return IntentResult(intent="automation", confidence=0.99, params={}, action_id="open_edge", needs_action_preview=True)
    if _contains_any(lt, ["open notepad", "notepad kholo"]):
        if _contains_any(lt, ["write", "type", "likho", "likh do"]):
            return IntentResult(
                intent="partial_automation",
                confidence=0.9,
                params={},
                action_id="open_notepad",
                needs_action_preview=True,
                response_text="I can safely open Notepad for you. Automatic typing is not enabled as an allowlisted action yet, so you can type the text yourself after it opens.",
            )
        return IntentResult(intent="automation", confidence=0.99, params={}, action_id="open_notepad", needs_action_preview=True)
    if _contains_any(lt, ["open calculator", "calculator kholo", "calc kholo"]):
        return IntentResult(intent="automation", confidence=0.99, params={}, action_id="open_calculator", needs_action_preview=True)
    if _contains_any(lt, ["open file explorer", "file explorer kholo", "explorer kholo", "my computer kholo", "this pc kholo", "open my project folder", "project folder kholo", "folder kholo"]):
        return IntentResult(intent="automation", confidence=0.97, params={}, action_id="open_file_explorer", needs_action_preview=True,
                            response_text="I can open File Explorer. If you need a specific project folder, please navigate to it there (opening arbitrary paths is restricted for safety).")
    if _contains_any(lt, ["open vs code", "open vscode", "vs code kholo", "vscode kholo", "visual studio code kholo"]):
        return IntentResult(intent="automation", confidence=0.98, params={}, action_id="open_vscode", needs_action_preview=True)

    # "open youtube" / "open google"
    if _contains_any(lt, ["open youtube", "youtube kholo"]):
        return IntentResult(intent="automation", confidence=0.98, params={"url": "https://www.youtube.com"}, action_id="open_url", needs_action_preview=True)
    if _contains_any(lt, ["open google", "google kholo"]):
        return IntentResult(intent="automation", confidence=0.97, params={"url": "https://www.google.com"}, action_id="open_url", needs_action_preview=True)

    # Generic open URL
    url_match = re.search(r"https?://[^\s]+", cleaned, flags=re.IGNORECASE)
    if url_match and _contains_any(lt, ["open", "kholo", "visit", "jao"]):
        return IntentResult(intent="automation", confidence=0.96, params={"url": url_match.group(0)}, action_id="open_url", needs_action_preview=True)
    if url_match:
        # If a URL is provided, ask/offer to open it
        return IntentResult(intent="automation", confidence=0.9, params={"url": url_match.group(0)}, action_id="open_url", needs_action_preview=True,
                            response_text="I found a URL in your message. I can open it after preview and confirmation.")

    # Create folder (needs safe path)
    if _contains_any(lt, ["create folder", "create a new folder", "new folder", "folder banao", "folder bana do", "naya folder"]):
        path = _extract_after(cleaned, ["create folder", "create a new folder", "new folder named", "new folder", "folder banao", "folder bana do", "naya folder"])
        if not path:
            return IntentResult(intent="clarification", confidence=0.92, params={}, clarification_question="What folder name or path should I create? (I can only create folders inside your Home, Desktop, Documents, or Downloads folders.)")
        return IntentResult(intent="automation", confidence=0.94, params={"path": path}, action_id="create_folder", needs_action_preview=True)

    # Unsupported but common requests (honest, safe responses)
    if _contains_any(lt, ["search for a file", "find a file", "file khojo", "file dhundo", "search file"]):
        return IntentResult(
            intent="unsupported",
            confidence=0.85,
            params={},
            answer_text="I can't safely search arbitrary files as an automated action yet. I can open File Explorer for you so you can search manually. Say 'open file explorer' if you'd like.",
        )

    # Small talk / acknowledgements
    if re.fullmatch(r"(thanks|thank you|dhanyavad|shukriya)\b[\s!.]*", lt):
        return IntentResult(intent="small_talk", confidence=0.9, params={}, answer_text="You're welcome!")

    # General knowledge fallback (honest, no fake answer)
    if _contains_any(lt, ["who is", "what is", "when was", "where is", "why", "how to", "explain", "capital of", "define", "kya hai", "kaun hai", "kab", "kyun", "kaise"]):
        return IntentResult(
            intent="general_knowledge",
            confidence=0.7,
            params={},
            answer_text=(
                "I can help with basic assistant tasks and allowlisted computer actions right now. "
                "For detailed general-knowledge answers, an AI/LLM provider can be integrated in a future update. "
                "If you want, ask me to perform a supported action like searching Google for this topic."
            ),
        )

    return IntentResult(
        intent="unknown",
        confidence=0.4,
        params={},
        clarification_question=(
            "I'm not sure what you want me to do. I can help with allowlisted actions like opening apps, searching Google/YouTube, "
            "telling time, screenshots, volume, windows, or lock/shutdown/restart (with confirmation). Please rephrase your command."
        ),
    )
