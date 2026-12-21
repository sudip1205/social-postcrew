"""The owner's rules for planning and writing videos, in ONE file: rules/script-rules.md (owner, 2026-11-26: "create rule file and keep
it as a rule file. No rule in the agent code. Only use rule from the rule file.").

The file is read from disk on every call, so an edit applies to the next plan or script without a restart."""
import re
from pathlib import Path

FILE = Path(__file__).with_name("script-rules.md")
_PART = re.compile(r"<!-- part: (\w+) -->\n(.*?)<!-- end -->", re.S)


def parts():
    return {m.group(1): m.group(2).strip() for m in _PART.finditer(FILE.read_text())}


def text(*names):
    """The named parts ("plan", "script", "titles", "tags"), as one block the agent follows."""
    p = parts()
    missing = [n for n in names if n not in p]
    if missing:
        raise KeyError(f"{FILE.name} has no part {', '.join(missing)}")
    return (f"=== THE OWNER'S RULES ({FILE.name}): follow every rule below exactly; they win over anything else you read ===\n\n"
            + "\n\n".join(p[n] for n in names) + "\n=== END OF RULES ===")


def plan():
    return text("plan", "titles", "tags")


def script():
    """Everything one writer of the whole episode follows: the words, the pictures, the title and the tags."""
    return text("script", "pictures", "titles", "tags")


def words():
    """The narration writer (agents/narration.py): the words only."""
    return text("script")


def editor():
    """The script editor's pass over the narration (owner, 2026-12-01: "the script is very robotic")."""
    return text("editor", "script")


def pictures():
    """The drawing step, which gets finished words: pictures, title and tags."""
    return text("pictures", "titles", "tags")


def thumbnails():
    """The thumbnail designer (render/thumb.py): its hook and the title it goes with."""
    return text("thumbnails", "titles")


def stage(kit=None):
    """The Stage look's scene planner (owner, 2026-12-05): its rules, the titles and the tags. kit "3d": the Stage 3D look (owner,
    2026-12-20) adds its own part."""
    return text("stage", "stage3d", "titles", "tags") if kit == "3d" else text("stage", "titles", "tags")
