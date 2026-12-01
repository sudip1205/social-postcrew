"""The narration writer: the spoken words of a Short, and nothing else (owner, 2026-12-01: "Again the new script is very robotic. not at
all human. There is some issue. Rewrite the script writing agent and rules.").

Before this, one Claude Code session wrote the words AND programmed the whole animation, copying the owner's old episodes "exactly",
so the words came out as clipped notes squeezed around the drawing. Now the words are written first, on their own:
  1. write: the whole talk, from the plan, following the rules file's "script" part (rules.words());
  2. edit: a second pass that reads it aloud as the owner's reference Shorts sound and rewrites every line that sounds read, not said
     (rules.editor());
  3. check: what a machine can see (note-style fragments, no questions, no "you", length, colons, digits); a script with problems
     goes back to the editor once more with the list.
The drawing step then gets these beats as fixed text (agents/shorts.py, _plan_iso). Every rule is in postcrew/rules/script-rules.md;
this file only runs the steps.
"""
import re

from .. import rules

SCHEMA = {
    "type": "object",
    "properties": {
        "talk": {"type": "string", "description": "the whole script as one spoken piece, before it is cut into beats"},
        "beats": {"type": "array", "items": {"type": "object", "properties": {
            "say": {"type": "string", "description": "what the voice says in this beat: one to three spoken sentences"},
            "picture": {"type": "string", "description": "what the viewer sees while it is said (for the drawing step)"}},
            "required": ["say", "picture"]}},
        "hook_options": {"type": "array", "items": {"type": "string"}, "description": "3 different hooks, the chosen one first"},
    },
    "required": ["beats", "hook_options"],
}

# a sentence that only a narrator reading notes would say: a heading or a label (owner, 2026-12-01: "The trick.", "Shuffle.", "The cost.")
_SPOKEN_SHORT = {"wrong", "also wrong", "stuck", "right", "exactly", "not quite", "nope", "yes", "no", "true", "false", "done",
                 "let's run it", "that's it", "same thing", "see it", "watch", "look", "and that's about it", "so here's the trick",
                 "here's the trick", "it works", "we made it", "neither", "both", "never", "always", "not yet", "almost", "now watch",
                 "why", "how", "so why", "but why", "think about it", "count is one", "count is two"}
_VERBISH = re.compile(r"\b(is|are|was|were|be|been|has|have|had|do|does|did|can|can't|could|will|won't|would|should|must|may|might|"
                      r"gets?|goes|go|went|comes?|came|makes?|made|takes?|took|keeps?|kept|sends?|sent|says?|said|holds?|moves?|"
                      r"lands?|jumps?|runs?|ran|reads?|writes?|wrote|turns?|finds?|found|knows?|looks?|sees?|saw|needs?|wants?|"
                      r"\w+'s|\w+'re|\w+'ll|\w+'ve|\w+'d|\w+(ed|es|s))\b", re.I)


def words(beats):
    return sum(len(str(b.get("say") or "").split()) for b in beats)


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", str(text or "").strip()) if s.strip()]


def robotic(beats):
    """Lines that sound read, not said: a heading or label as a sentence ("Shuffle.", "The cost."), or a beat that is a string of
    two-word fragments. Each item: (beat number from 1, the sentence)."""
    out = []
    for i, b in enumerate(beats, 1):
        for s in sentences(b.get("say")):
            bare = re.sub(r"[^\w' ]", "", s).strip().lower()
            n = len(bare.split())
            if not bare or s.endswith("?") or bare in _SPOKEN_SHORT or n > 4:
                continue
            if n <= 2 and not _VERBISH.search(bare) or (n <= 4 and s.endswith(".") and not _VERBISH.search(bare)
                                                       and not re.search(r"\b(you|we|i|it|they|that|this|there)\b", bare)):
                if not re.fullmatch(r"[a-z' ]*\b(one|two|three|four|five|six|seven|eight|nine|ten|zero)\b", bare):   # "Cat, one."
                    out.append((i, s))
    return out


def problems(beats, lo, hi):
    """What a machine can see in the words. Empty when the script is fine."""
    if not beats:
        return ["there are no beats"]
    p = []
    n = words(beats)
    if n < lo:
        p.append(f"the script has {n} words; a Short needs {lo} to {hi}. Explain more: walk the example step by step, try the "
                 f"obvious idea and break it, run the real idea on the example (Script rules S2)")
    if n > hi:
        p.append(f"the script has {n} words, over {hi}. Cut a side detail, never a step of the example")
    bad = robotic(beats)
    if len(bad) >= 2:
        p.append("these lines sound like notes or headings, not like a person talking (Script rules S7). Say each as a whole "
                 "sentence with someone doing something: " + "; ".join(f'beat {i} "{s}"' for i, s in bad[:8]))
    text = " ".join(str(b.get("say") or "") for b in beats)
    if text.count("?") < 2:
        p.append("it never asks what the viewer is wondering: ask and answer at least twice (\"So how does it know...?\", "
                 "\"right? Wrong.\") (Script rules S1)")
    if len(re.findall(r"\byou(r|'re|'ll|'d)?\b", text, re.I)) < 3:
        p.append("it does not talk to the viewer: say \"you\" where the viewer would act or think (Script rules S1)")
    if ":" in re.sub(r"\d:\d", "", text):
        p.append("a colon is in the narration: use a full stop (Script rules S6)")
    digits = sorted({m for m in re.findall(r"\b\d[\d,.]*\b", text)})
    if digits:
        p.append(f"numbers written as digits ({', '.join(digits[:6])}): write them in words as they are said (Script rules S6)")
    if len(beats) < 16 and words(beats) >= lo:
        p.append(f"only {len(beats)} beats: the picture changes too seldom. Cut the same words into 20 to 26 beats, a new beat wherever "
                 f"the picture changes (Script rules S5); do not change the words")
    long_beats = [i for i, b in enumerate(beats, 1) if len(str(b.get("say") or "").split()) > 42]
    if long_beats:
        p.append(f"beats {', '.join(map(str, long_beats[:6]))} are too long for one picture: split them where the picture changes")
    return p


def _clean(data):
    beats = [{"say": re.sub(r"\s+", " ", str(b.get("say") or "")).strip(), "picture": str(b.get("picture") or "").strip()}
             for b in (data or {}).get("beats") or [] if str(b.get("say") or "").strip()]
    hooks = [str(h).strip() for h in (data or {}).get("hook_options") or [] if str(h).strip()][:3]
    return beats, hooks


def brief(topic, subject, plan, recent=(), notes=()):
    """What this video is about: the topic, the owner's plan and the owner's notes."""
    import json
    lines = [f"Topic: {subject}" if subject else "",
             f"Angle: {topic.get('angle')}" if topic.get("angle") and topic.get("angle") != subject else "",
             ("The owner's plan for this video:\n" + json.dumps(plan, ensure_ascii=False, indent=1)) if plan else "",
             ("Recent videos (do not repeat their hook or example): " + "; ".join(recent)) if recent else "",
             ("\nThe owner's notes (do exactly this):\n- " + "\n- ".join(notes)) if notes else ""]
    return "\n".join(x for x in lines if x)


def write(ask, about, lo, hi, log=lambda m: None):
    """The words of one Short. ask(system, prompt, schema) -> dict calls the model. Returns {"beats", "hook_options", "problems"}:
    problems is what is still wrong after the last edit (empty when clean)."""
    target = f"{lo + 25} to {hi - 15}"
    first = ask(rules.words(),
                f"{about}\n\nWrite the narration of this vertical Short, {target} spoken words (90 to 120 seconds). First write the "
                f"whole talk in \"talk\" as one spoken piece, the way the friend in S1 would say it out loud, following the shape in "
                f"S2. Then cut it into \"beats\" where the picture changes, without changing the words, and say for each beat what "
                f"the viewer sees (\"picture\"). Give 3 hooks in \"hook_options\", the one you used first. Read it out loud (S7) and "
                f"fix it before you answer.", SCHEMA)
    beats, hooks = _clean(first)
    log(f"narration: draft of {len(beats)} beats, {words(beats)} words")
    for round_ in (1, 2):
        found = problems(beats, lo, hi)
        if round_ == 2 and not found:
            break
        script = "\n".join(f"{i}. {b['say']}   [picture: {b['picture']}]" for i, b in enumerate(beats, 1))
        fix = ("\n\nAlso fix these problems:\n- " + "\n- ".join(found)) if found else ""
        out = ask(rules.editor(), f"{about}\n\nThe script, one beat per line (the picture in brackets is for the drawing step):\n"
                                  f"{script}\n\nHooks: {hooks}{fix}\n\nKeep it {target} words. Return every beat, improved, with its "
                                  f"picture, and the hooks.", SCHEMA)
        b2, h2 = _clean(out)
        if b2:
            beats, hooks = b2, (h2 or hooks)
        log(f"narration: edit {round_}, {len(beats)} beats, {words(beats)} words" + (f" (fixed: {len(found)} problems)" if found else ""))
    return {"beats": beats, "hook_options": hooks or [beats[0]["say"]] if beats else [], "problems": problems(beats, lo, hi)}
