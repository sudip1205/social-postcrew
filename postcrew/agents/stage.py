"""The Stage look's scene planner (owner, 2026-12-05: "I want postcrew videos to make with the new visual themes ... it burns token fast. So
make some modification so that it do not burn token to make a video").

The owner's Keyframes "Full Visual" pack makes a reel with about fifteen agents: a plan, a critic, a scaffold, one Sonnet builder per scene and
five more for five hooks, each reading the skill and the examples and looking at its own stills. Here the look is kept and that work is not:
  1. the words: the narration writer (agents/narration.py), as for every Short;
  2. the pictures: ONE call here picks a template from the scene library for each sentence group and fills its params and its steps
     (each step lands on a spoken word), plus the title, description and tags;
  3. the check (free: shorts-factory/pipeline/make-stage.mjs --check --fast); a plan with problems goes back once, with the list;
  4. the render, on the lab, without a model (make-stage.mjs).
Every rule is in postcrew/rules/script-rules.md (part "stage"); the library is shorts-factory/engine/stage/catalog.json.
"""
import json
import subprocess
from pathlib import Path

from .. import rules

STEP = {"type": "object", "properties": {
    "word": {"type": "string", "description": "one word spoken in this scene's beats; the step lands on it"},
    "nth": {"type": "integer", "description": "which time the word is said in this scene, when not the first"},
    "do": {"type": "string", "description": "a verb the template lists"},
    "target": {"type": "string"}, "to": {"type": "string"}, "value": {"type": "number"}, "text": {"type": "string"}},
    "required": ["word", "do"]}

SCHEMA = {
    "type": "object",
    "properties": {
        "wrong_picture": {"type": "string", "description": "the viewer's wrong picture this video breaks, in about five words"},
        "accent": {"type": "string", "description": "the one colour of the invisible part (hex), e.g. #FFC233"},
        "scenes": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string", "description": "short lowercase name; the first is \"hook\""},
            "template": {"type": "string"},
            "beats": {"type": "array", "items": {"type": "integer"}, "description": "[first, last] beat of this scene, 1-based"},
            "keys": {"type": "array", "items": {"type": "string"}, "description": "the caption words of this scene drawn in the accent colour"},
            "params": {"type": "object"},
            "steps": {"type": "array", "items": STEP}},
            "required": ["id", "template", "beats", "keys", "params", "steps"]}},
        "title": {"type": "string"},
        "description": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["scenes", "title", "description", "tags"],
}


# The Stage 3D look (owner, 2026-12-20: "install the Keyframes 3D engine in postcrew and use it to create technology videos"): the same
# pipeline, planner and render, with the library's 3D templates (family "3d", drawn by the pack's kit3d renderer) as the main pictures and
# these flat ones kept for what the pack's own kit3d rules leave flat: numbers, tables, a real screen, a QR code.
FLAT_IN_3D = ("counter", "chart", "table", "phone", "browser", "compare", "qr")


def catalog(root, kit=None):
    """The scene library. kit "3d": the 3D templates and the flat ones allowed beside them; otherwise the flat (Stage) library."""
    cat = json.loads((Path(root) / "engine" / "stage" / "catalog.json").read_text())
    if kit == "3d":
        return {k: v for k, v in cat.items() if v.get("family") == "3d" or k in FLAT_IN_3D}
    return {k: v for k, v in cat.items() if v.get("family", "2d") != "3d"}


def catalog_text(cat):
    """The library as the planner reads it."""
    out = []
    for name, t in cat.items():
        out.append(f"## {name}\nUse: {t['use']}\nparams:\n" + "\n".join(f"  {k}: {v}" for k, v in t["params"].items())
                   + "\nsteps (\"do\"):\n" + "\n".join(f"  {k}: {v}" for k, v in t["verbs"].items())
                   + (f"\nneeds: {', '.join(t['needs'])}" if t.get("needs") else ""))
    return "\n\n".join(out)


def pictures_hint(cat):
    """For the narration writer, so the words are written for pictures that exist (owner: "take priority of this visual first")."""
    return ("VISUAL FIRST (the Stage look): every sentence group will be drawn as one of these real pictures, so write sentences that "
            "point at them: " + "; ".join(f"{k} ({v['use'].split(':')[0]})" for k, v in cat.items()) + ".")


def numbered(beats):
    return "\n".join(f"{i}. {b}" for i, b in enumerate(beats, 1))


def check(root, ep, fast=True):
    """make-stage.mjs --check: (problems, notes). Free: no voice, no model."""
    cmd = ["node", str(Path(root) / "pipeline" / "make-stage.mjs"), str(ep), "--check"] + (["--fast"] if fast else [])
    (Path(ep) / "build-stage" / "check.json").unlink(missing_ok=True)
    r = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, timeout=600)
    try:
        got = json.loads((Path(ep) / "build-stage" / "check.json").read_text())
        return got.get("problems") or [], got.get("notes") or []
    except (OSError, ValueError):
        tail = (r.stderr or r.stdout or "").strip().splitlines()
        return ([f"the check crashed: {(tail or [f'exit {r.returncode}'])[-1][:300]}"] if r.returncode else []), []


def _save(ep, slug, got, kit=None):
    plan = {"accent": got.get("accent") or "#FFC233", "wrong_picture": got.get("wrong_picture", ""), "scenes": got.get("scenes") or []}
    if kit:
        plan["kit"] = kit
    (Path(ep) / "stage.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n")
    meta = {"title": got.get("title", ""), "description": got.get("description", ""), "tags": got.get("tags") or [], "privacyStatus": "private",
            "video": f"../../out/{slug}-hyperframes.mp4", "captions": f"../../out/{slug}.srt"}
    (Path(ep) / "youtube.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    return plan, meta


def plan(ask, root, ep, slug, beats, about, notes=(), log=lambda m: None, kit=None):
    """The scene plan, the title, the description and the tags of one Short whose words are fixed. ask(system, prompt, schema) -> dict.
    Returns {"plan", "meta", "problems"}: problems is what the check still finds after the one repair (empty when clean)."""
    cat = catalog(root, kit)
    system = (rules.stage(kit) + "\n\n# The scene library (the only templates there are)\n\n" + catalog_text(cat))
    lines = numbered(beats)
    prompt = (f"{about}\n\nTHE WORDS (fixed, already approved; never change them). {len(beats)} beats:\n{lines}\n\n"
              f"Plan the pictures: split the beats into scenes (scene 1 = the hook = beat 1 only; every beat in exactly one scene, in order), pick a "
              f"template for each from the library, fill its params with the real things this topic is about, and add steps that land on "
              f"words spoken in that scene. Give the caption's key words per scene. Then the YouTube title, description and tags (Titles and "
              f"YouTube tags rules)."
              + ("\n\nThe owner's notes:\n- " + "\n- ".join(notes) if notes else ""))
    got = ask(system, prompt, SCHEMA)
    p, meta = _save(ep, slug, got, kit)
    problems, _ = check(root, ep)
    log(f"stage plan: {len(p['scenes'])} scenes, {len(problems)} problem(s)")
    if problems:
        fix = (f"{prompt}\n\nYOUR PLAN:\n{json.dumps(p, ensure_ascii=False)}\n\nTHE CHECK FOUND THESE PROBLEMS. Return the whole plan again with "
               f"every one fixed (keep what is right):\n- " + "\n- ".join(problems[:30]))
        got2 = ask(system, fix, SCHEMA)
        if got2.get("scenes"):
            got2.setdefault("title", got.get("title")); got2.setdefault("description", got.get("description")); got2.setdefault("tags", got.get("tags"))
            p, meta = _save(ep, slug, got2, kit)
            problems, _ = check(root, ep)
            log(f"stage plan: repaired, {len(problems)} problem(s) left")
    return {"plan": p, "meta": meta, "problems": problems}
