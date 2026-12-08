"""Paths, projects and progress shared by the aopww commands.

A project is one wake word: $AOPWW_HOME/projects/<slug>/ holding project.json (the phrase and its settings),
state.json (what the last step did, for agents to poll), tts/ (synthetic speech), voice/ (the owner's recordings,
local only), runs/<n>/ (trained models) and model.bin (the chosen model).
"""
import datetime
import json
import os
import re
import sys

HOME = os.environ.get("AOPWW_HOME", os.path.expanduser("~/.local/share/aopww"))
TOOL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))         # tools/aop-wakeword
REPO = os.path.dirname(os.path.dirname(TOOL))                               # the Aurora-AOP checkout
VOICES = os.environ.get("AOPWW_VOICES", os.path.join(HOME, "voices"))
DEVICE_DIR = "/var/lib/aurora-aop"                                          # installed models (root)

# Words that open a wake phrase without carrying it ("Hey" in "Hey Aurora"): a negative may contain these freely.
OPENERS = {"hey", "hi", "hello", "ok", "okay", "yo", "oh", "o", "dear", "hiya", "heya"}


def slug(phrase):
    s = re.sub(r"[^a-z0-9]+", "-", phrase.lower()).strip("-")
    if not s:
        raise SystemExit(f"cannot make a name from {phrase!r}")
    return s


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def key_words(phrase):
    """The words that make the phrase its own: a negative containing one would be labelled against itself."""
    words = re.findall(r"[a-z']+", phrase.lower())
    keys = [w for w in words if w not in OPENERS]
    return keys or words


class Project:
    def __init__(self, name):
        self.slug = slug(name)
        self.dir = os.path.join(HOME, "projects", self.slug)
        if not os.path.exists(os.path.join(self.dir, "project.json")):
            raise SystemExit(f"no wake word {self.slug!r}: make it with `aopww new \"<phrase>\"` "
                             f"(have: {', '.join(list_projects()) or 'none'})")
        self.cfg = json.load(open(os.path.join(self.dir, "project.json")))

    @property
    def phrase(self):
        return self.cfg["phrase"]

    def path(self, *p):
        return os.path.join(self.dir, *p)

    def save(self):
        tmp = self.path("project.json.tmp")
        json.dump(self.cfg, open(tmp, "w"), indent=1)
        os.replace(tmp, self.path("project.json"))

    def state(self):
        try:
            return json.load(open(self.path("state.json")))
        except (OSError, ValueError):
            return {}

    def set_state(self, **kw):
        s = self.state()
        s.update(kw, updated=now())
        tmp = self.path("state.json.tmp")
        json.dump(s, open(tmp, "w"), indent=1)
        os.replace(tmp, self.path("state.json"))

    def data_dirs(self, kind):
        """Directories of clips: kind 'tts' (synthetic) or 'voice' (owner). Own subdirectories plus linked ones."""
        own = os.path.join(self.dir, kind)
        dirs = sorted(os.path.join(own, d) for d in os.listdir(own)) if os.path.isdir(own) else []
        dirs += self.cfg.get("linked", {}).get(kind, [])
        # A combined wake word trains on its members' clips, read live so new takes count.
        for m in self.members:
            dirs += [d for d in Project(m).data_dirs(kind) if d not in dirs]
        return [d for d in dirs if os.path.exists(os.path.join(d, "index.jsonl"))]

    @property
    def members(self):
        """For a combined wake word: the member wake words' names. Empty for an ordinary one."""
        return self.cfg.get("members", [])

    @property
    def phrases(self):
        return self.cfg.get("phrases") or [self.phrase]

    def runs(self):
        r = self.path("runs")
        return sorted((d for d in os.listdir(r) if d.isdigit()), key=int) if os.path.isdir(r) else []


def create_project(phrase, confusables=None):
    s = slug(phrase)
    d = os.path.join(HOME, "projects", s)
    if os.path.exists(os.path.join(d, "project.json")):
        return Project(phrase), False
    os.makedirs(d, exist_ok=True)
    cfg = {"phrase": phrase, "slug": s, "created": now(), "keys": key_words(phrase),
           "confusables": confusables or [], "linked": {"tts": [], "voice": []}}
    json.dump(cfg, open(os.path.join(d, "project.json"), "w"), indent=1)
    return Project(phrase), True


def create_combined(names, name=None):
    """One model for several phrases: their clips together, each phrase's six parts on the same six units, so the
    AOP's single keyword path fires on any of them. It does not say which one was said."""
    members = [Project(n) for n in dict.fromkeys(names)]
    if len(members) < 2:
        raise SystemExit("a combined wake word needs two or more wake words")
    for m in members:
        if m.members:
            raise SystemExit(f"{m.slug} is itself combined: name its members instead")
    phrases = [m.phrase for m in members]
    s = slug(name or " ".join(m.slug for m in members))
    d = os.path.join(HOME, "projects", s)
    os.makedirs(d, exist_ok=True)
    keys = list(dict.fromkeys(k for m in members for k in m.cfg["keys"]))
    conf = list(dict.fromkeys(c for m in members for c in m.cfg.get("confusables", [])))
    prev = json.load(open(os.path.join(d, "project.json"))) if os.path.exists(os.path.join(d, "project.json")) else {}
    cfg = {"phrase": " / ".join(phrases), "slug": s, "created": prev.get("created", now()), "keys": keys,
           "confusables": conf, "linked": {"tts": [], "voice": []}, "members": [m.slug for m in members],
           "phrases": phrases}
    json.dump(cfg, open(os.path.join(d, "project.json"), "w"), indent=1)
    return Project(s), not prev


def list_projects():
    p = os.path.join(HOME, "projects")
    return sorted(d for d in os.listdir(p) if os.path.exists(os.path.join(p, d, "project.json"))) \
        if os.path.isdir(p) else []


class Log:
    """Prints progress to stderr (stdout carries the JSON result) and appends it to a file."""
    def __init__(self, path=None, quiet=False):
        self.f = open(path, "a") if path else None
        self.quiet = quiet

    def __call__(self, *m):
        s = " ".join(str(x) for x in m)
        if not self.quiet:
            print(s, file=sys.stderr, flush=True)
        if self.f:
            self.f.write(f"{datetime.datetime.now():%H:%M:%S} {s}\n")
            self.f.flush()


def emit(obj, as_json):
    """The command's result: JSON on stdout for agents, or a short readable form."""
    if as_json:
        print(json.dumps(obj, indent=1, default=str))
        return
    for k, v in obj.items():
        if isinstance(v, (dict, list)):
            v = json.dumps(v, default=str)
        print(f"{k}: {v}")
