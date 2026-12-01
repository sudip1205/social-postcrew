"""A copy of every video on the YouTube channel on the owner's own drive (owner, 2026-12-01: "if anytime youtube delete my channel I'll
lose everything ... download all the videos one by one date wise and save it in this shared SMB path ... going forward as soon as a
video is published to youtube create a backup on this drive").

One folder per video, oldest first, in `backup.dir` (the lab: the NAS share mounted at /mnt/diptodive):

    <dir>/2026-11-29 Redis Isn't Just a Cache/
        video.mp4         the original file Postcrew uploaded when it is still here (best quality), else downloaded from YouTube (yt-dlp)
        thumbnail.jpg     the picture YouTube shows (full size); when YouTube's cannot be had, the designed one Postcrew made
        info.json         title, description, tags, date, privacy, length, views, likes, link
        description.txt   the description as plain text

A video is done when its folder has video.mp4 and info.json; a run skips those, so it can stop and go on any time. The list of what
is done is kept in state/channel-backup.json. Nothing on the drive is ever deleted by Postcrew.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import urllib.request
from datetime import datetime
from pathlib import Path

BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_lock = threading.Lock()


def settings(ws):
    return ws.config().get("backup") or {}


def backup_dir(ws):
    d = settings(ws).get("dir") or ""
    return Path(d) if d else None


def ready(path):
    """The drive is mounted (an empty mount point on the lab's own disk must not fill up) or carries a .postcrew-archive marker."""
    return bool(path) and path.is_dir() and (os.path.ismount(path) or (path / ".postcrew-archive").exists() or
                                             any(os.path.ismount(p) for p in path.parents if str(p) != "/"))


def folder_name(published_at, title):
    """'2026-11-29 Redis Isn't Just a Cache': the local date it went up, then the title (no characters a Windows/SMB share refuses)."""
    try:
        day = datetime.fromisoformat(str(published_at).replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d")
    except ValueError:
        day = "0000-00-00"
    t = BAD.sub("", str(title or "untitled")).replace("  ", " ").strip().rstrip(". ")
    return f"{day} {t[:110].rstrip('. ')}".strip()


def _index(ws):
    return ws.state("channel-backup", {}) or {}


def _local_post(ws, video_id):
    """The post Postcrew uploaded as this video (queue or history), for its original file and designed thumbnail."""
    for p in list(ws.queue()) + list(ws.history()):
        if isinstance(p, dict) and (p.get("youtube") or {}).get("video_id") == video_id:
            return p
    return None


def _local_video(ws, post, old_archive):
    """The original file: still in the workspace, or where the old monthly archive copied it (<dir>/<YYYY-MM>/media/<name>)."""
    if not post or not post.get("media"):
        return None
    f = ws.root / post["media"]
    if f.is_file() and f.stat().st_size > 0:
        return f
    if old_archive and old_archive.is_dir():
        for m in sorted(old_archive.glob(f"*/media/{Path(post['media']).name}")):
            if m.is_file() and m.stat().st_size > 0:
                return m
    return None


def _ytdlp():
    for c in (shutil.which("yt-dlp"), str(Path.home() / ".local/bin/yt-dlp")):
        if c and Path(c).exists():
            return c
    return None


def _download(video_id, out, runner=subprocess.run):
    """The video from YouTube, best picture and sound merged into one mp4."""
    exe = _ytdlp()
    if not exe:
        raise RuntimeError("yt-dlp is not installed, so videos that are no longer on this computer cannot be downloaded")
    with tempfile.TemporaryDirectory(prefix="postcrew-yt-") as d:
        js = ["--js-runtimes", "node"] if shutil.which("node") else []   # YouTube now needs a JS runtime for most formats
        r = runner([exe, "--no-playlist", "--no-progress", *js, "-f", "bv*+ba/b", "--merge-output-format", "mp4",
                    "-o", str(Path(d) / "v.%(ext)s"), f"https://www.youtube.com/watch?v={video_id}"],
                   capture_output=True, text=True, timeout=3600)
        got = sorted(Path(d).glob("v.*"), key=lambda p: p.stat().st_size, reverse=True)
        if r.returncode != 0 or not got:
            err = (r.stderr or r.stdout or "")
        if "Sign in" in err or "cookies" in err or "Private video" in err:
            raise RuntimeError("YouTube asks to sign in for this one (a private video): download it yourself in YouTube Studio")
        raise RuntimeError(f"yt-dlp could not download it: {err[-300:].strip()}")
        _copy(got[0], out)


def _copy(src, dst):
    """Copy through a .part file, so a half-written file never looks finished."""
    part = Path(str(dst) + ".part")
    shutil.copyfile(src, part)
    if part.stat().st_size != Path(src).stat().st_size:
        part.unlink(missing_ok=True)
        raise OSError(f"the copy of {Path(src).name} is incomplete")
    part.replace(dst)


def _fetch(url, out):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "postcrew-backup"}), timeout=60) as r:
        data = r.read()
    if len(data) < 2000:   # YouTube's grey "no thumbnail" placeholder is tiny
        raise OSError("no thumbnail")
    part = Path(str(out) + ".part")
    part.write_bytes(data)
    part.replace(out)


def save_video(ws, meta, root, old_archive=None, download=_download, fetch=_fetch, log=print):
    """Back up one video (meta = YouTube.videos() row). Returns the folder, or raises when the video file could not be saved."""
    vid = meta["id"]
    folder = root / folder_name(meta.get("published_at"), meta.get("title"))
    folder.mkdir(parents=True, exist_ok=True)
    post = _local_post(ws, vid)
    video = folder / "video.mp4"
    if not (video.is_file() and video.stat().st_size > 0):
        src = _local_video(ws, post, old_archive)
        if src:
            log(f"backup: {meta.get('title')}: copying the original file")
            _copy(src, video)
        else:
            log(f"backup: {meta.get('title')}: downloading from YouTube")
            download(vid, video)
    thumb, note = folder / "thumbnail.jpg", ""
    if not thumb.exists():
        try:
            fetch(meta.get("thumbnail_max") or f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg", thumb)
        except Exception:   # noqa: BLE001 - the designed thumbnail Postcrew made, else none (the owner adds it)
            mine = ws.root / post["poster_image"] if post and post.get("poster_image") else None
            if mine and mine.is_file():
                _copy(mine, thumb)
            else:
                note = "no thumbnail could be saved: add it as thumbnail.jpg in this folder"
    info = {"video_id": vid, "url": f"https://www.youtube.com/watch?v={vid}", "title": meta.get("title", ""),
            "description": meta.get("description", ""), "tags": meta.get("tags") or [], "published_at": meta.get("published_at"),
            "privacy": meta.get("privacy", ""), "duration": meta.get("duration", ""), "seconds": meta.get("seconds"),
            "category_id": meta.get("category_id", ""), "views": meta.get("views"), "likes": meta.get("likes"),
            "comments": meta.get("comments"), "postcrew_post": (post or {}).get("id"),
            "backed_up_at": datetime.now().astimezone().isoformat(timespec="seconds"), **({"note": note} if note else {})}
    (folder / "description.txt").write_text(f"{info['title']}\n\n{info['description']}\n\nTags: {', '.join(info['tags'])}\n"
                                           f"Published: {info['published_at']}\n{info['url']}\n")
    (folder / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2))
    return folder


def _client(ws):
    from .youtube import YouTube
    s = ws.secrets()
    if not s.get("youtube_refresh_token"):
        raise RuntimeError("YouTube is not connected")
    return YouTube(s["youtube_client_id"], s["youtube_client_secret"], s["youtube_refresh_token"])


def run(ws, client=None, only=None, log=print, **kw):
    """Back up every video on the channel not backed up yet, oldest first (only: just these video ids). Returns a summary."""
    root = backup_dir(ws)
    if not root:
        return {"skipped": "no backup folder set (backup.dir)"}
    if not ready(root):
        return {"skipped": f"the backup drive is not mounted at {root}"}
    with _lock:
        client = client or _client(ws)
        ch = client.channel_stats()
        ids = list(only) if only else client.uploads(ch["uploads"], limit=5000)
        idx = _index(ws)
        todo = [i for i in ids if not (idx.get(i) and (root / idx[i] / "video.mp4").is_file() and (root / idx[i] / "info.json").is_file())]
        metas = sorted(client.videos(todo), key=lambda m: m.get("published_at") or "") if todo else []
        done, failed = [], []
        for m in metas:
            try:
                f = save_video(ws, m, root, old_archive=root, log=log, **kw)
                idx[m["id"]] = f.name
                ws.save_state("channel-backup", idx)
                done.append(f.name)
            except Exception as e:   # noqa: BLE001 - one bad video never stops the rest; it is tried again next time
                try:   # no empty folder left behind
                    (root / folder_name(m.get("published_at"), m.get("title"))).rmdir()
                except OSError:
                    pass
                failed.append({"id": m["id"], "title": m.get("title"), "error": str(e)[:300]})
                log(f"backup: {m.get('title')}: not saved ({e})")
        res = {"channel": ch.get("title"), "videos": len(ids), "already": len(ids) - len(todo), "saved": len(done), "failed": failed,
               "dir": str(root), "at": datetime.now().astimezone().isoformat(timespec="seconds")}
        ws.save_state("channel-backup-last", res)
        return res


def after_publish(ws, video_id, log=print):
    """Right after an upload: back that video up in the background (the upload never waits for the drive)."""
    if not backup_dir(ws):
        return None

    def go():
        try:
            log(f"backup: {run(ws, only=[video_id], log=log)}")
        except Exception as e:   # noqa: BLE001 - tried again by the daily catch-up
            log(f"backup: {video_id} not saved yet ({e})")
    t = threading.Thread(target=go, daemon=True)
    t.start()
    return t
