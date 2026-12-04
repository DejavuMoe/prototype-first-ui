#!/usr/bin/env python3
"""The review workflow of a design project.

The command line (the agent) and the review workbench (the user) call the same
operations here: confirm a stop, present a round, comment, answer, request
changes, approve. Each one either changes the records and returns what it did,
or raises Refusal with its reasons and writes nothing.

Standard library only (Python 3.9+).
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Callable, Dict, List, Optional, Sequence, Set, Tuple

import pfui_records as records
import validate_workflow
from pfui_records import ProjectLock, RecordError, SPEC_PAGE

STOP_ORDER = ("brief", "directions", "language", "screens", "approved")
STOP_NEXT = {
    "brief": "Write brief.md, propose it and wait for the user to confirm it; then `pfui.py stop {project} brief --evidence \"<their words>\"`.",
    "directions": "Show two or three directions on the key screen (ready state only) and wait for the choice; then `pfui.py stop {project} direction --chosen <name> --evidence \"<their words>\"` and remove the others.",
    "language": "Build the spec page and finish the key screen, then present system.html with `pfui.py submit {project} --asset system.html --note \"...\"` and wait for its approval.",
    "screens": "Build the remaining screens from the spec page, present them with `pfui.py submit {project}` and wait for approval.",
    "approved": "All four stops passed. Product UI: the implementation gate, then one slice.",
}
NEXT_STEP = {
    "draft": "Finish the draft, look at every state rendered, then present it: `pfui.py submit {project} --asset {asset} --note \"<what to look at>\"`.",
    "needs-review": "Waiting for the user's decision on this exact file; praise is not approval. They decide in the review workbench (`pfui.py serve`). Said in chat instead, record their words: `pfui.py approve {project} --asset {asset} --evidence \"...\"` or `pfui.py revise {project} --asset {asset} --evidence \"...\"`.",
    "changes-requested": "Read `pfui.py feedback {project}`, revise, answer each comment with `pfui.py resolve {project} <id> --note \"...\"`, then present it again with `pfui.py submit {project} --asset {asset} --note \"...\"`.",
}
PRESENTED_CHANGED = "Changed since it was presented in round {round}, so the user would decide on files they were not shown. Present the current ones: `pfui.py submit {project} --asset {asset} --note \"<what changed>\"`."
APPROVED_NEXT = {
    "missing": "Approved, but nothing ties the approval to these files. If they are what the user approved, run `pfui.py approve {project} --asset {asset}`; otherwise present it again with `pfui.py submit`.",
    "changed": "Changed since it was approved, so the approval no longer covers it. Present the change: `pfui.py submit {project} --asset {asset} --note \"<what changed>\"`.",
    "current": "Approved and unchanged.",
}
SURFACE_NEXT = {
    "approved": "Run `pfui.py gate implementation-gate {project} --asset {asset}`, then implement one slice and set the surface to implemented.",
    "implemented": "Implemented. Verify against production with `pfui.py compare`; a later change starts in the prototype.",
    "drift": "Prototype and production disagree. Classify each mismatch (sync) before editing either side.",
}
VARIANT_NAME = re.compile(r'data-variant-view\s*=\s*["\']([^"\']+)["\']')
SCREEN_NAME = re.compile(r'data-screen-id\s*=\s*["\']([^"\'{}]+)["\']')
SEVERITIES = ("p0", "p1", "p2", "p3")
MAX_TEXT = 4000


class Refusal(Exception):
    """An operation that changed nothing, with the reasons to show."""

    def __init__(self, reasons: Sequence[str], code: int = 1) -> None:
        super().__init__("; ".join(reasons))
        self.reasons = list(reasons)
        self.code = code


def shown_path(project: Path) -> str:
    """The project as a command would name it: relative to the working folder when it is inside it."""
    try:
        return project.resolve().relative_to(Path.cwd().resolve()).as_posix() or "."
    except ValueError:
        return project.resolve().as_posix()


def contract_of(project: Path) -> object:
    return records.load_json(project / records.CONTRACT_NAME)


# --------------------------------------------------------------------------
# Where a project stands
# --------------------------------------------------------------------------


def stop_report(project: Path) -> Optional[Dict[str, object]]:
    """Where a new product or redesign stands among its four stops, and what ran ahead of one."""
    config = records.load_config(project)
    if config is None or not isinstance(config.get("stops"), dict):
        return None
    stops = config["stops"]
    brief = isinstance(stops.get("brief"), str) and bool(stops["brief"].strip())  # type: ignore[union-attr]
    direction = isinstance(stops.get("direction"), str) and bool(stops["direction"].strip())  # type: ignore[union-attr]
    statuses: Dict[str, str] = {}
    for asset in records.review_records(records.load_review(project)):
        statuses[str(asset.get("path"))] = str(asset.get("status"))
    language = statuses.get(SPEC_PAGE)
    entries = [status for path, status in statuses.items() if path != SPEC_PAGE]
    variants: Set[str] = set()
    screens: Set[str] = set()
    for path in records.walk_files(project, max_depth=4):
        relative = path.relative_to(project.resolve())
        if path.name == SPEC_PAGE or path.suffix.lower() not in {".html", ".htm", ".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte"} or "styles" in path.parts:
            continue
        if records.OUTPUT_DIRS & set(relative.parts[:-1]):
            continue
        text = records.read_page(path)
        variants.update(VARIANT_NAME.findall(text))
        screens.update(SCREEN_NAME.findall(text))
    for screen in config.get("screens") if isinstance(config.get("screens"), list) else []:  # type: ignore[union-attr]
        if isinstance(screen, dict) and isinstance(screen.get("id"), str) and screen.get("retired") is not True:
            screens.add(screen["id"])
    any_approved = any(status == "approved" for status in entries)
    all_approved = bool(entries) and all(status == "approved" for status in entries)
    if not brief:
        stop = "brief"
    elif not direction:
        stop = "directions"
    elif language != "approved":
        stop = "language"
    elif not all_approved:
        stop = "screens"
    else:
        stop = "approved"
    errors: List[str] = []
    if not brief and len(variants) >= 2:
        errors.append("directions were built before the brief was confirmed; confirm it with the user and record their words (`pfui.py stop <project> brief`), or go back to it")
    if not direction and (language in {"needs-review", "approved"} or len(screens) > 1 or any_approved):
        errors.append("work moved past the choice of direction, but pfui.json stops.direction does not record what the user chose (`pfui.py stop <project> direction`)")
    if direction and len(variants) >= 2:
        errors.append("a direction is recorded as chosen but %d variant views remain (%s); remove the rejected ones" % (len(variants), ", ".join(sorted(variants))))
    language_errors: List[str] = []
    if language is not None and language != "approved":
        if len(screens) > 1:
            language_errors.append("%d screens exist (%s) but the language is not approved; approve %s with one key screen first" % (len(screens), ", ".join(sorted(screens)), SPEC_PAGE))
        if any_approved:
            language_errors.append("the prototype is approved but its language (%s) is %s; the language is approved first" % (SPEC_PAGE, language))
    return {
        "stop": stop,
        "next": STOP_NEXT[stop].format(project=shown_path(project)),
        "errors": errors + language_errors,
        "languageErrors": language_errors,
        "variants": sorted(variants),
        "screens": sorted(screens),
        "confirmed": {"brief": stops.get("brief") if brief else None, "direction": stops.get("direction") if direction else None},  # type: ignore[union-attr]
    }


def approval_state(project: Path, asset: Dict[str, object], contract: object) -> str:
    """Whether the files on disk are still what an approval covers: current, changed or missing."""
    fingerprint = asset.get("fingerprint")
    if fingerprint is None:
        return "missing"
    return "changed" if validate_workflow.verify_fingerprint(project, str(asset.get("path")), fingerprint, contract) else "current"


def presented_state(project: Path, asset_path: str, log: Dict[str, object], contract: object) -> Tuple[Optional[int], str]:
    """The round that presented a file, and whether the files on disk are still the ones presented."""
    round_ = records.last_round(log, asset_path)
    if round_ is None:
        return None, "unrecorded"
    fingerprints = round_.get("fingerprints")
    fingerprint = fingerprints.get(asset_path) if isinstance(fingerprints, dict) else None
    if fingerprint is None:
        return int(round_["n"]), "unrecorded"  # type: ignore[call-overload]
    changed = validate_workflow.verify_fingerprint(project, asset_path, fingerprint, contract)
    return int(round_["n"]), "changed" if changed else "current"  # type: ignore[call-overload]


def asset_next(project: Path, asset: Dict[str, object], contract: object, log: Optional[Dict[str, object]] = None) -> Dict[str, object]:
    """One review record as a resume point: who acts next, and on what."""
    path, status = str(asset.get("path")), str(asset.get("status"))
    names = {"project": shown_path(project), "asset": path}
    entry: Dict[str, object] = {"path": asset.get("path"), "status": status}
    waiting = "agent"
    if status == "approved":
        state = approval_state(project, asset, contract)
        entry["approval"] = state
        steps = [APPROVED_NEXT[state]]
        surface = validate_workflow.surface_for_asset(contract, path)
        if state == "current" and surface is not None and surface.get("status") in SURFACE_NEXT:
            steps.append(SURFACE_NEXT[str(surface["status"])])
        entry["next"] = " ".join(steps).format(**names)
    elif status == "needs-review":
        round_number, presented = presented_state(project, path, log or records.empty_log(), contract)
        entry["round"] = round_number
        entry["presented"] = presented
        if presented == "changed":
            entry["next"] = PRESENTED_CHANGED.format(round=round_number, **names)
        else:
            entry["next"] = NEXT_STEP[status].format(**names)
            waiting = "user"
    else:
        entry["next"] = NEXT_STEP.get(status, "Unknown status; fix design-review.json.").format(**names)
    if log is not None:
        entry["comments"] = {
            "open": len(records.items_of(log, asset=path, statuses=records.ITEM_OPEN, sources=("reviewer",))),
            "answered": len(records.items_of(log, asset=path, statuses=records.ITEM_ANSWERED, sources=("reviewer",))),
        }
    entry["waitingOn"] = waiting
    return entry


def project_status(project: Path, root: Path) -> Dict[str, object]:
    """One project as `pfui.py status` and the review workbench show it."""
    config = records.load_config(project)
    review = records.load_review(project)
    contract = contract_of(project)
    problems: List[str] = []
    try:
        log = records.load_log(project)
    except RecordError as exc:
        log = records.empty_log()
        problems.append(str(exc))
    assets = [asset_next(project, asset, contract, log) for asset in records.review_records(review)]
    surfaces = []
    if isinstance(contract, dict) and isinstance(contract.get("surfaces"), list):
        for surface in contract["surfaces"]:
            if isinstance(surface, dict):
                surfaces.append({"id": surface.get("id"), "status": surface.get("status")})
    summary = records.log_summary(log)
    names = ("pfui.json", "brief.md", "design-review.json", "review-log.json", "ui-contract.json", "content-inventory.json", "design-sources.json", "tokens.json")
    entry: Dict[str, object] = {
        "path": project.resolve().relative_to(root.resolve()).as_posix() if project.resolve() != root.resolve() else ".",
        "name": records.display_name(project, config),
        "kind": config.get("kind") if config is not None else None,
        "platform": config.get("platform") if config is not None else None,
        "rigor": records.rigor_of(project, config),
        "assets": assets,
        "surfaces": surfaces,
        "waitingOn": "user" if any(asset["waitingOn"] == "user" for asset in assets) else "agent",
        "round": summary["round"],
        "comments": {"open": summary["open"], "answered": summary["answered"]},
        "findings": summary["findings"],
        "records": sorted(name for name in names if (project / name).exists()),
    }
    if problems:
        entry["problems"] = problems
    stops = stop_report(project)
    if stops is not None:
        entry["stop"] = stops["stop"]
        entry["stopNext"] = stops["next"]
        entry["stopErrors"] = stops["errors"]
    return entry


# --------------------------------------------------------------------------
# Stops
# --------------------------------------------------------------------------


def record_stop(project: Path, stop: str, evidence: Optional[str], chosen: Optional[str] = None, via: str = "cli") -> Dict[str, object]:
    """Record the user's own words confirming the brief, or choosing a direction."""
    shown = shown_path(project)
    config = records.load_config(project)
    if config is None:
        raise Refusal(["no readable pfui.json in %s" % shown], 2)
    if not isinstance(config.get("stops"), dict):
        raise Refusal(["%s has no stops: it is a sketch or a change to an aligned product, so there is no brief or direction to confirm here" % shown])
    words = (evidence or "").strip()
    reasons: List[str] = []
    if not words:
        reasons.append("--evidence is required: the user's own words. A stop is their answer, never a step you take for them.")
    if stop == "brief":
        state, unwritten = records.brief_state(project)
        if state == "missing":
            reasons.append("%s/brief.md is missing; write the brief there before asking the user to confirm it" % shown)
        elif state == "unwritten":
            reasons.append("brief.md still has unwritten sections (%s); write them, or delete the ones that do not apply" % ", ".join(unwritten))
    elif stop == "direction":
        stops = config["stops"]
        if not (isinstance(stops.get("brief"), str) and stops["brief"].strip()):  # type: ignore[union-attr]
            reasons.append("the brief is not confirmed yet; `pfui.py stop %s brief` comes first" % shown)
        report = stop_report(project) or {}
        variants = list(report.get("variants") or [])  # type: ignore[call-overload]
        if chosen is not None:
            if not records.NAME.fullmatch(chosen):
                reasons.append("--chosen must be the name of a direction, such as quiet")
            elif variants and chosen not in variants:
                reasons.append("--chosen %s is not a direction this project shows (%s)" % (chosen, ", ".join(variants)))
    else:
        raise Refusal(["unknown stop %r; the stops you record are brief and direction" % stop], 2)
    if reasons:
        raise Refusal(reasons)
    with ProjectLock(project):
        config = records.load_config(project) or config
        config["stops"][stop] = words  # type: ignore[index]
        if stop == "direction" and chosen:
            config["chosenDirection"] = chosen
        records.write_json(project / records.CONFIG_NAME, config)
        log = records.load_log(project)
        detail = "%s: %s" % (stop if not chosen else "direction (%s)" % chosen, words)
        records.add_event(log, "stop", via=via, text=detail)
        records.save_log(project, log)
    return {"stop": stop, "evidence": words, "chosen": chosen}


# --------------------------------------------------------------------------
# Presenting a round
# --------------------------------------------------------------------------


def presentable(project: Path, review: Optional[Dict[str, object]], log: Dict[str, object], contract: object) -> List[str]:
    """Files that have something new to show: drafts, requested changes, and anything edited since it was shown or approved."""
    ready: List[str] = []
    for asset in records.review_records(review):
        path, status = str(asset.get("path")), asset.get("status")
        if status in {"draft", "changes-requested"}:
            ready.append(path)
        elif status == "approved" and approval_state(project, asset, contract) == "changed":
            ready.append(path)
        elif status == "needs-review" and presented_state(project, path, log, contract)[1] == "changed":
            ready.append(path)
    return ready


def file_changes(previous: object, current: Dict[str, object]) -> Optional[Dict[str, List[str]]]:
    """Which reviewed files differ between two fingerprints of one deliverable."""
    if not isinstance(previous, dict) or not isinstance(previous.get("files"), dict):
        return None
    before: Dict[str, str] = previous["files"]
    after: Dict[str, str] = current["files"]  # type: ignore[assignment]
    return {
        "changed": sorted(name for name in after if name in before and before[name] != after[name]),
        "added": sorted(name for name in after if name not in before),
        "removed": sorted(name for name in before if name not in after),
    }


def submit(
    project: Path,
    assets: Optional[Sequence[str]],
    note: Optional[str],
    questions: Sequence[str] = (),
    every: bool = False,
    via: str = "cli",
    precheck: Optional[Callable[[Sequence[str], Sequence[str]], List[str]]] = None,
) -> Dict[str, object]:
    """Present one or more files to the user as a new review round.

    `precheck` is given the files to present and everything they cover once the rest is in
    order, and returns the reasons they are not fit to show; with any, nothing is presented.
    """
    shown = shown_path(project)
    config = records.load_config(project)
    review = records.load_review(project)
    if review is None:
        if records.rigor_of(project, config) == "sketch":
            raise Refusal(["%s is a sketch: nothing in it is reviewed or approved. `pfui.py rigor %s standard` adds review rounds and approval." % (shown, shown)])
        raise Refusal(["no readable design-review.json in %s" % shown], 2)
    contract = contract_of(project)
    try:
        log = records.load_log(project)
    except RecordError as exc:
        raise Refusal([str(exc)], 2) from exc
    ready = presentable(project, review, log, contract)
    chosen = [str(value) for value in assets or []]
    if every:
        chosen = ready
    if not chosen:
        if len(ready) == 1:
            chosen = ready
        elif not ready:
            raise Refusal(["nothing to present: no file is a draft, has requested changes or was edited since it was shown"])
        else:
            raise Refusal(["pass --asset for each file to present, or --all; ready to present: %s" % ", ".join(ready)], 2)
    reasons: List[str] = []
    stops = config.get("stops") if config is not None else None
    if isinstance(stops, dict):
        waiting_on = [name for name in ("brief", "direction") if not (isinstance(stops.get(name), str) and stops[name].strip())]
        if waiting_on:
            reasons.append(
                "nothing is presented for approval before the user has confirmed the brief and chosen a direction; still open: %s. "
                "Record their words with `pfui.py stop %s %s --evidence \"...\"`." % (" and ".join(waiting_on), shown, waiting_on[0])
            )
    text = (note or "").strip()
    if not text:
        reasons.append("--note is required: what you built or changed and what the user should look at, in their language")
    asked = [question.strip() for question in questions if question and question.strip()]
    fingerprints: Dict[str, Dict[str, object]] = {}
    normalized: List[str] = []
    for value in chosen:
        path = records.safe_relative(value)
        record = records.asset_record(review, path) if path else None
        if path is None or record is None:
            reasons.append("design-review.json must list %s exactly once" % value)
            continue
        if path in normalized:
            continue
        normalized.append(path)
        status = record.get("status")
        if status == "approved" and approval_state(project, record, contract) == "current":
            reasons.append("%s is approved and unchanged; there is nothing new to present" % path)
        elif status == "needs-review":
            round_number, presented = presented_state(project, path, log, contract)
            if presented == "current":
                reasons.append("%s is already waiting for review, unchanged since round %s" % (path, round_number))
        unanswered = records.items_of(log, asset=path, statuses=records.ITEM_OPEN, sources=("reviewer",))
        if unanswered:
            reasons.append(
                "%d comment(s) on %s have no answer yet (%s); answer each with `pfui.py resolve %s <id> --note \"...\"` before presenting again"
                % (len(unanswered), path, ", ".join(str(item["id"]) for item in unanswered), shown)
            )
        try:
            fingerprints[path] = validate_workflow.build_fingerprint(project, path, contract)
        except ValueError as exc:
            reasons.append(str(exc))
    if not reasons and precheck is not None:
        covered = sorted({str(name) for fingerprint in fingerprints.values() for name in fingerprint["files"]})  # type: ignore[union-attr]
        reasons.extend(precheck(normalized, covered))
    if reasons:
        raise Refusal(reasons)

    with ProjectLock(project):
        review = records.load_review(project) or review
        log = records.load_log(project)
        number = len(records.rounds_of(log)) + 1
        merged: Dict[str, Set[str]] = {"changed": set(), "added": set(), "removed": set()}
        since: Optional[int] = None
        for path in normalized:
            earlier = records.last_round(log, path)
            if earlier is None:
                continue
            before = earlier.get("fingerprints", {}).get(path) if isinstance(earlier.get("fingerprints"), dict) else None  # type: ignore[union-attr]
            difference = file_changes(before, fingerprints[path])
            if difference is None:
                continue
            since = max(since or 0, int(earlier["n"]))  # type: ignore[call-overload]
            for key, names in difference.items():
                merged[key].update(names)
        changes = {"since": since, "files": {key: sorted(value) for key, value in merged.items()}, "shots": []} if since else None
        round_: Dict[str, object] = {
            "n": number,
            "assets": normalized,
            "submittedAt": records.now_iso(),
            "note": text,
            "questions": asked,
            "fingerprints": fingerprints,
            "changes": changes,
            "shots": None,
            "decisions": {},
        }
        log["rounds"].append(round_)  # type: ignore[union-attr]
        for path in normalized:
            record = records.asset_record(review, path)
            assert record is not None
            for key in ("fingerprint", "approvedAt", "approvedVia"):
                record.pop(key, None)
            record.update({"status": "needs-review", "approvalEvidence": None, "round": number})
        records.add_event(log, "submitted", via=via, round=number, text=", ".join(normalized))
        updated_contract = None
        if isinstance(contract, dict):
            updated_contract = json.loads(json.dumps(contract))
            touched = False
            for path in normalized:
                surface = validate_workflow.surface_for_asset(updated_contract, path)
                if surface is not None and surface.get("status") != "needs-review":
                    surface["status"] = "needs-review"
                    touched = True
            if not touched:
                updated_contract = None
        records.write_json(project / records.REVIEW_NAME, review)
        if updated_contract is not None:
            records.write_json(project / records.CONTRACT_NAME, updated_contract)
        records.save_log(project, log)
    return {"round": number, "assets": normalized, "changes": changes, "questions": asked}


def attach_shots(project: Path, number: int, shots: Optional[Dict[str, object]], shot_changes: Optional[List[Dict[str, object]]]) -> None:
    """Add the screenshots taken for a round, and how each differs from the round before."""
    with ProjectLock(project):
        log = records.load_log(project)
        for round_ in records.rounds_of(log):
            if round_.get("n") != number:
                continue
            round_["shots"] = shots
            if shot_changes is not None and isinstance(round_.get("changes"), dict):
                round_["changes"]["shots"] = shot_changes  # type: ignore[index]
        records.save_log(project, log)


# --------------------------------------------------------------------------
# Comments and their answers
# --------------------------------------------------------------------------


def _name(value: object, label: str, reasons: List[str]) -> Optional[str]:
    if value in (None, ""):
        return None
    if not isinstance(value, str) or not records.NAME.fullmatch(value):
        reasons.append("%s must be a short lowercase name; got %r" % (label, value))
        return None
    return value


def _anchor(value: object) -> Optional[Dict[str, object]]:
    """Where on the page a comment points. Only the known keys are kept, each bounded."""
    if not isinstance(value, dict):
        return None
    anchor: Dict[str, object] = {}
    for key, limit in (("selector", 600), ("label", 200)):
        if isinstance(value.get(key), str) and value[key].strip():
            anchor[key] = value[key].strip()[:limit]
    for key, size in (("rect", 4), ("point", 2), ("viewport", 2)):
        numbers = value.get(key)
        if isinstance(numbers, list) and len(numbers) == size and all(isinstance(number, (int, float)) and not isinstance(number, bool) for number in numbers):
            anchor[key] = [round(float(number), 1) for number in numbers]
    return anchor or None


def add_comment(
    project: Path,
    text: Optional[str],
    *,
    page: Optional[str] = None,
    state: Optional[str] = None,
    variant: Optional[str] = None,
    data: Optional[str] = None,
    theme: Optional[str] = None,
    width: Optional[int] = None,
    anchor: object = None,
    source: str = "reviewer",
    severity: Optional[str] = None,
    rule: Optional[str] = None,
    via: str = "cli",
) -> Dict[str, object]:
    """Record a comment from the user, or a finding of the agent's own."""
    reasons: List[str] = []
    body = (text or "").strip()
    if not body:
        reasons.append("the comment has no text")
    elif len(body) > MAX_TEXT:
        reasons.append("the comment is longer than %d characters" % MAX_TEXT)
    if source not in {"reviewer", "agent", "probe"}:
        reasons.append("unknown source %r" % source)
    if severity is not None and severity not in SEVERITIES:
        reasons.append("severity must be one of %s" % ", ".join(SEVERITIES))
    target: Optional[str] = None
    if page:
        target = records.safe_relative(page)
        if target is None or not (project / target).is_file():
            reasons.append("%s is not a file of this project" % page)
    names = {
        "state": _name(state, "state", reasons),
        "variant": _name(variant, "variant", reasons),
        "data": _name(data, "data set", reasons),
        "theme": theme if theme in {"light", "dark"} else None,
    }
    if width is not None and (not isinstance(width, int) or isinstance(width, bool) or not 200 <= width <= 8000):
        reasons.append("width must be a viewport width in pixels")
    if reasons:
        raise Refusal(reasons)
    with ProjectLock(project):
        log = records.load_log(project)
        latest = records.last_round(log)
        item: Dict[str, object] = {
            "id": records.next_item_id(log),
            "source": source,
            "round": latest["n"] if latest else None,
            "at": records.now_iso(),
            "via": via,
            "page": target,
            "state": names["state"],
            "variant": names["variant"],
            "data": names["data"],
            "theme": names["theme"],
            "width": width,
            "anchor": _anchor(anchor),
            "text": body,
            "severity": severity,
            "status": "open",
            "reply": None,
        }
        if rule:
            item["rule"] = rule
        log["items"].append(item)  # type: ignore[union-attr]
        records.save_log(project, log)
    return item


def _items(log: Dict[str, object], ids: Sequence[str]) -> List[Dict[str, object]]:
    by_id = {str(item.get("id")): item for item in log.get("items", []) if isinstance(item, dict)}  # type: ignore[union-attr]
    missing = [identifier for identifier in ids if identifier not in by_id]
    if missing:
        raise Refusal(["no comment %s in review-log.json" % ", ".join(missing)], 2)
    return [by_id[identifier] for identifier in ids]


def answer(project: Path, ids: Sequence[str], note: Optional[str], decline: bool = False) -> List[Dict[str, object]]:
    """The agent's answer to comments: what changed, or (declined) why nothing did."""
    reply = (note or "").strip()
    if not ids:
        raise Refusal(["name the comment(s) to answer, for example c3"], 2)
    if not reply:
        raise Refusal(["--note is required: what you changed for this comment, or why you did not"])
    with ProjectLock(project):
        log = records.load_log(project)
        items = _items(log, ids)
        closed = [str(item["id"]) for item in items if item.get("status") == "closed"]
        if closed:
            raise Refusal(["%s is closed; the user reopens a comment in the review workbench" % ", ".join(closed)])
        for item in items:
            item.update({"status": "declined" if decline else "addressed", "reply": reply, "repliedAt": records.now_iso()})
        records.save_log(project, log)
    return items


def set_item(project: Path, identifier: str, action: str, text: Optional[str] = None) -> Dict[str, object]:
    """What the person who commented may do with a comment: close, reopen, reword or delete it."""
    with ProjectLock(project):
        log = records.load_log(project)
        item = _items(log, [identifier])[0]
        if action == "close":
            item.update({"status": "closed", "closedAt": records.now_iso()})
        elif action == "reopen":
            item["status"] = "open"
            item.pop("closedAt", None)
        elif action == "edit":
            body = (text or "").strip()
            if not body or len(body) > MAX_TEXT:
                raise Refusal(["the comment needs text of at most %d characters" % MAX_TEXT])
            if item.get("source") != "reviewer" or item.get("reply"):
                raise Refusal(["only a comment of your own that has no answer yet can be reworded"])
            item["text"] = body
        elif action == "delete":
            if item.get("source") != "reviewer" or item.get("reply"):
                raise Refusal(["only a comment of your own that has no answer yet can be deleted; close it instead"])
            log["items"] = [other for other in log["items"] if other is not item]  # type: ignore[union-attr]
        else:
            raise Refusal(["unknown action %r" % action], 2)
        records.save_log(project, log)
    return item


# --------------------------------------------------------------------------
# The user's decision
# --------------------------------------------------------------------------


def waiting_assets(review: Optional[Dict[str, object]]) -> List[str]:
    return [str(asset.get("path")) for asset in records.review_records(review) if asset.get("status") == "needs-review"]


def request_changes(project: Path, assets: Optional[Sequence[str]], words: Optional[str], via: str = "cli") -> Dict[str, object]:
    """Record that the user asked for changes to what was presented."""
    shown = shown_path(project)
    review = records.load_review(project)
    if review is None:
        raise Refusal(["no readable design-review.json in %s" % shown], 2)
    waiting = waiting_assets(review)
    chosen = [str(records.safe_relative(value) or value) for value in assets or []] or waiting
    reasons: List[str] = []
    if not chosen:
        reasons.append("no file is waiting for review")
    for path in chosen:
        if path not in waiting:
            record = records.asset_record(review, path)
            reasons.append("%s is %s, not waiting for review" % (path, record.get("status") if record else "not in design-review.json"))
    said = (words or "").strip()
    try:
        log = records.load_log(project)
    except RecordError as exc:
        raise Refusal([str(exc)], 2) from exc
    commented = [item for path in chosen for item in records.items_of(log, asset=path, statuses=records.ITEM_OPEN, sources=("reviewer",))]
    if not said and not commented:
        reasons.append("say what should change: the user's own words (--evidence), or at least one comment of theirs on the files")
    if len(said) > MAX_TEXT:
        reasons.append("the words are longer than %d characters" % MAX_TEXT)
    if reasons:
        raise Refusal(reasons)
    with ProjectLock(project):
        review = records.load_review(project) or review
        log = records.load_log(project)
        stamp = records.now_iso()
        for path in chosen:
            record = records.asset_record(review, path)
            assert record is not None
            record.update({"status": "changes-requested", "approvalEvidence": None})
            round_ = records.last_round(log, path)
            if round_ is not None:
                round_.setdefault("decisions", {})[path] = {"status": "changes-requested", "at": stamp, "via": via, "words": said or None}  # type: ignore[index,union-attr]
        item = None
        if said:
            latest = records.last_round(log)
            item = {
                "id": records.next_item_id(log), "source": "reviewer", "round": latest["n"] if latest else None, "at": stamp, "via": via,
                "page": chosen[0] if len(chosen) == 1 else None, "state": None, "variant": None, "data": None, "theme": None, "width": None,
                "anchor": None, "text": said, "severity": None, "status": "open", "reply": None,
            }
            log["items"].append(item)  # type: ignore[union-attr]
        latest = records.last_round(log)
        records.add_event(log, "changes-requested", via=via, round=latest["n"] if latest else None, text=", ".join(chosen))
        records.write_json(project / records.REVIEW_NAME, review)
        records.save_log(project, log)
    open_items = records.items_of(log, statuses=records.ITEM_OPEN, sources=("reviewer",))
    return {"assets": chosen, "item": item, "open": [str(entry["id"]) for entry in open_items]}


def approve(project: Path, asset: Optional[str], evidence: Optional[str], via: str = "cli") -> Dict[str, object]:
    """Record the user's approval of one deliverable, tied to the content of the files it covers."""
    from content_audit import validate_inventory

    shown = shown_path(project)
    review = records.load_review(project)
    if review is None:
        raise Refusal(["no readable design-review.json in %s" % shown], 2)
    waiting = waiting_assets(review)
    asset_path = asset
    if asset_path is None:
        if len(waiting) != 1:
            raise Refusal(["pass --asset; %s" % ("files waiting for review: %s" % ", ".join(waiting) if waiting else "no file is waiting for review")], 2)
        asset_path = waiting[0]
    try:
        asset_path = str(validate_workflow.safe_relative(asset_path, "--asset"))
    except ValueError as exc:
        raise Refusal([str(exc)], 2) from exc
    matches = [record for record in records.review_records(review) if record.get("path") == asset_path]
    if len(matches) != 1:
        raise Refusal(["design-review.json must list %s exactly once; found %d" % (asset_path, len(matches))])
    record = matches[0]
    status = record.get("status")
    contract = contract_of(project)
    words = (evidence or "").strip()
    try:
        log = records.load_log(project)
    except RecordError as exc:
        raise Refusal([str(exc)], 2) from exc

    refusals: List[str] = []
    if status == "approved":
        words = words or str(record.get("approvalEvidence") or "").strip()
        if record.get("fingerprint") is not None and validate_workflow.verify_fingerprint(project, asset_path, record["fingerprint"], contract):
            refusals.append("%s changed after it was approved. Present the change with `pfui.py submit`, and approve what the user then accepts." % asset_path)
    elif status != "needs-review":
        refusals.append("%s is %s. Present it and set needs-review first (`pfui.py submit`): approval is the user's answer to a review, not a step you take." % (asset_path, status))
    else:
        round_number, presented = presented_state(project, asset_path, log, contract)
        if presented == "changed":
            refusals.append("%s changed after it was presented in round %s. Present the current files with `pfui.py submit`, so the approval covers what the user saw." % (asset_path, round_number))
        unanswered = records.items_of(log, asset=asset_path, statuses=records.ITEM_OPEN, sources=("reviewer",))
        if unanswered:
            refusals.append(
                "%d comment(s) on it are still open (%s). The user closes the ones they drop, in the review workbench; the rest need an answer and another round."
                % (len(unanswered), ", ".join(str(item["id"]) for item in unanswered))
            )
        config = records.load_config(project)
        language = records.asset_record(review, SPEC_PAGE)
        if asset_path != SPEC_PAGE and config is not None and isinstance(config.get("stops"), dict) and language is not None and language.get("status") != "approved":
            refusals.append("the language (%s) is %s; the language is approved first, then the screens built from it" % (SPEC_PAGE, language.get("status")))
    if not words:
        refusals.append("--evidence is required: the user's own words approving this exact deliverable. Praise or a change request is not approval.")

    fingerprint: Dict[str, object] = {}
    surface = validate_workflow.surface_for_asset(contract, asset_path)
    updated_contract = None
    if not refusals:
        try:
            fingerprint = validate_workflow.build_fingerprint(project, asset_path, contract)
        except ValueError as exc:
            refusals.append(str(exc))
    if not refusals and surface is not None:
        if status == "needs-review" or surface.get("status") not in {"approved", "implemented"}:
            updated_contract = json.loads(json.dumps(contract))
            validate_workflow.surface_for_asset(updated_contract, asset_path)["status"] = "approved"  # type: ignore[index]
        candidate = updated_contract or contract
        refusals.extend(validate_workflow.validate_contract(candidate, project, "approved", target_asset=asset_path))
        content = candidate.get("content") if isinstance(candidate, dict) else None
        inventory = records.load_json(project / str(content.get("inventory"))) if isinstance(content, dict) and isinstance(content.get("inventory"), str) else None
        if inventory is not None:
            inventory_errors, _ = validate_inventory(inventory, allow_static=False, fail_on_soft_flags=False)
            refusals.extend("content inventory: %s" % message for message in inventory_errors)
        sources_name = candidate.get("designSources") if isinstance(candidate, dict) else None
        if isinstance(sources_name, str):
            sources = records.load_json(project / sources_name)
            refusals.extend("design sources: %s" % message for message in (validate_workflow.validate_sources(sources, project) if sources is not None else ["%s is missing or invalid" % sources_name]))
    if refusals:
        raise Refusal(refusals)

    with ProjectLock(project):
        stamp = records.now_iso()
        fresh = records.load_review(project) or review
        target = records.asset_record(fresh, asset_path)
        assert target is not None
        log = records.load_log(project)
        round_ = records.last_round(log, asset_path)
        target.update({"status": "approved", "approvalEvidence": words, "fingerprint": fingerprint})
        if status != "approved":
            target.update({"approvedAt": stamp, "approvedVia": via})
            if round_ is not None:
                target["round"] = round_["n"]
                round_.setdefault("decisions", {})[asset_path] = {"status": "approved", "at": stamp, "via": via, "words": words}  # type: ignore[index,union-attr]
            records.add_event(log, "approved", via=via, round=round_["n"] if round_ else None, asset=asset_path, text=words)
        closed: List[str] = []
        for item in records.items_of(log, asset=asset_path, statuses=records.ITEM_ANSWERED, sources=("reviewer",)):
            if item.get("page") == asset_path or len(waiting) <= 1:
                item.update({"status": "closed", "closedAt": stamp})
                closed.append(str(item["id"]))
        records.write_json(project / records.REVIEW_NAME, fresh)
        if updated_contract is not None:
            records.write_json(project / records.CONTRACT_NAME, updated_contract)
        if status != "approved" or closed or (project / records.LOG_NAME).is_file():
            records.save_log(project, log)
    return {"asset": asset_path, "files": len(fingerprint["files"]), "surface": surface is not None, "closed": closed, "evidence": words}  # type: ignore[arg-type]


# --------------------------------------------------------------------------
# Rigor, screens and records from before 6.0
# --------------------------------------------------------------------------


def new_surface(project: Path, identifier: str, page: str, profile: str) -> Dict[str, object]:
    """A contract surface for one screen: the page, what it loads, the spec page and its states."""
    files = {page} | set(records.loaded_files(project, page))
    if (project / SPEC_PAGE).is_file():
        files.add(SPEC_PAGE)
    states = records.scan_page(records.read_page(project / page))["states"]
    return {
        "id": identifier,
        "contentProfile": profile,
        "prototype": {"entry": page, "assetPath": page, "files": sorted(files), "states": states or ["default"], "stableIds": [identifier]},
        "production": {"routeOrWindow": None, "files": [], "interfaces": [], "tests": []},
        "status": "prototype",
    }


def new_contract(project: Path, config: Dict[str, object], profile: Optional[str] = None, slug: Optional[str] = None) -> Dict[str, object]:
    kind = config.get("kind")
    chosen = profile or ("operational-strict" if kind == "app" else "marketing-approved")
    name = records.display_name(project, config)
    slug = slug or re.sub(r"[^a-z0-9]+", "-", project.resolve().name.lower()).strip("-") or "design"
    surfaces = [
        new_surface(project, str(screen["id"]), str(screen["page"]), chosen)
        for screen in records.screens_of(project, config)
        if screen["exists"] and not screen["retired"]
    ]
    return {
        "schemaVersion": 2,
        "project": {"name": name, "slug": slug, "surfaceType": "operational" if kind == "app" else "marketing"},
        "content": {"defaultProfile": chosen, "inventory": "content-inventory.json", "approvedCopySources": []},
        "designSources": None,
        "surfaces": surfaces,
    }


def reviewed_pages(project: Path, config: Dict[str, object]) -> List[str]:
    """The files a person approves: each screen's page, then the spec page."""
    pages = [str(screen["page"]) for screen in records.screens_of(project, config) if screen["exists"] and not screen["retired"]]
    if (project / SPEC_PAGE).is_file() and SPEC_PAGE not in pages:
        pages.append(SPEC_PAGE)
    return pages


def set_rigor(project: Path, level: str, profile: Optional[str] = None) -> Dict[str, object]:
    """Raise how carefully a project is run, writing the records the new level needs."""
    shown = shown_path(project)
    config = records.load_config(project)
    if config is None:
        raise Refusal(["no readable pfui.json in %s" % shown], 2)
    if config.get("schemaVersion") != records.CONFIG_VERSION:
        raise Refusal(["%s/pfui.json is from before 6.0; run `pfui.py migrate %s` first" % (shown, shown)])
    if level not in records.RIGORS:
        raise Refusal(["rigor is one of %s" % ", ".join(records.RIGORS)], 2)
    current = records.rigor_of(project, config)
    order = records.RIGORS.index
    if order(level) < order(current):
        raise Refusal(["%s is %s. Rigor only goes up here: lowering it would drop records people relied on. To really run it with less, remove those records by hand and edit pfui.json." % (shown, current)])
    if level == "strict" and config.get("kind") == "system":
        raise Refusal(["a design system has no product surface to contract; strict applies to app and site projects"])
    written: List[str] = []
    with ProjectLock(project):
        if order(level) >= order("standard") and not (project / records.REVIEW_NAME).is_file():
            pages = reviewed_pages(project, config) or [records.GALLERY_PAGE]
            records.write_json(project / records.REVIEW_NAME, {"schemaVersion": 1, "assets": [{"path": page, "status": "draft", "approvalEvidence": None} for page in pages]})
            written.append(records.REVIEW_NAME)
        if level == "strict" and not (project / records.CONTRACT_NAME).is_file():
            records.write_json(project / records.CONTRACT_NAME, new_contract(project, config, profile))
            written.append(records.CONTRACT_NAME)
        if level != current:
            config["rigor"] = level
            records.write_json(project / records.CONFIG_NAME, config)
            log = records.load_log(project)
            records.add_event(log, "rigor", via="cli", text="%s -> %s" % (current, level))
            records.save_log(project, log)
    return {"from": current, "to": level, "written": written}


def add_screen(project: Path, identifier: str, title: Optional[str], page: Optional[str] = None, source: Optional[str] = None) -> Dict[str, object]:
    """Add a screen: its page (a copy of an existing one to rebuild, unless the page already exists) and its records."""
    shown = shown_path(project)
    config = records.load_config(project)
    if config is None:
        raise Refusal(["no readable pfui.json in %s" % shown], 2)
    if config.get("schemaVersion") != records.CONFIG_VERSION:
        raise Refusal(["%s/pfui.json is from before 6.0; run `pfui.py migrate %s` first" % (shown, shown)])
    reasons: List[str] = []
    if config.get("kind") not in {"app", "site"}:
        reasons.append("screens belong to app and site projects")
    if not records.SLUG.fullmatch(identifier or ""):
        reasons.append("the screen id must be lowercase letters, digits and hyphens, such as order-detail")
    screens = records.screens_of(project, config)
    if any(screen["id"] == identifier for screen in screens if screen["declared"]):
        reasons.append("pfui.json already lists a screen %s" % identifier)
    target = records.safe_relative(page or "%s.html" % identifier)
    if target is None or not target.lower().endswith((".html", ".htm")):
        reasons.append("the page must be an HTML file inside the project")
    elif any(screen["page"] == target for screen in screens if screen["declared"]):
        reasons.append("%s is already the page of another screen" % target)
    origin: Optional[str] = None
    if target is not None and not (project / target).exists():
        origin = records.safe_relative(source) if source else next((str(screen["page"]) for screen in screens if screen["exists"]), None)
        if origin is None or not (project / origin).is_file():
            reasons.append("there is no page to copy from; write %s yourself or pass --from <page>" % target)
        elif Path(target).parent != Path(origin).parent:
            reasons.append("the new page must sit in the same folder as %s, so the copy still finds its styles" % origin)
    if reasons:
        raise Refusal(reasons)
    assert target is not None
    created = False
    with ProjectLock(project):
        if origin is not None:
            text = records.read_page(project / origin)
            old_ids = records.scan_page(text)["screenIds"]
            if old_ids:
                text = re.sub(r'(data-screen-id\s*=\s*["\'])%s(["\'])' % re.escape(old_ids[0]), lambda match: match.group(1) + identifier + match.group(2), text)
            records.write_text(project / target, text)
            created = True
        config = records.load_config(project) or config
        entries = config.get("screens") if isinstance(config.get("screens"), list) else []
        entry: Dict[str, object] = {"id": identifier, "page": target}
        if title and title.strip():
            entry["title"] = title.strip()
        entries.append(entry)  # type: ignore[union-attr]
        config["screens"] = entries
        records.write_json(project / records.CONFIG_NAME, config)
        review = records.load_review(project)
        if review is not None and records.asset_record(review, target) is None:
            review["assets"].append({"path": target, "status": "draft", "approvalEvidence": None})  # type: ignore[union-attr]
            records.write_json(project / records.REVIEW_NAME, review)
        contract = contract_of(project)
        if isinstance(contract, dict) and isinstance(contract.get("surfaces"), list) and validate_workflow.surface_for_asset(contract, target) is None:
            content = contract.get("content")
            profile = content.get("defaultProfile") if isinstance(content, dict) else None
            taken = {surface.get("id") for surface in contract["surfaces"] if isinstance(surface, dict)}
            surface_id = identifier if identifier not in taken else "%s-screen" % identifier
            contract["surfaces"].append(new_surface(project, surface_id, target, str(profile or "operational-strict")))
            records.write_json(project / records.CONTRACT_NAME, contract)
        if (project / records.LOG_NAME).is_file() or review is not None:
            log = records.load_log(project)
            records.add_event(log, "screen", via="cli", asset=target, text="added %s" % identifier)
            records.save_log(project, log)
    return {"id": identifier, "page": target, "created": created, "copiedFrom": origin}


def migrate_project(project: Path, dry_run: bool = False) -> List[str]:
    """Bring one project's records to the current ones. Returns what changed (or would), in plain lines."""
    done: List[str] = []
    config = records.load_config(project)
    if config is None:
        return ["no readable pfui.json; `pfui.py init <kind> --dest %s --force` adds the missing records without touching existing files" % shown_path(project)]
    version = config.get("schemaVersion")
    if version not in (1, records.CONFIG_VERSION):
        return ["pfui.json has schemaVersion %r, which this version does not know; update the skill" % version]
    updated = dict(config)
    if version == 1:
        updated["schemaVersion"] = records.CONFIG_VERSION
        ordered: Dict[str, object] = {"schemaVersion": records.CONFIG_VERSION, "name": records.display_name(project, config)}
        ordered.update({key: value for key, value in updated.items() if key != "schemaVersion"})
        ordered.setdefault("rigor", records.rigor_of(project, config))
        if config.get("kind") in {"app", "site"} and "screens" not in ordered:
            ordered["screens"] = [
                {"id": screen["id"], "title": screen["title"], "page": screen["page"]}
                for screen in records.screens_of(project, config)
                if screen["exists"]
            ]
            ordered.setdefault("flows", [])
        updated = ordered
        done.append("pfui.json: schemaVersion 1 -> 2 (name, rigor %s%s)" % (updated["rigor"], ", %d screen(s)" % len(updated.get("screens", [])) if "screens" in updated else ""))  # type: ignore[arg-type]
    stops = updated.get("stops")
    brief_words = stops.get("brief") if isinstance(stops, dict) and isinstance(stops.get("brief"), str) and stops["brief"].strip() else None
    write_brief: Optional[str] = None
    if isinstance(stops, dict) and not (project / records.BRIEF_NAME).is_file():
        if brief_words:
            write_brief = (
                "# Brief\n\n## Confirmed by the user\n\n> %s\n\n"
                "The brief was agreed in conversation before briefs were kept as files. Write it out here when the work continues.\n"
                % str(brief_words).strip().replace("\n", "\n> ")
            )
            done.append("brief.md: written from the confirmation recorded in pfui.json")
        else:
            template = Path(__file__).resolve().parent.parent / "assets" / "brief.template.md"
            write_brief = template.read_text(encoding="utf-8").replace("{{NAME}}", str(updated.get("name") or project.name))
            done.append("brief.md: added, still to be written")
    review = records.load_review(project)
    make_log = review is not None and not (project / records.LOG_NAME).is_file()
    log = records.empty_log()
    if make_log:
        contract = contract_of(project)
        waiting = waiting_assets(review)
        if waiting:
            fingerprints: Dict[str, object] = {}
            for path in waiting:
                try:
                    fingerprints[path] = validate_workflow.build_fingerprint(project, path, contract)
                except ValueError:
                    continue
            log["rounds"].append({  # type: ignore[union-attr]
                "n": 1, "assets": waiting, "submittedAt": records.now_iso(),
                "note": "Presented before review rounds were recorded.", "questions": [],
                "fingerprints": fingerprints, "changes": None, "shots": None, "decisions": {},
            })
        records.add_event(log, "migrated", via="cli", text="records brought to 6.0")
        done.append("review-log.json: added%s" % (" with round 1 for %s" % ", ".join(waiting) if waiting else ""))
    if not done:
        return []
    if dry_run:
        return done
    with ProjectLock(project):
        if updated != config:
            records.write_json(project / records.CONFIG_NAME, updated)
        if write_brief is not None:
            records.write_text(project / records.BRIEF_NAME, write_brief)
        if make_log:
            if log["rounds"]:
                for asset in records.review_records(review):
                    if asset.get("status") == "needs-review":
                        asset["round"] = 1
                records.write_json(project / records.REVIEW_NAME, review)
            records.save_log(project, log)
    return done
