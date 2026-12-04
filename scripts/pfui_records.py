#!/usr/bin/env python3
"""The records of a design project: where they live and how they are read and written.

  pfui.json           the project: kind, platform, rigor, stops, screens, flows
  brief.md            the brief the user confirmed
  design-review.json  the status of each reviewed file and what an approval covers
  review-log.json     review rounds, comments with their answers, and a timeline

The command line (the agent) and the review workbench (the user) write the same
files, so every write takes a lock file and replaces the record atomically.

Standard library only (Python 3.9+).
"""

from __future__ import annotations

import datetime as dt
from html.parser import HTMLParser
import json
import os
from pathlib import Path, PurePosixPath
import re
import time
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple
from urllib.parse import unquote, urlsplit

import json_schema

IGNORED_DIRS = {".git", "node_modules", "dist", "build", "coverage", "__pycache__", ".cache", ".venv", "venv", "target", ".next", ".nuxt"}
PROJECT_MARKERS = ("pfui.json", "design-review.json", "ui-contract.json")
SPEC_PAGE = "system.html"
GALLERY_PAGE = "components.html"
CONFIG_NAME = "pfui.json"
REVIEW_NAME = "design-review.json"
CONTRACT_NAME = "ui-contract.json"
LOG_NAME = "review-log.json"
BRIEF_NAME = "brief.md"
BRIEF_UNWRITTEN = "_Not written yet._"
LOCK_NAME = ".pfui.lock"
RIGORS = ("sketch", "standard", "strict")
CONFIG_VERSION = 2
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
OUTPUT_DIRS = {"screenshots", "exports", "handoff"}


class RecordError(Exception):
    """A record cannot be read or written; the message says which and why."""


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def walk_files(root: Path, max_depth: int = 6) -> List[Path]:
    found: List[Path] = []
    root = root.resolve()
    for directory, dirs, files in os.walk(root):
        current = Path(directory)
        depth = len(current.relative_to(root).parts)
        dirs[:] = sorted(name for name in dirs if name not in IGNORED_DIRS and not name.startswith(".") and depth < max_depth)
        found.extend(current / name for name in sorted(files))
    return found


def load_json(path: Path) -> Optional[object]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None


def write_text(path: Path, text: str) -> None:
    """Write LF text so a reader never sees half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = path.with_name("%s.%d.tmp" % (path.name, os.getpid()))
    with scratch.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    for attempt in range(40):
        try:
            os.replace(str(scratch), str(path))
            return
        except PermissionError:
            # Another process has the record open for a moment (Windows).
            if attempt == 39:
                scratch.unlink()
                raise
            time.sleep(0.05)


def write_json(path: Path, value: object) -> None:
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


_HELD: Dict[str, int] = {}


class ProjectLock:
    """One writer at a time per project, across processes. Re-entrant within a process."""

    STALE_SECONDS = 30.0

    def __init__(self, project: Path, timeout: float = 15.0) -> None:
        self.path = project.resolve() / LOCK_NAME
        self.timeout = timeout

    def __enter__(self) -> "ProjectLock":
        key = str(self.path)
        if _HELD.get(key):
            _HELD[key] += 1
            return self
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                handle = os.open(key, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(handle, str(os.getpid()).encode("ascii"))
                os.close(handle)
                _HELD[key] = 1
                return self
            except FileExistsError:
                try:
                    if time.time() - self.path.stat().st_mtime > self.STALE_SECONDS:
                        self.path.unlink()
                        continue
                except OSError:
                    continue
            except OSError as exc:
                raise RecordError("cannot write in %s: %s" % (self.path.parent, exc)) from exc
            if time.monotonic() > deadline:
                raise RecordError("%s is locked by another pfui command; retry, or delete the lock file if nothing is running" % self.path)
            time.sleep(0.05)

    def __exit__(self, *_: object) -> None:
        key = str(self.path)
        _HELD[key] = _HELD.get(key, 1) - 1
        if _HELD[key] <= 0:
            _HELD.pop(key, None)
            try:
                self.path.unlink()
            except OSError:
                pass


def safe_relative(value: object) -> Optional[str]:
    """A path inside the project, POSIX style; None when it is absolute, climbs out or is empty."""
    if not isinstance(value, str) or not value.strip():
        return None
    normalized = value.replace("\\", "/")
    path = PurePosixPath(normalized)
    if path.is_absolute() or re.match(r"^[A-Za-z]:", normalized) or ".." in path.parts or str(path) == ".":
        return None
    return str(path)


# --------------------------------------------------------------------------
# Pages: what a prototype page declares and what it loads
# --------------------------------------------------------------------------

STATE_VIEW = re.compile(r"data-state-view\s*=\s*[\"']([a-z0-9][a-z0-9-]{0,39})[\"']")
VARIANT_VIEW = re.compile(r"data-variant-view\s*=\s*[\"']([a-z0-9][a-z0-9-]{0,39})[\"']")
SCREEN_ID = re.compile(r"data-screen-id\s*=\s*[\"']([^\"'{}]+)[\"']")
FIXTURE_SETS = re.compile(r"<html\b[^>]*\bdata-fixtures\s*=\s*[\"']([a-z0-9 -]{1,200})[\"']", re.IGNORECASE)
TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
CSS_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
CSS_IMPORT = re.compile(r"@import\s+(?:url\(\s*)?[\"']?([^\"')\s;]+)", re.IGNORECASE)
CSS_URL = re.compile(r"url\(\s*[\"']?([^\"')]+?)[\"']?\s*\)", re.IGNORECASE)
REFERENCE_ATTRIBUTES = {
    "link": ("href",),
    "script": ("src",),
    "img": ("src", "srcset"),
    "source": ("src", "srcset"),
    "video": ("src", "poster"),
    "audio": ("src",),
    "track": ("src",),
    "embed": ("src",),
    "object": ("data",),
    "iframe": ("src",),
    "use": ("href", "xlink:href"),
    "image": ("href", "xlink:href"),
    "input": ("src",),
}


def unique(values: Iterable[str]) -> List[str]:
    seen: List[str] = []
    for value in values:
        if value not in seen:
            seen.append(value)
    return seen


def scan_page(text: str) -> Dict[str, List[str]]:
    """The states, variants, data sets and screen ids a page declares in its markup."""
    declared = FIXTURE_SETS.search(text)
    fixtures = [name for name in (declared.group(1).split() if declared else []) if NAME.fullmatch(name)]
    return {
        "states": unique(STATE_VIEW.findall(text)),
        "variants": unique(VARIANT_VIEW.findall(text)),
        "fixtures": unique(fixtures),
        "screenIds": unique(SCREEN_ID.findall(text)),
    }


def read_page(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def page_title(text: str) -> Optional[str]:
    match = TITLE.search(text)
    if not match:
        return None
    title = re.sub(r"\s+", " ", match.group(1)).strip()
    return title or None


class _References(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found: List[str] = []
        self.inline_css: List[str] = []
        self._in_style = False

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        values = {key: value for key, value in attrs if value}
        if tag == "style":
            self._in_style = True
        if tag == "link":
            rel = set((values.get("rel") or "").lower().split())
            if not rel & {"stylesheet", "icon", "preload", "modulepreload", "manifest", "apple-touch-icon"}:
                return
        for name in REFERENCE_ATTRIBUTES.get(tag, ()):
            raw = values.get(name)
            if not raw:
                continue
            if name == "srcset":
                self.found.extend(part.strip().split()[0] for part in raw.split(",") if part.strip())
            else:
                self.found.append(raw)
        if values.get("style"):
            self.inline_css.append(values["style"])

    def handle_startendtag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag == "style":
            self._in_style = False

    def handle_data(self, data: str) -> None:
        if self._in_style:
            self.inline_css.append(data)


def _local_target(project: Path, folder: Path, raw: str) -> Optional[Path]:
    """The project file a reference names, or None for anything remote, absolute, missing or outside."""
    raw = raw.strip()
    if not raw or raw.startswith(("#", "//", "/")) or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", raw):
        return None
    relative = unquote(urlsplit(raw).path)
    if not relative:
        return None
    target = (folder / relative).resolve()
    root = project.resolve()
    if root not in target.parents or not target.is_file():
        return None
    return target


def _css_references(text: str) -> List[str]:
    text = CSS_COMMENT.sub("", text)
    return CSS_IMPORT.findall(text) + CSS_URL.findall(text)


def loaded_files(project: Path, page: str) -> List[str]:
    """Local files a page loads: stylesheets, scripts, images and media, and what its stylesheets load.

    Read from the markup, so a file fetched from script at run time is not seen.
    """
    root = project.resolve()
    start = root / page
    found: Set[Path] = set()
    parser = _References()
    try:
        parser.feed(read_page(start))
        parser.close()
    except Exception:  # noqa: BLE001 - malformed markup still yields the references read so far
        pass
    queue: List[Path] = []
    for raw in parser.found:
        target = _local_target(root, start.parent, raw)
        if target is not None and target != start.resolve() and target not in found:
            found.add(target)
            queue.append(target)
    for css in parser.inline_css:
        for raw in _css_references(css):
            target = _local_target(root, start.parent, raw)
            if target is not None and target not in found:
                found.add(target)
                queue.append(target)
    while queue and len(found) < 400:
        current = queue.pop()
        if current.suffix.lower() != ".css":
            continue
        for raw in _css_references(read_page(current)):
            target = _local_target(root, current.parent, raw)
            if target is not None and target not in found:
                found.add(target)
                queue.append(target)
    return sorted(path.relative_to(root).as_posix() for path in found)


def project_pages(project: Path) -> List[str]:
    """HTML pages of a project, entry first; generated output folders are skipped."""
    root = project.resolve()
    pages = []
    for path in walk_files(root, max_depth=4):
        if path.suffix.lower() not in {".html", ".htm"}:
            continue
        relative = path.relative_to(root)
        if OUTPUT_DIRS & set(relative.parts[:-1]):
            continue
        pages.append(relative.as_posix())
    pages.sort(key=lambda page: (page not in {"index.html", GALLERY_PAGE, SPEC_PAGE}, page))
    return pages


# --------------------------------------------------------------------------
# pfui.json
# --------------------------------------------------------------------------


def find_projects(root: Path) -> List[Path]:
    projects: Set[Path] = set()
    base = root.resolve()
    for path in walk_files(root, max_depth=5):
        # A copy inside an output folder (an exported review, a handoff) is a product of a project, not one.
        if path.name in PROJECT_MARKERS and not OUTPUT_DIRS & set(path.relative_to(base).parts[:-1]):
            projects.add(path.parent)
    return sorted(projects)


def load_config(project: Path) -> Optional[Dict[str, object]]:
    data = load_json(project / CONFIG_NAME)
    return data if isinstance(data, dict) else None


def rigor_of(project: Path, config: Optional[Dict[str, object]]) -> str:
    """How carefully a project is run. Records from before 6.0 say it by which files exist."""
    if config is not None and config.get("rigor") in RIGORS:
        return str(config["rigor"])
    if (project / CONTRACT_NAME).is_file():
        return "strict"
    return "standard" if (project / REVIEW_NAME).is_file() or config is not None else "sketch"


def display_name(project: Path, config: Optional[Dict[str, object]]) -> str:
    if config is not None and isinstance(config.get("name"), str) and config["name"].strip():  # type: ignore[union-attr]
        return str(config["name"]).strip()
    contract = load_json(project / CONTRACT_NAME)
    if isinstance(contract, dict) and isinstance(contract.get("project"), dict):
        name = contract["project"].get("name")
        if isinstance(name, str) and name.strip():
            return name.strip()
    return project.resolve().name


def _declared_states(value: object) -> List[Dict[str, object]]:
    states: List[Dict[str, object]] = []
    for item in value if isinstance(value, list) else []:
        if isinstance(item, str) and NAME.fullmatch(item):
            states.append({"id": item, "title": None})
        elif isinstance(item, dict) and isinstance(item.get("id"), str) and NAME.fullmatch(item["id"]):
            title = item.get("title")
            states.append({"id": item["id"], "title": title.strip() if isinstance(title, str) and title.strip() else None})
    return states


def screens_of(project: Path, config: Optional[Dict[str, object]]) -> List[Dict[str, object]]:
    """Each screen with its page and states, declared order first.

    pfui.json names the screens and gives states an order and a title; the
    page's [data-state-view] elements decide which states exist. A project with
    no declared screens gets one per page that is not the spec page or gallery.
    """
    declared = config.get("screens") if config is not None and isinstance(config.get("screens"), list) else None
    entries: List[Dict[str, object]] = []
    if declared is not None:
        for item in declared:
            if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                continue
            page = safe_relative(item.get("page"))
            if page is None:
                continue
            title = item.get("title")
            entries.append({
                "id": item["id"],
                "title": title.strip() if isinstance(title, str) and title.strip() else None,
                "page": page,
                "declaredStates": _declared_states(item.get("states")),
                "retired": item.get("retired") is True,
                "declared": True,
            })
    else:
        kind = config.get("kind") if config is not None else None
        for page in project_pages(project):
            if page in {SPEC_PAGE, GALLERY_PAGE} and kind != "system":
                continue
            entries.append({"id": None, "title": None, "page": page, "declaredStates": [], "retired": False, "declared": False})
    screens: List[Dict[str, object]] = []
    for entry in entries:
        text = read_page(project / str(entry["page"]))
        scan = scan_page(text)
        exists = bool(text) or (project / str(entry["page"])).is_file()
        states: List[Dict[str, object]] = []
        named = set()
        for state in entry["declaredStates"]:  # type: ignore[union-attr]
            named.add(state["id"])
            states.append({"id": state["id"], "title": state["title"], "missing": state["id"] not in scan["states"]})
        states.extend({"id": state, "title": None, "missing": False} for state in scan["states"] if state not in named)
        identifier = entry["id"] or (scan["screenIds"][0] if scan["screenIds"] and SLUG.fullmatch(scan["screenIds"][0]) else None)
        if identifier is None:
            stem = re.sub(r"[^a-z0-9]+", "-", PurePosixPath(str(entry["page"])).with_suffix("").as_posix().lower()).strip("-")
            identifier = stem or "screen"
        screens.append({
            "id": identifier,
            "title": entry["title"] or page_title(text) or identifier,
            "page": entry["page"],
            "exists": exists,
            "states": states,
            "variants": scan["variants"],
            "fixtures": scan["fixtures"],
            "retired": entry["retired"],
            "declared": entry["declared"],
        })
    return screens


def flows_of(config: Optional[Dict[str, object]]) -> List[Dict[str, object]]:
    flows: List[Dict[str, object]] = []
    for item in (config.get("flows") if config is not None and isinstance(config.get("flows"), list) else []):  # type: ignore[union-attr]
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not isinstance(item.get("steps"), list):
            continue
        steps = [
            {"screen": step.get("screen"), "state": step.get("state") if isinstance(step.get("state"), str) else None, "note": step.get("note") if isinstance(step.get("note"), str) else None}
            for step in item["steps"]
            if isinstance(step, dict) and isinstance(step.get("screen"), str)
        ]
        title = item.get("title")
        flows.append({"id": item["id"], "title": title.strip() if isinstance(title, str) and title.strip() else item["id"], "steps": steps})
    return flows


def validate_config(project: Path, config: object) -> Tuple[List[str], List[str]]:
    """Errors and warnings for a pfui.json and what it says about screens and flows."""
    errors: List[str] = []
    warnings: List[str] = []
    if not isinstance(config, dict):
        return ["pfui.json must contain an object"], warnings
    version = config.get("schemaVersion")
    if version == 1:
        warnings.append("pfui.json is schemaVersion 1; `pfui.py migrate` upgrades the records of this project to the current ones")
        return errors, warnings
    unknown: List[str] = []
    errors.extend(json_schema.validate_record("pfui", config, unknown))
    warnings.extend("pfui.json: %s is not a key this version uses" % path for path in unknown)
    if errors:
        return errors, warnings
    rigor = config.get("rigor")
    if rigor == "strict" and not (project / CONTRACT_NAME).is_file():
        errors.append("rigor is strict but there is no ui-contract.json; `pfui.py rigor %s strict` writes one" % project.as_posix())
    if rigor in {"standard", "strict"} and not (project / REVIEW_NAME).is_file():
        errors.append("rigor is %s but there is no design-review.json; `pfui.py rigor %s %s` writes one" % (rigor, project.as_posix(), rigor))
    screens = screens_of(project, config)
    seen: Set[str] = set()
    pages: Set[str] = set()
    by_id: Dict[str, Dict[str, object]] = {}
    for screen in screens:
        identifier = str(screen["id"])
        if identifier in seen:
            errors.append("screens: id %s is used more than once" % identifier)
        seen.add(identifier)
        by_id[identifier] = screen
        if screen["page"] in pages:
            errors.append("screens: %s is the page of more than one screen; give each screen its own page" % screen["page"])
        pages.add(str(screen["page"]))
        if not screen["exists"]:
            errors.append("screens: %s names %s, which does not exist" % (identifier, screen["page"]))
            continue
        for state in screen["states"]:  # type: ignore[union-attr]
            if state["missing"]:
                warnings.append("screens: %s lists state %s, which %s does not have" % (identifier, state["id"], screen["page"]))
    flow_ids: Set[str] = set()
    for flow in flows_of(config):
        if flow["id"] in flow_ids:
            errors.append("flows: id %s is used more than once" % flow["id"])
        flow_ids.add(str(flow["id"]))
        for index, step in enumerate(flow["steps"], start=1):  # type: ignore[arg-type]
            screen = by_id.get(str(step["screen"]))
            if screen is None:
                errors.append("flows: %s step %d names screen %s, which pfui.json does not list" % (flow["id"], index, step["screen"]))
                continue
            known = {state["id"] for state in screen["states"] if not state["missing"]}  # type: ignore[union-attr]
            if step["state"] and step["state"] not in known:
                errors.append("flows: %s step %d names state %s, which screen %s does not have" % (flow["id"], index, step["state"], step["screen"]))
    return errors, warnings


# --------------------------------------------------------------------------
# brief.md
# --------------------------------------------------------------------------


def brief_state(project: Path) -> Tuple[str, List[str]]:
    """missing, unwritten (with the headings still to write) or written."""
    path = project / BRIEF_NAME
    if not path.is_file():
        return "missing", []
    heading = ""
    open_sections: List[str] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return "missing", []
    for line in lines:
        if line.startswith("#"):
            heading = line.lstrip("#").strip()
        elif BRIEF_UNWRITTEN in line and heading and heading not in open_sections:
            open_sections.append(heading)
    return ("unwritten" if open_sections else "written"), open_sections


# --------------------------------------------------------------------------
# design-review.json
# --------------------------------------------------------------------------


def load_review(project: Path) -> Optional[Dict[str, object]]:
    data = load_json(project / REVIEW_NAME)
    return data if isinstance(data, dict) and isinstance(data.get("assets"), list) else None


def review_records(review: Optional[Dict[str, object]]) -> List[Dict[str, object]]:
    return [asset for asset in review["assets"] if isinstance(asset, dict)] if review is not None else []  # type: ignore[union-attr]


def asset_record(review: Optional[Dict[str, object]], path: str) -> Optional[Dict[str, object]]:
    matches = [asset for asset in review_records(review) if asset.get("path") == path]
    return matches[0] if len(matches) == 1 else None


# --------------------------------------------------------------------------
# review-log.json
# --------------------------------------------------------------------------

ITEM_OPEN = ("open",)
ITEM_ANSWERED = ("addressed", "declined")


def empty_log() -> Dict[str, object]:
    return {"schemaVersion": 1, "rounds": [], "items": [], "events": []}


def load_log(project: Path) -> Dict[str, object]:
    """The review log, or an empty one when the project has none yet."""
    path = project / LOG_NAME
    if not path.is_file():
        return empty_log()
    data = load_json(path)
    if not isinstance(data, dict) or not isinstance(data.get("rounds"), list) or not isinstance(data.get("items"), list):
        raise RecordError("%s is not a readable review log; fix or remove it" % path.as_posix())
    if not isinstance(data.get("events"), list):
        data["events"] = []
    return data


def save_log(project: Path, log: Dict[str, object]) -> None:
    write_json(project / LOG_NAME, log)


def validate_log(log: object) -> List[str]:
    errors = json_schema.validate_record("review-log", log)
    if errors or not isinstance(log, dict):
        return errors
    numbers = [round_["n"] for round_ in log["rounds"]]
    if numbers != list(range(1, len(numbers) + 1)):
        errors.append("rounds must be numbered 1, 2, 3 in order; found %s" % numbers)
    ids = [item["id"] for item in log["items"]]
    for identifier in sorted({value for value in ids if ids.count(value) > 1}):
        errors.append("items: id %s is used more than once" % identifier)
    for item in log["items"]:
        if item["status"] in ITEM_ANSWERED and not (isinstance(item.get("reply"), str) and item["reply"].strip()):
            errors.append("items: %s is %s without a reply" % (item["id"], item["status"]))
    return errors


def rounds_of(log: Dict[str, object]) -> List[Dict[str, object]]:
    return [round_ for round_ in log.get("rounds", []) if isinstance(round_, dict)]  # type: ignore[union-attr]


def last_round(log: Dict[str, object], asset: Optional[str] = None) -> Optional[Dict[str, object]]:
    """The latest round, or the latest one that presented this file."""
    for round_ in reversed(rounds_of(log)):
        if asset is None or asset in (round_.get("assets") or []):  # type: ignore[operator]
            return round_
    return None


def items_of(
    log: Dict[str, object],
    *,
    asset: Optional[str] = None,
    statuses: Optional[Sequence[str]] = None,
    sources: Optional[Sequence[str]] = None,
) -> List[Dict[str, object]]:
    """Comments and findings; with `asset`, those about that file or about no file in particular."""
    found = []
    for item in log.get("items", []):  # type: ignore[union-attr]
        if not isinstance(item, dict):
            continue
        if statuses is not None and item.get("status") not in statuses:
            continue
        if sources is not None and item.get("source") not in sources:
            continue
        if asset is not None and item.get("page") not in (None, asset):
            continue
        found.append(item)
    return found


def next_item_id(log: Dict[str, object]) -> str:
    highest = 0
    for item in log.get("items", []):  # type: ignore[union-attr]
        match = re.fullmatch(r"c(\d+)", str(item.get("id"))) if isinstance(item, dict) else None
        if match:
            highest = max(highest, int(match.group(1)))
    return "c%d" % (highest + 1)


def add_event(log: Dict[str, object], kind: str, **fields: object) -> Dict[str, object]:
    event: Dict[str, object] = {"at": now_iso(), "type": kind}
    event.update({key: value for key, value in fields.items() if value is not None})
    log.setdefault("events", []).append(event)  # type: ignore[union-attr]
    return event


def log_summary(log: Dict[str, object]) -> Dict[str, object]:
    """Counts a status line needs: the round, and comments open and answered."""
    latest = last_round(log)
    reviewer = items_of(log, sources=("reviewer",))
    return {
        "round": latest["n"] if latest else None,
        "open": len([item for item in reviewer if item.get("status") in ITEM_OPEN]),
        "answered": len([item for item in reviewer if item.get("status") in ITEM_ANSWERED]),
        "findings": len(items_of(log, sources=("agent", "probe"), statuses=ITEM_OPEN)),
    }


def skill_version() -> str:
    """metadata.version from the skill's SKILL.md, or `unknown`."""
    try:
        text = (Path(__file__).resolve().parent.parent / "SKILL.md").read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return "unknown"
    head = text.split("\n---", 1)[0]
    match = re.search(r"^\s+version:\s*[\"']?([0-9][^\"'\s]*)", head, re.MULTILINE)
    return match.group(1) if match else "unknown"
