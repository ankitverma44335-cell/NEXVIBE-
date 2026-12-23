"""Lightweight system RAM monitor with zero mandatory dependencies (Windows 11 + Linux)."""
from __future__ import annotations

import ctypes
import platform
from pathlib import Path


def get_memory_summary() -> dict[str, float | str]:
    """Return total/available RAM in MB using psutil if present, else OS native APIs."""
    try:
        import psutil  # type: ignore[import-not-found]

        vm = psutil.virtual_memory()
        return {
            "total_mb": round(vm.total / (1024 * 1024), 1),
            "available_mb": round(vm.available / (1024 * 1024), 1),
            "percent_used": round(float(vm.percent), 1),
            "source": "psutil",
        }
    except Exception:
        pass

    system = platform.system()
    if system == "Windows":
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):  # type: ignore[attr-defined]
                return {
                    "total_mb": round(stat.ullTotalPhys / (1024 * 1024), 1),
                    "available_mb": round(stat.ullAvailPhys / (1024 * 1024), 1),
                    "percent_used": float(stat.dwMemoryLoad),
                    "source": "win32",
                }
        except Exception:
            pass

    proc_mem = Path("/proc/meminfo")
    if proc_mem.exists():
        info: dict[str, int] = {}
        for line in proc_mem.read_text(encoding="utf-8", errors="ignore").splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[1].isdigit():
                info[parts[0].rstrip(":")] = int(parts[1])
        total_kb = info.get("MemTotal", 0)
        avail_kb = info.get("MemAvailable", 0)
        if total_kb > 0:
            pct = round(((total_kb - avail_kb) / total_kb) * 100.0, 1)
            return {
                "total_mb": round(total_kb / 1024.0, 1),
                "available_mb": round(avail_kb / 1024.0, 1),
                "percent_used": pct,
                "source": "procfs",
            }

    return {"total_mb": 0.0, "available_mb": 0.0, "percent_used": 0.0, "source": "unknown"}
