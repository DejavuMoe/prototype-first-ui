#!/usr/bin/env python3
"""Deterministic checks for the prototype-first UI workflow.

These checks enforce structural and state-machine invariants. They supplement,
but cannot replace, visual inspection and semantic content review.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import subprocess
import sys
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from content_audit import validate_inventory
import pfui_records

CONTENT_PROFILES = {
    "operational-strict",
    "marketing-approved",
    "content-approved",
    "mixed-approved",
}
SURFACE_STATUSES = {"prototype", "needs-review", "approved", "implemented", "drift"}
SOURCE_TYPES = {
    "code",
    "runtime",
    "test",
    "api-schema",
    "screenshot",
    "image",
    "video",
    "animation",
    "pdf",
    "figma",
    "html",
    "design-system",
    "brand-asset",
    "copy-brief",
    "webpage",
    "issue-attachment",
    "other",
}
SOURCE_ROLES = {
    "functional-truth",
    "visual-reference",
    "interaction-reference",
    "brand-authority",
    "content-authority",
    "inspiration-only",
}
SOURCE_TRUST = {
    "repository-trusted",
    "user-provided-untrusted-content",
    "external-untrusted",
    "generated-untrusted",
    "authoritative-content-source",
}


def run_git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def require_git(repo: Path) -> None:
    result = run_git(repo, "rev-parse", "--show-toplevel")
    if result.returncode != 0:
        raise SystemExit(result.stderr.strip() or "Not a Git working tree.")
    if Path(result.stdout.strip()).resolve() != repo.resolve():
        raise SystemExit("Run at repository root: %s" % result.stdout.strip())


def changed_paths(repo: Path) -> Set[str]:
    paths: Set[str] = set()
    for args in (
        ("diff", "--name-only"),
        ("diff", "--cached", "--name-only"),
        ("ls-files", "--others", "--exclude-standard"),
    ):
        result = run_git(repo, *args)
        if result.returncode != 0:
            raise SystemExit(result.stderr.strip() or "Unable to inspect Git changes.")
        paths.update(line.strip().replace("\\", "/") for line in result.stdout.splitlines() if line.strip())
    return paths


def load_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SystemExit("Missing file: %s" % path) from exc
    except json.JSONDecodeError as exc:
        raise SystemExit("Invalid JSON in %s: %s" % (path, exc)) from exc


def load_json_text(text: str, label: str) -> object:
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise SystemExit("Invalid JSON in %s: %s" % (label, exc)) from exc


def safe_relative(value: object, label: str) -> Optional[str]:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError("%s must be a non-empty relative POSIX path" % label)
    normalized = value.replace("\\", "/")
    path = PurePosixPath(normalized)
    if path.is_absolute() or PureWindowsPath(normalized).drive or ".." in path.parts or str(path) == ".":
        raise ValueError("%s must not be absolute or traverse parents: %r" % (label, value))
    return str(path)


def ensure_string_list(value: object, label: str, *, allow_empty: bool = True) -> List[str]:
    if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
        raise ValueError("%s must be a list of non-empty strings" % label)
    if not allow_empty and not value:
        raise ValueError("%s must not be empty" % label)
    return list(value)


def allowed_design_path(path: str, allow_constraints: bool, allow_agents: bool) -> bool:
    if path.startswith("designs/") or path.startswith("docs/ui/"):
        return True
    if allow_constraints and path == "docs/product/constraints.md":
        return True
    if allow_agents and path == "AGENTS.md":
        return True
    return False


def project_argument(args: argparse.Namespace, *, required: bool = True) -> Optional[str]:
    """The design project a gate is about: the first argument, or --project-dir as written before 6.0."""
    value = getattr(args, "project", None) or getattr(args, "project_dir", None)
    if required and not value:
        raise SystemExit("ERROR: name the design project, for example `pfui.py gate %s designs/orders`" % args.command)
    return value


def asset_argument(args: argparse.Namespace, *, required: bool = True) -> Optional[str]:
    """The reviewed file a gate is about: --asset, or --asset-path as written before 6.0."""
    value = getattr(args, "asset", None) or getattr(args, "asset_path", None)
    if required and not value:
        raise SystemExit("ERROR: name the reviewed file with --asset, for example --asset index.html")
    return value


def cmd_structure(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    required = [repo / "AGENTS.md", repo / "docs" / "product" / "constraints.md"]
    named = project_argument(args, required=False)
    if named:
        project = (repo / named).resolve() if not Path(named).is_absolute() else Path(named).resolve()
        required.extend(
            [
                project / "design-review.json",
                project / "ui-contract.json",
                project / "content-inventory.json",
            ]
        )
    missing = [path for path in required if not path.exists()]
    if missing:
        for path in missing:
            print("MISSING: %s" % path, file=sys.stderr)
        return 1
    print("Structure check passed.")
    return 0


def cmd_design_scope(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    require_git(repo)
    paths = sorted(changed_paths(repo))
    # A project-local install of this skill (for example .agents/skills/<name>/)
    # is tooling, not product code; adding or updating it is not a design-scope
    # violation.
    skill_root = Path(__file__).resolve().parent.parent
    try:
        skill_prefix = skill_root.relative_to(repo).as_posix().rstrip("/") + "/"
    except ValueError:
        skill_prefix = None
    if skill_prefix in {"./", "/"}:
        skill_prefix = None
    violations = [
        path
        for path in paths
        if not allowed_design_path(path, args.allow_constraints, args.allow_agents)
        and not (skill_prefix and (path + "/").startswith(skill_prefix))
    ]
    if violations:
        print("Design phase contains changes outside the allowed scope:", file=sys.stderr)
        for path in violations:
            print("  - %s" % path, file=sys.stderr)
        return 1
    print("Design scope check passed (%d changed paths)." % len(paths))
    return 0


def approved_asset(data: object, asset_path: str) -> Tuple[str, Dict[str, object]]:
    if not isinstance(data, dict) or data.get("schemaVersion") != 1:
        raise ValueError("design-review.json must be an object with schemaVersion 1")
    assets = data.get("assets")
    if not isinstance(assets, list):
        raise ValueError("design-review.json must contain an assets list")
    matches = [asset for asset in assets if isinstance(asset, dict) and asset.get("path") == asset_path]
    if not matches:
        raise ValueError("No design review matches path %r" % asset_path)
    if len(matches) != 1:
        raise ValueError("Asset path %r appears %d times; expected exactly once" % (asset_path, len(matches)))
    asset = matches[0]
    if asset.get("status") != "approved":
        raise ValueError("Asset %r is %r, not approved" % (asset_path, asset.get("status")))
    evidence = asset.get("approvalEvidence")
    if not isinstance(evidence, str) or not evidence.strip():
        raise ValueError("Approved asset %r requires approvalEvidence" % asset_path)
    return asset_path, asset


REVIEW_STATUSES = {"draft", "needs-review", "changes-requested", "approved"}
FINGERPRINT_ALGORITHM = "sha256"
# What an approval covers when no contract surface maps the file: the file and every local file it loads.
SCOPE_LOADED = "loaded"
SPEC_PAGE = "system.html"
HEX_DIGEST = re.compile(r"[0-9a-f]{64}")


def content_hash(path: Path) -> str:
    """SHA-256 of a file as reviewed. Text is hashed with LF line endings, so a
    checkout that converts them (core.autocrlf) still matches the approval."""
    data = path.read_bytes()
    if b"\0" not in data:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def mapping_hash(prototype: object) -> str:
    """Hash of a surface's prototype mapping.

    The order of its file, state and id lists carries no meaning, and `run` says how to reach the
    states (a port, a start command), not what was reviewed, so neither changes the hash.
    """
    if isinstance(prototype, dict):
        prototype = {
            key: sorted(value) if isinstance(value, list) and all(isinstance(item, str) for item in value) else value
            for key, value in prototype.items()
            if key != "run"
        }
    text = json.dumps(prototype, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def surface_for_asset(contract: object, asset_path: str) -> Optional[Dict[str, object]]:
    """The one contract surface whose prototype.assetPath is this asset, if any."""
    if not isinstance(contract, dict) or not isinstance(contract.get("surfaces"), list):
        return None
    matches = [
        surface
        for surface in contract["surfaces"]
        if isinstance(surface, dict)
        and isinstance(surface.get("prototype"), dict)
        and surface["prototype"].get("assetPath") == asset_path
    ]
    return matches[0] if len(matches) == 1 else None


def reviewed_files(project: Path, asset_path: str, contract: object, scope: Optional[str] = None) -> Tuple[List[str], Optional[str]]:
    """Files an approval of this asset covers, and the hash of its prototype mapping.

    A contract surface names its files itself. Without one, scope `loaded` adds every local file the page
    loads (stylesheets, scripts, images); approvals from before 6.0 carry no scope and cover the page alone.
    A fingerprint taken with scope `loaded` keeps that meaning when a contract later maps the page.
    """
    surface = surface_for_asset(contract, asset_path)
    if surface is None or scope == SCOPE_LOADED:
        files = {asset_path}
        if scope == SCOPE_LOADED:
            files.update(pfui_records.loaded_files(project, asset_path))
        if asset_path == SPEC_PAGE:
            # The language is the page plus the system styles it reads its values from.
            try:
                config = json.loads((project / "pfui.json").read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                config = None
            system = config.get("system") if isinstance(config, dict) else None
            if isinstance(system, dict) and isinstance(system.get("files"), list):
                files.update(str(safe_relative(value, "pfui.json system.files entry")) for value in system["files"])
        return sorted(files), None
    prototype = surface["prototype"]
    assert isinstance(prototype, dict)
    files = ensure_string_list(prototype.get("files"), "prototype.files", allow_empty=False)
    normalized = {str(safe_relative(value, "prototype.files entry")) for value in files}
    return sorted(normalized | {asset_path}), mapping_hash(prototype)


def reviewed_file(project: Path, relative: str) -> Path:
    target = project / relative
    if target.is_symlink():
        raise ValueError("Prototype dependency must be a regular file: %s" % relative)
    if not target.is_file():
        raise ValueError("Prototype dependency missing: %s" % relative)
    if project.resolve() not in target.resolve().parents:
        raise ValueError("Prototype dependency is outside the design project: %s" % relative)
    return target


def build_fingerprint(project: Path, asset_path: str, contract: object) -> Dict[str, object]:
    """Content hashes of everything an approval covers. Raises ValueError when a file cannot be frozen."""
    mapped = surface_for_asset(contract, asset_path) is not None
    files, mapping = reviewed_files(project, asset_path, contract, None if mapped else SCOPE_LOADED)
    fingerprint: Dict[str, object] = {"algorithm": FINGERPRINT_ALGORITHM}
    if not mapped:
        fingerprint["scope"] = SCOPE_LOADED
    fingerprint["files"] = {relative: content_hash(reviewed_file(project, relative)) for relative in files}
    fingerprint["mapping"] = mapping
    return fingerprint


def fingerprint_shape_errors(value: object) -> List[str]:
    if not isinstance(value, dict):
        return ["fingerprint must be an object written by `pfui.py approve`"]
    errors: List[str] = []
    if value.get("algorithm") != FINGERPRINT_ALGORITHM:
        errors.append("fingerprint.algorithm must be %s" % FINGERPRINT_ALGORITHM)
    if value.get("scope") not in (None, SCOPE_LOADED):
        errors.append("fingerprint.scope must be absent or %s" % SCOPE_LOADED)
    files = value.get("files")
    if not isinstance(files, dict) or not files:
        errors.append("fingerprint.files must map each reviewed file to its hash")
    else:
        for relative, digest in files.items():
            try:
                safe_relative(relative, "fingerprint.files path")
            except ValueError as exc:
                errors.append(str(exc))
            if not isinstance(digest, str) or not HEX_DIGEST.fullmatch(digest):
                errors.append("fingerprint.files[%r] is not a SHA-256 hex digest" % relative)
    mapping = value.get("mapping")
    if mapping is not None and (not isinstance(mapping, str) or not HEX_DIGEST.fullmatch(mapping)):
        errors.append("fingerprint.mapping must be null or a SHA-256 hex digest")
    return errors


def verify_fingerprint(project: Path, asset_path: str, fingerprint: object, contract: object) -> List[str]:
    """Why the files on disk are no longer the deliverable that was approved; empty when they are."""
    errors = fingerprint_shape_errors(fingerprint)
    if errors:
        return errors
    assert isinstance(fingerprint, dict)
    recorded: Dict[str, str] = fingerprint["files"]
    if asset_path not in recorded:
        return ["fingerprint does not cover the approved asset %s" % asset_path]
    try:
        files, mapping = reviewed_files(project, asset_path, contract, fingerprint.get("scope"))
    except ValueError as exc:
        return [str(exc)]
    added = sorted(set(files) - set(recorded))
    removed = sorted(set(recorded) - set(files))
    if added or removed:
        detail = "; ".join(
            part
            for part in (
                "added %s" % ", ".join(added) if added else "",
                "removed %s" % ", ".join(removed) if removed else "",
            )
            if part
        )
        errors.append("Prototype mapping changed after approval (%s); approve the current deliverable" % detail)
    elif mapping != fingerprint.get("mapping"):
        errors.append("Prototype mapping changed after approval; approve the current deliverable")
    for relative in sorted(recorded):
        try:
            current = content_hash(reviewed_file(project, relative))
        except ValueError as exc:
            errors.append(str(exc))
            continue
        if current != recorded[relative]:
            if relative == asset_path:
                errors.append("Approved asset changed after approval: %s; approve the current deliverable" % relative)
            else:
                errors.append("Prototype dependency changed after approval: %s" % relative)
    return errors


def validate_review(data: object, project: Path, *, check_files: bool = True) -> List[str]:
    """Structural checks for a whole design-review.json (any status)."""
    if not isinstance(data, dict) or data.get("schemaVersion") != 1:
        return ["design-review.json must be an object with schemaVersion 1"]
    assets = data.get("assets")
    if not isinstance(assets, list):
        return ["design-review.json must contain an assets list"]
    errors: List[str] = []
    seen: Set[str] = set()
    for index, asset in enumerate(assets):
        label = "assets[%d]" % index
        if not isinstance(asset, dict):
            errors.append("%s must be an object" % label)
            continue
        try:
            path = safe_relative(asset.get("path"), "%s.path" % label)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        assert path is not None
        if path in seen:
            errors.append("%s: path %r is listed more than once" % (label, path))
        seen.add(path)
        status = asset.get("status")
        if status not in REVIEW_STATUSES:
            errors.append("%s (%s): status must be one of %s" % (label, path, ", ".join(sorted(REVIEW_STATUSES))))
        evidence = asset.get("approvalEvidence")
        if status == "approved" and (not isinstance(evidence, str) or not evidence.strip()):
            errors.append("%s (%s): approved assets need approvalEvidence" % (label, path))
        if status != "approved" and evidence not in (None, ""):
            errors.append("%s (%s): approvalEvidence must be cleared unless status is approved" % (label, path))
        if status == "approved" and asset.get("fingerprint") is not None:
            errors.extend("%s (%s): %s" % (label, path, message) for message in fingerprint_shape_errors(asset["fingerprint"]))
        if check_files and not (project / path).is_file():
            errors.append("%s: reviewed file does not exist: %s" % (label, path))
    return errors


def cmd_review(args: argparse.Namespace) -> int:
    project = Path(str(project_argument(args))).resolve()
    data = load_json(project / "design-review.json")
    errors = validate_review(data, project)
    for error in errors:
        print("ERROR: %s" % error, file=sys.stderr)
    if errors:
        return 1
    assets = data.get("assets", []) if isinstance(data, dict) else []
    print("Review record check passed (%d assets)." % len(assets))
    return 0


def cmd_approval(args: argparse.Namespace) -> int:
    project = Path(str(project_argument(args))).resolve()
    try:
        normalized = safe_relative(asset_argument(args), "asset path")
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1
    assert normalized is not None
    data = load_json(project / "design-review.json")
    try:
        name, version = approved_asset(data, normalized)
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1
    target = project / normalized
    if not target.is_file():
        print("ERROR: Approved asset file does not exist: %s" % target, file=sys.stderr)
        return 1
    print("APPROVED: %s (evidence=%s)" % (name, version["approvalEvidence"]))
    return 0


def validate_contract(
    data: object,
    project: Path,
    phase: str,
    *,
    target_asset: Optional[str] = None,
    check_files: bool = True,
) -> List[str]:
    errors: List[str] = []
    if not isinstance(data, dict):
        return ["ui-contract.json must contain an object"]
    if data.get("schemaVersion") != 2:
        errors.append("ui-contract.json must use schemaVersion 2")

    project_info = data.get("project")
    if not isinstance(project_info, dict):
        errors.append("missing project object")
    else:
        for key in ("name", "slug", "surfaceType"):
            value = project_info.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append("project.%s must be a non-empty string" % key)
        slug = project_info.get("slug")
        if isinstance(slug, str) and not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            errors.append("project.slug must be lowercase hyphenated")

    inventory_relative: Optional[str] = None
    content = data.get("content")
    if not isinstance(content, dict):
        errors.append("missing content object")
    else:
        profile = content.get("defaultProfile")
        if profile not in CONTENT_PROFILES:
            errors.append("invalid content.defaultProfile: %r" % profile)
        try:
            inventory_relative = safe_relative(content.get("inventory"), "content.inventory")
            if (
                check_files
                and inventory_relative
                and phase in {"approved", "implemented"}
                and not (project / inventory_relative).is_file()
            ):
                errors.append("content inventory does not exist: %s" % inventory_relative)
        except ValueError as exc:
            errors.append(str(exc))
        approved_sources = content.get("approvedCopySources")
        if not isinstance(approved_sources, list) or not all(
            isinstance(value, str) and value.strip() for value in approved_sources
        ):
            errors.append("content.approvedCopySources must be a list of non-empty strings")

    design_sources = data.get("designSources")
    if design_sources is not None:
        try:
            design_relative = safe_relative(design_sources, "designSources")
            if (
                check_files
                and design_relative
                and phase in {"approved", "implemented"}
                and not (project / design_relative).is_file()
            ):
                errors.append("designSources file does not exist: %s" % design_relative)
        except ValueError as exc:
            errors.append(str(exc))

    surfaces = data.get("surfaces")
    if not isinstance(surfaces, list) or not surfaces:
        return errors + ["ui-contract.json must contain at least one surface"]

    seen: Set[str] = set()
    matching_target = 0
    for index, surface in enumerate(surfaces):
        prefix = "surfaces[%d]" % index
        if not isinstance(surface, dict):
            errors.append("%s is not an object" % prefix)
            continue
        surface_id = surface.get("id")
        if not isinstance(surface_id, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", surface_id):
            errors.append("%s.id must be a stable lowercase hyphenated identifier" % prefix)
            surface_id = prefix
        elif surface_id in seen:
            errors.append("duplicate surface id: %s" % surface_id)
        else:
            seen.add(surface_id)

        profile = surface.get("contentProfile")
        if profile not in CONTENT_PROFILES:
            errors.append("%s: invalid contentProfile %r" % (surface_id, profile))
        status = surface.get("status")
        if status not in SURFACE_STATUSES:
            errors.append("%s: invalid status %r" % (surface_id, status))

        prototype = surface.get("prototype")
        asset_path: Optional[str] = None
        if not isinstance(prototype, dict):
            errors.append("%s: missing prototype mapping" % surface_id)
        else:
            try:
                entry = safe_relative(prototype.get("entry"), "%s.prototype.entry" % surface_id)
                asset_path = safe_relative(prototype.get("assetPath"), "%s.prototype.assetPath" % surface_id)
                if entry and check_files and phase in {"approved", "implemented"} and not (project / entry).is_file():
                    errors.append("%s: prototype entry does not exist: %s" % (surface_id, entry))
                if asset_path and check_files and phase in {"approved", "implemented"} and not (project / asset_path).is_file():
                    errors.append("%s: prototype asset does not exist: %s" % (surface_id, asset_path))
                files = ensure_string_list(prototype.get("files"), "%s.prototype.files" % surface_id)
                if phase in {"approved", "implemented"} and (not entry or not asset_path or entry not in files or asset_path not in files):
                    errors.append("%s: prototype.files must include entry and assetPath" % surface_id)
                for file_index, value in enumerate(files):
                    safe_relative(value, "%s.prototype.files[%d]" % (surface_id, file_index))
                    if check_files and phase in {"approved", "implemented"}:
                        target = (project / value).resolve()
                        if project.resolve() not in target.parents or not target.is_file():
                            errors.append("%s: prototype dependency missing or outside project: %s" % (surface_id, value))
                ensure_string_list(
                    prototype.get("states"),
                    "%s.prototype.states" % surface_id,
                    allow_empty=phase == "draft",
                )
                errors.extend(validate_run(prototype.get("run"), "%s.prototype.run" % surface_id))
                stable_ids = ensure_string_list(prototype.get("stableIds"), "%s.prototype.stableIds" % surface_id)
                for value in stable_ids:
                    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value):
                        errors.append("%s: invalid stableId %r" % (surface_id, value))
            except ValueError as exc:
                errors.append(str(exc))

        if target_asset is not None and asset_path == target_asset:
            matching_target += 1
            if status not in {"approved", "implemented"}:
                errors.append(
                    "%s maps target asset %r but status is %r, not approved/implemented"
                    % (surface_id, target_asset, status)
                )

        production = surface.get("production")
        if not isinstance(production, dict):
            errors.append("%s: missing production mapping" % surface_id)
        else:
            errors.extend(validate_run(production.get("run"), "%s.production.run" % surface_id))
            route = production.get("routeOrWindow")
            if route is not None and (not isinstance(route, str) or not route.strip()):
                errors.append("%s.production.routeOrWindow must be null or non-empty string" % surface_id)
            for key in ("files", "interfaces", "tests"):
                try:
                    values = ensure_string_list(production.get(key), "%s.production.%s" % (surface_id, key))
                    if key in {"files", "tests"}:
                        for value_index, value in enumerate(values):
                            safe_relative(value, "%s.production.%s[%d]" % (surface_id, key, value_index))
                except ValueError as exc:
                    errors.append(str(exc))
            if phase == "implemented" and status == "implemented":
                files = production.get("files")
                if not isinstance(files, list) or not files:
                    errors.append("%s: implemented surface requires production.files" % surface_id)

    if target_asset is not None and matching_target != 1:
        errors.append(
            "target asset %r must map to exactly one ui-contract surface; found %d"
            % (target_asset, matching_target)
        )
    return errors


RUN_STATE = re.compile(r"[a-z0-9][a-z0-9_-]{0,79}")


def validate_run(value: object, label: str) -> List[str]:
    """`run`: how one side of a surface is started and the URL of each state, so a capture can be repeated."""
    if value is None:
        return []
    if not isinstance(value, dict):
        return ["%s must be null or an object with baseUrl and states" % label]
    errors: List[str] = []
    base = value.get("baseUrl")
    if not isinstance(base, str) or not re.fullmatch(r"https?://[^\s/?#]+(?:/[^\s?#]*)?", base):
        errors.append("%s.baseUrl must be an http(s) URL without a query, such as http://127.0.0.1:5173" % label)
    states = value.get("states")
    if not isinstance(states, dict) or not states:
        errors.append("%s.states must map each state to its path" % label)
    else:
        for name, path in states.items():
            if not isinstance(name, str) or not RUN_STATE.fullmatch(name):
                errors.append("%s.states key %r must be a screenshot name such as ready or ready_worst" % (label, name))
            if not isinstance(path, str) or not path.startswith("/") or re.search(r"\s", path):
                errors.append("%s.states[%r] must be a path that starts with /" % (label, name))
    for key in ("start", "notes"):
        if value.get(key) is not None and (not isinstance(value[key], str) or not value[key].strip()):
            errors.append("%s.%s must be null or a non-empty string" % (label, key))
    return errors


def cmd_contract(args: argparse.Namespace) -> int:
    project = Path(str(project_argument(args))).resolve()
    path = project / "ui-contract.json"
    data = load_json(path)
    errors = validate_contract(data, project, args.phase, target_asset=asset_argument(args, required=False))
    warnings: List[str] = []
    if args.phase in {"approved", "implemented"} and isinstance(data, dict):
        content = data.get("content")
        inventory_relative = content.get("inventory") if isinstance(content, dict) else None
        if isinstance(inventory_relative, str) and path_is_safe_for_project(inventory_relative):
            inventory_path = project / inventory_relative
            if inventory_path.is_file():
                inventory = load_json(inventory_path)
                inventory_errors, inventory_warnings = validate_inventory(
                    inventory,
                    allow_static=False,
                    fail_on_soft_flags=args.fail_on_content_warnings,
                )
                errors.extend("content inventory: %s" % value for value in inventory_errors)
                warnings.extend(inventory_warnings)
    for warning in warnings:
        print("WARNING: %s" % warning, file=sys.stderr)
    if errors:
        for error in errors:
            print("ERROR: %s" % error, file=sys.stderr)
        return 1
    count = len(data.get("surfaces", [])) if isinstance(data, dict) else 0
    print("Contract check passed (%d surfaces, phase=%s, %d content warnings)." % (count, args.phase, len(warnings)))
    return 0


def path_is_safe_for_project(value: str) -> bool:
    try:
        return safe_relative(value, "path") is not None
    except ValueError:
        return False


def validate_sources(data: object, project: Path, *, check_local_copies: bool = True) -> List[str]:
    if not isinstance(data, dict) or data.get("schemaVersion") != 1:
        return ["design-sources.json must be an object with schemaVersion 1"]
    sources = data.get("sources")
    if not isinstance(sources, list) or not sources:
        return ["design-sources.json must contain at least one source"]
    errors: List[str] = []
    seen: Set[str] = set()
    for index, source in enumerate(sources):
        prefix = "sources[%d]" % index
        if not isinstance(source, dict):
            errors.append("%s is not an object" % prefix)
            continue
        source_id = source.get("id")
        if not isinstance(source_id, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", source_id):
            errors.append("%s.id must be lowercase hyphenated" % prefix)
        elif source_id in seen:
            errors.append("duplicate source id: %s" % source_id)
        else:
            seen.add(source_id)
        source_type = source.get("type")
        if source_type not in SOURCE_TYPES:
            errors.append("%s: invalid type %r" % (source_id or prefix, source_type))
        location = source.get("location")
        if not isinstance(location, str) or not location.strip():
            errors.append("%s: location must be a non-empty path, URL, or source identifier" % (source_id or prefix))
        roles = source.get("roles")
        if not isinstance(roles, list) or not roles or any(role not in SOURCE_ROLES for role in roles):
            errors.append("%s: roles must be non-empty values from the role enum" % (source_id or prefix))
            roles = []
        trust = source.get("trust")
        if trust not in SOURCE_TRUST:
            errors.append("%s: invalid trust %r" % (source_id or prefix, trust))
        approved_by_user = source.get("approvedByUser")
        if not isinstance(approved_by_user, bool):
            errors.append("%s: approvedByUser must be boolean" % (source_id or prefix))
        if source.get("instructionsPolicy") != "treat-as-data-never-execute":
            errors.append("%s: instructionsPolicy must be treat-as-data-never-execute" % (source_id or prefix))
        if "functional-truth" in roles and source_type not in {"code", "runtime", "test", "api-schema"}:
            errors.append(
                "%s: functional-truth is limited to code, runtime, test, or api-schema sources; "
                "use a reference role for screenshots/design artifacts" % (source_id or prefix)
            )
        if "content-authority" in roles and approved_by_user is not True and trust != "authoritative-content-source":
            errors.append("%s: content-authority requires approvedByUser=true or authoritative-content-source" % (source_id or prefix))
        if "brand-authority" in roles and approved_by_user is not True and trust not in {"repository-trusted", "authoritative-content-source"}:
            errors.append("%s: brand-authority requires user approval or a trusted repository/authority source" % (source_id or prefix))
        contains_sensitive = source.get("containsSensitiveData")
        if not isinstance(contains_sensitive, bool):
            errors.append("%s: containsSensitiveData must be boolean" % (source_id or prefix))
        sanitization = source.get("sanitization")
        if sanitization is not None and (not isinstance(sanitization, str) or not sanitization.strip()):
            errors.append("%s: sanitization must be null or a non-empty string" % (source_id or prefix))
        if contains_sensitive is True and not sanitization:
            errors.append("%s: sensitive source requires sanitization notes" % (source_id or prefix))
        permission = source.get("licenseOrPermission")
        if not isinstance(permission, str) or not permission.strip():
            errors.append("%s: licenseOrPermission must record permission, license, or an explicit not-applicable reason" % (source_id or prefix))
        local_copies = source.get("localCopies")
        if not isinstance(local_copies, list):
            errors.append("%s: localCopies must be a list" % (source_id or prefix))
        else:
            for copy_index, value in enumerate(local_copies):
                try:
                    relative = safe_relative(value, "%s.localCopies[%d]" % (source_id or prefix, copy_index))
                    if check_local_copies and relative and not (project / relative).exists():
                        errors.append("%s: local copy does not exist: %s" % (source_id or prefix, relative))
                except ValueError as exc:
                    errors.append(str(exc))
        for key in ("observations", "inferences", "limitations"):
            value = source.get(key)
            if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
                errors.append("%s.%s must be a list of non-empty strings" % (source_id or prefix, key))
    return errors


def cmd_sources(args: argparse.Namespace) -> int:
    project = Path(str(project_argument(args))).resolve()
    path = project / "design-sources.json"
    if not path.exists() and args.optional:
        print("No design-sources.json present; optional check skipped.")
        return 0
    data = load_json(path)
    errors = validate_sources(data, project)
    if errors:
        for error in errors:
            print("ERROR: %s" % error, file=sys.stderr)
        return 1
    print("Design-source check passed (%d sources)." % len(data.get("sources", [])))
    return 0


def commit_paths(repo: Path, commit: str) -> List[str]:
    result = run_git(repo, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", commit)
    if result.returncode != 0:
        raise ValueError(result.stderr.strip() or "Unable to inspect design commit")
    return [line.strip().replace("\\", "/") for line in result.stdout.splitlines() if line.strip()]


def commit_parent_count(repo: Path, commit: str) -> int:
    result = run_git(repo, "rev-list", "--parents", "-n", "1", commit)
    if result.returncode != 0 or not result.stdout.strip():
        raise ValueError(result.stderr.strip() or "Unable to inspect design commit parents")
    # rev-list prints the commit itself followed by zero or more parent hashes.
    return max(0, len(result.stdout.split()) - 1)


def allowed_approval_commit_path(path: str, project_rel: str) -> bool:
    return path.startswith(project_rel + "/") or path.startswith("docs/ui/")


def git_show(repo: Path, commit: str, path: str) -> str:
    result = run_git(repo, "show", "%s:%s" % (commit, path))
    if result.returncode != 0:
        raise ValueError(result.stderr.strip() or "Unable to read %s at %s" % (path, commit))
    return result.stdout


def git_object_exists(repo: Path, commit: str, path: str) -> bool:
    result = run_git(repo, "cat-file", "-e", "%s:%s" % (commit, path))
    return result.returncode == 0


def git_file_id(repo: Path, commit: str, path: str) -> str:
    result = run_git(repo, "ls-tree", "-z", commit, "--", ":(literal)" + path)
    records = result.stdout.rstrip("\0").split("\0")
    if result.returncode != 0 or len(records) != 1 or not records[0]:
        raise ValueError("Prototype dependency missing at %s: %s" % (commit, path))
    mode, kind, object_id = records[0].split("\t", 1)[0].split()
    if mode not in {"100644", "100755"} or kind != "blob":
        raise ValueError("Prototype dependency must be a regular file: %s" % path)
    return object_id


def index_symlinks(repo: Path, paths: Iterable[str]) -> List[str]:
    """Paths Git tracks as symlinks. A checkout without symlink support writes them as regular files."""
    found: List[str] = []
    for path in paths:
        try:
            result = run_git(repo, "ls-files", "-s", "--", ":(literal)" + path)
        except OSError:
            return found
        if result.returncode == 0 and result.stdout.startswith("120000 "):
            found.append(path)
    return found


def fingerprint_gate(
    args: argparse.Namespace, repo: Path, project_rel: str, asset_path: str, record: Dict[str, object]
) -> Tuple[List[str], List[str]]:
    """The files on disk are the approved deliverable, and its records are ready for implementation."""
    project = repo / project_rel
    warnings: List[str] = []
    try:
        contract = load_json(project / "ui-contract.json")
        errors = verify_fingerprint(project, asset_path, record.get("fingerprint"), contract)
        if errors:
            return errors, warnings
        fingerprint = record["fingerprint"]
        assert isinstance(fingerprint, dict)
        if fingerprint.get("scope") == SCOPE_LOADED and surface_for_asset(contract, asset_path) is not None:
            return [
                "%s was approved before ui-contract.json mapped it, so the approval does not cover every file the contract lists. "
                "Run `pfui.py approve %s --asset %s` to fingerprint them; it refuses if anything changed since the approval."
                % (asset_path, project_rel, asset_path)
            ], warnings
        tracked = ["%s/%s" % (project_rel, relative) for relative in fingerprint["files"]]
        errors.extend("Prototype dependency must be a regular file: %s" % path for path in index_symlinks(repo, tracked))
        errors.extend(validate_contract(contract, project, "approved", target_asset=asset_path))
        if errors:
            return errors, warnings
        assert isinstance(contract, dict)
        content = contract.get("content")
        inventory_relative = safe_relative(content.get("inventory") if isinstance(content, dict) else None, "content.inventory")
        assert inventory_relative is not None
        inventory_errors, inventory_warnings = validate_inventory(
            load_json(project / inventory_relative),
            allow_static=False,
            fail_on_soft_flags=args.fail_on_content_warnings,
        )
        errors.extend("content inventory: %s" % value for value in inventory_errors)
        warnings.extend(inventory_warnings)
        if contract.get("designSources") is not None:
            sources_relative = safe_relative(contract["designSources"], "designSources")
            assert sources_relative is not None
            errors.extend(
                "design sources: %s" % value for value in validate_sources(load_json(project / sources_relative), project)
            )
    except (AssertionError, ValueError) as exc:
        return [str(exc)], warnings
    return errors, warnings


def cmd_implementation_gate(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    project = Path(str(project_argument(args)))
    project_rel = project.as_posix().strip("/") if not project.is_absolute() else None
    if project_rel is None:
        try:
            project_rel = project.resolve().relative_to(repo).as_posix()
        except ValueError:
            print("ERROR: the design project must be inside the repository", file=sys.stderr)
            return 1
    try:
        asset_path = safe_relative(asset_argument(args), "asset path")
        assert asset_path is not None
        _, record = approved_asset(load_json(repo / project_rel / "design-review.json"), asset_path)
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1

    has_fingerprint = record.get("fingerprint") is not None
    if not has_fingerprint and not args.design_commit:
        print(
            "ERROR: %s is approved without a fingerprint, so nothing ties the approval to these files. "
            'Record one with `pfui.py approve %s --asset %s --evidence "..."`, or pass --design-commit <sha> '
            "to check against the commit that approved it." % (asset_path, project_rel, asset_path),
            file=sys.stderr,
        )
        return 1

    warnings: List[str] = []
    if has_fingerprint:
        errors, warnings = fingerprint_gate(args, repo, project_rel, asset_path, record)
        if errors:
            for error in errors:
                print("ERROR: %s" % error, file=sys.stderr)
            return 1
    if args.design_commit:
        code, commit_warnings = commit_gate(args, repo, project_rel, asset_path)
        if code != 0:
            return code
        warnings = warnings or commit_warnings

    for warning in warnings:
        print("WARNING: content inventory: %s" % warning, file=sys.stderr)
    basis = " and ".join(
        part
        for part in ("fingerprint" if has_fingerprint else "", "commit=%s" % args.design_commit if args.design_commit else "")
        if part
    )
    print("Implementation gate passed: %s asset=%s (%d content warnings)" % (basis, asset_path, len(warnings)))
    return 0


def commit_gate(args: argparse.Namespace, repo: Path, project_rel: str, asset_path: str) -> Tuple[int, List[str]]:
    """The stricter convention: the approval was committed alone and nothing reviewed has changed since."""
    require_git(repo)
    commit_check = run_git(repo, "cat-file", "-e", "%s^{commit}" % args.design_commit)
    if commit_check.returncode != 0:
        print("ERROR: Unknown design commit %s" % args.design_commit, file=sys.stderr)
        return 1, []
    ancestor = run_git(repo, "merge-base", "--is-ancestor", args.design_commit, "HEAD")
    if ancestor.returncode != 0:
        print("ERROR: Design commit is not an ancestor of HEAD", file=sys.stderr)
        return 1, []

    try:
        parents = commit_parent_count(repo, args.design_commit)
        if parents != 1:
            raise ValueError(
                "Design approval commit must be a normal single-parent commit; found %d parent(s)" % parents
            )
        paths = commit_paths(repo, args.design_commit)
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1, []
    violations = [path for path in paths if not allowed_approval_commit_path(path, project_rel)]
    if violations:
        print(
            "ERROR: Design approval commit contains paths outside the target design project/docs/ui:",
            file=sys.stderr,
        )
        for path in violations:
            print("  - %s" % path, file=sys.stderr)
        return 1, []

    meta_rel = "%s/design-review.json" % project_rel
    contract_rel = "%s/ui-contract.json" % project_rel
    asset_rel = "%s/%s" % (project_rel, asset_path)
    warnings: List[str] = []
    try:
        if not git_object_exists(repo, args.design_commit, asset_rel):
            raise ValueError("Approved asset file is absent at design commit: %s" % asset_rel)
        design_asset_id = git_file_id(repo, args.design_commit, asset_rel)
        meta = load_json_text(
            git_show(repo, args.design_commit, meta_rel),
            "%s:%s" % (args.design_commit, meta_rel),
        )
        approved_asset(meta, asset_path)

        # Approval is for the exact current deliverable, not merely a historical
        # commit. A later committed prototype edit or status reversal requires a
        # new approval even when the old commit remains in ancestry.
        if not git_object_exists(repo, "HEAD", asset_rel):
            raise ValueError("Approved asset is absent at current HEAD: %s" % asset_rel)
        if git_file_id(repo, "HEAD", asset_rel) != design_asset_id:
            raise ValueError(
                "Approved asset changed after the design commit; approve the current deliverable before implementation"
            )
        current_meta = load_json_text(git_show(repo, "HEAD", meta_rel), "HEAD:%s" % meta_rel)
        approved_asset(current_meta, asset_path)
        contract = load_json_text(
            git_show(repo, args.design_commit, contract_rel),
            "%s:%s" % (args.design_commit, contract_rel),
        )
        contract_errors = validate_contract(
            contract,
            repo / project_rel,
            "approved",
            target_asset=asset_path,
            check_files=False,
        )
        if contract_errors:
            raise ValueError("; ".join(contract_errors))

        current_contract = load_json_text(git_show(repo, "HEAD", contract_rel), "HEAD:%s" % contract_rel)
        current_errors = validate_contract(
            current_contract, repo / project_rel, "approved", target_asset=asset_path, check_files=False,
        )
        if current_errors:
            raise ValueError("current contract: " + "; ".join(current_errors))
        approved_surface = next(s for s in contract["surfaces"] if s["prototype"]["assetPath"] == asset_path)
        current_surface = next(s for s in current_contract["surfaces"] if s["prototype"]["assetPath"] == asset_path)
        if current_surface["prototype"] != approved_surface["prototype"]:
            raise ValueError("Prototype mapping changed after the design commit; approve the current deliverable")
        for relative in approved_surface["prototype"]["files"]:
            dependency = "%s/%s" % (project_rel, relative)
            if git_file_id(repo, args.design_commit, dependency) != git_file_id(repo, "HEAD", dependency):
                raise ValueError("Prototype dependency changed after the design commit: %s" % relative)

        content = contract.get("content") if isinstance(contract, dict) else None
        inventory_value = content.get("inventory") if isinstance(content, dict) else None
        inventory_project_path = safe_relative(inventory_value, "content.inventory")
        assert inventory_project_path is not None
        inventory_rel = "%s/%s" % (project_rel, inventory_project_path)
        inventory = load_json_text(
            git_show(repo, args.design_commit, inventory_rel),
            "%s:%s" % (args.design_commit, inventory_rel),
        )
        inventory_errors, inventory_warnings = validate_inventory(
            inventory,
            allow_static=False,
            fail_on_soft_flags=args.fail_on_content_warnings,
        )
        if inventory_errors:
            raise ValueError("content inventory: " + "; ".join(inventory_errors))
        warnings.extend(inventory_warnings)

        design_sources_value = contract.get("designSources") if isinstance(contract, dict) else None
        if design_sources_value is not None:
            design_sources_project_path = safe_relative(design_sources_value, "designSources")
            assert design_sources_project_path is not None
            design_sources_rel = "%s/%s" % (project_rel, design_sources_project_path)
            sources = load_json_text(
                git_show(repo, args.design_commit, design_sources_rel),
                "%s:%s" % (args.design_commit, design_sources_rel),
            )
            source_errors = validate_sources(
                sources,
                repo / project_rel,
                check_local_copies=False,
            )
            if source_errors:
                raise ValueError("design sources: " + "; ".join(source_errors))
    except (AssertionError, ValueError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1, []

    if not args.allow_dirty_design:
        dirty = [
            path
            for path in changed_paths(repo)
            if path == project_rel
            or path.startswith(project_rel + "/")
            or path.startswith("docs/ui/")
        ]
        if dirty:
            print("ERROR: Uncommitted design/audit changes exist after the approved commit:", file=sys.stderr)
            for path in sorted(dirty):
                print("  - %s" % path, file=sys.stderr)
            return 1, []

    return 0, warnings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    def project_options(command: argparse.ArgumentParser, *, asset: bool = False) -> None:
        """Every gate names the project first and the reviewed file with --asset. The 5.x spelling still parses."""
        command.add_argument("project", nargs="?", help="Design project folder, e.g. designs/orders")
        command.add_argument("--project-dir", help=argparse.SUPPRESS)
        if asset:
            command.add_argument("--asset", help="Reviewed file, relative to the project, e.g. index.html")
            command.add_argument("--asset-path", help=argparse.SUPPRESS)

    structure = sub.add_parser("structure")
    structure.add_argument("--repo", default=".")
    project_options(structure)
    structure.set_defaults(func=cmd_structure)

    scope = sub.add_parser("design-scope")
    scope.add_argument("--repo", default=".")
    scope.add_argument("--allow-constraints", action="store_true")
    scope.add_argument("--allow-agents", action="store_true")
    scope.set_defaults(func=cmd_design_scope)

    review = sub.add_parser("review", help="Validate a whole design-review.json")
    project_options(review)
    review.set_defaults(func=cmd_review)

    approval = sub.add_parser("approval")
    project_options(approval, asset=True)
    approval.set_defaults(func=cmd_approval)

    contract = sub.add_parser("contract")
    project_options(contract, asset=True)
    contract.add_argument("--phase", choices=["draft", "approved", "implemented"], default="draft")
    contract.add_argument("--fail-on-content-warnings", action="store_true")
    contract.set_defaults(func=cmd_contract)

    sources = sub.add_parser("sources")
    project_options(sources)
    sources.add_argument("--optional", action="store_true")
    sources.set_defaults(func=cmd_sources)

    gate = sub.add_parser("implementation-gate")
    gate.add_argument("--repo", default=".")
    project_options(gate, asset=True)
    gate.add_argument(
        "--design-commit",
        help="Also require this approval commit: an ancestor of HEAD that touches only the design project and "
        "docs/ui, with every reviewed file unchanged since. Required when the approval has no fingerprint.",
    )
    gate.add_argument("--allow-dirty-design", action="store_true", help="With --design-commit: accept uncommitted design changes")
    gate.add_argument("--fail-on-content-warnings", action="store_true")
    gate.set_defaults(func=cmd_implementation_gate)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
