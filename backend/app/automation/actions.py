from __future__ import annotations

import os
import platform
import re
import subprocess
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote_plus, urlparse


class ActionError(Exception):
    """User-safe automation action error."""


def _is_windows() -> bool:
    return platform.system().lower() == "windows"


def _ensure_windows() -> None:
    if not _is_windows():
        raise ActionError("Windows automation actions are only supported on Windows.")


def _safe_text(value: Any, field: str, max_len: int = 300) -> str:
    text = str(value or "").strip()
    if not text:
        raise ActionError(f"{field} is required.")
    if len(text) > max_len:
        raise ActionError(f"{field} is too long (max {max_len} characters).")
    # Reject control characters that can hide intent in logs/UI
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", text):
        raise ActionError(f"{field} contains invalid control characters.")
    return text


def _safe_url(value: Any) -> str:
    url = _safe_text(value, "URL", max_len=500)
    parsed = urlparse(url)
    if parsed.scheme.lower() not in {"http", "https"}:
        raise ActionError("Only http/https URLs are allowed.")
    if not parsed.netloc:
        raise ActionError("URL must include a valid host.")
    # Disallow embedded credentials in URLs for safer previews/sharing
    if parsed.username or parsed.password:
        raise ActionError("URLs with embedded credentials are not allowed.")
    return url


def _allowed_base_dirs() -> list[Path]:
    home = Path.home()
    return [
        (home / "Desktop").resolve(),
        (home / "Documents").resolve(),
        (home / "Downloads").resolve(),
        home.resolve(),
    ]


def _resolve_safe_folder_path(raw_path: Any) -> Path:
    raw = _safe_text(raw_path, "Folder path", max_len=260)
    expanded = os.path.expandvars(os.path.expanduser(raw))
    path = Path(expanded)
    if not path.is_absolute():
        path = (Path.home() / path).resolve()
    else:
        path = path.resolve()

    bases = _allowed_base_dirs()
    allowed = False
    for base in bases:
        try:
            # Defense in depth: ensure resolved target stays within a resolved allowed base
            common = os.path.commonpath([str(path), str(base)])
            if os.path.normcase(common) == os.path.normcase(str(base)):
                allowed = True
                break
        except Exception:
            continue
    if not allowed:
        raise ActionError(
            "Folder creation is restricted to your user folders (Home/Desktop/Documents/Downloads)."
        )
    if path.drive == "":
        raise ActionError("A valid drive path is required.")
    return path


def _load_pyautogui():
    try:
        import pyautogui  # type: ignore

        pyautogui.FAILSAFE = True
        return pyautogui
    except Exception as e:  # pragma: no cover - environment dependent
        raise ActionError(
            "pyautogui is not available. Install backend dependencies: pip install -r requirements.txt"
        ) from e


def _load_pygetwindow():
    try:
        import pygetwindow as gw  # type: ignore

        return gw
    except Exception as e:  # pragma: no cover
        raise ActionError(
            "pygetwindow is not available. Install backend dependencies: pip install -r requirements.txt"
        ) from e


def _launch_allowlisted_app(key: str) -> dict[str, Any]:
    _ensure_windows()
    commands: dict[str, list[str]] = {
        "notepad": ["cmd", "/c", "start", "", "notepad"],
        "calculator": ["cmd", "/c", "start", "", "calc"],
        "explorer": ["cmd", "/c", "start", "", "explorer"],
        "chrome": ["cmd", "/c", "start", "", "chrome"],
        "edge": ["cmd", "/c", "start", "", "msedge"],
        "vscode": ["cmd", "/c", "start", "", "code"],
    }
    if key not in commands:
        raise ActionError("Requested application is not in the allowlist.")

    try:
        subprocess.Popen(commands[key], shell=False)
    except Exception as e:
        raise ActionError(f"Failed to launch application: {e}") from e

    return {"launched": key}


def _open_url(url: str) -> dict[str, Any]:
    safe = _safe_url(url)
    ok = webbrowser.open(safe)
    if not ok:
        raise ActionError("Failed to open URL in the default browser.")
    return {"url": safe}


def _search_google(query: Any) -> dict[str, Any]:
    q = _safe_text(query, "Search query", max_len=200)
    url = f"https://www.google.com/search?q={quote_plus(q)}"
    return _open_url(url) | {"query": q}


def _search_youtube(query: Any) -> dict[str, Any]:
    q = _safe_text(query, "Search query", max_len=200)
    url = f"https://www.youtube.com/results?search_query={quote_plus(q)}"
    return _open_url(url) | {"query": q}


def _get_time_info(_: dict[str, Any]) -> dict[str, Any]:
    now = datetime.now()
    return {
        "local_time": now.strftime("%H:%M:%S"),
        "local_date": now.strftime("%Y-%m-%d"),
        "local_datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
    }


def _take_screenshot(_: dict[str, Any]) -> dict[str, Any]:
    _ensure_windows()
    pag = _load_pyautogui()
    pictures = Path.home() / "Pictures" / "UDAY-AI"
    pictures.mkdir(parents=True, exist_ok=True)
    file_path = pictures / f"screenshot-{datetime.now().strftime('%Y%m%d-%H%M%S')}.png"
    image = pag.screenshot()
    image.save(str(file_path))
    return {"path": str(file_path)}


def _list_windows(_: dict[str, Any]) -> dict[str, Any]:
    _ensure_windows()
    gw = _load_pygetwindow()
    titles: list[str] = []
    try:
        for w in gw.getAllWindows():
            title = (getattr(w, "title", "") or "").strip()
            if title:
                titles.append(title)
    except Exception as e:
        raise ActionError(f"Unable to list windows: {e}") from e
    # de-duplicate preserving order
    seen = set()
    uniq = []
    for t in titles:
        if t not in seen:
            uniq.append(t)
            seen.add(t)
    return {"count": len(uniq), "windows": uniq[:50]}


def _minimize_all(_: dict[str, Any]) -> dict[str, Any]:
    _ensure_windows()
    pag = _load_pyautogui()
    pag.hotkey("win", "d")
    return {"minimized": True}


def _switch_window(params: dict[str, Any]) -> dict[str, Any]:
    _ensure_windows()
    gw = _load_pygetwindow()
    title_query = _safe_text(params.get("title"), "Window title", max_len=200).lower()
    try:
        windows = [w for w in gw.getAllWindows() if (getattr(w, "title", "") or "").strip()]
        match = None
        for w in windows:
            if title_query in (w.title or "").lower():
                match = w
                break
        if not match:
            raise ActionError("No matching window title found.")
        if getattr(match, "isMinimized", False):
            match.restore()
        match.activate()
        time.sleep(0.1)
    except ActionError:
        raise
    except Exception as e:
        raise ActionError(f"Unable to switch window: {e}") from e
    return {"activated_title": match.title}


def _media_key(key: str) -> dict[str, Any]:
    _ensure_windows()
    pag = _load_pyautogui()
    pag.press(key)
    return {"key": key}


def _create_folder(params: dict[str, Any]) -> dict[str, Any]:
    folder_path = _resolve_safe_folder_path(params.get("path"))
    folder_path.mkdir(parents=True, exist_ok=True)
    return {"path": str(folder_path), "created_or_exists": True}


def _lock_computer(_: dict[str, Any]) -> dict[str, Any]:
    _ensure_windows()
    subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"], shell=False)
    return {"locked": True}


def _shutdown_computer(params: dict[str, Any]) -> dict[str, Any]:
    _ensure_windows()
    delay = int(params.get("delay_seconds", 60) or 60)
    if delay < 10 or delay > 600:
        raise ActionError("Shutdown delay must be between 10 and 600 seconds.")
    subprocess.Popen(["shutdown", "/s", "/t", str(delay)], shell=False)
    return {"scheduled": "shutdown", "delay_seconds": delay, "note": "Use Cancel Scheduled Shutdown to abort."}


def _restart_computer(params: dict[str, Any]) -> dict[str, Any]:
    _ensure_windows()
    delay = int(params.get("delay_seconds", 60) or 60)
    if delay < 10 or delay > 600:
        raise ActionError("Restart delay must be between 10 and 600 seconds.")
    subprocess.Popen(["shutdown", "/r", "/t", str(delay)], shell=False)
    return {"scheduled": "restart", "delay_seconds": delay, "note": "Use Cancel Scheduled Shutdown to abort."}


def _cancel_shutdown(_: dict[str, Any]) -> dict[str, Any]:
    _ensure_windows()
    try:
        subprocess.run(["shutdown", "/a"], check=True, capture_output=True, text=True, shell=False)
        return {"cancelled": True}
    except subprocess.CalledProcessError as e:
        msg = (e.stderr or e.stdout or "").strip() or "No shutdown/restart was scheduled."
        raise ActionError(msg) from e


ActionHandler = Callable[[dict[str, Any]], dict[str, Any]]


def _wrap_no_params(fn: Callable[[dict[str, Any]], dict[str, Any]]) -> ActionHandler:
    return lambda params: fn(params or {})


ACTIONS: dict[str, dict[str, Any]] = {
    "get_current_time": {
        "title": "Get Current Time",
        "description": "Read the current local date and time from the computer.",
        "risk": "low",
        "requires_confirmation": False,
        "params": [],
        "handler": _wrap_no_params(_get_time_info),
    },
    "open_notepad": {
        "title": "Open Notepad",
        "description": "Launch Notepad (allowlisted Windows app).",
        "risk": "low",
        "requires_confirmation": False,
        "params": [],
        "handler": lambda _: _launch_allowlisted_app("notepad"),
    },
    "open_calculator": {
        "title": "Open Calculator",
        "description": "Launch Calculator (allowlisted Windows app).",
        "risk": "low",
        "requires_confirmation": False,
        "params": [],
        "handler": lambda _: _launch_allowlisted_app("calculator"),
    },
    "open_file_explorer": {
        "title": "Open File Explorer",
        "description": "Launch File Explorer.",
        "risk": "low",
        "requires_confirmation": False,
        "params": [],
        "handler": lambda _: _launch_allowlisted_app("explorer"),
    },
    "open_chrome": {
        "title": "Open Google Chrome",
        "description": "Launch Google Chrome if installed and available.",
        "risk": "low",
        "requires_confirmation": False,
        "params": [],
        "handler": lambda _: _launch_allowlisted_app("chrome"),
    },
    "open_edge": {
        "title": "Open Microsoft Edge",
        "description": "Launch Microsoft Edge.",
        "risk": "low",
        "requires_confirmation": False,
        "params": [],
        "handler": lambda _: _launch_allowlisted_app("edge"),
    },
    "open_vscode": {
        "title": "Open VS Code",
        "description": "Launch Visual Studio Code via the 'code' command if available.",
        "risk": "low",
        "requires_confirmation": False,
        "params": [],
        "handler": lambda _: _launch_allowlisted_app("vscode"),
    },
    "open_url": {
        "title": "Open URL",
        "description": "Open an http/https URL in the default browser.",
        "risk": "medium",
        "requires_confirmation": True,
        "params": [{"name": "url", "type": "string", "required": True, "label": "URL (http/https)"}],
        "handler": lambda p: _open_url(p.get("url")),
    },
    "search_google": {
        "title": "Search Google",
        "description": "Open Google search results for a query in the default browser.",
        "risk": "medium",
        "requires_confirmation": True,
        "params": [{"name": "query", "type": "string", "required": True, "label": "Search query"}],
        "handler": lambda p: _search_google(p.get("query")),
    },
    "search_youtube": {
        "title": "Search YouTube",
        "description": "Open YouTube search results for a query in the default browser.",
        "risk": "medium",
        "requires_confirmation": True,
        "params": [{"name": "query", "type": "string", "required": True, "label": "Search query"}],
        "handler": lambda p: _search_youtube(p.get("query")),
    },
    "take_screenshot": {
        "title": "Take Screenshot",
        "description": "Capture the screen and save it to Pictures/UDAY-AI.",
        "risk": "medium",
        "requires_confirmation": True,
        "params": [],
        "handler": _wrap_no_params(_take_screenshot),
    },
    "list_open_windows": {
        "title": "List Open Windows",
        "description": "List visible window titles (read-only).",
        "risk": "low",
        "requires_confirmation": False,
        "params": [],
        "handler": _wrap_no_params(_list_windows),
    },
    "minimize_all_windows": {
        "title": "Minimize All Windows",
        "description": "Show desktop (Win+D).",
        "risk": "medium",
        "requires_confirmation": True,
        "params": [],
        "handler": _wrap_no_params(_minimize_all),
    },
    "switch_window": {
        "title": "Switch Window",
        "description": "Activate a window whose title contains the provided text.",
        "risk": "medium",
        "requires_confirmation": True,
        "params": [{"name": "title", "type": "string", "required": True, "label": "Window title contains"}],
        "handler": lambda p: _switch_window(p or {}),
    },
    "volume_up": {
        "title": "Volume Up",
        "description": "Increase system volume (media key).",
        "risk": "low",
        "requires_confirmation": False,
        "params": [],
        "handler": lambda _: _media_key("volumeup"),
    },
    "volume_down": {
        "title": "Volume Down",
        "description": "Decrease system volume (media key).",
        "risk": "low",
        "requires_confirmation": False,
        "params": [],
        "handler": lambda _: _media_key("volumedown"),
    },
    "volume_mute": {
        "title": "Mute / Unmute",
        "description": "Toggle system mute (media key).",
        "risk": "low",
        "requires_confirmation": False,
        "params": [],
        "handler": lambda _: _media_key("volumemute"),
    },
    "create_folder": {
        "title": "Create Folder",
        "description": "Create a folder only inside your user folders (Home/Desktop/Documents/Downloads).",
        "risk": "medium",
        "requires_confirmation": True,
        "params": [{"name": "path", "type": "string", "required": True, "label": "Folder path (inside your user folders)"}],
        "handler": lambda p: _create_folder(p or {}),
    },
    "lock_computer": {
        "title": "Lock Computer",
        "description": "Lock the Windows session.",
        "risk": "high",
        "requires_confirmation": True,
        "params": [],
        "handler": _wrap_no_params(_lock_computer),
    },
    "shutdown_computer": {
        "title": "Shutdown Computer (Scheduled)",
        "description": "Schedule Windows shutdown after a delay (default 60s). Requires confirmation. Use cancel action to abort.",
        "risk": "high",
        "requires_confirmation": True,
        "params": [{"name": "delay_seconds", "type": "integer", "required": False, "label": "Delay seconds (10-600)", "default": 60}],
        "handler": lambda p: _shutdown_computer(p or {}),
    },
    "restart_computer": {
        "title": "Restart Computer (Scheduled)",
        "description": "Schedule Windows restart after a delay (default 60s). Requires confirmation. Use cancel action to abort.",
        "risk": "high",
        "requires_confirmation": True,
        "params": [{"name": "delay_seconds", "type": "integer", "required": False, "label": "Delay seconds (10-600)", "default": 60}],
        "handler": lambda p: _restart_computer(p or {}),
    },
    "cancel_shutdown": {
        "title": "Cancel Scheduled Shutdown/Restart",
        "description": "Abort a scheduled shutdown or restart (shutdown /a).",
        "risk": "low",
        "requires_confirmation": False,
        "params": [],
        "handler": _wrap_no_params(_cancel_shutdown),
    },
}


def list_actions() -> list[dict[str, Any]]:
    items = []
    for action_id, spec in ACTIONS.items():
        items.append(
            {
                "id": action_id,
                "title": spec["title"],
                "description": spec["description"],
                "risk": spec["risk"],
                "requires_confirmation": spec["requires_confirmation"],
                "params": spec.get("params", []),
            }
        )
    return sorted(items, key=lambda x: ({"low": 0, "medium": 1, "high": 2}.get(x["risk"], 9), x["title"]))


def _normalize_params(action_id: str, params: dict[str, Any] | None) -> dict[str, Any]:
    spec = ACTIONS.get(action_id)
    if not spec:
        raise ActionError("Action is not allowlisted.")
    provided = params or {}
    normalized: dict[str, Any] = {}
    for p in spec.get("params", []):
        name = p["name"]
        value = provided.get(name, p.get("default"))
        if p.get("required") and (value is None or str(value).strip() == ""):
            raise ActionError(f"{p.get('label', name)} is required.")
        if value is None:
            continue
        if p.get("type") == "integer":
            try:
                value = int(value)
            except Exception:
                raise ActionError(f"{p.get('label', name)} must be an integer.")
            # Early validation for sensitive scheduling actions (better preview safety/UX)
            if name == "delay_seconds" and action_id in {"shutdown_computer", "restart_computer"}:
                if value < 10 or value > 600:
                    raise ActionError("Shutdown delay must be between 10 and 600 seconds.")
        normalized[name] = value
    # ignore unknown params (never pass arbitrary extra data to handlers)
    return normalized


def preview_action(action_id: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    spec = ACTIONS.get(action_id)
    if not spec:
        raise ActionError("Action is not allowlisted.")
    normalized = _normalize_params(action_id, params)

    # Extra explicit preview details for sensitive actions
    details = {"action_id": action_id, "params": normalized}
    if action_id == "open_url":
        details["resolved_url"] = _safe_url(normalized.get("url"))
    if action_id == "search_google":
        q = _safe_text(normalized.get("query"), "Search query", 200)
        details["resolved_url"] = f"https://www.google.com/search?q={quote_plus(q)}"
    if action_id == "search_youtube":
        q = _safe_text(normalized.get("query"), "Search query", 200)
        details["resolved_url"] = f"https://www.youtube.com/results?search_query={quote_plus(q)}"
    if action_id == "create_folder":
        details["resolved_path"] = str(_resolve_safe_folder_path(normalized.get("path")))

    summary = f"{spec['title']} ({action_id})"
    return {
        "action_id": action_id,
        "title": spec["title"],
        "description": spec["description"],
        "risk": spec["risk"],
        "requires_confirmation": spec["requires_confirmation"],
        "params": normalized,
        "preview": details,
        "summary": summary,
    }


def execute_action(action_id: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    spec = ACTIONS.get(action_id)
    if not spec:
        raise ActionError("Action is not allowlisted.")
    normalized = _normalize_params(action_id, params)
    handler: ActionHandler = spec["handler"]
    result = handler(normalized)
    return {
        "action_id": action_id,
        "title": spec["title"],
        "risk": spec["risk"],
        "params": normalized,
        "result": result,
        "executed_at": datetime.now().isoformat(),
    }
