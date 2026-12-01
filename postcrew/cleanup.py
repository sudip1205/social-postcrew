"""Tidying the workspace: delete what is old so the disk does not fill up with finished videos, frames and run files.

Every day (when `postcrew serve` runs; time and age in the `cleanup` settings) everything older than `keep_days` (30) is deleted:
the run folders (logs, scripts, frames, videos), the planner's logs, the voice cache, the day briefs, the videos and pictures kept in
media/ and motion/, the Reels left to post by hand in instagram/, old config and history backups (*.bak*), and in the Shorts
factory (when cleanup.factory is on: the lab) every episode (script, voice, render) and render in episodes/ and out/ whose newest
file is that old. A run, a video or a picture that a post still in the Queue uses is never deleted, whatever its age.

What is NEVER deleted: config.json, secrets.json, the access token, history.json and queue.json (the history is how Postcrew knows what it
has already published), and state/ (the plan, the lessons the crew has learned, the scheduler's memory).

With `cleanup.archive_dir` set (e.g. the NAS mounted at /mnt/diptodive), every video is COPIED there before it is deleted:
<archive_dir>/<YYYY-MM>/<area>/<name> (a Reel folder from instagram/ goes whole: video, cover, caption). If that folder is not
there (the NAS is not mounted), nothing holding a video is deleted that day; the rest is cleaned as usual.

`python3 -m postcrew clean --dry-run` shows what would go; `--videos` also clears every finished video, frames and voice recording at
once (the one-off "delete my old videos"), whatever their age.
"""
import json
import os
import shutil
import time
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv", ".m4v"}
AUDIO_EXT = {".mp3", ".m4a", ".wav", ".aiff", ".aif", ".ogg"}
KEEP_FILES = {"config.json", "secrets.json", "history.json", "queue.json", "studio-token"}
KEEP_DIRS = {"state"}
DAY = 86400


def _size(path):
    path = Path(path)
    if path.is_symlink() or path.is_file():
        try:
            return path.lstat().st_size
        except OSError:
            return 0
    return sum(f.lstat().st_size for f in path.rglob("*") if f.is_file() and not f.is_symlink())


def _newest(path):
    """When a file, or anything inside a folder, last changed."""
    path = Path(path)
    try:
        if path.is_dir() and not path.is_symlink():   # the files inside say how old a folder is, not the folder's own date
            times = [f.lstat().st_mtime for f in path.rglob("*") if f.is_file()]
            return max(times) if times else path.lstat().st_mtime
        return path.lstat().st_mtime
    except OSError:
        return time.time()


def _protected(ws):
    """Names (files and run ids) that a post still in the Queue uses."""
    files, runs = set(), set()
    for p in ws.queue():
        for key in ("media", "poster_image"):
            if p.get(key):
                files.add(str((ws.root / p[key]).resolve()))
        if p.get("run_id"):
            runs.add(p["run_id"])
    # with the channel backup on (owner, 2026-12-01): a published video's original stays until it is on the backup drive
    if (ws.config().get("backup") or {}).get("dir"):
        done = ws.state("channel-backup", {}) or {}
        for p in list(ws.queue()) + list(ws.history()):
            vid = (p.get("youtube") or {}).get("video_id") if isinstance(p, dict) else None
            if vid and vid not in done:
                for key in ("media", "poster_image"):
                    if p.get(key):
                        files.add(str((ws.root / p[key]).resolve()))
    return files, runs


def _unfinished_episodes(ws):
    """Factory episodes still being worked on (a plan not published yet, or a video waiting in the Queue): never cleaned, whatever
    their age, so a short keep_days (the lab: 2) cannot delete a script, voice or video the owner has not published."""
    names = set()
    try:
        for p in (ws.state("factory-plans", {}) or {}).get("items") or []:
            if p.get("slug") and p.get("state") != "published":
                names.add(p["slug"])
    except AttributeError:
        pass
    for p in ws.queue():
        ep = (p.get("youtube") or {}).get("episode") if isinstance(p, dict) else None
        if ep and p.get("status") not in ("published", "vetoed"):
            names.add(Path(str(ep)).name)
    return names


def _remove(path, roots, dry_run):
    """Delete a file or folder (never outside the workspace or the factory's video folders, never through a link). Returns the bytes freed."""
    path = Path(path)
    if not any(Path(r).resolve() in path.resolve().parents for r in roots) and not path.is_symlink():
        return 0
    freed = _size(path)
    if dry_run:
        return freed
    try:
        if path.is_symlink() or path.is_file():
            path.unlink()
        else:
            shutil.rmtree(path)
    except OSError:
        return 0
    return freed


ARCHIVE_AREAS = {"media", "instagram", "videos"}   # finished videos only; drafts and renders in runs/ and the factory are not kept


def _archive_ready(archive):
    """The archive is a mounted drive (an empty mount point on the local disk does not count) or carries a .postcrew-archive marker."""
    return archive.is_dir() and (os.path.ismount(archive) or (archive / ".postcrew-archive").exists())


def _videos_in(path):
    path = Path(path)
    if path.is_file():
        return [path] if path.suffix.lower() in VIDEO_EXT else []
    return [f for f in path.rglob("*") if f.is_file() and not f.is_symlink() and f.suffix.lower() in VIDEO_EXT] if path.is_dir() else []


def _archive(path, area, archive, dry_run):
    """Copy the videos in path (a Reel folder: the whole folder) to archive/<YYYY-MM>/<area>/. True when it is safe to delete path."""
    vids = _videos_in(path)
    if not vids:
        return True
    if archive is None:
        return True
    if not _archive_ready(archive):   # the NAS is not mounted: keep the videos until it is
        return False
    if dry_run:
        return True
    month = time.strftime("%Y-%m", time.localtime(_newest(path)))
    dest = archive / month / area
    try:
        dest.mkdir(parents=True, exist_ok=True)
        path = Path(path)
        items = [path] if area == "instagram" else vids   # a Reel folder goes whole (video, cover, caption)
        for src in items:
            tgt = dest / src.name
            if src.is_dir():
                if not (tgt.is_dir() and _size(tgt) == _size(src)):
                    shutil.copytree(src, tgt, dirs_exist_ok=True)
            elif not (tgt.exists() and tgt.stat().st_size == src.stat().st_size):
                shutil.copy2(src, tgt.with_suffix(tgt.suffix + ".part"))
                tgt.with_suffix(tgt.suffix + ".part").replace(tgt)
            if (_size(tgt) if tgt.is_dir() else tgt.stat().st_size) != _size(src):
                return False
        return True
    except OSError:
        return False


def _factory(ws):
    """The Shorts factory's episodes/ and out/ (scripts, voice, renders): cleaned too. Never its skill, code, music or secrets."""
    try:
        from . import platforms
        from .agents.shorts import factory_dir
        f = factory_dir(platforms.view(ws.config(), "youtube"))
    except Exception:   # noqa: BLE001 - no factory, nothing to clean there
        return []
    return [f / n for n in FACTORY_DIRS if (f / n).is_dir()]


FACTORY_DIRS = ("episodes", "out")


def clean(ws, keep_days=30, dry_run=False, now=None, videos=False, factory=(), archive=None, archive_after_days=0):
    """Delete what is older than keep_days (and, with videos=True, every finished video, frames folder and voice recording).
    Returns {"removed": files and folders, "freed_mb", "areas": {name: count}, "dry_run", "videos"}."""
    root = ws.root.resolve()
    cutoff = (now or time.time()) - keep_days * DAY
    keep_files, keep_runs = _protected(ws)
    removed, freed, areas = [], 0, {}
    archive = Path(archive) if archive else None
    archived, kept = [0], set()
    fdirs = [Path(d).resolve() for d in factory]   # the factory folders to clean (run_cleanup passes them when cleanup.factory is on)

    def drop(path, area, base=None):
        nonlocal freed
        if str(Path(path).resolve()) in keep_files:
            return
        if archive is not None and area in ARCHIVE_AREAS:
            if not _archive(path, area, archive, dry_run):
                kept.add(str(path))
                return
            archived[0] += len(_videos_in(path))
        n = _remove(path, [base or root], dry_run)
        if n or dry_run:
            freed += n
            removed.append(str(Path(path).relative_to(base.parent)) if base else str(Path(path).relative_to(root)))
            areas[area] = areas.get(area, 0) + 1

    if archive is not None:   # finished videos go to the archive early: only today's (and archive_after_days more) stay on this machine
        t = time.localtime(now if now is not None else time.time())
        acut = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, 0, 0, 0, 0, 0, -1)) - archive_after_days * 86400
        for f in sorted((root / "media").glob("*")) if (root / "media").is_dir() else []:
            if f.is_file() and f.suffix.lower() in VIDEO_EXT and f.lstat().st_mtime < acut:
                drop(f, "media")
        for d in sorted((root / "instagram").glob("*")) if (root / "instagram").is_dir() else []:
            if d.is_dir() and _newest(d) < acut:
                drop(d, "instagram")
        for f in sorted(root.glob("*")):
            if f.is_file() and f.suffix.lower() in VIDEO_EXT and f.lstat().st_mtime < acut:
                drop(f, "videos")

    # old things, whatever they are: run folders, planner logs, caches, briefs, pictures and videos kept in media/, config backups
    for name, kind in (("runs", "runs"), ("plans", "plans")):
        for d in sorted((root / name).glob("*")) if (root / name).is_dir() else []:
            if d.is_dir() and d.name not in keep_runs and _newest(d) < cutoff:
                drop(d, kind)
    for name in ("media", "cache", "briefs", "motion"):
        base = root / name
        if base.is_dir():
            for f in sorted(base.rglob("*")):
                if f.is_file() and f.lstat().st_mtime < cutoff:
                    drop(f, name)
    for d in sorted((root / "instagram").glob("*")) if (root / "instagram").is_dir() else []:   # Reels left to post by hand
        if _newest(d) < cutoff:
            drop(d, "instagram")
    for f in sorted(set(root.glob("config.backup-*.json")) | set(root.glob("*.bak*"))):
        if f.is_file() and f.name not in KEEP_FILES and f.lstat().st_mtime < cutoff:
            drop(f, "backups")
    busy = _unfinished_episodes(ws) if fdirs else set()
    for base in fdirs:   # the factory: an episode (script, voice, render) or a render older than keep_days, judged by its newest file
        for d in sorted(base.iterdir()):
            if d.is_dir() and not d.is_symlink() and not any(d.iterdir()):
                continue
            if d.name in busy:   # not published yet
                continue
            if d.is_dir() and not d.is_symlink() and d.name == "queued":   # out/queued/<video>: one level down
                for q in sorted(d.iterdir()):
                    if _newest(q) < cutoff:
                        drop(q, "factory", base)
            elif _newest(d) < cutoff:
                drop(d, "factory", base)
    for f in sorted(root.glob("*")):   # a video left in the workspace folder itself
        if f.is_file() and f.suffix.lower() in VIDEO_EXT and f.lstat().st_mtime < cutoff:
            drop(f, "videos")

    if videos:   # the one-off: every finished video, frames folder and voice recording, whatever their age
        for f in sorted(root.rglob("*")):
            rel = f.relative_to(root).parts
            if rel[0] in KEEP_DIRS or f.name in KEEP_FILES or not f.exists():
                continue
            if f.is_file() and f.suffix.lower() in VIDEO_EXT | AUDIO_EXT and not (rel[0] == "cache" and f.suffix.lower() == ".mp3"):
                if rel[0] == "runs" and len(rel) > 1 and rel[1] in keep_runs:
                    continue
                drop(f, "videos")
        for d in sorted(root.glob("runs/*/frames*")) + sorted(root.glob("demo-*")):
            if d.is_dir() and not (d.parent.name in keep_runs):
                drop(d, "frames")

    for d in sorted((p for p in root.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):   # folders left empty
        if not dry_run and len(d.relative_to(root).parts) >= 2 and d.relative_to(root).parts[0] not in KEEP_DIRS:   # never the top folders
            try:
                d.rmdir()
            except OSError:
                pass
    result = {"removed": len(removed), "freed_mb": round(freed / 1e6, 1), "areas": areas, "dry_run": dry_run, "videos": videos,
              "keep_days": keep_days, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    if archive is not None:
        result.update(archive=str(archive), archived_videos=archived[0], kept_not_archived=len(kept))
    if not dry_run:
        ws.save_state("cleanup", result)
    if dry_run:
        result["examples"] = removed[:12]
    return result


def run_cleanup(ws):
    """The scheduler's daily job (settings: cleanup.enabled, cleanup.keep_days)."""
    cfg = ws.config().get("cleanup") or {}
    if not cfg.get("enabled", True):
        return None
    return clean(ws, keep_days=int(cfg.get("keep_days", 30)), factory=_factory(ws) if cfg.get("factory") else (),
                 archive=cfg.get("archive_dir") or None, archive_after_days=int(cfg.get("archive_after_days", 0)))
