import platform
from datetime import datetime, timezone

import psutil


def get_system_metrics() -> dict:
    """Collect read-only local system metrics for the dashboard (Phase 3)."""
    cpu_percent = psutil.cpu_percent(interval=0.15)
    virtual_mem = psutil.virtual_memory()

    # disk_usage can raise on inaccessible drives in some environments; root/system drive is sufficient for dashboard.
    try:
        disk = psutil.disk_usage("C:\\")
        disk_info = {
            "path": "C:\\",
            "total_gb": round(disk.total / (1024 ** 3), 2),
            "used_gb": round(disk.used / (1024 ** 3), 2),
            "percent": disk.percent,
        }
    except Exception:
        disk_info = None

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "processor": platform.processor() or "Unknown",
            "python_version": platform.python_version(),
        },
        "cpu": {
            "percent": cpu_percent,
            "count_logical": psutil.cpu_count(logical=True),
            "count_physical": psutil.cpu_count(logical=False),
        },
        "memory": {
            "percent": virtual_mem.percent,
            "total_gb": round(virtual_mem.total / (1024 ** 3), 2),
            "used_gb": round(virtual_mem.used / (1024 ** 3), 2),
            "available_gb": round(virtual_mem.available / (1024 ** 3), 2),
        },
        "disk": disk_info,
    }
