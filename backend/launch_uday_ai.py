from __future__ import annotations

import os
import threading
import time
import webbrowser
from pathlib import Path

import uvicorn

# Packaging/runtime launcher: runs backend and opens local UI.
# When frontend/dist exists, FastAPI serves it at /.


def open_browser_later(url: str, delay: float = 1.5) -> None:
    def _open() -> None:
        time.sleep(delay)
        try:
            webbrowser.open(url)
        except Exception:
            pass

    threading.Thread(target=_open, daemon=True).start()


def main() -> None:
    host = os.environ.get("UDAY_AI_HOST", "127.0.0.1")
    port = int(os.environ.get("UDAY_AI_PORT", "8000"))
    url = f"http://{host}:{port}/"
    open_browser_later(url)
    uvicorn.run("app.main:app", host=host, port=port, reload=False, log_level="info")


if __name__ == "__main__":
    # Ensure working directory is backend folder when launched from packaged scripts/exe contexts
    backend_dir = Path(__file__).resolve().parent
    os.chdir(backend_dir)
    main()
