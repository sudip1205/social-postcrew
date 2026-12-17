"""Postcrew Studio: local web UI + JSON API. Standard library only.

Binds to 127.0.0.1. Secrets are write-only from the browser (it only learns whether each one is set).
Every state-changing request must carry the X-Postcrew header and a localhost Origin/Host, which blocks
other web sites from driving the Studio through your browser (CSRF / DNS rebinding).

On another interface (`serve --lan` / `--host`) the Studio can be opened from other computers, and then every request must carry
the access token (a cookie set by the link `http://<address>:<port>/?token=...` the server prints, or `Authorization: Bearer`).
A page on another site cannot read that cookie, and a write must come from the same site as the page that sent it.
"""
import json
import mimetypes
import re
import secrets as pysecrets
import threading
import time
import traceback
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .. import __version__, assets as assets_mod, crew, linkedin, notify as notify_mod, platforms, voice as voice_mod, youtube
from .. import monthly
from ..agents import team as team_mod
from .. import memory as memory_mod
from ..agents.credentials import run_check
from ..agents.publisher import publish_post, scheduled_at
from ..agents.supervisor import CREW, Supervisor
from ..agents.blackboard import BlackboardAgent, ExplainerAgent
from ..agents.explainroo import ExplainrooAgent
from ..agents.frames import HyperFramesAgent, RemotionAgent, RemotionFramesAgent
from ..agents.hooks import HooksAgent
from ..agents.graphics import GraphicsAgent
from ..agents.video_review import VideoReviewAgent
from .. import attachments, engage, factory_chat, factory_edit, factory_refs, factory_styles, factory_plans, factory_voice, rewards, voice_desk, yt_analytics
from ..agents.direction import CreativeDirectorAgent
from ..agents.quality import QualityDirectorAgent
from ..agents.voice import VoiceAgent
from ..llm import LLMError, agent_settings, make_backend
from ..runlog import STEPS, read_events
from ..workspace import validate_config

STATIC = Path(__file__).resolve().parent / "static"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "[::1]"}
SAFE_ID = re.compile(r"^[A-Za-z0-9_.-]+$")


class Studio:
    def __init__(self, ws, port=8765, token=None):
        self.ws, self.port = ws, port
        self.token = token   # set when the Studio is reachable from other computers: every request must carry it
        self.oauth_states = {}
        self.jobs = {}   # app -> the plan generation running or last finished: {state, message, started_at, month, result}
        from .motion_api import MotionAPI
        self.motion = MotionAPI(ws)   # the Style page: reference videos analysed in the background

    @property
    def redirect_uri(self):
        return f"http://localhost:{self.port}/oauth/callback"

    @property
    def youtube_redirect_uri(self):
        return f"http://localhost:{self.port}/oauth/youtube/callback"

    # ---------- api ----------
    def _view(self, platform=None):
        """(platform id, config as that app sees it). Raises ValueError for an app that does not exist."""
        platform = platform or platforms.LINKEDIN
        try:
            return platform, platforms.view(self.ws.config(), platform)
        except KeyError:
            raise ValueError(f"unknown app {platform!r}")

    def overview(self, platform=None):
        platform, cfg = self._view(platform)
        full = self.ws.config()
        q = [p for p in self.ws.queue() if platforms.platform_of(p) == platform]
        now = crew.local_now(cfg)
        target = crew.target_date(cfg, now)
        return {"version": __version__, "workspace": str(self.ws.root), "running": crew.is_running(), "planning": self.planning,
                "analyzing": self.motion.busy, "factory": factory_plans.busy() or voice_desk.busy() or factory_edit.busy(),
                "platform": platform,
                "platforms": [{"id": p, "label": platforms.label(p), "enabled": platforms.is_enabled(full, p)}
                              for p in platforms.PLATFORM_IDS],
                "upcoming": [{"date": d.isoformat(), "category": v["category"], "time": v["time"],
                              "label": cfg["categories"].get(v["category"], {}).get("label", v["category"])}
                             for d, v in platforms.upcoming(cfg["schedule"], now.date(), 21)][:7],
                "paused": self.ws.paused(), "config_errors": validate_config(full),
                "credentials": self.ws.state("credentials", {}), "notifications": notify_mod.unread(self.ws)[-20:],
                "queue": {s: sum(1 for p in q if p["status"] == s) for s in
                          ("queued", "awaiting_approval", "approved", "failed", "dry_run")},
                "next": {"generate_for": target.isoformat(), "category": crew.category_for(cfg, target),
                         # "Run now" defaults to a date that has a post: the target date, else the next scheduled one
                         "run_for": next((d.isoformat() for d, _s in platforms.upcoming(cfg["schedule"], target, 21)), target.isoformat()),
                         "generate_time": cfg["schedule"]["generate_time"], "post_time": cfg["schedule"]["post_time"],
                         "timezone": cfg["schedule"]["timezone"]},
                "dry_run": cfg["publishing"]["dry_run"], "approval": cfg["publishing"]["approval"],
                "published": sum(1 for p in self.ws.history() if platforms.platform_of(p) == platform)}

    def agents(self):
        cfg = self.ws.config()
        rows = []
        roster = team_mod.load(self.ws)["members"]
        for a in [monthly.MonthPlanner()] + CREW + [VoiceAgent(), BlackboardAgent(), ExplainerAgent(), ExplainrooAgent(), HyperFramesAgent(), RemotionFramesAgent(), RemotionAgent(), CreativeDirectorAgent(), GraphicsAgent(), VideoReviewAgent(), HooksAgent(), QualityDirectorAgent(), Supervisor()]:
            role = {"research": "research", "writer": "writer"}.get(a.id)
            members = [m["name"] for m in roster if m["role"] == role][:cfg["team"][role]] if role else []
            rows.append({"id": a.id, "title": a.title, "name": a.name, "role": a.role, "members": members,
                         "uses_llm": getattr(a, "uses_llm", True),
                         "llm": agent_settings(cfg, a.id) if getattr(a, "uses_llm", True) else None})
            if a.id == "writer":
                rows.append({"id": "reviewer", "title": "Pre-reviewer", "name": "Iris", "members": [], "uses_llm": True,
                             "role": "Scores every draft the way the Editor will, so the best one goes on.",
                             "llm": agent_settings(cfg, "reviewer")})
        return {"agents": rows, "steps": STEPS}

    def run_detail(self, run_id, after):
        d = self.ws.runs_dir / run_id
        if not SAFE_ID.match(run_id) or not (d / "status.json").exists():
            return None
        files = sorted(p.name for p in d.iterdir() if p.is_file() and p.name not in ("events.jsonl",))
        mem = d / "memory.json"
        return {"status": json.loads((d / "status.json").read_text()), "events": read_events(d, after),
                "files": files, "memory": json.loads(mem.read_text()) if mem.exists() else []}

    def start_run(self, body):
        if crew.is_running():
            raise ValueError("a crew run is already in progress")
        monthly.sync_all(self.ws, self._view(body.get("platform"))[0])   # the day's current plan (several can wait on one day)
        platform, cfg = self._view(body.get("platform"))
        errs = validate_config(self.ws.config())
        if errs:
            raise ValueError("fix the settings first: " + "; ".join(errs[:3]))
        day = body.get("date") or crew.target_date(cfg).isoformat()
        datetime.strptime(day, "%Y-%m-%d")
        category = body.get("category") or None
        when = datetime.strptime(day, "%Y-%m-%d").date()
        if category and category not in cfg["categories"]:
            raise ValueError(f"{platforms.label(platform)} has no topic {category!r}: pick one from the Category list")
        if not category and not platforms.category_for(cfg["schedule"], when):
            nxt = platforms.upcoming(cfg["schedule"], crew.local_now(cfg).date(), 21)[:3]
            hint = "; ".join(f"{d.strftime('%a %Y-%m-%d')} ({cfg['categories'].get(s['category'], {}).get('label', s['category'])})"
                             for d, s in nxt)
            raise ValueError(f"nothing is scheduled for {platforms.label(platform)} on {when.strftime('%A %Y-%m-%d')}. Choose a topic "
                             f"in Category (it is written for that date), or pick a scheduled date" + (f": {hint}" if hint else ""))
        options = {}
        if body.get("format"):
            if body["format"] not in ("short", "long"):
                raise ValueError("format must be short or long")
            options["format"] = body["format"]
        if body.get("target_seconds"):
            options["target_seconds"] = int(body["target_seconds"])
        if body.get("kept"):   # only from rerun(), never from the request itself
            options["kept"], options["kept_from"] = body["kept"], body["kept_from"]
        run_id = self.ws.new_run_id(day)
        outcome = {}

        def go():
            try:
                outcome["result"] = crew.run_crew(self.ws, day, category, dry_run=bool(body.get("dry_run")), run_id=run_id,
                                                  platform=platform, options=options)
            except Exception as e:
                traceback.print_exc()
                outcome["error"] = str(e)[:300]
                notify_mod.notify(self.ws, "Crew run crashed", str(e)[:300], level="error")
        threading.Thread(target=go, daemon=True).start()
        # Answer only once the run exists (the Workflow page opens it next), or say at once why it could not start.
        started = self.ws.runs_dir / run_id / "status.json"
        for _ in range(100):
            res = outcome.get("result")
            if started.exists():
                break
            if outcome.get("error"):
                raise ValueError(f"the crew could not start: {outcome['error']}")
            if res is not None and not res.get("run_id"):
                raise ValueError(f"the crew did not start: {res.get('reason', 'unknown reason')}")
            time.sleep(0.05)
        return {"run_id": run_id}

    # ---------- monthly plan ----------
    def plan(self, platform=None, month=None):
        """One month of the plan: the generated plans, the days they are assigned to, and the topics they came from."""
        platform, cfg = self._view(platform)
        monthly.sync_all(self.ws, platform)   # plans published since the page was last opened leave the calendar
        today = crew.local_now(cfg).date()
        month = month or monthly.month_key(today)
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
            raise ValueError("month must look like 2026-11")
        return dict(monthly.view(self.ws, platform, month, today), today=today.isoformat(), this_month=monthly.month_key(today),
                    planning=cfg["planning"], job=self.jobs.get(platform))

    def plan_generate(self, body):
        """Generate plan, as a background job: the page asks for it and then watches (plan_job), so a slow or interrupted connection loses nothing.
        It clears the plans not made yet, writes the plans for the month's topics (YouTube: researched first) and puts them on the days."""
        platform, cfg = self._view(body.get("platform"))
        today = crew.local_now(cfg).date()
        month = body.get("month") or monthly.month_key(today)
        if month < monthly.month_key(today):
            raise ValueError("that month is over: plans are written for this month or a coming one")
        if not monthly.topics_of(cfg):
            raise ValueError(f"{platforms.label(platform)} has no topics yet: add some in Settings > Topics, then generate the plan")
        if (self.jobs.get(platform) or {}).get("state") == "running":
            raise ValueError("the plans are already being generated for this app: watch the progress here")
        self._start_plan_job(platform, month, today, resume=False)
        return self.plan_job(platform)

    def _start_plan_job(self, platform, month, today, resume):
        job = {"state": "running", "message": "Starting…", "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "month": month,
               "platform": platform, "resumed": resume}
        self.jobs[platform] = job
        marks = self.ws.state("plan-job", {})   # saved while it runs: a restart of the Studio carries it on instead of losing it
        marks[platform] = {"month": month, "started_at": job["started_at"]}
        self.ws.save_state("plan-job", marks)

        def say(msg):
            job["message"] = msg

        def go():
            try:
                if resume:   # an interrupted generation: write the topics that are missing, then fill the month
                    out = monthly.generate(self.ws, platform, month, today=today, progress=say)
                    say("Putting the plans on the month's days")
                    out["calendar"] = monthly.auto_assign(self.ws, platform, month, today=today)
                    out.update(cleared=0, kept=0)
                else:
                    out = monthly.regenerate(self.ws, platform, month, today=today, progress=say)
                bad = [r["error"] for r in out["topics"].values() if isinstance(r, dict)]
                job.update(state="done", message="Done", result={"added": out["added"], "failed": len(bad), "placed": out["calendar"]["assigned"],
                                                                 "cleared": out["cleared"], "kept": out["kept"]})
            except Exception as e:
                traceback.print_exc()
                job.update(state="error", message=str(e)[:400])
            finally:
                left = self.ws.state("plan-job", {})
                left.pop(platform, None)
                self.ws.save_state("plan-job", left)
        threading.Thread(target=go, daemon=True, name=f"plan-{platform}").start()

    def resume_plan_jobs(self):
        """At start: carry on any plan generation a restart interrupted."""
        for platform, m in list(self.ws.state("plan-job", {}).items()):
            try:
                cfg = platforms.view(self.ws.config(), platform)
                self._start_plan_job(platform, m["month"], crew.local_now(cfg).date(), resume=True)
                print(f"Resuming the {platform} plan generation for {m['month']} that a restart interrupted", flush=True)
            except Exception:
                traceback.print_exc()

    def plan_job(self, platform):
        platform = self._view(platform)[0]
        return dict(self.jobs.get(platform) or {"state": "idle"}, platform=platform)

    @property
    def planning(self):
        return any(j.get("state") == "running" for j in self.jobs.values())

    def plan_assign(self, body):
        platform, cfg = self._view(body.get("platform"))
        today = crew.local_now(cfg).date()
        item = monthly.assign(self.ws, platform, str(body.get("id") or ""), str(body.get("date") or ""), body.get("format"), today)
        return self.plan(platform, body.get("month") or item["assigned"]["date"][:7])

    def manual(self, platform):
        """The Manual run page: every plan that is not on a day and not made yet."""
        platform, cfg = self._view(platform)
        return {"platform": platform, "items": monthly.unassigned(self.ws, platform), "formats": platform != platforms.LINKEDIN,
                "default_format": (cfg.get("video") or {}).get("format", "short"), "running": crew.is_running()}

    def rerun(self, body):
        """Run a failed run again: the same app, date and topic (the day's plan, which a failed run never used up). A new run, so the
        failed one stays as it was for its log."""
        run_id = str(body.get("run_id") or "")
        if not re.fullmatch(r"[\w-]+", run_id):
            raise ValueError("unknown run")
        path = self.ws.runs_dir / run_id / "status.json"
        if not path.exists():
            raise ValueError(f"no run {run_id}")
        st = json.loads(path.read_text())
        if st.get("state") not in ("failed", "stopped", "interrupted"):
            raise ValueError("only a run that failed can be run again")
        meta = st.get("meta") or {}
        go = {"platform": meta.get("platform") or "linkedin", "date": meta.get("date"), "category": meta.get("category")}
        if body.get("keep_script"):
            go["kept"], go["kept_from"] = self._kept_script(path.parent, st), f"run {run_id}"
        return self.start_run(go)

    @staticmethod
    def _kept_script(rundir, st):
        """Keep a failed run's topic, research and script (the owner approves the script the Editor last scored): the new run starts
        at the step after the Editor, so a script the Editor nearly passed is not paid for again."""
        if (st.get("steps") or {}).get("writer", {}).get("state") != "passed" or not (rundir / "writer.json").exists():
            raise ValueError("that run has no finished script to keep")
        kept = {s: json.loads((rundir / f"{s}.json").read_text()) for s in ("credentials", "topic", "research", "writer")
                if (rundir / f"{s}.json").exists()}
        if not {"topic", "writer"} <= set(kept):
            raise ValueError("that run has no finished script to keep")
        reviews = sorted(rundir.glob("editor.rejected.*.json"), key=lambda p: int(p.stem.rsplit(".", 1)[1]))
        last = json.loads(reviews[-1].read_text()) if reviews else {}
        kept["editor"] = dict(last, passed=True, fixes=[], approved_by="owner",
                              reasons=f"approved by the owner after the Editor's last score of {last.get('overall', '?')}. "
                                      + str(last.get("reasons") or ""))
        return kept

    def manual_run(self, body):
        """Run one plan now (Short or Long for YouTube): the crew starts at once for today, with this plan."""
        platform, cfg = self._view(body.get("platform"))
        if crew.is_running():
            raise ValueError("a crew run is already in progress")
        today = crew.local_now(cfg).date()
        fmt = body.get("format") if platform != platforms.LINKEDIN else None
        try:
            src = monthly._item(monthly.load(self.ws, platform), str(body.get("id") or "")).get("source") or {}
        except ValueError:
            src = {}
        if platform != platforms.LINKEDIN and (src.get("statement") or {}).get("shape"):
            from .. import shapes
            why = shapes.stop_reason(src["statement"]["shape"], "reader")
            if why:
                raise ValueError(why[0].upper() + why[1:])
        if src.get("files") and src.get("state") != "done":
            raise ValueError({"reading": "the Reader is still reading your files: run it when it says Read",
                              "failed": f"your files could not be read ({src.get('error')}): read them again or remove them"}
                             .get(src.get("state"), "your files are not read yet: click Read files first"))
        info = monthly.run_plan(self.ws, platform, str(body.get("id") or ""), fmt, today)
        run = self.start_run({"platform": platform, "date": info["date"], "category": info["category"], **({"format": fmt} if fmt else {})})
        return dict(run, plan=info["item"]["title"])

    def manual_plan(self, body):
        """Add (or change) a plan you wrote yourself; with run: true, make it now."""
        platform, _cfg = self._view(body.get("platform"))
        fmt = body.get("format") if platform != platforms.LINKEDIN else None
        refs = body.get("references") or []
        if isinstance(refs, str):
            refs = refs.split()
        item = monthly.add_manual(self.ws, platform, body.get("title"), body.get("details", ""), body.get("how", ""), fmt,
                                  body.get("takeaway", ""), body.get("tone", ""), refs, item_id=body.get("id") or None,
                                  algorithm=bool(body.get("algorithm")))
        if body.get("run"):
            return dict(self.manual_run({"platform": platform, "id": item["id"], **({"format": fmt} if fmt else {})}), item=item)
        return {"item": item, **self.manual(platform)}

    def manual_plan_read(self, body):
        """Have the Reader read the plan's files (in the background: a PDF of several pages takes a minute or two)."""
        platform = self._view(body.get("platform"))[0]
        started = attachments.read_in_background(self.ws, platform, str(body.get("id") or ""))
        return {"started": started, **self.manual(platform)}

    def manual_plan_file_remove(self, body):
        platform = self._view(body.get("platform"))[0]
        attachments.remove_file(self.ws, platform, str(body.get("id") or ""), str(body.get("file") or ""))
        return self.manual(platform)

    def manual_plan_remove(self, body):
        platform = self._view(body.get("platform"))[0]
        monthly.remove_manual(self.ws, platform, str(body.get("id") or ""))
        return self.manual(platform)

    def plan_unassign(self, body):
        platform = self._view(body.get("platform"))[0]
        monthly.unassign(self.ws, platform, str(body.get("id") or ""))
        return self.plan(platform, body.get("month"))

    # ---------- team ----------
    def team(self):
        cfg = self.ws.config()
        data = team_mod.load(self.ws)
        size = {r: cfg["team"][r] for r in team_mod.ROLES}
        rows = []
        for m in data["members"]:
            same = [x["id"] for x in data["members"] if x["role"] == m["role"]]
            v = team_mod.verdicts(m, cfg["team"]["fire_window"])
            rows.append(dict(m, working=same.index(m["id"]) < size[m["role"]], at_risk=len(v) >= 3 and
                             sum(v) / len(v) < cfg["team"]["fire_min_success"], window=v))
        rw = rewards.load(self.ws)
        best = rewards.best_exemplar(self.ws)
        return {"members": rows, "fired": data["fired"][::-1], "lessons": data["lessons"], "size": size,
                "rules": {k: cfg["team"][k] for k in ("fire_window", "fire_min_success", "pre_review")},
                "rewards": {"agents": rw["agents"], "points": {"reward": rewards.REWARD, "penalty": rewards.PENALTY},
                            "exemplars": [{k: e.get(k) for k in ("post", "topic", "points", "pinned", "outcome", "saved_at", "words")}
                                          | {"scenes": len(e.get("scenes") or []), "following": bool(best and best["post"] == e["post"])}
                                          for e in sorted(rewards.exemplars(self.ws), key=lambda e: e.get("saved_at", ""), reverse=True)],
                            "vetoed": [dict(v, post=k) for k, v in rw["posts"].items() if v.get("delta", 0) < 0][-10:]}}

    def rewards_pin(self, body):
        rewards.pin(self.ws, str(body.get("post") or ""), bool(body.get("on", True)))
        return self.team()

    def memory(self):
        return {"memory": memory_mod.load(self.ws)}

    def memory_forget(self, body):
        memory_mod.forget(self.ws, body.get("step", ""), int(body.get("index", -1)))
        return self.memory()

    def team_action(self, action, body):
        role = body.get("role")
        if action == "fire":
            team_mod.fire(self.ws, body.get("id", ""), self.ws.config(),
                          reason=(body.get("reason") or "replaced from the Studio")[:200])
        elif action == "hire":
            if role not in team_mod.ROLES:
                raise ValueError("role must be research or writer")
            if sum(1 for m in team_mod.load(self.ws)["members"] if m["role"] == role) >= 4:
                raise ValueError("a team has at most 4 members; replace one instead")
            team_mod.hire(self.ws, role)
            cfg = self.ws.config()
            cfg["team"][role] = min(4, cfg["team"][role] + 1)
            self.ws.save_config(cfg)
        elif action == "lesson-remove":
            team_mod.remove_lesson(self.ws, role, int(body.get("index", -1)))
        else:
            raise ValueError(f"unknown action {action}")
        return self.team()

    # ---------- published list ----------
    def history_add(self, body):
        """Add a post you published yourself, so the crew never repeats its topic."""
        topic, text = (body.get("topic") or "").strip(), (body.get("text") or "").strip()
        day = (body.get("date") or "").strip()
        datetime.strptime(day, "%Y-%m-%d")
        if not 3 <= len(topic) <= 150 or len(text) > 3000:
            raise ValueError("the topic must be 3-150 characters (and the text under 3,000)")
        platform, cfg = self._view(body.get("platform"))
        cat = body.get("category") or ""
        if cat and cat not in cfg["categories"]:
            raise ValueError(f"unknown topic type {cat!r}")
        self.ws.add_history({"id": "manual-" + pysecrets.token_hex(4), "platform": platform, "date": day,
                             "topic": topic, "category": cat, "text": text, "imported": True, "added_by_hand": True})
        return {"history": self.ws.history()}

    def history_remove(self, body):
        """Forget a published entry (its topic may then be used again). Never touches LinkedIn."""
        key = (body.get("id"), body.get("date"), body.get("topic"))
        gone = self.ws.remove_history(lambda p: (p.get("id"), p.get("date"), p.get("topic")) == key)
        if not gone:
            raise KeyError("that entry is not in the published list")
        return {"history": self.ws.history()}

    # ---------- comments on your LinkedIn posts (engage.py) ----------
    # ---------- missed schedule items ----------
    def missed(self):
        from .. import scheduler
        return {"items": [dict(m, app=platforms.label(m["platform"])) for m in scheduler.missed(self.ws)], "running": crew.is_running(),
                "paused": self.ws.paused()}

    def missed_run(self, body):
        """Make missed posts: body {"all": true} or {"platform", "date"}. The scheduler makes them one at a time, oldest first."""
        from .. import scheduler
        items = scheduler.missed(self.ws) if body.get("all") else [{"platform": body.get("platform"), "date": body.get("date")}]
        added = scheduler.queue_missed(self.ws, items)
        if not added:
            raise ValueError("nothing to catch up: the post was made meanwhile, or it is already waiting to run")
        return dict(self.missed(), added=added)

    def missed_dismiss(self, body):
        from .. import scheduler
        if not body.get("platform") or not body.get("date"):
            raise ValueError("platform and date are needed")
        scheduler.dismiss_missed(self.ws, body["platform"], body["date"])
        return self.missed()

    def engage_check(self):
        """Read and answer comments now, in the background (the Replier may take a minute)."""
        from ..scheduler import _engage_in_background
        started = _engage_in_background(self.ws) if self.ws.secrets().get("linkedin_access_token") else False
        return {"started": started, **engage.overview(self.ws)}

    def engage_act(self, body):
        urn = body.get("urn") or ""
        if body.get("action") == "skip":
            engage.skip(self.ws, urn)
        else:
            row = engage.send(self.ws, urn, body.get("text"))
            if row["status"] == "failed":
                raise ValueError(f"LinkedIn did not take the reply: {row.get('error')}")
        return engage.overview(self.ws)

    def retry_comment(self, body):
        """Try a published post's first comment again now (also after the three automatic tries)."""
        from ..agents.publisher import retry_comments
        h = next((p for p in self.ws.history() if p.get("id") == body.get("id") and p.get("urn")), None)
        if not h or not h.get("first_comment"):
            raise KeyError("that post has no first comment to add")
        if h.get("comment_status") == "added":
            return {"history": self.ws.history(), "comment_status": "added"}
        self.ws.remove_history(lambda p: p.get("id") == h["id"] and p.get("urn") == h["urn"])
        self.ws.add_history({**h, "comment_status": "failed", "comment_tries": 0})
        retry_comments(self.ws, only=h["id"])
        h = next(p for p in self.ws.history() if p.get("id") == body.get("id"))
        if h.get("comment_status") != "added":
            raise ValueError(f"LinkedIn did not take the first comment: {h.get('comment_error')}")
        return {"history": self.ws.history(), "comment_status": "added"}

    def queue_action(self, pid, action, body):
        posts = self.ws.queue()
        post = next((p for p in posts if p["id"] == pid), None)
        if not post:
            raise KeyError(pid)
        if post.get("status") == "editing" and action in ("approve", "publish_now"):
            raise ValueError("this video is still in the Factory's video editor: approve it there (Factory > Plans > Edit video)")
        if action == "approve":
            if post["status"] not in ("awaiting_approval", "queued", "failed", "dry_run"):
                raise ValueError(f"cannot approve a {post['status']} post")
            post["status"] = "approved"
            if post.get("channel_switch"):   # approving after the channel guard stopped it: upload to the channel connected now
                post["channel_ok"] = post["channel_switch"]["to"]["id"]
                post["error"] = None
            rewards.record(self.ws, post, "approved")   # every agent that made it earns points; a video becomes a model to follow
        elif action == "veto":
            post["status"] = "vetoed"
            post["veto_reason"] = str(body.get("reason") or "").strip()[:300]
            rewards.record(self.ws, post, "vetoed", post["veto_reason"])
        elif action == "restore":
            pcfg = platforms.view(self.ws.config(), platforms.platform_of(post))
            post["status"] = "awaiting_approval" if pcfg["publishing"]["approval"] == "manual" else "queued"
            rewards.record(self.ws, post, "restored")
        elif action == "publish_now":
            post = publish_post(self.ws, dict(post))
            if post["status"] == "published":
                rewards.record(self.ws, post, "published")
                self.ws.save_queue([p for p in self.ws.queue() if p["id"] != pid])
                return post
        elif action == "edit" and platforms.platform_of(post) == "youtube":
            yt = post.setdefault("youtube", {})
            title = (body.get("title", yt.get("title")) or "").strip()
            desc = body.get("description", yt.get("description")) or ""
            tags = body.get("tags", yt.get("tags", []))
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(",") if t.strip()]
            if not 5 <= len(title) <= 100 or len(desc) > 5000 or len(tags) > 15 or sum(len(t) + 1 for t in tags) > 500:
                raise ValueError("the title must be 5-100 characters, the description under 5,000, and at most 15 tags "
                                 "(500 characters in all)")
            yt.update(title=title, description=desc, tags=tags)
            post["topic"], post["text"], post["edited"] = title, desc, True
            if body.get("date"):
                d = datetime.strptime(body["date"], "%Y-%m-%d").date()
                post["date"], post["scheduled_at"] = d.isoformat(), scheduled_at(
                    platforms.view(self.ws.config(), "youtube"), d)
        elif action == "edit":
            text = body.get("text", post["text"])
            if not text.strip() or len(text) > 3000:
                raise ValueError("text must be 1-3000 characters")
            post["text"], post["first_comment"] = text, body.get("first_comment", post.get("first_comment", ""))
            if body.get("date"):
                d = datetime.strptime(body["date"], "%Y-%m-%d").date()
                post["date"], post["scheduled_at"] = d.isoformat(), scheduled_at(
                    platforms.view(self.ws.config(), platforms.platform_of(post)), d)
            post["edited"] = True
        elif action == "delete":
            self.ws.save_queue([p for p in posts if p["id"] != pid])
            return {"deleted": pid}
        else:
            raise ValueError(f"unknown action {action}")
        self.ws.save_queue([post if p["id"] == pid else p for p in self.ws.queue()])
        return post

    def credentials(self):
        llm = self.ws.config()["llm"]
        return {"secrets": self.ws.masked_secrets(), "status": self.ws.state("credentials", {}),
                "redirect_uri": self.redirect_uri, "scopes": linkedin.SCOPE,
                "youtube_redirect_uri": self.youtube_redirect_uri,
                "backend": llm["backend"], "base_url": llm.get("api", {}).get("base_url", "")}

    def save_credentials(self, body):
        allowed = {"linkedin_client_id", "linkedin_client_secret", "gmail_address", "gmail_app_password", "email_to",
                   "telegram_bot_token", "telegram_chat_id", "anthropic_api_key", "openai_api_key", "llm_api_key",
                   "youtube_client_id", "youtube_client_secret", "elevenlabs_api_key",
                   "comments_mail_address", "comments_mail_password", "comments_mail_server"}
        changes = {k: (v.strip() if isinstance(v, str) else v) for k, v in body.items() if k in allowed}
        if any(k not in allowed for k in body):
            raise ValueError(f"only these can be set here: {sorted(allowed)}")
        for k, v in changes.items():
            if v is not None and (not isinstance(v, str) or len(v) > 400 or "\n" in v):
                raise ValueError(f"{k} looks wrong")
        cid = changes.get("linkedin_client_id")
        if cid and not re.fullmatch(r"[A-Za-z0-9]{8,40}", cid):
            raise ValueError("linkedin_client_id should be the 8-40 letter/digit Client ID from the app's Auth tab")
        if changes.get("youtube_client_id") and not re.fullmatch(r"[0-9]+-[A-Za-z0-9_]+\.apps\.googleusercontent\.com",
                                                                 changes["youtube_client_id"]):
            raise ValueError("youtube_client_id should look like 1234567890-abc123.apps.googleusercontent.com "
                             "(Google Cloud > APIs & Services > Credentials)")
        if "youtube_client_id" in changes or "youtube_client_secret" in changes:   # new app: the old connection is void
            changes.setdefault("youtube_refresh_token", None)
        if changes.get("comments_mail_server") and not re.fullmatch(r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}", changes["comments_mail_server"]):
            raise ValueError("the mail server should be a host name, e.g. imap.mail.me.com")
        for k in ("gmail_address", "email_to", "comments_mail_address"):
            if changes.get(k) and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", changes[k]):
                raise ValueError(f"{k} should be an email address")
        self.ws.update_secrets(**{k: v for k, v in changes.items()})
        return self.credentials()

    def test_mail(self):
        """Sign in to the comment mailbox and count LinkedIn's emails. Read-only."""
        from .. import mailbox
        try:
            return mailbox.test(self.ws.secrets())
        except mailbox.MailError as e:
            return {"ok": False, "message": str(e)}

    def test_email(self):
        """Send one email now, whether or not email notifications are switched on, and report the result."""
        s = self.ws.secrets()
        if not (s.get("gmail_address") and s.get("gmail_app_password")):
            return {"ok": False, "error": "save the Gmail address and App Password first"}
        cfg = self.ws.config()
        days = ", ".join(f"{d.title()} {cfg['categories'].get(c, {}).get('label', c)}"
                         for d, c in cfg["schedule"]["days"].items() if c)
        err = notify_mod.email(self.ws, "Test email", "If you can read this, Postcrew can email you notifications. "
                               "Real alerts look like this, with the post and its poster when there is one.",
                               details={"rows": [("Sent to", s.get("email_to") or s["gmail_address"]),
                                                 ("AI provider", cfg["llm"]["backend"]),
                                                 ("Publishing", "practice mode (nothing is sent)" if cfg["publishing"]["dry_run"]
                                                  else f"live, approval: {cfg['publishing']['approval']}"),
                                                 ("Posts go out at", f"{cfg['schedule']['post_time']} {cfg['schedule']['timezone']}"),
                                                 ("Weekly schedule", days)]},
                               action={"label": "Open Settings", "tab": "settings"}, subject="Postcrew: test email")
        return {"ok": not err, "error": err, "to": s.get("email_to") or s["gmail_address"]}

    def oauth_start(self):
        s = self.ws.secrets()
        if not (s.get("linkedin_client_id") and s.get("linkedin_client_secret")):
            raise ValueError("save the LinkedIn Client ID and Client Secret first")
        state = pysecrets.token_urlsafe(24)
        self.oauth_states = {k: v for k, v in self.oauth_states.items()
                             if v > datetime.now(timezone.utc) - timedelta(minutes=15)}
        self.oauth_states[state] = datetime.now(timezone.utc)
        return linkedin.authorize_url(s["linkedin_client_id"], self.redirect_uri, state,
                                      (self.ws.config().get("engage") or {}).get("scopes") or ())

    def oauth_callback(self, q):
        if q.get("error"):
            raise ValueError(f"LinkedIn said: {q['error']} - {q.get('error_description', '')}")
        state = q.get("state", "")
        if state not in self.oauth_states or state.startswith("yt-"):
            raise ValueError("sign-in expired or did not start here; click Connect LinkedIn again")
        del self.oauth_states[state]
        s = self.ws.secrets()
        tok = linkedin.exchange_code(s["linkedin_client_id"], s["linkedin_client_secret"], q["code"], self.redirect_uri)
        expires = datetime.now(timezone.utc) + timedelta(seconds=int(tok.get("expires_in", 0)))
        li = linkedin.LinkedIn(tok["access_token"], self.ws.config()["publishing"]["linkedin_api_version"])
        info = li.userinfo()
        self.ws.update_secrets(linkedin_access_token=tok["access_token"],
                               linkedin_token_expires_at=expires.isoformat(timespec="seconds"),
                               linkedin_person_urn=f"urn:li:person:{info['sub']}", linkedin_name=info.get("name", ""))
        run_check(self.ws, notify_user=False)
        notify_mod.notify(self.ws, "LinkedIn connected", f"Signed in as {info.get('name', 'you')}; token valid "
                                                         f"until {expires.date().isoformat()}.", level="success")
        return info.get("name", "")

    # ---------- YouTube ----------
    def youtube_start(self):
        s = self.ws.secrets()
        if not (s.get("youtube_client_id") and s.get("youtube_client_secret")):
            raise ValueError("save the Google OAuth client ID and secret first")
        state = "yt-" + pysecrets.token_urlsafe(24)
        self.oauth_states = {k: v for k, v in self.oauth_states.items()
                             if v > datetime.now(timezone.utc) - timedelta(minutes=15)}
        self.oauth_states[state] = datetime.now(timezone.utc)
        return youtube.auth_url(s["youtube_client_id"], self.youtube_redirect_uri, state)

    def youtube_callback(self, q):
        if q.get("error"):
            raise ValueError(f"Google said: {q['error']}")
        state = q.get("state", "")
        if state not in self.oauth_states or not state.startswith("yt-"):
            raise ValueError("sign-in expired or did not start here; click Connect YouTube again")
        del self.oauth_states[state]
        s = self.ws.secrets()
        tok = youtube.exchange_code(s["youtube_client_id"], s["youtube_client_secret"], q["code"], self.youtube_redirect_uri)
        if not tok.get("refresh_token"):
            raise ValueError("Google did not return a refresh token: remove Postcrew from myaccount.google.com/permissions "
                             "and connect again")
        ch = youtube.YouTube(s["youtube_client_id"], s["youtube_client_secret"], tok["refresh_token"]).channel()
        self.ws.update_secrets(youtube_refresh_token=tok["refresh_token"], youtube_channel_title=ch.get("title", ""))
        run_check(self.ws, notify_user=False)
        notify_mod.notify(self.ws, "YouTube connected", f"Connected to the channel {ch.get('title', '')}.", level="success")
        return ch.get("title", "")

    def youtube_finish(self, body):
        """Finish a YouTube sign-in whose last redirect could not open. Google always sends the browser to http://localhost:<port>/oauth/youtube/callback; when the
        Studio is used over the network, "localhost" is the other computer and the page does not load. The owner pastes the address the browser was sent to
        (it carries the code and the state) and the Studio finishes the sign-in itself."""
        url = str(body.get("url") or "").strip()
        q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
        if not (q.get("code") or q.get("error")):
            raise ValueError("paste the whole address from the browser's address bar: it looks like http://localhost:8765/oauth/youtube/callback?state=...&code=...")
        return {"channel": self.youtube_callback(q)}

    def disconnect(self, app):
        if app == "youtube":
            self.ws.update_secrets(youtube_refresh_token=None, youtube_channel_title=None)
        elif app in ("linkedin", None):
            self.ws.update_secrets(linkedin_access_token=None, linkedin_token_expires_at=None,
                                   linkedin_person_urn=None, linkedin_name=None)
        else:
            raise ValueError(f"unknown app {app!r}")
        return run_check(self.ws, notify_user=False)

    # ---------- voice ----------
    def _voice_key(self):
        key = self.ws.secrets().get("elevenlabs_api_key")
        if not key:
            raise ValueError("add your ElevenLabs API key in Credentials first")
        return key

    def test_voice(self):
        try:
            r = voice_mod.check_key(self._voice_key())
        except voice_mod.VoiceError as e:
            return {"ok": False, "message": str(e), "characters_left": None}
        return {"ok": r["ok"], "message": r["message"], "characters_left": r.get("characters_left")}

    def voices(self):
        try:
            return {"voices": voice_mod.list_voices(self._voice_key())}
        except voice_mod.VoiceError as e:
            raise ValueError(str(e))

    def voice_sample(self, body):
        voice_id = str(body.get("voice_id") or "")
        if not re.fullmatch(r"[A-Za-z0-9]{8,40}", voice_id):
            raise ValueError("pick a voice first")
        text = (body.get("text") or "This is how your videos will sound. Short sentences, clear words, one idea at a time.")[:300]
        vcfg = dict(self.ws.config()["platforms"]["youtube"]["video"]["voice"], voice_id=voice_id)
        try:
            r = voice_mod.cached_synthesize(self.ws.root, text, vcfg, self._voice_key())
        except voice_mod.VoiceError as e:
            raise ValueError(str(e))
        dest = self.ws.root / "media" / f"sample-{Path(r['path']).stem}.mp3"
        dest.parent.mkdir(exist_ok=True)
        if not dest.exists():
            dest.write_bytes(Path(r["path"]).read_bytes())
        return {"url": f"/media/{dest.name}"}

    # ---------- the owner's own script, voice and video ----------
    def assets_list(self, platform, day):
        return {"assets": assets_mod.describe(self.ws, platform, day, platforms.view(self.ws.config(), platform))}

    def asset_upload(self, platform, day, kind, name, rfile, length):
        try:
            assets_mod.save_stream(self.ws, platform, day, kind, name, rfile, length)
        except assets_mod.AssetError as e:
            raise ValueError(str(e))
        return self.assets_list(platform, day)

    def asset_remove(self, platform, day, kind):
        try:
            assets_mod.remove(self.ws, platform, day, kind)
        except assets_mod.AssetError as e:
            raise ValueError(str(e))
        return self.assets_list(platform, day)

    def test_ai(self):
        try:
            res = make_backend(self.ws.config(), self.ws.secrets()).call(
                "supervisor", "Reply only through the schema.", "Say ok.",
                {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]})
            return {"ok": True, "model": res.model, "cost_usd": res.cost_usd, "seconds": res.duration_s}
        except LLMError as e:
            return {"ok": False, "error": str(e), "kind": e.kind}


def make_handler(studio):
    class Handler(BaseHTTPRequestHandler):
        server_version = "PostcrewStudio"

        def log_message(self, fmt, *args):
            if not (self.path.startswith("/api/runs/") and self.command == "GET"):
                super().log_message(fmt, *args)

        # ---------- plumbing ----------
        def send(self, code, data=None, ctype="application/json", body=None, headers=None):
            if body is None:
                body = json.dumps(data, ensure_ascii=False, default=str).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", (headers or {}).get("X-Frame-Options", "DENY"))
            for k, v in (headers or {}).items():
                if k == "X-Frame-Options":
                    continue
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def host_ok(self):
            if studio.token:   # reachable from the network: the access token is the guard, not the address
                return True
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
            return host in LOCAL_HOSTS

        def mutation_ok(self):
            origin = self.headers.get("Origin")
            if studio.token:   # a write must come from the very page the Studio served (same site as the Host it was reached on)
                host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
                if origin and (urlparse(origin).hostname or "") != host:
                    return False
            elif origin and urlparse(origin).hostname not in ("localhost", "127.0.0.1", "::1"):
                return False
            return self.headers.get("X-Postcrew") == "1"

        def authorised(self, u):
            """(ok, redirect cookie header). Without a token (localhost only) everything is allowed."""
            if not studio.token:
                return True, None
            given = [self.headers.get("Authorization", "")[7:] if self.headers.get("Authorization", "").startswith("Bearer ") else ""]
            given += [c.split("=", 1)[1] for c in (self.headers.get("Cookie") or "").replace(" ", "").split(";") if c.startswith("postcrew_token=")]
            if any(g and pysecrets.compare_digest(g, studio.token) for g in given):
                return True, None
            # The LinkedIn/YouTube sign-in comes back from their site, and the browser leaves the SameSite=Strict
            # cookie off that hop, so these pages always looked locked. They let themselves in with the single-use
            # sign-in state that only a signed-in Studio can start (oauth_callback, youtube_callback).
            if self.command == "GET" and u.path in ("/oauth/callback", "/oauth/youtube/callback"):
                return True, None
            link = parse_qs(u.query).get("token", [""])[0]
            if self.command == "GET" and link and pysecrets.compare_digest(link, studio.token):
                return True, f"postcrew_token={studio.token}; Path=/; HttpOnly; SameSite=Strict; Max-Age=31536000"
            return False, None

        def body(self):
            """The request's JSON, read once (a second read would wait forever for bytes already read)."""
            if not hasattr(self, "_body"):
                n = int(self.headers.get("Content-Length") or 0)
                if n > 2_000_000:
                    raise ValueError("request too large")
                self._body = json.loads(self.rfile.read(n) or b"{}")
            return self._body

        def file(self, path, root):
            path = Path(path).resolve()
            if root.resolve() not in path.parents or not path.is_file():
                return self.send(404, {"error": "not found"})
            ctype = ({".woff2": "font/woff2", ".js": "text/javascript", ".css": "text/css"}.get(path.suffix)
                     or mimetypes.guess_type(path.name)[0] or "application/octet-stream")
            return self.send(200, body=path.read_bytes(), ctype=ctype)

        def media(self, path, root):
            """Images, audio and video, streamed in pieces and with Range support so <video> can seek."""
            path = Path(path).resolve()
            if root.resolve() not in path.parents or not path.is_file():
                return self.send(404, {"error": "not found"})
            size = path.stat().st_size
            ctype = {".mp4": "video/mp4", ".mp3": "audio/mpeg", ".png": "image/png"}.get(path.suffix) \
                or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            start, end, code = 0, size - 1, 200
            m = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range", ""))
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    start = int(m.group(1))
                    end = int(m.group(2)) if m.group(2) else size - 1
                else:
                    start = max(0, size - int(m.group(2)))
                if start >= size or end < start:
                    return self.send(416, {"error": "range not satisfiable"}, headers={"Content-Range": f"bytes */{size}"})
                end, code = min(end, size - 1), 206
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(end - start + 1))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("X-Content-Type-Options", "nosniff")
            if code == 206:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.end_headers()
            if self.command != "HEAD":
                with open(path, "rb") as f:
                    f.seek(start)
                    left = end - start + 1
                    while left:
                        chunk = f.read(min(1 << 20, left))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        left -= len(chunk)

        def page(self, title, message, ok=True):
            html = (f"<!doctype html><meta charset=utf-8><title>{title}</title><body style='font:16px system-ui;"
                    f"padding:40px;background:#f6f7f9'><h2 style='color:{'#0a7d43' if ok else '#b42318'}'>{title}</h2>"
                    f"<p>{message}</p><p><a href='/#credentials'>Back to Postcrew Studio</a></p>")
            return self.send(200, body=html.encode(), ctype="text/html; charset=utf-8")

        # ---------- routing ----------
        def do_GET(self):
            self.route("GET")

        def do_POST(self):
            self.route("POST")

        def do_PUT(self):
            self.route("PUT")

        def do_DELETE(self):
            self.route("DELETE")

        def route(self, method):
            if not self.host_ok():
                return self.send(403, {"error": "Studio only answers on localhost"})
            ok, cookie = self.authorised(urlparse(self.path))
            if not ok:
                page = (b"<!doctype html><meta charset=utf-8><title>Postcrew Studio</title><body style='font:16px system-ui;max-width:34rem;margin:15vh auto;padding:0 1rem'>"
                        b"<h2>Postcrew Studio is locked</h2><p>Open the link the server printed when it started: it ends with <code>/?token=...</code>. "
                        b"It also sits in <code>studio-token</code> in the workspace folder.</p>")
                return self.send(401, ctype="text/html; charset=utf-8", body=page)
            if cookie:   # the link with the token: keep it in a cookie, then show the Studio without the token in the address bar
                return self.send(302, {}, headers={"Set-Cookie": cookie, "Location": urlparse(self.path).path or "/"})
            if method != "GET" and not self.mutation_ok():
                return self.send(403, {"error": "missing X-Postcrew header or foreign origin"})
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            p = u.path.rstrip("/") or "/"
            ws = studio.ws
            try:
                if method == "GET" and p in ("/", "/index.html"):
                    return self.file(STATIC / "index.html", STATIC)
                if method == "GET" and p.startswith("/static/"):
                    return self.file(STATIC / p[len("/static/"):], STATIC)
                if method == "GET" and p.startswith("/media/"):
                    return self.media(ws.root / "media" / p[len("/media/"):], ws.root / "media")
                if method == "GET" and p.startswith("/factory-voice/"):   # your recordings, to listen back (Factory > My voice)
                    root = factory_voice.factory_dir(factory_voice._cfg(ws)) / "episodes"
                    rel = p[len("/factory-voice/"):]
                    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,80}/voice/scene\d+\.wav", rel):
                        return self.send(404, {"error": "not found"})
                    return self.media(root / rel, root)
                if method == "GET" and p.startswith("/factory-ref/"):   # reference videos and their frames (Factory page)
                    root = factory_refs.folder(ws)
                    return self.media(root / p[len("/factory-ref/"):], root)
                m = re.match(r"^/factory-thumb/([A-Za-z0-9._-]+)\.jpg$", p) if method == "GET" else None
                if m:   # an episode's designed YouTube thumbnail, to download (owner, 2026-11-26: "make it downloadable")
                    from ..agents.shorts import factory_dir
                    eps = factory_dir(platforms.view(ws.config(), "youtube")) / "episodes"
                    return self.media(eps / m.group(1) / "thumbnail.jpg", eps)
                if method == "GET" and p.startswith("/factory-out/"):   # the Shorts factory's rendered videos (Factory page)
                    from ..agents.shorts import factory_dir
                    out = factory_dir(platforms.view(ws.config(), "youtube")) / "out"
                    return self.media(out / p[len("/factory-out/"):], out)
                if method == "GET" and p.startswith("/factory-files/"):   # the video editor's animation page loads the kit and the episode's drawing
                    try:
                        f, froot = factory_edit.file_path(ws, p[len("/factory-files/"):])
                    except KeyError:
                        return self.send(404, {"error": "not found"})
                    return self.file(f, froot)
                m = re.match(r"^/factory-edit/([A-Za-z0-9._-]+)/page\.html$", p)
                if method == "GET" and m:   # the episode's own animation, live, for the video editor (owner, 2026-11-23)
                    try:
                        return self.send(200, body=factory_edit.page(ws, m.group(1)).encode(), ctype="text/html; charset=utf-8",
                                         headers={"X-Frame-Options": "SAMEORIGIN"})
                    except ValueError as e:
                        return self.send(404, {"error": str(e)})
                if method == "GET" and p == "/oauth/start":
                    try:
                        return self.send(302, {}, headers={"Location": studio.oauth_start()})
                    except ValueError as e:
                        return self.page("Cannot connect yet", str(e), ok=False)
                if method == "GET" and p == "/oauth/callback":
                    try:
                        name = studio.oauth_callback(q)
                        return self.page("LinkedIn connected", f"Signed in as {name or 'you'}. You can close this tab.")
                    except (ValueError, linkedin.LinkedInError, KeyError) as e:
                        return self.page("LinkedIn sign-in failed", str(e), ok=False)
                m = re.match(r"^/api/runs/([^/]+)(?:/(artifact|file)/(.+))?$", p)
                if method == "GET" and m:
                    run_id, kind, name = m.groups()
                    if not SAFE_ID.match(run_id):
                        return self.send(400, {"error": "bad run id"})
                    if kind:
                        return self.file(ws.runs_dir / run_id / name, ws.runs_dir / run_id)
                    d = studio.run_detail(run_id, float(q.get("after", 0)))
                    return self.send(200, d) if d else self.send(404, {"error": "no such run"})
                if method == "GET" and p == "/oauth/youtube/start":
                    try:
                        return self.send(302, {}, headers={"Location": studio.youtube_start()})
                    except ValueError as e:
                        return self.page("Cannot connect yet", str(e), ok=False)
                if method == "GET" and p == "/oauth/youtube/callback":
                    try:
                        name = studio.youtube_callback(q)
                        return self.page("YouTube connected", f"Connected to {name or 'your channel'}. You can close this tab.")
                    except (ValueError, youtube.YouTubeError, KeyError) as e:
                        return self.page("YouTube sign-in failed", str(e), ok=False)
                m = re.match(r"^/api/assets/([a-z0-9-]+)/(\d{4}-\d{2}-\d{2})(?:/(remove))?$", p)
                if m:
                    platform, day, remove = m.groups()
                    if method == "GET" and not remove:
                        return self.send(200, studio.assets_list(platform, day))
                    if method == "POST" and remove:
                        return self.send(200, studio.asset_remove(platform, day, self.body().get("kind", "")))
                    if method == "POST":
                        n = int(self.headers.get("Content-Length") or 0)
                        return self.send(200, studio.asset_upload(platform, day, q.get("kind", ""), q.get("name", ""),
                                                                  self.rfile, n))
                if method == "GET" and p.startswith("/motion-media/"):   # a reference's frames, contact sheets and video
                    return self.media(ws.root / "motion" / "references" / p[len("/motion-media/"):], ws.root / "motion" / "references")
                if p == "/api/manual/plan/attach" and method == "POST":   # a PDF or image for your own plan (raw body)
                    return self.send(200, {"source": attachments.save_upload(ws, studio._view(q.get("platform"))[0], q.get("id", ""), q.get("name", ""),
                                                                              self.rfile, int(self.headers.get("Content-Length") or 0))})
                if p == "/api/voice-desk/upload" and method == "POST":   # your recording of a whole script (raw body), Factory > Plans
                    return self.send(200, voice_desk.upload(ws, q.get("slug"), q.get("name", ""), self.rfile,
                                                            int(self.headers.get("Content-Length") or 0)))
                if method == "GET" and p.startswith("/voice-desk/"):   # your processed take, to listen to before approving it
                    root = voice_desk._root(ws) / "episodes"
                    rel = p[len("/voice-desk/"):]
                    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,80}/voice-take/(take(-converted|-american|-ai)?|scenes-ai/scene[0-9]{1,3})\.wav", rel):
                        return self.send(404, {"error": "not found"})
                    return self.media(root / rel, root)
                if p == "/api/factory/voice/upload" and method == "POST":   # your own recording for a Factory video (raw body)
                    return self.send(200, factory_voice.upload(ws, q.get("slug"), q.get("scene"), q.get("name", ""), self.rfile,
                                                               int(self.headers.get("Content-Length") or 0)))
                if p == "/api/factory/references/upload" and method == "POST":   # a reference video for the Factory (raw body)
                    return self.send(200, factory_refs.add_upload(ws, q.get("name", ""), q.get("comment", ""), self.rfile,
                                                                  int(self.headers.get("Content-Length") or 0)))
                if p == "/api/motion/references/upload" and method == "POST":
                    return self.send(200, studio.motion.upload(q, self.rfile, int(self.headers.get("Content-Length") or 0)))
                m = re.match(r"^/api/motion/references/([a-z0-9-]+)/(analyze|approve|reject|delete)$", p)
                if m and method == "POST":
                    rid, what = m.groups()
                    return self.send(200, studio.motion.analyze(rid, self.body()) if what == "analyze" else studio.motion.action(rid, what))
                m = re.match(r"^/api/team/(fire|hire|lesson-remove)$", p)
                if m and method == "POST":
                    return self.send(200, studio.team_action(m.group(1), self.body()))
                m = re.match(r"^/api/queue/([^/]+)/(approve|veto|restore|publish_now|edit|delete)$", p)
                if method == "POST" and m:
                    return self.send(200, studio.queue_action(m.group(1), m.group(2), self.body()))
                routes = {
                    ("GET", "/api/motion"): lambda: studio.motion.state(),
                    ("POST", "/api/rewards/pin"): lambda: studio.rewards_pin(self.body()),
                    ("POST", "/api/motion/references/url"): lambda: studio.motion.add_url(self.body()),
                    ("POST", "/api/motion/style"): lambda: studio.motion.style(self.body()),
                    ("POST", "/api/motion/feedback"): lambda: studio.motion.feedback(self.body()),
                    ("GET", "/api/overview"): lambda: studio.overview(q.get("platform")),
                    ("GET", "/api/plan"): lambda: studio.plan(q.get("platform"), q.get("month")),
                    ("GET", "/api/team"): lambda: studio.team(),
                    ("GET", "/api/memory"): lambda: studio.memory(),
                    ("POST", "/api/memory/forget"): lambda: studio.memory_forget(self.body()),
                    ("POST", "/api/plan/generate"): lambda: studio.plan_generate(self.body()),
                    ("GET", "/api/manual"): lambda: studio.manual(q.get("platform")),
                    ("POST", "/api/youtube/finish"): lambda: studio.youtube_finish(self.body()),
                    ("GET", "/api/plan/job"): lambda: studio.plan_job(q.get("platform")),
                    ("POST", "/api/manual/run"): lambda: studio.manual_run(self.body()),
                    ("GET", "/api/youtube/analytics"): lambda: yt_analytics.overview(ws, refresh=q.get("refresh") == "1"),
                    ("POST", "/api/manual/plan"): lambda: studio.manual_plan(self.body()),
                    ("POST", "/api/manual/plan/remove"): lambda: studio.manual_plan_remove(self.body()),
                    ("POST", "/api/manual/plan/read"): lambda: studio.manual_plan_read(self.body()),
                    ("POST", "/api/manual/plan/file-remove"): lambda: studio.manual_plan_file_remove(self.body()),
                    ("POST", "/api/plan/assign"): lambda: studio.plan_assign(self.body()),
                    ("POST", "/api/plan/unassign"): lambda: studio.plan_unassign(self.body()),
                    ("GET", "/api/agents"): lambda: studio.agents(),
                    ("GET", "/api/runs"): lambda: {"runs": crew.list_runs(ws)},
                    ("POST", "/api/runs"): lambda: studio.start_run({k: v for k, v in self.body().items() if k not in ("kept", "kept_from")}),
                    ("POST", "/api/runs/rerun"): lambda: studio.rerun(self.body()),
                    ("GET", "/api/missed"): lambda: studio.missed(),
                    ("GET", "/api/factory"): lambda: factory_chat.view(ws),
                    ("POST", "/api/factory/styles"): lambda: {"styles": factory_styles.save(ws, self.body().get("styles"), self.body().get("variant")), "variant": factory_styles.variant(ws)},
                    ("POST", "/api/factory/send"): lambda: factory_chat.send(ws, self.body().get("text")),
                    ("POST", "/api/factory/stop"): lambda: factory_chat.stop(ws),
                    ("POST", "/api/factory/reset"): lambda: factory_chat.reset(ws),
                    ("GET", "/api/factory/plan"): lambda: factory_chat.plan_prompt(ws, q.get("id")),
                    ("GET", "/api/factory/voice"): lambda: factory_voice.view(ws, q.get("slug")),
                    # Factory > Plans: the next days' scripts, your voice for each, and your approvals (owner, 2026-11-16)
                    ("GET", "/api/voice-desk"): lambda: voice_desk.view(ws),
                    # Factory plans: topic -> researched plans -> script with your instructions -> your voice -> Make the video (owner, 2026-11-17)
                    ("POST", "/api/factory-plans/plan"): lambda: factory_plans.plan(ws, self.body().get("topic"), self.body().get("count", 3),
                                                                                    self.body().get("hint", ""), self.body().get("format", "short")),
                    ("POST", "/api/factory-plans/add"): lambda: factory_plans.add_own(ws, self.body().get("title"), self.body().get("angle", ""),
                                                                                   self.body().get("format", "short"), **{k: self.body().get(k, "") for k in ("topic", "hook", "story", "visual", "references")}),
                    ("POST", "/api/factory-plans/script"): lambda: factory_plans.write_script(ws, self.body().get("id"), self.body().get("instructions", "")),
                    ("POST", "/api/factory-plans/make"): lambda: factory_plans.make(ws, self.body().get("id"), self.body().get("look"),
                                                                                  theme=self.body().get("theme")),
                    ("POST", "/api/factory-edit/thumbnail"): lambda: factory_edit.thumbnail(ws, self.body().get("slug")),
                    ("POST", "/api/factory-edit/theme"):lambda: factory_edit.theme(ws, self.body().get("slug"), self.body().get("theme")),
                    ("GET", "/api/factory-edit"): lambda: factory_edit.view(ws, q.get("slug")),
                    ("POST", "/api/factory-edit/edits"): lambda: factory_edit.save_edits(ws, self.body().get("slug"), self.body().get("edits")),
                    ("POST", "/api/factory-edit/ask"): lambda: factory_edit.ask(ws, self.body().get("slug"), self.body().get("command"),
                                                                              self.body().get("frames"), self.body().get("sections")),
                    ("POST", "/api/factory-edit/undo"): lambda: factory_edit.undo(ws, self.body().get("slug")),
                    ("POST", "/api/factory-edit/prepare"): lambda: factory_edit.prepare(ws, self.body().get("slug")),
                    ("POST", "/api/factory-edit/render"): lambda: factory_edit.render(ws, self.body().get("slug")),
                    ("POST", "/api/factory-edit/approve"): lambda: factory_edit.approve(ws, self.body().get("slug")),
                    ("POST", "/api/factory-edit/reopen"): lambda: factory_edit.reopen(ws, self.body().get("slug")),
                    ("POST", "/api/factory-plans/remove"): lambda: factory_plans.remove(ws, self.body().get("id")),
                    ("POST", "/api/factory-plans/tags"): lambda: factory_plans.set_tags(ws, self.body().get("id"), self.body().get("tags")),
                    ("POST", "/api/voice-desk/lines"): lambda: voice_desk.save_lines(ws, self.body().get("slug"), self.body().get("lines")),
                    ("POST", "/api/voice-desk/approve-script"): lambda: voice_desk.approve_script(ws, self.body().get("slug"), self.body().get("approved", True)),
                    ("POST", "/api/voice-desk/voice"): lambda: voice_desk.choose(ws, self.body().get("slug"), self.body().get("mode")),
                    ("POST", "/api/voice-desk/generate"): lambda: voice_desk.generate(ws, self.body().get("slug"), self.body().get("voice"),
                                                                       self.body().get("feedback", ""), self.body().get("redo")),
                    ("POST", "/api/voice-desk/reopen"): lambda: voice_desk.reopen_voice(ws, self.body().get("slug")),
                    ("POST", "/api/voice-desk/make"): lambda: voice_desk.make(ws, self.body().get("slug")),
                    ("POST", "/api/voice-desk/delete"): lambda: voice_desk.delete(ws, self.body().get("slug")),
                    ("POST", "/api/factory/voice/clear"): lambda: factory_voice.clear(ws, self.body().get("slug"), self.body().get("scene")),
                    ("POST", "/api/factory/voice/render"): lambda: factory_voice.render(ws, self.body().get("slug")),
                    ("POST", "/api/factory/references/link"): lambda: factory_refs.add_link(ws, self.body().get("url"), self.body().get("comment")),
                    ("POST", "/api/factory/references/comment"): lambda: factory_refs.comment(ws, self.body().get("id"), self.body().get("comment")),
                    ("POST", "/api/factory/references/delete"): lambda: factory_refs.delete(ws, self.body().get("id")),
                    ("POST", "/api/factory/references/teach"): lambda: factory_chat.teach(ws, self.body().get("ids") or self.body().get("id"), self.body().get("note") or ""),
                    ("POST", "/api/factory/publish"): lambda: factory_chat.publish_video(ws, self.body().get("slug"), self.body().get("title"),
                                                                         self.body().get("description"), self.body().get("tags")),
                    ("POST", "/api/factory/delete"): lambda: factory_chat.delete_video(ws, self.body().get("slug")),
                    ("POST", "/api/factory/queue"): lambda: factory_chat.queue_video(ws, **{k: v for k, v in self.body().items()
                                                                                          if k in ("slug", "date", "title", "description", "tags")}),
                    ("POST", "/api/missed/run"): lambda: studio.missed_run(self.body()),
                    ("POST", "/api/missed/dismiss"): lambda: studio.missed_dismiss(self.body()),
                    ("GET", "/api/queue"): lambda: {"queue": ws.queue(), "history": ws.history()},
                    ("POST", "/api/history"): lambda: studio.history_add(self.body()),
                    ("POST", "/api/history/remove"): lambda: studio.history_remove(self.body()),
                    ("POST", "/api/history/retry-comment"): lambda: studio.retry_comment(self.body()),
                    ("GET", "/api/engage"): lambda: engage.overview(ws),
                    ("POST", "/api/engage/check"): lambda: studio.engage_check(),
                    ("POST", "/api/engage/reply"): lambda: studio.engage_act(self.body()),
                    ("GET", "/api/config"): lambda: {"config": ws.config()},
                    ("PUT", "/api/config"): lambda: self.save_config(),
                    ("POST", "/api/config/validate"): lambda: {"errors": validate_config(self.body().get("config", {}))},
                    ("GET", "/api/credentials"): lambda: studio.credentials(),
                    ("PUT", "/api/credentials"): lambda: studio.save_credentials(self.body()),
                    ("POST", "/api/credentials/check"): lambda: run_check(ws),
                    ("POST", "/api/credentials/disconnect"): lambda: studio.disconnect(self.body().get("app")),
                    ("POST", "/api/credentials/test-voice"): lambda: studio.test_voice(),
                    ("GET", "/api/voices"): lambda: studio.voices(),
                    ("POST", "/api/voices/sample"): lambda: studio.voice_sample(self.body()),
                    ("POST", "/api/credentials/test-ai"): lambda: studio.test_ai(),
                    ("GET", "/api/notifications"): lambda: ws.state("notifications", {"items": []}),
                    ("POST", "/api/notifications/read"): lambda: (notify_mod.mark_read(ws, self.body().get("ids")),
                                                                  {"ok": True})[1],
                    ("POST", "/api/notifications/test"): lambda: notify_mod.notify(
                        ws, "Test notification", "If you can read this, notifications work.", level="info"),
                    ("POST", "/api/notifications/test-email"): lambda: studio.test_email(),
                    ("POST", "/api/credentials/test-mail"): lambda: studio.test_mail(),
                    ("POST", "/api/pause"): lambda: self.pause(),
                }
                fn = routes.get((method, p))
                if not fn:
                    return self.send(404, {"error": f"no route {method} {p}"})
                return self.send(200, fn())
            except KeyError as e:
                return self.send(404, {"error": f"not found: {e}"})
            except (ValueError, linkedin.LinkedInError) as e:
                return self.send(400, {"error": str(e)})
            except Exception as e:
                traceback.print_exc()
                return self.send(500, {"error": f"{type(e).__name__}: {e}"})

        def save_config(self):
            cfg = self.body().get("config")
            if not isinstance(cfg, dict):
                raise ValueError("send {\"config\": {...}}")
            errs = validate_config(cfg)
            if errs:
                return {"ok": False, "errors": errs}
            studio.ws.save_config(cfg)
            return {"ok": True, "config": studio.ws.config()}

        def pause(self):
            flag = studio.ws.root / "PAUSE"
            if self.body().get("paused"):
                flag.write_text("paused from the Studio\n")
            elif flag.exists():
                flag.unlink()
            return {"paused": studio.ws.paused()}

    return Handler


def lan_addresses():
    """This computer's address(es) on the local network, for the link the server prints."""
    import socket
    found = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))   # no packet is sent: it only picks the interface a LAN address would leave by
        found.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        found += [i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)]
    except OSError:
        pass
    return [a for a in dict.fromkeys(found) if not a.startswith("127.")]


def access_token(ws, given=None):
    """The token that unlocks a Studio opened to the network: --token / $POSTCREW_TOKEN, else one made once and kept in the workspace."""
    import os
    token = given or os.environ.get("POSTCREW_TOKEN")
    if token:
        return token
    path = ws.root / "studio-token"
    saved = path.read_text().strip() if path.exists() else ""
    if saved:
        return saved
    token = pysecrets.token_urlsafe(18)
    path.write_text(token + "\n")
    path.chmod(0o600)
    return token


def serve(ws, port=8765, scheduler=True, host="127.0.0.1", token=None):
    from ..scheduler import Scheduler
    local = host in ("127.0.0.1", "localhost", "::1")
    token = None if local else access_token(ws, token)
    studio = Studio(ws, port, token)
    studio.resume_plan_jobs()
    try:   # work a restart cut off: say so, and let it be started again (owner, 2026-11-18: a plan hung on "writing")
        for note in factory_plans.recover(ws) + crew.mark_interrupted(ws):
            print(note, flush=True)
    except Exception:
        traceback.print_exc()
    httpd = ThreadingHTTPServer((host, port), make_handler(studio))
    if scheduler:
        Scheduler(ws).start()
    print(f"Postcrew Studio {__version__}: http://localhost:{port}  (workspace: {ws.root})", flush=True)
    if token:
        shown = lan_addresses() if host in ("0.0.0.0", "") else [host]
        print("Open to the network. Anyone with the link below can run the crew and publish, so share it only with people you trust:", flush=True)
        for a in shown or ["<this computer's address>"]:
            print(f"  http://{a}:{port}/?token={token}", flush=True)
        print("(LinkedIn and YouTube sign-in redirects to localhost: connect those accounts on this computer, or through an SSH tunnel.)", flush=True)
    if scheduler:
        print("Scheduler is on: it writes, reviews and publishes on the times in Settings.", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
