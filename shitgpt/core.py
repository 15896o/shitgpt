from __future__ import annotations
import os, re, shutil, stat, time
from pathlib import Path
from typing import Iterable

DEFAULT_EXTENSIONS = {".tmp", ".temp", ".part", ".cache"}


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=True))
        return True
    except (ValueError, OSError):
        return False


def scan_temp_files(root: str | Path, older_than_hours: float = 24,
                    extensions: Iterable[str] = DEFAULT_EXTENSIONS) -> list[dict]:
    """List eligible regular files; never follows symlinks or reads contents."""
    base = Path(root).expanduser()
    if not base.exists() or not base.is_dir() or base.is_symlink():
        raise ValueError("扫描目录必须是存在的普通目录，且不能是符号链接")
    allowed = {e.lower() if e.startswith(".") else "." + e.lower() for e in extensions}
    cutoff = time.time() - max(0, older_than_hours) * 3600
    found = []
    for current, dirs, files in os.walk(base, followlinks=False):
        current_path = Path(current)
        dirs[:] = [d for d in dirs if not (current_path / d).is_symlink()]
        for name in files:
            p = current_path / name
            try:
                if p.is_symlink() or p.suffix.lower() not in allowed or not p.is_file():
                    continue
                st = p.stat(follow_symlinks=False)
                if st.st_mtime <= cutoff and _inside(p, base):
                    found.append({"_path": p, "name": p.name, "size_bytes": st.st_size,
                                  "modified": st.st_mtime,
                                  "_stat": (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)})
            except OSError:
                continue
    return sorted(found, key=lambda x: (x["modified"], x["name"]))


def directory_usage(root: str | Path) -> dict:
    base = Path(root).expanduser()
    if not base.exists() or not base.is_dir() or base.is_symlink():
        raise ValueError("监测目录必须是存在的普通目录，且不能是符号链接")
    total = count = 0
    for current, dirs, files in os.walk(base, followlinks=False):
        cp = Path(current)
        dirs[:] = [d for d in dirs if not (cp / d).is_symlink()]
        for name in files:
            p = cp / name
            try:
                if p.is_symlink() or not p.is_file():
                    continue
                total += p.stat(follow_symlinks=False).st_size
                count += 1
            except OSError:
                pass
    return {"path_label": base.name or "directory", "files": count,
            "used_bytes": total, "used_mb": round(total / 1024**2, 3)}


def monitor(root: str | Path, threshold_mb: float = 500,
            context_used: int | None = None, context_capacity: int | None = None) -> dict:
    usage = directory_usage(root)
    threshold_bytes = max(0, int(threshold_mb * 1024**2))
    alert = usage["used_bytes"] >= threshold_bytes
    context = None
    if context_used is not None or context_capacity is not None:
        if context_used is None or context_capacity is None or context_capacity <= 0 or context_used < 0:
            raise ValueError("上下文用量必须同时提供非负 used 和正数 capacity")
        pct = min(100.0, context_used / context_capacity * 100)
        context = {"used": context_used, "capacity": context_capacity,
                   "percent": round(pct, 1), "alert": pct >= 85}
    return {"usage": usage, "threshold_mb": threshold_mb, "alert": alert,
            "context": context, "context_source": "agent_supplied" if context else "unknown"}


def clean_files(root: str | Path, candidates: list[dict], confirm: bool = False) -> dict:
    """Delete only previously scanned candidates after explicit confirmation."""
    base = Path(root).expanduser().resolve(strict=True)
    before = directory_usage(base)["used_bytes"]
    deleted, freed, skipped, failed = 0, 0, 0, 0
    outcomes = []
    for item in candidates:
        p = Path(item["_path"])
        try:
            st = os.lstat(p)
            if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode) or not _inside(p, base):
                skipped += 1
                outcomes.append({"name": p.name, "size_bytes": int(item.get("size_bytes", 0)), "status": "skipped"})
                continue
            scanned_stat = item.get("_stat")
            if scanned_stat is not None and (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns) != tuple(scanned_stat):
                skipped += 1
                outcomes.append({"name": p.name, "size_bytes": st.st_size, "status": "changed"})
                continue
            size = st.st_size
            if not confirm:
                skipped += 1
                outcomes.append({"name": p.name, "size_bytes": size, "status": "dry_run"})
                continue
            p.unlink()
            deleted += 1
            freed += size
            outcomes.append({"name": p.name, "size_bytes": size, "status": "deleted"})
        except FileNotFoundError:
            skipped += 1
        except OSError:
            failed += 1
            outcomes.append({"name": p.name, "size_bytes": int(item.get("size_bytes", 0)), "status": "failed"})
    after = directory_usage(base)["used_bytes"]
    return {"confirmed": confirm, "deleted_count": deleted, "freed_bytes": freed,
            "freed_mb": round(freed / 1024**2, 3), "before_bytes": before,
            "after_bytes": after, "skipped_count": skipped, "failed_count": failed,
            "outcomes": outcomes}
